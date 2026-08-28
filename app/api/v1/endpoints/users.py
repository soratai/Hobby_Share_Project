from fastapi import APIRouter, Depends, HTTPException
from typing import List, Dict, Any

from app.core.dependencies import get_current_user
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
async def get_users(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取用户列表（需要认证，仅管理员）"""
    # 检查权限
    if current_user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Insufficient permissions"
        )
    
    # 返回用户列表
    return ResponseModel(
        data=[
            {"id": "1", "username": "admin", "role": "admin"},
            {"id": "2", "username": "user1", "role": "user"}
        ]
    )