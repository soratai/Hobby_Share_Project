from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, status as http_status
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.account import User
from app.models.plan import Goal, PlanItem
from app.models.plan_schema import (
    DailyPlanStat,
    GoalBreakdownOut,
    GoalBreakdownRequest,
    GoalCreate,
    GoalOut,
    GoalUpdate,
    PlanItemCreate,
    PlanItemOut,
    PlanItemStatusUpdate,
    PlanItemUpdate,
    PlanMonthOut,
    PlanStatsOut,
)
from app.models.response import ResponseModel
from app.services.couple import get_shared_user_ids

router = APIRouter(prefix="/plans", tags=["计划"])


def _today() -> date:
    return datetime.now(ZoneInfo("Asia/Shanghai")).date()


def _month_bounds(month: Optional[str]) -> Tuple[date, date, str]:
    if month:
        try:
            start = datetime.strptime(month, "%Y-%m").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="月份格式应为 YYYY-MM")
    else:
        start = _today().replace(day=1)

    if start.month == 12:
        end = date(start.year + 1, 1, 1)
    else:
        end = date(start.year, start.month + 1, 1)
    return start, end, f"{start.year:04d}-{start.month:02d}"


def _plan_user_ids(db: Session, current_user: Dict) -> List[str]:
    return get_shared_user_ids(db, current_user["id"], "plans")


def _name_map(db: Session, user_ids: List[str], current_user: Dict) -> Dict[str, str]:
    rows = db.query(User.id, User.username).filter(User.id.in_(user_ids)).all()
    names = {user_id: username for user_id, username in rows}
    names[current_user["id"]] = current_user["username"]
    return names


def _get_goal(db: Session, goal_id: str, user_ids: List[str]) -> Goal:
    goal = (
        db.query(Goal)
        .filter(Goal.id == goal_id, Goal.user_id.in_(user_ids))
        .first()
    )
    if not goal:
        raise HTTPException(status_code=404, detail="目标不存在")
    return goal


def _get_item(db: Session, item_id: str, user_ids: List[str]) -> PlanItem:
    item = (
        db.query(PlanItem)
        .options(joinedload(PlanItem.goal))
        .filter(PlanItem.id == item_id, PlanItem.user_id.in_(user_ids))
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="计划不存在")
    return item


def _check_version(expected: Optional[int], current: int) -> None:
    if expected is not None and expected != current:
        raise HTTPException(status_code=409, detail="数据已被修改，请刷新后重试")


def _clean_title(value: str) -> str:
    title = value.strip()
    if not title:
        raise HTTPException(status_code=400, detail="标题不能为空")
    return title


def _goal_counts(
    db: Session, user_ids: List[str], goal_ids: List[str]
) -> Dict[str, Tuple[int, int]]:
    if not goal_ids:
        return {}
    rows = (
        db.query(PlanItem.goal_id, PlanItem.status)
        .filter(PlanItem.user_id.in_(user_ids), PlanItem.goal_id.in_(goal_ids))
        .all()
    )
    counts: Dict[str, List[int]] = defaultdict(lambda: [0, 0])
    for goal_id, item_status in rows:
        counts[goal_id][0] += 1
        if item_status == "done":
            counts[goal_id][1] += 1
    return {goal_id: (value[0], value[1]) for goal_id, value in counts.items()}


def _goal_out(
    goal: Goal,
    counts: Dict[str, Tuple[int, int]],
    names: Dict[str, str],
    current_user_id: str,
) -> GoalOut:
    total, done = counts.get(goal.id, (0, 0))
    progress = round(done / total * 100, 1) if total else 0.0
    return GoalOut(
        id=goal.id,
        title=goal.title,
        description=goal.description,
        target_date=goal.target_date,
        category=goal.category,
        status=goal.status,
        total_items=total,
        done_items=done,
        progress=progress,
        version=goal.version,
        owner_id=goal.user_id,
        owner_name=names.get(goal.user_id, ""),
        is_me=goal.user_id == current_user_id,
        created_at=goal.created_at,
        updated_at=goal.updated_at,
    )


