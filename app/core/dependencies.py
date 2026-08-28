from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
from app.core.security import decode_token

# HTTP Bearer认证方案
security = HTTPBearer()


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """获取当前用户（依赖注入）"""
    token = credentials.credentials
    payload = decode_token(token)
    
    # 检查是否是刷新令牌
    if payload.get("type") == "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token cannot be used for authentication",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 从payload中提取用户信息
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 这里可以从数据库获取完整的用户信息
    # 目前返回简单的用户信息
    return {
        "id": user_id,
        "username": payload.get("username"),
        "role": payload.get("role", "user")
    }


async def get_refresh_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """获取刷新用户（用于刷新令牌）"""
    token = credentials.credentials
    payload = decode_token(token)
    
    # 检查是否是刷新令牌
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return payload