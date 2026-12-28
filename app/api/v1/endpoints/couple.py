import hashlib
import json
import secrets
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.api.v1.endpoints.ledger import _month_range
from app.core.config import settings
from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.account import CoupleInvite, CoupleLink, User
from app.models.couple_schema import (
    CoupleMemberStat,
    CoupleSettingsIn,
    CoupleStatsOut,
    CoupleStatusOut,
    CoupleTransactionListOut,
    CoupleTransactionOut,
    InviteOut,
    JoinCoupleIn,
    PartnerOut,
)
from app.models.ledger import Transaction
from app.models.ledger_schema import CategoryOut
from app.models.response import ResponseModel
from app.services.cache import delete_pattern, get_json, set_json
from app.services.couple import get_couple_link, get_partner, pair_key

router = APIRouter(prefix="/couple", tags=["情侣账本"])

INVITE_TTL_MINUTES = 30
INVITE_CODE_LENGTH = 6
INVITE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _require_partner(db: Session, user_id: str) -> User:
    partner = get_partner(db, user_id)
    if not partner:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="尚未绑定情侣，请先完成绑定",
        )
    return partner


def _pending_invite(db: Session, user_id: str) -> Optional[CoupleInvite]:
    return (
        db.query(CoupleInvite)
        .filter(
            CoupleInvite.inviter_id == user_id,
            CoupleInvite.used_by.is_(None),
            CoupleInvite.expires_at > datetime.now(),
        )
        .order_by(CoupleInvite.created_at.desc())
        .first()
    )


def _require_ledger_share(db: Session, user_id: str) -> None:
    link = get_couple_link(db, user_id)
    if not link or not link.share_ledger:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="账本共享已关闭，请在共享设置中开启",
        )


def _status_data(db: Session, user_id: str) -> CoupleStatusOut:
    link = get_couple_link(db, user_id)
    partner = get_partner(db, user_id)
    if partner and link:
        return CoupleStatusOut(
            linked=True,
            partner=PartnerOut(id=partner.id, username=partner.username),
            share_ledger=link.share_ledger,
            share_plans=link.share_plans,
            share_trips=link.share_trips,
        )

    invite = _pending_invite(db, user_id)
    return CoupleStatusOut(
        linked=False,
        invite_code=invite.code if invite else None,
        invite_expires_at=invite.expires_at if invite else None,
    )


def _couple_cache_key(pair: str, kind: str, filters: dict) -> str:
    serialized = json.dumps(filters, ensure_ascii=False, sort_keys=True)
    fingerprint = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    return f"couple:{kind}:{pair}:{fingerprint}"


@router.get("/status", response_model=ResponseModel[CoupleStatusOut])
async def couple_status(
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """查询情侣绑定状态及待使用的邀请码"""
    return ResponseModel(data=_status_data(db, current_user["id"]))


@router.put("/settings", response_model=ResponseModel[CoupleStatusOut])
async def update_settings(
    payload: CoupleSettingsIn,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """更新账本、计划、旅行的共享开关"""
    user_id = current_user["id"]
    link = get_couple_link(db, user_id)
    if not link:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="尚未绑定情侣，请先完成绑定",
        )

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if value is not None:
            setattr(link, field, value)
    db.commit()

    partner = get_partner(db, user_id)
    if partner:
        pair = pair_key(user_id, partner.id)
        delete_pattern(f"couple:stats:{pair}:*")
        delete_pattern(f"couple:transactions:{pair}:*")

    return ResponseModel(data=_status_data(db, user_id))


@router.post("/invite", response_model=ResponseModel[InviteOut])
async def create_invite(
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """生成 30 分钟有效的一次性邀请码"""
    user_id = current_user["id"]
    if get_couple_link(db, user_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="你已经绑定了情侣，无需重复邀请",
        )

    # 重新生成时作废旧邀请码，避免多个有效码同时流出
    db.query(CoupleInvite).filter(
        CoupleInvite.inviter_id == user_id,
        CoupleInvite.used_by.is_(None),
    ).delete(synchronize_session=False)

    expires_at = datetime.now() + timedelta(minutes=INVITE_TTL_MINUTES)
    code = ""
    for _ in range(5):
        candidate = "".join(
            secrets.choice(INVITE_ALPHABET) for _ in range(INVITE_CODE_LENGTH)
        )
        if not db.query(CoupleInvite.id).filter(CoupleInvite.code == candidate).first():
            code = candidate
            break
    if not code:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="邀请码生成失败，请重试",
        )

    db.add(
        CoupleInvite(code=code, inviter_id=user_id, expires_at=expires_at)
    )
    db.commit()
    return ResponseModel(data=InviteOut(code=code, expires_at=expires_at))


@router.post("/join", response_model=ResponseModel[CoupleStatusOut])
async def join_couple(
    payload: JoinCoupleIn,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """使用对方邀请码完成绑定"""
    user_id = current_user["id"]
    code = payload.code.strip().upper()

    invite = db.query(CoupleInvite).filter(CoupleInvite.code == code).first()
    if not invite or invite.used_by or invite.expires_at <= datetime.now():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="邀请码无效或已过期",
        )
    if invite.inviter_id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能使用自己的邀请码",
        )
    if get_couple_link(db, user_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="你已经绑定了情侣",
        )

    inviter = db.query(User).filter(User.id == invite.inviter_id).first()
    if not inviter:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="邀请人不存在",
        )
    if get_couple_link(db, inviter.id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="对方已经绑定了其他人",
        )

    db.add(CoupleLink(user_a_id=inviter.id, user_b_id=user_id))
    invite.used_by = user_id
    # 同一邀请人剩余的邀请码立即失效
    db.query(CoupleInvite).filter(
        CoupleInvite.inviter_id == inviter.id,
        CoupleInvite.id != invite.id,
        CoupleInvite.used_by.is_(None),
    ).delete(synchronize_session=False)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="绑定冲突，请刷新后重试",
        )

    pair = pair_key(user_id, inviter.id)
    delete_pattern(f"couple:stats:{pair}:*")
    delete_pattern(f"couple:transactions:{pair}:*")

    return ResponseModel(data=_status_data(db, user_id))