def _item_out(
    item: PlanItem, names: Dict[str, str], current_user_id: str
) -> PlanItemOut:
    return PlanItemOut(
        id=item.id,
        goal_id=item.goal_id,
        goal_title=item.goal.title if item.goal else None,
        plan_date=item.plan_date,
        title=item.title,
        note=item.note,
        priority=item.priority,
        estimated_minutes=item.estimated_minutes,
        status=item.status,
        completed_at=item.completed_at,
        version=item.version,
        owner_id=item.user_id,
        owner_name=names.get(item.user_id, ""),
        is_me=item.user_id == current_user_id,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


def _streak_days(db: Session, user_ids: List[str]) -> int:
    today = _today()
    since = today - timedelta(days=365)
    rows = (
        db.query(PlanItem.plan_date)
        .filter(
            PlanItem.user_id.in_(user_ids),
            PlanItem.status == "done",
            PlanItem.plan_date >= since,
            PlanItem.plan_date <= today,
        )
        .distinct()
        .all()
    )
    done_dates = {row[0] for row in rows}
    cursor = today if today in done_dates else today - timedelta(days=1)
    streak = 0
    while cursor in done_dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def _build_stats(
    db: Session,
    user_ids: List[str],
    month: str,
    start: date,
    end: date,
    items: List[PlanItem],
) -> PlanStatsOut:
    total = len(items)
    done = sum(1 for item in items if item.status == "done")
    daily: Dict[date, List[int]] = defaultdict(lambda: [0, 0])
    for item in items:
        daily[item.plan_date][0] += 1
        if item.status == "done":
            daily[item.plan_date][1] += 1

    daily_stats = [
        DailyPlanStat(date=day, total=values[0], done=values[1])
        for day, values in sorted(daily.items())
    ]
    return PlanStatsOut(
        month=month,
        total=total,
        done=done,
        todo=total - done,
        completion_rate=round(done / total * 100, 1) if total else 0.0,
        streak=_streak_days(db, user_ids),
        daily=daily_stats,
    )


@router.get("/goals", response_model=ResponseModel[List[GoalOut]])
async def list_goals(
    month: Optional[str] = Query(default=None, description="月份，格式 YYYY-MM"),
    status_filter: Optional[str] = Query(
        default=None, alias="status", pattern="^(active|done)$"
    ),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """查询未来目标，可按目标月份和状态筛选"""
    user_ids = _plan_user_ids(db, current_user)
    names = _name_map(db, user_ids, current_user)
    query = db.query(Goal).filter(Goal.user_id.in_(user_ids))
    if month:
        start, end, _ = _month_bounds(month)
        query = query.filter(Goal.target_date >= start, Goal.target_date < end)
    if status_filter:
        query = query.filter(Goal.status == status_filter)

    goals = query.order_by(Goal.target_date.asc(), Goal.created_at.asc()).all()
    counts = _goal_counts(db, user_ids, [goal.id for goal in goals])
    return ResponseModel(
        data=[
            _goal_out(goal, counts, names, current_user["id"]) for goal in goals
        ]
    )


@router.get("/goals/{goal_id}", response_model=ResponseModel[GoalOut])
async def get_goal(
    goal_id: str,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    user_ids = _plan_user_ids(db, current_user)
    goal = _get_goal(db, goal_id, user_ids)
    counts = _goal_counts(db, user_ids, [goal.id])
    names = _name_map(db, user_ids, current_user)
    return ResponseModel(data=_goal_out(goal, counts, names, current_user["id"]))


@router.post(
    "/goals",
    response_model=ResponseModel[GoalOut],
    status_code=http_status.HTTP_201_CREATED,
)
async def create_goal(
    payload: GoalCreate,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """创建未来目标"""
    user_id = current_user["id"]
    goal = Goal(
        user_id=user_id,
        title=_clean_title(payload.title),
        description=payload.description,
        target_date=payload.target_date,
        category=payload.category.strip() or "个人",
        status=payload.status,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    names = {user_id: current_user["username"]}
    return ResponseModel(data=_goal_out(goal, {}, names, user_id))


@router.put("/goals/{goal_id}", response_model=ResponseModel[GoalOut])
async def update_goal(
    goal_id: str,
    payload: GoalUpdate,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    user_ids = _plan_user_ids(db, current_user)
    goal = _get_goal(db, goal_id, user_ids)
    _check_version(payload.version, goal.version)

    updates = payload.model_dump(exclude_unset=True, exclude={"version"})
    if "title" in updates:
        if updates["title"] is None:
            raise HTTPException(status_code=400, detail="标题不能为空")
        updates["title"] = _clean_title(updates["title"])
    if "category" in updates:
        updates["category"] = (updates["category"] or "").strip() or "个人"
    if "target_date" in updates and updates["target_date"] is None:
        raise HTTPException(status_code=400, detail="目标日期不能为空")
    if "status" in updates and updates["status"] is None:
        raise HTTPException(status_code=400, detail="目标状态不能为空")

    for field, value in updates.items():
        setattr(goal, field, value)
    goal.updated_by = current_user["id"]
    goal.version += 1
    db.commit()
    db.refresh(goal)

    counts = _goal_counts(db, user_ids, [goal.id])
    names = _name_map(db, user_ids, current_user)
    return ResponseModel(data=_goal_out(goal, counts, names, current_user["id"]))


@router.delete("/goals/{goal_id}", response_model=ResponseModel[Dict])
async def delete_goal(
    goal_id: str,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """删除目标，关联的每日计划保留但解除关联"""
    goal = _get_goal(db, goal_id, _plan_user_ids(db, current_user))
    db.delete(goal)
    db.commit()
    return ResponseModel(data={"id": goal_id})


@router.post(
    "/goals/{goal_id}/breakdown",
    response_model=ResponseModel[GoalBreakdownOut],
    status_code=http_status.HTTP_201_CREATED,
)
async def breakdown_goal(
    goal_id: str,
    payload: GoalBreakdownRequest,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """把一个未来目标手动拆解成多条每日计划"""
    user_ids = _plan_user_ids(db, current_user)
    goal = _get_goal(db, goal_id, user_ids)
    user_id = current_user["id"]
    names = _name_map(db, user_ids, current_user)

    created: List[PlanItem] = []
    for row in payload.items:
        item = PlanItem(
            user_id=user_id,
            goal_id=goal.id,
            plan_date=row.plan_date,
            title=_clean_title(row.title),
            note=row.note,
            priority=row.priority,
            estimated_minutes=row.estimated_minutes,
            status="todo",
            created_by=user_id,
            updated_by=user_id,
        )
        db.add(item)
        created.append(item)

    goal.updated_by = user_id
    goal.version += 1
    db.commit()
    for item in created:
        db.refresh(item)
        item.goal = goal

    return ResponseModel(
        data=GoalBreakdownOut(
            created=len(created),
            items=[_item_out(item, names, user_id) for item in created],
        )
    )


@router.get("/items", response_model=ResponseModel[List[PlanItemOut]])
async def list_items(
    month: Optional[str] = Query(default=None, description="月份，格式 YYYY-MM"),
    plan_date: Optional[date] = Query(default=None, alias="date"),
    goal_id: Optional[str] = None,
    status_filter: Optional[str] = Query(
        default=None, alias="status", pattern="^(todo|done)$"
    ),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    user_ids = _plan_user_ids(db, current_user)
    names = _name_map(db, user_ids, current_user)
    query = (
        db.query(PlanItem)
        .options(joinedload(PlanItem.goal))
        .filter(PlanItem.user_id.in_(user_ids))
    )
    if month:
        start, end, _ = _month_bounds(month)
        query = query.filter(PlanItem.plan_date >= start, PlanItem.plan_date < end)
    if plan_date:
        query = query.filter(PlanItem.plan_date == plan_date)
    if goal_id:
        query = query.filter(PlanItem.goal_id == goal_id)
    if status_filter:
        query = query.filter(PlanItem.status == status_filter)

    items = query.order_by(
        PlanItem.plan_date.asc(), PlanItem.created_at.asc()
    ).all()
    return ResponseModel(
        data=[_item_out(item, names, current_user["id"]) for item in items]
    )


@router.get("/items/{item_id}", response_model=ResponseModel[PlanItemOut])
async def get_item(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    user_ids = _plan_user_ids(db, current_user)
    item = _get_item(db, item_id, user_ids)
    names = _name_map(db, user_ids, current_user)
    return ResponseModel(data=_item_out(item, names, current_user["id"]))


@router.get("/month", response_model=ResponseModel[PlanMonthOut])
async def plan_month(
    month: Optional[str] = Query(default=None, description="月份，格式 YYYY-MM"),
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    """月计划聚合：目标、每日计划和完成统计"""
    start, end, month_key = _month_bounds(month)
    user_ids = _plan_user_ids(db, current_user)
    names = _name_map(db, user_ids, current_user)

    goals = (
        db.query(Goal)
        .filter(
            Goal.user_id.in_(user_ids),
            Goal.target_date >= start,
            Goal.target_date < end,
        )
        .order_by(Goal.target_date.asc(), Goal.created_at.asc())
        .all()
    )
    items = (
        db.query(PlanItem)
        .options(joinedload(PlanItem.goal))
        .filter(
            PlanItem.user_id.in_(user_ids),
            PlanItem.plan_date >= start,
            PlanItem.plan_date < end,
        )
        .order_by(PlanItem.plan_date.asc(), PlanItem.created_at.asc())
        .all()
    )

    counts = _goal_counts(db, user_ids, [goal.id for goal in goals])
    stats = _build_stats(db, user_ids, month_key, start, end, items)
    return ResponseModel(
        data=PlanMonthOut(
            month=month_key,
            goals=[
                _goal_out(goal, counts, names, current_user["id"])
                for goal in goals
            ],
            items=[
                _item_out(item, names, current_user["id"]) for item in items
            ],
            stats=stats,
        )
    )


@router.post(
    "/items",
    response_model=ResponseModel[PlanItemOut],
    status_code=http_status.HTTP_201_CREATED,
)
async def create_item(
    payload: PlanItemCreate,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    user_id = current_user["id"]
    user_ids = _plan_user_ids(db, current_user)
    names = _name_map(db, user_ids, current_user)
    if payload.goal_id:
        _get_goal(db, payload.goal_id, user_ids)

    item = PlanItem(
        user_id=user_id,
        goal_id=payload.goal_id,
        plan_date=payload.plan_date,
        title=_clean_title(payload.title),
        note=payload.note,
        priority=payload.priority,
        estimated_minutes=payload.estimated_minutes,
        status=payload.status,
        completed_at=datetime.now() if payload.status == "done" else None,
        created_by=user_id,
        updated_by=user_id,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return ResponseModel(data=_item_out(item, names, user_id))


@router.put("/items/{item_id}", response_model=ResponseModel[PlanItemOut])
async def update_item(
    item_id: str,
    payload: PlanItemUpdate,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    user_ids = _plan_user_ids(db, current_user)
    item = _get_item(db, item_id, user_ids)
    _check_version(payload.version, item.version)

    updates = payload.model_dump(exclude_unset=True, exclude={"version"})
    if "title" in updates:
        if updates["title"] is None:
            raise HTTPException(status_code=400, detail="标题不能为空")
        updates["title"] = _clean_title(updates["title"])
    if "goal_id" in updates and updates["goal_id"]:
        _get_goal(db, updates["goal_id"], user_ids)
    if "plan_date" in updates and updates["plan_date"] is None:
        raise HTTPException(status_code=400, detail="计划日期不能为空")
    if "priority" in updates and updates["priority"] is None:
        raise HTTPException(status_code=400, detail="优先级不能为空")

    for field, value in updates.items():
        setattr(item, field, value)
    item.updated_by = current_user["id"]
    item.version += 1
    db.commit()
    db.refresh(item)
    names = _name_map(db, user_ids, current_user)
    return ResponseModel(data=_item_out(item, names, current_user["id"]))


@router.patch("/items/{item_id}/status", response_model=ResponseModel[PlanItemOut])
async def update_item_status(
    item_id: str,
    payload: PlanItemStatusUpdate,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    user_ids = _plan_user_ids(db, current_user)
    item = _get_item(db, item_id, user_ids)
    _check_version(payload.version, item.version)

    item.status = payload.status
    item.completed_at = datetime.now() if payload.status == "done" else None
    item.updated_by = current_user["id"]
    item.version += 1
    db.commit()
    db.refresh(item)
    names = _name_map(db, user_ids, current_user)
    return ResponseModel(data=_item_out(item, names, current_user["id"]))


@router.delete("/items/{item_id}", response_model=ResponseModel[Dict])
async def delete_item(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(get_current_user),
):
    item = _get_item(db, item_id, _plan_user_ids(db, current_user))
    db.delete(item)
    db.commit()
    return ResponseModel(data={"id": item_id})
