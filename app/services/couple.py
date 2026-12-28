from typing import List, Literal, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.account import CoupleLink, User

ShareModule = Literal["ledger", "plans", "trips"]


def get_couple_link(db: Session, user_id: str) -> Optional[CoupleLink]:
    return (
        db.query(CoupleLink)
        .filter(or_(CoupleLink.user_a_id == user_id, CoupleLink.user_b_id == user_id))
        .first()
    )


def get_partner(db: Session, user_id: str) -> Optional[User]:
    link = get_couple_link(db, user_id)
    if not link:
        return None
    partner_id = link.user_b_id if link.user_a_id == user_id else link.user_a_id
    return db.query(User).filter(User.id == partner_id).first()


def get_shared_user_ids(db: Session, user_id: str, module: ShareModule) -> List[str]:
    """返回当前用户可见的账号范围；模块共享关闭时只看自己。"""
    link = get_couple_link(db, user_id)
    if not link or not getattr(link, f"share_{module}", False):
        return [user_id]
    partner_id = link.user_b_id if link.user_a_id == user_id else link.user_a_id
    return [user_id, partner_id]


def pair_key(user_a: str, user_b: str) -> str:
    return "_".join(sorted((user_a, user_b)))
