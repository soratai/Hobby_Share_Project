from datetime import datetime
from decimal import Decimal
import hashlib
import json
from typing import Dict, List, Optional, Set, Tuple
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.ledger import Category, Transaction
from app.models.ledger_schema import (
    CategoryOut,
    CategoryStat,
    DailyStat,
    ImportResultOut,
    StatsOut,
    TransactionCreate,
    TransactionListOut,
    TransactionOut,
)
from app.models.response import ResponseModel
from app.services.bill_import import BillParseError, classify_category, parse_bill
from app.services.cache import delete_pattern, get_json, set_json
from app.services.couple import get_partner, pair_key

router = APIRouter(prefix="/ledger", tags=["记账"])

MAX_IMPORT_SIZE = 10 * 1024 * 1024
CATEGORY_CACHE_KEY = "ledger:categories:all"
CATEGORY_CACHE_TTL = 3600


def _invalidate_user_cache(db: Session, user_id: str) -> None:
    delete_pattern(f"ledger:stats:{user_id}:*")
    delete_pattern(f"ledger:transactions:{user_id}:*")

    # 已绑定情侣时，两人的合并视图缓存也要一起失效
    partner = get_partner(db, user_id)
    if partner:
        pair = pair_key(user_id, partner.id)
        delete_pattern(f"couple:stats:{pair}:*")
        delete_pattern(f"couple:transactions:{pair}:*")


def _transactions_cache_key(user_id: str, filters: dict) -> str:
    serialized = json.dumps(filters, ensure_ascii=False, sort_keys=True)
    fingerprint = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    return f"ledger:transactions:{user_id}:{fingerprint}"


def _month_range(month: Optional[str]) -> Tuple[datetime, datetime, str]:
    now = datetime.now()
    if month:
        try:
            start = datetime.strptime(month, "%Y-%m")
        except ValueError:
            raise HTTPException(status_code=400, detail="月份格式应为 YYYY-MM")
    else:
        start = datetime(now.year, now.month, 1)
        month = f"{now.year:04d}-{now.month:02d}"

    if start.month == 12:
        end = datetime(start.year + 1, 1, 1)
    else:
        end = datetime(start.year, start.month + 1, 1)
    return start, end, month


def _normalize_time(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(ZoneInfo("Asia/Shanghai")).replace(tzinfo=None)


def _get_category(db: Session, category_id: int) -> Category:
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="分类不存在")
    return category


