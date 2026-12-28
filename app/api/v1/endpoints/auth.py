import logging
import secrets
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Request, status
from redis.exceptions import RedisError
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    verify_password, get_password_hash, 
    create_access_token, create_refresh_token,
    decode_token
)
from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.account import User
from app.models.response import (
    CaptchaResponse,
    PasswordReset,
    ResponseModel,
    SmsCodeRequest,
    SmsLogin,
    SmsSendResponse,
    TokenRefresh,
    TokenResponse,
    UserLogin,
    UserRegister,
    WechatBindPhone,
    WechatLogin,
    WechatLoginResult,
)
from app.models.user import UserResponse
from app.services.audit import record_audit_log
from app.services.cache import redis_client
from app.services.captcha import (
    CaptchaUnavailableError,
    consume_login_captcha,
    create_login_captcha,
)
from app.services.sms import (
    SmsDailyLimitExceeded,
    SmsNotConfigured,
    SmsRateLimited,
    SmsSendError,
    SmsUnavailable,
    create_and_send_code,
    verify_code,
)
from app.services.wechat import (
    WechatError,
    WechatNotConfigured,
    WechatUnavailable,
    consume_bind_ticket,
    create_bind_ticket,
    exchange_code_for_session,
    peek_bind_ticket,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["认证"])


def _find_user_by_phone(db: Session, phone: str) -> User | None:
    """兼容历史账号：手机号或用户名等于该手机号。"""
    return db.query(User).filter(
        or_(User.phone == phone, User.username == phone)
    ).first()


def _password_fail_key(request: Request, phone: str) -> str:
    client_ip = request.client.host if request.client else "unknown"
    return f"auth:password_fail:{client_ip}:{phone}"


def _password_fail_count(key: str) -> int:
    try:
        value = redis_client.get(key)
        return int(value) if value else 0
    except (RedisError, ValueError):
        logger.warning("读取密码失败次数失败，按首次登录处理")
        return 0


def _record_password_failure(key: str) -> None:
    try:
        pipe = redis_client.pipeline()
        pipe.incr(key)
        pipe.expire(key, settings.PASSWORD_FAIL_TTL_SECONDS)
        pipe.execute()
    except RedisError:
        logger.warning("记录密码失败次数失败")


def _clear_password_failure(key: str) -> None:
    try:
        redis_client.delete(key)
    except RedisError:
        logger.warning("清除密码失败次数失败")


def _login_response(user: User, request: Request, method: str) -> ResponseModel:
    token_data = {"sub": user.id, "username": user.username, "role": user.role}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    record_audit_log(
        request=request,
        user_id=user.id,
        username=user.username,
        event_type="login",
        params={"body": {"phone": user.phone or "", "method": method}},
    )

    return ResponseModel(
        data=TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
    )


def _wechat_login_result(user: User, request: Request) -> WechatLoginResult:
    token = _login_response(user, request, "wechat").data
    return WechatLoginResult(
        need_bind_phone=False,
        access_token=token.access_token,
        refresh_token=token.refresh_token,
        expires_in=token.expires_in,
    )


@router.get("/captcha", response_model=ResponseModel[CaptchaResponse])
async def get_login_captcha():
    """获取一次性图形验证码，密码登录失败后使用"""
    try:
        data = create_login_captcha()
    except CaptchaUnavailableError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="验证码服务暂不可用，请稍后重试",
        )
    return ResponseModel(data=CaptchaResponse(**data))


@router.post("/register", response_model=ResponseModel[UserResponse])
async def register(user_data: UserRegister, db: Session = Depends(get_db)):
    """手机号 + 短信验证码注册，账号持久化到 PostgreSQL"""
    phone = user_data.phone.strip()
    username = (user_data.username or phone).strip()
    if not username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名不能为空",
        )

    if db.query(User).filter(
        or_(User.phone == phone, User.username == username)
    ).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该手机号或用户名已注册"
        )

    # 注册必须提供手机号收到的短信验证码
    try:
        sms_valid = verify_code(phone, "register", user_data.sms_code)
    except SmsUnavailable:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="验证码服务暂不可用，请稍后重试",
        )
    if not sms_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="短信验证码错误或已过期",
        )

    user = User(
        username=username,
        phone=phone,
        email=user_data.email,
        role="user",
        is_active=True,
        hashed_password=get_password_hash(user_data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该手机号或用户名已注册"
        )
    db.refresh(user)

    return ResponseModel(
        data=UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            phone=user.phone,
            role=user.role,
            created_at=user.created_at,
            avatar_url=user.avatar_url,
            nickname=user.nickname,
        )
    )


