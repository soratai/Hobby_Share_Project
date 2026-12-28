import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


def generate_account_id() -> str:
    return uuid.uuid4().hex


class User(Base):
    """账号信息，持久化到 PostgreSQL，保证情侣绑定关系稳定"""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=generate_account_id)
    username: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(128))
    phone: Mapped[Optional[str]] = mapped_column(String(32), unique=True, index=True)
    wx_openid: Mapped[Optional[str]] = mapped_column(String(64), unique=True, index=True)
    wx_unionid: Mapped[Optional[str]] = mapped_column(String(64), index=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(512))
    nickname: Mapped[Optional[str]] = mapped_column(String(64))
    role: Mapped[str] = mapped_column(String(20), default="user", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, onupdate=datetime.now, nullable=False
    )


class CoupleLink(Base):
    """情侣绑定关系，一个账号最多出现在一条记录中"""

    __tablename__ = "couple_links"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=generate_account_id)
    user_a_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    user_b_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    share_ledger: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    share_plans: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    share_trips: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)


class CoupleInvite(Base):
    """一次性情侣邀请码，带有效期，使用后标记 used_by"""

    __tablename__ = "couple_invites"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=generate_account_id)
    code: Mapped[str] = mapped_column(String(12), unique=True, index=True, nullable=False)
    inviter_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True, nullable=False)
    used_by: Mapped[Optional[str]] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
