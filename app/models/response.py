from typing import Optional, Any, Generic, TypeVar, Literal
from pydantic import BaseModel, Field
from datetime import datetime

T = TypeVar('T')


class ResponseModel(BaseModel, Generic[T]):
    """统一响应模型"""
    code: int = 200
    message: str = "success"
    data: Optional[T] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class TokenResponse(BaseModel):
    """令牌响应模型"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class UserLogin(BaseModel):
    """手机号 + 密码登录；验证码仅在密码失败后要求"""
    phone: str = Field(pattern=r"^1[3-9]\d{9}$")
    password: str = Field(min_length=1, max_length=72)
    captcha_id: Optional[str] = Field(default=None, max_length=64)
    captcha_code: Optional[str] = Field(default=None, max_length=8)


class SmsCodeRequest(BaseModel):
    """发送短信验证码；scene 区分登录、注册、重置密码与微信绑定手机号场景"""
    phone: str = Field(pattern=r"^1[3-9]\d{9}$")
    scene: Literal["login", "register", "reset", "bind"] = "login"
    bind_ticket: Optional[str] = Field(default=None, max_length=128)


class SmsLogin(BaseModel):
    """短信验证码登录"""
    phone: str = Field(pattern=r"^1[3-9]\d{9}$")
    code: str = Field(min_length=4, max_length=8)


class SmsSendResponse(BaseModel):
    expires_in: int
    interval: int


class CaptchaResponse(BaseModel):
    """图形验证码响应，答案仅保存在 Redis，不下发到客户端"""
    captcha_id: str
    image: str
    expires_in: int


class UserRegister(BaseModel):
    """手机号注册，必须通过短信验证码验证手机号归属"""
    phone: str = Field(pattern=r"^1[3-9]\d{9}$")
    password: str = Field(min_length=6, max_length=72)
    sms_code: str = Field(min_length=4, max_length=8)
    username: Optional[str] = Field(default=None, min_length=1, max_length=32)
    email: Optional[str] = None


class PasswordReset(BaseModel):
    """短信验证码重置密码"""
    phone: str = Field(pattern=r"^1[3-9]\d{9}$")
    sms_code: str = Field(min_length=4, max_length=8)
    new_password: str = Field(min_length=6, max_length=72)


class TokenRefresh(BaseModel):
    """令牌刷新模型"""
    refresh_token: str


class WechatLogin(BaseModel):
    """微信小程序 wx.login 返回的临时 code"""
    code: str = Field(min_length=1, max_length=512)


class WechatLoginResult(BaseModel):
    """微信登录结果：已绑定直接返回令牌，未绑定返回一次性绑定凭证"""
    need_bind_phone: bool
    bind_ticket: Optional[str] = None
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    expires_in: Optional[int] = None


class WechatBindPhone(BaseModel):
    """微信登录后绑定手机号"""
    bind_ticket: str = Field(min_length=1, max_length=128)
    phone: str = Field(pattern=r"^1[3-9]\d{9}$")
    sms_code: str = Field(min_length=4, max_length=8)
