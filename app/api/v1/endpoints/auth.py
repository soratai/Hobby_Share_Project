from fastapi import APIRouter, Depends, HTTPException, status
from datetime import timedelta
from typing import Dict, Any

from app.core.config import settings
from app.core.security import (
    verify_password, get_password_hash, 
    create_access_token, create_refresh_token,
    decode_token
)
from app.core.dependencies import get_current_user, get_refresh_user
from app.models.response import ResponseModel, TokenResponse, UserLogin, UserRegister, TokenRefresh
from app.models.user import UserResponse

# 模拟用户数据库（实际项目应使用真实数据库）
fake_users_db = {}

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register", response_model=ResponseModel[UserResponse])
async def register(user_data: UserRegister):
    """用户注册"""
    # 检查用户名是否存在
    if user_data.username in fake_users_db:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists"
        )
    
    # 创建用户
    user_id = f"user_{len(fake_users_db) + 1}"
    user_dict = {
        "id": user_id,
        "username": user_data.username,
        "email": user_data.email,
        "phone": user_data.phone,
        "role": "user",
        "is_active": True,
        "hashed_password": get_password_hash(user_data.password),
        "created_at": datetime.now(),
        "updated_at": datetime.now()
    }
    
    fake_users_db[user_data.username] = user_dict
    
    # 返回用户信息（不包含密码）
    return ResponseModel(
        data=UserResponse(
            id=user_id,
            username=user_data.username,
            email=user_data.email,
            phone=user_data.phone,
            role="user",
            created_at=datetime.now()
        )
    )


@router.post("/login", response_model=ResponseModel[TokenResponse])
async def login(user_data: UserLogin):
    """用户登录"""
    # 查找用户
    user = fake_users_db.get(user_data.username)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 验证密码
    if not verify_password(user_data.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 创建令牌
    token_data = {"sub": user["id"], "username": user["username"], "role": user["role"]}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)
    
    return ResponseModel(
        data=TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
    )


@router.post("/refresh", response_model=ResponseModel[TokenResponse])
async def refresh_token(refresh_data: TokenRefresh):
    """刷新访问令牌"""
    try:
        payload = decode_token(refresh_data.refresh_token)
        
        # 检查是否是刷新令牌
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
        
        # 获取用户信息
        user_id = payload.get("sub")
        username = payload.get("username")
        
        # 检查用户是否存在
        user = fake_users_db.get(username)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        
        # 创建新的访问令牌
        token_data = {"sub": user["id"], "username": user["username"], "role": user["role"]}
        new_access_token = create_access_token(token_data)
        new_refresh_token = create_refresh_token(token_data)
        
        return ResponseModel(
            data=TokenResponse(
                access_token=new_access_token,
                refresh_token=new_refresh_token,
                expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
            )
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )


@router.get("/me", response_model=ResponseModel[UserResponse])
async def get_current_user_info(current_user: Dict[str, Any] = Depends(get_current_user)):
    """获取当前用户信息（需要认证）"""
    # 从数据库获取完整的用户信息
    username = current_user.get("username")
    user = fake_users_db.get(username)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return ResponseModel(
        data=UserResponse(
            id=user["id"],
            username=user["username"],
            email=user["email"],
            phone=user["phone"],
            role=user["role"],
            created_at=user["created_at"]
        )
    )