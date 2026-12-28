from datetime import datetime
from decimal import Decimal
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    icon: str
    color: str
    type: str
    sort_order: int


class TransactionCreate(BaseModel):
    type: Literal["expense", "income"] = "expense"
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    category_id: int
    merchant: str = Field(default="", max_length=128)
    description: str = Field(default="", max_length=255)
    occurred_at: datetime = Field(default_factory=datetime.now)
    source: str = Field(default="manual", max_length=20)


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    type: str
    amount: float
    category_id: int
    category: CategoryOut
    merchant: Optional[str] = ""
    description: Optional[str] = ""
    occurred_at: datetime
    source: str
    created_at: datetime


class TransactionListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[TransactionOut]


class CategoryStat(BaseModel):
    category_id: int
    name: str
    icon: str
    color: str
    type: str
    amount: float
    count: int
    percentage: float


class DailyStat(BaseModel):
    date: str
    expense: float
    income: float


class StatsOut(BaseModel):
    month: str
    expense: float
    income: float
    balance: float
    count: int
    by_category: List[CategoryStat]
    daily: List[DailyStat]


class ImportResultOut(BaseModel):
    source: str
    total: int
    imported: int
    duplicated: int
    failed: int
    message: str