@router.get("/transactions", response_model=ResponseModel[CoupleTransactionListOut])
async def couple_transactions(
    month: Optional[str] = Query(default=None, description="月份，格式 YYYY-MM"),
    type: Optional[str] = Query(default=None, pattern="^(expense|income)$"),
    owner: Literal["all", "me", "partner"] = Query(default="all"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """分页查看两人合并账单，支持只看我或只看对方"""
    user_id = current_user["id"]
    partner = _require_partner(db, user_id)
    _require_ledger_share(db, user_id)
    start, end, month_key = _month_range(month)
    pair = pair_key(user_id, partner.id)

    cache_key = _couple_cache_key(
        pair,
        "transactions",
        {
            "month": month_key,
            "type": type,
            "owner": owner,
            "page": page,
            "page_size": page_size,
        },
    )
    cached = get_json(cache_key)
    if cached is not None:
        return ResponseModel(data=CoupleTransactionListOut(**cached))

    if owner == "me":
        owner_ids = [user_id]
    elif owner == "partner":
        owner_ids = [partner.id]
    else:
        owner_ids = [user_id, partner.id]

    query = (
        db.query(Transaction)
        .options(joinedload(Transaction.category))
        .filter(
            Transaction.user_id.in_(owner_ids),
            Transaction.occurred_at >= start,
            Transaction.occurred_at < end,
        )
    )
    if type:
        query = query.filter(Transaction.type == type)

    total = query.count()
    rows = (
        query.order_by(Transaction.occurred_at.desc(), Transaction.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    name_map = {user_id: current_user["username"], partner.id: partner.username}
    items = [
        CoupleTransactionOut(
            id=row.id,
            type=row.type,
            amount=float(row.amount),
            category_id=row.category_id,
            category=CategoryOut.model_validate(row.category),
            merchant=row.merchant,
            description=row.description,
            occurred_at=row.occurred_at,
            source=row.source,
            created_at=row.created_at,
            owner_id=row.user_id,
            owner_name=name_map[row.user_id],
            is_me=row.user_id == user_id,
        )
        for row in rows
    ]

    data = CoupleTransactionListOut(
        total=total, page=page, page_size=page_size, items=items
    )
    set_json(cache_key, data.model_dump(mode="json"), settings.CACHE_TTL_SECONDS)
    return ResponseModel(data=data)


@router.get("/stats", response_model=ResponseModel[CoupleStatsOut])
async def couple_stats(
    month: Optional[str] = Query(default=None, description="月份，格式 YYYY-MM"),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """两人合计统计，并给出各自支出与收入"""
    user_id = current_user["id"]
    partner = _require_partner(db, user_id)
    _require_ledger_share(db, user_id)
    start, end, month_key = _month_range(month)
    pair = pair_key(user_id, partner.id)

    cache_key = f"couple:stats:{pair}:{month_key}"
    cached = get_json(cache_key)
    if cached is not None:
        return ResponseModel(data=CoupleStatsOut(**cached))

    rows = (
        db.query(Transaction)
        .filter(
            Transaction.user_id.in_([user_id, partner.id]),
            Transaction.occurred_at >= start,
            Transaction.occurred_at < end,
        )
        .all()
    )

    totals = {
        user_id: {"expense": Decimal("0"), "income": Decimal("0"), "count": 0},
        partner.id: {"expense": Decimal("0"), "income": Decimal("0"), "count": 0},
    }
    for row in rows:
        item = totals[row.user_id]
        item[row.type] += Decimal(row.amount)
        item["count"] += 1

    expense_total = sum((item["expense"] for item in totals.values()), Decimal("0"))
    income_total = sum((item["income"] for item in totals.values()), Decimal("0"))

    def member(user_id_value: str, name: str) -> CoupleMemberStat:
        item = totals[user_id_value]
        return CoupleMemberStat(
            user_id=user_id_value,
            username=name,
            is_me=user_id_value == user_id,
            expense=round(float(item["expense"]), 2),
            income=round(float(item["income"]), 2),
            balance=round(float(item["income"] - item["expense"]), 2),
            count=item["count"],
        )

    data = CoupleStatsOut(
        month=month_key,
        expense=round(float(expense_total), 2),
        income=round(float(income_total), 2),
        balance=round(float(income_total - expense_total), 2),
        count=len(rows),
        members=[
            member(user_id, current_user["username"]),
            member(partner.id, partner.username),
        ],
    )
    set_json(cache_key, data.model_dump(mode="json"), settings.CACHE_TTL_SECONDS)
    return ResponseModel(data=data)
