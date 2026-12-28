import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def generate_id() -> str:
    return uuid.uuid4().hex


class Category(Base):
    """账本分类（系统预置）"""

    __tablename__ = "ledger_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    icon: Mapped[str] = mapped_column(String(50), default="label-o", nullable=False)
    color: Mapped[str] = mapped_column(String(20), default="#5B8FF9", nullable=False)
    type: Mapped[str] = mapped_column(String(10), default="expense", nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_system: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)

    transactions: Mapped[list["Transaction"]] = relationship(back_populates="category")


class Transaction(Base):
    """收支流水"""

    __tablename__ = "ledger_transactions"
    __table_args__ = (
        UniqueConstraint("user_id", "source", "external_id", name="uq_ledger_tx_external"),
        Index("ix_ledger_tx_user_time", "user_id", "occurred_at"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=generate_id)
    user_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("ledger_categories.id"), index=True, nullable=False
    )
    type: Mapped[str] = mapped_column(String(10), default="expense", index=True, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    merchant: Mapped[Optional[str]] = mapped_column(String(128), default="")
    description: Mapped[Optional[str]] = mapped_column(String(255), default="")
    occurred_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)
    source: Mapped[str] = mapped_column(String(20), default="manual", nullable=False)
    external_id: Mapped[Optional[str]] = mapped_column(String(128), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)

    category: Mapped[Category] = relationship(back_populates="transactions")
