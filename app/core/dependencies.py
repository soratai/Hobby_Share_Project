from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.db.session import get_db
from app.models.account import User
from app.services.audit import extract_request_params, record_audit_log

# HTTP Bearer认证方案
security = HTTPBearer()


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    """获取当前用户并记录已认证接口访问日志"""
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

    # 账号以数据库为准，避免旧令牌继续代表不存在的账号
    account = db.query(User).filter(User.id == user_id).first()
    if not account or not account.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = {
        "id": account.id,
        "username": account.username,
        "role": account.role
    }
    params = await extract_request_params(request)
    record_audit_log(
        request=request,
        user_id=account.id,
        username=account.username,
        event_type="api",
        params=params,
    )
    return user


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