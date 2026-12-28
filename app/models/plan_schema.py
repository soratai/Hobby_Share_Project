from datetime import date, datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

Priority = Literal["low", "medium", "high"]
ItemStatus = Literal["todo", "done"]
GoalStatus = Literal["active", "done"]


class GoalCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    target_date: date
    category: str = Field(default="个人", max_length=32)
    status: GoalStatus = "active"


class GoalUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    target_date: Optional[date] = None
    category: Optional[str] = Field(default=None, max_length=32)
    status: Optional[GoalStatus] = None
    version: Optional[int] = None


class GoalOut(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    target_date: date
    category: str
    status: str
    total_items: int
    done_items: int
    progress: float
    version: int
    owner_id: str = ""
    owner_name: str = ""
    is_me: bool = True
    created_at: datetime
    updated_at: datetime


class PlanItemCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    plan_date: date
    goal_id: Optional[str] = None
    note: Optional[str] = Field(default=None, max_length=1000)
    priority: Priority = "medium"
    estimated_minutes: Optional[int] = Field(default=None, ge=0, le=1440)
    status: ItemStatus = "todo"


class PlanItemUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    plan_date: Optional[date] = None
    goal_id: Optional[str] = None
    note: Optional[str] = Field(default=None, max_length=1000)
    priority: Optional[Priority] = None
    estimated_minutes: Optional[int] = Field(default=None, ge=0, le=1440)
    version: Optional[int] = None


class PlanItemStatusUpdate(BaseModel):
    status: ItemStatus
    version: Optional[int] = None


class PlanItemOut(BaseModel):
    id: str
    goal_id: Optional[str] = None
    goal_title: Optional[str] = None
    plan_date: date
    title: str
    note: Optional[str] = None
    priority: str
    estimated_minutes: Optional[int] = None
    status: str
    completed_at: Optional[datetime] = None
    version: int
    owner_id: str = ""
    owner_name: str = ""
    is_me: bool = True
    created_at: datetime
    updated_at: datetime


class BreakdownItem(BaseModel):
    plan_date: date
    title: str = Field(min_length=1, max_length=200)
    note: Optional[str] = Field(default=None, max_length=1000)
    priority: Priority = "medium"
    estimated_minutes: Optional[int] = Field(default=None, ge=0, le=1440)


class GoalBreakdownRequest(BaseModel):
    items: List[BreakdownItem] = Field(min_length=1, max_length=100)


class GoalBreakdownOut(BaseModel):
    created: int
    items: List[PlanItemOut]


class DailyPlanStat(BaseModel):
    date: date
    total: int
    done: int


class PlanStatsOut(BaseModel):
    month: str
    total: int
    done: int
    todo: int
    completion_rate: float
    streak: int
    daily: List[DailyPlanStat]


class PlanMonthOut(BaseModel):
    month: str
    goals: List[GoalOut]
    items: List[PlanItemOut]
    stats: PlanStatsOut
