from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel

from app.models.ledger_schema import TransactionOut


class PartnerOut(BaseModel):
    id: str
    username: str


class CoupleStatusOut(BaseModel):
    linked: bool
    partner: Optional[PartnerOut] = None
    invite_code: Optional[str] = None
    invite_expires_at: Optional[datetime] = None
    share_ledger: bool = True
    share_plans: bool = True
    share_trips: bool = True


class CoupleSettingsIn(BaseModel):
    share_ledger: Optional[bool] = None
    share_plans: Optional[bool] = None
    share_trips: Optional[bool] = None


class InviteOut(BaseModel):
    code: str
    expires_at: datetime


class JoinCoupleIn(BaseModel):
    code: str


class CoupleTransactionOut(TransactionOut):
    owner_id: str
    owner_name: str
    is_me: bool


class CoupleTransactionListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[CoupleTransactionOut]


class CoupleMemberStat(BaseModel):
    user_id: str
    username: str
    is_me: bool
    expense: float
    income: float
    balance: float
    count: int


class CoupleStatsOut(BaseModel):
    month: str
    expense: float
    income: float
    balance: float
    count: int
    members: List[CoupleMemberStat]
