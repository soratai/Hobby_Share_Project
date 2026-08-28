from typing import Optional, Any, Generic, TypeVar
from pydantic import BaseModel
from datetime import datetime

T = TypeVar('T')


class ResponseModel(BaseModel, Generic[T]):
    """统一响应模型"""
    code: int = 200
    message: str = "success"
    data: Optional[T] = None
    timestamp: datetime = datetime.now()


class TokenResponse(BaseModel):
    """令牌响应模型"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class UserLogin(BaseModel):
    """用户登录模型"""
    username: str
    password: str


class UserRegister(BaseModel):
    """用户注册模型"""
    username: str
    password: str
    email: Optional[str] = None
    phone: Optional[str] = None


class TokenRefresh(BaseModel):
    """令牌刷新模型"""
    refresh_token: str