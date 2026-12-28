from fastapi import APIRouter, Depends, HTTPException
from typing import List, Dict, Any

from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.account import User
from app.models.response import ResponseModel

router = APIRouter(prefix="/users", tags=["用户管理"])


@router.get("/profile", response_model=ResponseModel[Dict[str, Any]])
async def get_profile(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取用户个人资料（需要认证）"""
    return ResponseModel(
        data={
            "user_id": current_user["id"],
            "username": current_user["username"],
            "role": current_user["role"],
            "permissions": ["read", "write"] if current_user["role"] == "admin" else ["read"]
        }
    )


@router.get("/list", response_model=ResponseModel[List[Dict[str, Any]]])
async def get_users(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取用户列表（需要认证，仅管理员），数据来自 PostgreSQL"""
    # 检查权限
    if current_user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Insufficient permissions"
        )

    users = db.query(User).order_by(User.created_at.asc()).all()
    return ResponseModel(
        data=[
            {"id": user.id, "username": user.username, "role": user.role}
            for user in users
        ]
    )