@router.get("/categories", response_model=ResponseModel[List[CategoryOut]])
async def list_categories(
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """获取系统预置收支分类"""
    cached = get_json(CATEGORY_CACHE_KEY)
    if cached is not None:
        return ResponseModel(data=[CategoryOut(**item) for item in cached])

    categories = (
        db.query(Category)
        .order_by(Category.type.desc(), Category.sort_order.asc(), Category.id.asc())
        .all()
    )
    data = [CategoryOut.model_validate(category) for category in categories]
    set_json(
        CATEGORY_CACHE_KEY,
        [item.model_dump(mode="json") for item in data],
        CATEGORY_CACHE_TTL,
    )
    return ResponseModel(data=data)


@router.post(
    "/transactions",
    response_model=ResponseModel[TransactionOut],
    status_code=status.HTTP_201_CREATED,
)
async def create_transaction(
    payload: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """新增一笔收支"""
    category = _get_category(db, payload.category_id)
    if category.type != payload.type:
        raise HTTPException(status_code=400, detail="分类类型与收支类型不一致")

    transaction = Transaction(
        user_id=current_user["id"],
        category_id=category.id,
        type=payload.type,
        amount=payload.amount,
        merchant=payload.merchant.strip(),
        description=payload.description.strip(),
        occurred_at=_normalize_time(payload.occurred_at),
        source=payload.source.strip() or "manual",
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    transaction.category = category
    _invalidate_user_cache(db, current_user["id"])
    return ResponseModel(data=transaction)


@router.get("/transactions", response_model=ResponseModel[TransactionListOut])
async def list_transactions(
    month: Optional[str] = Query(default=None, description="月份，格式 YYYY-MM"),
    type: Optional[str] = Query(default=None, pattern="^(expense|income)$"),
    category_id: Optional[int] = None,
    keyword: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """分页查询收支流水"""
    start, end, month_key = _month_range(month)
    cache_key = _transactions_cache_key(
        current_user["id"],
        {
            "month": month_key,
            "type": type,
            "category_id": category_id,
            "keyword": keyword,
            "page": page,
            "page_size": page_size,
        },
    )
    cached = get_json(cache_key)
    if cached is not None:
        return ResponseModel(data=TransactionListOut(**cached))

    query = (
        db.query(Transaction)
        .options(joinedload(Transaction.category))
        .filter(
            Transaction.user_id == current_user["id"],
            Transaction.occurred_at >= start,
            Transaction.occurred_at < end,
        )
    )
    if type:
        query = query.filter(Transaction.type == type)
    if category_id:
        query = query.filter(Transaction.category_id == category_id)
    if keyword:
        like = f"%{keyword.strip()}%"
        query = query.filter(
            (Transaction.merchant.ilike(like)) | (Transaction.description.ilike(like))
        )

    total = query.count()
    items = (
        query.order_by(Transaction.occurred_at.desc(), Transaction.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    data = TransactionListOut(total=total, page=page, page_size=page_size, items=items)
    set_json(cache_key, data.model_dump(mode="json"), settings.CACHE_TTL_SECONDS)
    return ResponseModel(data=data)


@router.delete("/transactions/{transaction_id}", response_model=ResponseModel[Dict])
async def delete_transaction(
    transaction_id: str,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """删除一笔收支"""
    transaction = (
        db.query(Transaction)
        .filter(
            Transaction.id == transaction_id,
            Transaction.user_id == current_user["id"],
        )
        .first()
    )
    if not transaction:
        raise HTTPException(status_code=404, detail="记录不存在")

    db.delete(transaction)
    db.commit()
    _invalidate_user_cache(db, current_user["id"])
    return ResponseModel(data={"id": transaction_id})


@router.get("/stats", response_model=ResponseModel[StatsOut])
async def monthly_stats(
    month: Optional[str] = Query(default=None, description="月份，格式 YYYY-MM"),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """月度收支统计与分类占比"""
    start, end, month_key = _month_range(month)
    cache_key = f"ledger:stats:{current_user['id']}:{month_key}"
    cached = get_json(cache_key)
    if cached is not None:
        return ResponseModel(data=StatsOut(**cached))

    rows = (
        db.query(Transaction)
        .options(joinedload(Transaction.category))
        .filter(
            Transaction.user_id == current_user["id"],
            Transaction.occurred_at >= start,
            Transaction.occurred_at < end,
        )
        .all()
    )

    expense_total = Decimal("0")
    income_total = Decimal("0")
    category_totals: Dict[int, Dict] = {}
    daily: Dict[str, Dict[str, Decimal]] = {}

    for row in rows:
        amount = Decimal(row.amount)
        date_key = row.occurred_at.strftime("%Y-%m-%d")
        daily.setdefault(date_key, {"expense": Decimal("0"), "income": Decimal("0")})
        daily[date_key][row.type] += amount

        if row.type == "expense":
            expense_total += amount
        else:
            income_total += amount

        stat = category_totals.setdefault(
            row.category_id,
            {
                "category": row.category,
                "amount": Decimal("0"),
                "count": 0,
            },
        )
        stat["amount"] += amount
        stat["count"] += 1

    by_category = []
    for item in category_totals.values():
        amount = item["amount"]
        base = expense_total if item["category"].type == "expense" else income_total
        percentage = float(amount / base * 100) if base else 0.0
        by_category.append(
            CategoryStat(
                category_id=item["category"].id,
                name=item["category"].name,
                icon=item["category"].icon,
                color=item["category"].color,
                type=item["category"].type,
                amount=round(float(amount), 2),
                count=item["count"],
                percentage=round(percentage, 1),
            )
        )
    by_category.sort(key=lambda stat: stat.amount, reverse=True)

    daily_stats = [
        DailyStat(
            date=date_key,
            expense=round(float(values["expense"]), 2),
            income=round(float(values["income"]), 2),
        )
        for date_key, values in sorted(daily.items())
    ]

    data = StatsOut(
        month=month_key,
        expense=round(float(expense_total), 2),
        income=round(float(income_total), 2),
        balance=round(float(income_total - expense_total), 2),
        count=len(rows),
        by_category=by_category,
        daily=daily_stats,
    )
    set_json(cache_key, data.model_dump(mode="json"), settings.CACHE_TTL_SECONDS)
    return ResponseModel(data=data)


@router.post("/import", response_model=ResponseModel[ImportResultOut])
async def import_bill(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """导入支付宝 / 微信 CSV 账单（自动识别来源与编码）"""
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="文件内容为空")
    if len(content) > MAX_IMPORT_SIZE:
        raise HTTPException(status_code=413, detail="文件不能超过 10MB")

    try:
        parsed = parse_bill(content, file.filename or "")
    except BillParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    categories = {category.name: category for category in db.query(Category).all()}

    existing_ids: Set[str] = {
        external_id
        for (external_id,) in db.query(Transaction.external_id)
        .filter(
            Transaction.user_id == current_user["id"],
            Transaction.source == parsed.source,
            Transaction.external_id.isnot(None),
        )
        .all()
    }

    imported = 0
    duplicated = 0
    seen: Set[str] = set()

    for row in parsed.rows:
        if row.external_id in existing_ids or row.external_id in seen:
            duplicated += 1
            continue
        seen.add(row.external_id)

        category_name = classify_category(
            row.direction, row.category_hint, row.merchant, row.product
        )
        category = categories.get(category_name)
        if category is None:
            category = categories.get("其他" if row.direction == "expense" else "其他收入")
        if category is None:
            continue

        db.add(
            Transaction(
                user_id=current_user["id"],
                category_id=category.id,
                type=row.direction,
                amount=row.amount,
                merchant=row.merchant or row.product,
                description=row.product,
                occurred_at=row.occurred_at,
                source=parsed.source,
                external_id=row.external_id[:128],
            )
        )
        imported += 1

    if imported:
        db.commit()
        _invalidate_user_cache(db, current_user["id"])

    source_label = "支付宝" if parsed.source == "alipay" else "微信"
    message = f"已从{source_label}账单导入 {imported} 笔记录"
    if duplicated:
        message += f"，跳过 {duplicated} 笔重复记录"

    return ResponseModel(
        data=ImportResultOut(
            source=parsed.source,
            total=len(parsed.rows),
            imported=imported,
            duplicated=duplicated,
            failed=parsed.skipped,
            message=message,
        )
    )