@router.post("/login", response_model=ResponseModel[TokenResponse])
async def login(
    user_data: UserLogin,
    request: Request,
    db: Session = Depends(get_db),
):
    """手机号 + 密码登录：首次不需要验证码，失败后才要求"""
    phone = user_data.phone.strip()
    fail_key = _password_fail_key(request, phone)

    # 已经失败过，本次必须先通过图形验证码
    if _password_fail_count(fail_key) > 0:
        if not user_data.captcha_id or not user_data.captcha_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="密码错误次数过多，请输入图形验证码",
            )
        try:
            captcha_valid = consume_login_captcha(
                user_data.captcha_id, user_data.captcha_code
            )
        except CaptchaUnavailableError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="验证码服务暂不可用，请稍后重试",
            )
        if not captcha_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="验证码错误或已过期，请刷新后重试",
            )

    user = _find_user_by_phone(db, phone)
    if (
        not user
        or not user.is_active
        or not verify_password(user_data.password, user.hashed_password)
    ):
        _record_password_failure(fail_key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="手机号或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    _clear_password_failure(fail_key)
    return _login_response(user, request, "password")


@router.post("/sms/send", response_model=ResponseModel[SmsSendResponse])
async def send_sms_code(
    payload: SmsCodeRequest,
    db: Session = Depends(get_db),
):
    """发送登录、注册、重置密码或微信绑定手机号短信验证码"""
    phone = payload.phone.strip()
    user = _find_user_by_phone(db, phone)
    if payload.scene == "bind":
        if not payload.bind_ticket:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="绑定凭证缺失，请重新微信登录",
            )
        try:
            ticket = peek_bind_ticket(payload.bind_ticket)
        except WechatUnavailable:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="微信登录状态暂不可用，请稍后重试",
            )
        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="绑定已过期，请重新微信登录",
            )
        if user and not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该手机号账号已停用",
            )
        if user and user.wx_openid and user.wx_openid != ticket["openid"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该手机号已绑定其他微信",
            )
    elif payload.scene == "register":
        if user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该手机号已注册，请直接登录",
            )
    elif not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该手机号尚未注册",
        )

    try:
        data = create_and_send_code(phone, payload.scene)
    except SmsNotConfigured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="短信服务未配置，请联系管理员",
        )
    except SmsRateLimited:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="验证码发送过于频繁，请稍后重试",
        )
    except SmsDailyLimitExceeded:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="今日验证码发送次数已达上限，请明天再试",
        )
    except SmsUnavailable:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="验证码服务暂不可用，请稍后重试",
        )
    except SmsSendError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="短信发送失败，请稍后重试",
        )

    return ResponseModel(data=SmsSendResponse(**data))


@router.post("/sms/login", response_model=ResponseModel[TokenResponse])
async def sms_login(
    payload: SmsLogin,
    request: Request,
    db: Session = Depends(get_db),
):
    """手机号 + 短信验证码登录"""
    phone = payload.phone.strip()
    try:
        code_valid = verify_code(phone, "login", payload.code)
    except SmsUnavailable:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="验证码服务暂不可用，请稍后重试",
        )
    if not code_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="短信验证码错误或已过期",
        )

    user = _find_user_by_phone(db, phone)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该手机号尚未注册",
        )

    return _login_response(user, request, "sms")


@router.post("/wechat/login", response_model=ResponseModel[WechatLoginResult])
async def wechat_login(
    payload: WechatLogin,
    request: Request,
    db: Session = Depends(get_db),
):
    """微信小程序 code 登录；未绑定手机号时返回一次性绑定凭证"""
    try:
        session = exchange_code_for_session(payload.code)
    except WechatNotConfigured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="微信登录未配置，请联系管理员",
        )
    except WechatUnavailable:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="微信登录服务暂不可用，请稍后重试",
        )
    except WechatError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="微信登录失败，请重试",
        )

    user = db.query(User).filter(User.wx_openid == session["openid"]).first()
    if not user:
        try:
            ticket = create_bind_ticket(session["openid"], session.get("unionid"))
        except WechatUnavailable:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="微信登录状态暂不可用，请稍后重试",
            )
        return ResponseModel(
            data=WechatLoginResult(need_bind_phone=True, bind_ticket=ticket)
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="账号已停用",
        )

    return ResponseModel(data=_wechat_login_result(user, request))


@router.post("/wechat/bind-phone", response_model=ResponseModel[WechatLoginResult])
async def wechat_bind_phone(
    payload: WechatBindPhone,
    request: Request,
    db: Session = Depends(get_db),
):
    """微信登录后绑定手机号，自动合并现有手机号账号"""
    try:
        ticket = consume_bind_ticket(payload.bind_ticket)
    except WechatUnavailable:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="微信登录状态暂不可用，请稍后重试",
        )
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="绑定已过期，请重新微信登录",
        )

    phone = payload.phone.strip()
    try:
        code_valid = verify_code(phone, "bind", payload.sms_code)
    except SmsUnavailable:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="验证码服务暂不可用，请稍后重试",
        )
    if not code_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="短信验证码错误或已过期",
        )

    openid = ticket["openid"]
    unionid = ticket.get("unionid")
    user = _find_user_by_phone(db, phone)

    if user:
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该手机号账号已停用",
            )
        if user.wx_openid and user.wx_openid != openid:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="该手机号已绑定其他微信",
            )
        user.wx_openid = openid
        if unionid and not user.wx_unionid:
            user.wx_unionid = unionid
        if not user.phone:
            user.phone = phone
    else:
        user = User(
            username=phone,
            phone=phone,
            role="user",
            is_active=True,
            hashed_password=get_password_hash(secrets.token_urlsafe(32)),
            wx_openid=openid,
            wx_unionid=unionid,
        )
        db.add(user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该微信或手机号已被绑定",
        )
    db.refresh(user)

    record_audit_log(
        request=request,
        user_id=user.id,
        username=user.username,
        event_type="wechat_bind",
        params={"body": {"phone": phone}},
    )

    return ResponseModel(data=_wechat_login_result(user, request))


@router.post("/password/reset", response_model=ResponseModel[Dict[str, Any]])
async def reset_password(
    payload: PasswordReset,
    request: Request,
    db: Session = Depends(get_db),
):
    """短信验证码校验通过后重置密码"""
    phone = payload.phone.strip()
    user = _find_user_by_phone(db, phone)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该手机号尚未注册",
        )

    try:
        code_valid = verify_code(phone, "reset", payload.sms_code)
    except SmsUnavailable:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="验证码服务暂不可用，请稍后重试",
        )
    if not code_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="短信验证码错误或已过期",
        )

    user.hashed_password = get_password_hash(payload.new_password)
    db.commit()

    record_audit_log(
        request=request,
        user_id=user.id,
        username=user.username,
        event_type="password_reset",
        params={"body": {"phone": user.phone or ""}},
    )

    return ResponseModel(data={"phone": user.phone})


@router.post("/refresh", response_model=ResponseModel[TokenResponse])
async def refresh_token(refresh_data: TokenRefresh, db: Session = Depends(get_db)):
    """刷新访问令牌"""
    payload = decode_token(refresh_data.refresh_token)

    # 检查是否是刷新令牌
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )

    # 检查用户是否存在
    user = db.query(User).filter(User.id == payload.get("sub")).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    # 创建新的访问令牌
    token_data = {"sub": user.id, "username": user.username, "role": user.role}
    new_access_token = create_access_token(token_data)
    new_refresh_token = create_refresh_token(token_data)

    return ResponseModel(
        data=TokenResponse(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
    )


@router.get("/me", response_model=ResponseModel[UserResponse])
async def get_current_user_info(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取当前用户信息（需要认证）"""
    user = db.query(User).filter(User.id == current_user.get("id")).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return ResponseModel(
        data=UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            phone=user.phone,
            role=user.role,
            created_at=user.created_at,
            avatar_url=user.avatar_url,
            nickname=user.nickname,
        )
    )
