import json
import logging
import secrets
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from redis.exceptions import RedisError

from app.core.config import settings
from app.services.cache import build_key, redis_client

logger = logging.getLogger(__name__)


class WechatError(Exception):
    """微信登录异常基类"""


class WechatNotConfigured(WechatError):
    """微信小程序 AppID / AppSecret 未配置"""


class WechatUnavailable(WechatError):
    """微信接口或 Redis 暂不可用"""


def exchange_code_for_session(code: str) -> dict:
    """用 wx.login 的 code 换取 openid，不保存 session_key。"""
    if not settings.WECHAT_APP_ID.strip() or not settings.WECHAT_APP_SECRET.strip():
        raise WechatNotConfigured

    params = {
        "appid": settings.WECHAT_APP_ID,
        "secret": settings.WECHAT_APP_SECRET,
        "js_code": code,
        "grant_type": "authorization_code",
    }
    url = f"{settings.WECHAT_LOGIN_URL}?{urlencode(params)}"

    try:
        with urlopen(url, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        # 不记录完整 URL，避免把 AppSecret 写进日志
        logger.warning("微信登录 HTTP 错误：%s", exc.code)
        raise WechatUnavailable from exc
    except (URLError, OSError, json.JSONDecodeError) as exc:
        logger.warning("微信登录请求失败：%s", exc.__class__.__name__)
        raise WechatUnavailable from exc

    if payload.get("errcode"):
        logger.warning(
            "微信登录失败：%s %s", payload.get("errcode"), payload.get("errmsg")
        )
        raise WechatError(payload.get("errmsg") or "微信登录失败")

    openid = payload.get("openid")
    if not openid:
        raise WechatError("微信登录未返回 openid")
    return {"openid": openid, "unionid": payload.get("unionid")}


def create_bind_ticket(openid: str, unionid: str | None) -> str:
    """生成一次性绑定凭证，用于微信登录后绑定手机号。"""
    ticket = secrets.token_urlsafe(32)
    key = build_key(f"wechat:bind:{ticket}")
    value = json.dumps({"openid": openid, "unionid": unionid}, separators=(",", ":"))
    try:
        redis_client.set(key, value, ex=settings.WECHAT_BIND_TICKET_TTL_SECONDS)
    except RedisError as exc:
        raise WechatUnavailable from exc
    return ticket


def peek_bind_ticket(ticket: str) -> dict | None:
    """读取绑定凭证但不消费，用于发送绑定短信前校验。"""
    key = build_key(f"wechat:bind:{ticket}")
    try:
        value = redis_client.get(key)
    except RedisError as exc:
        raise WechatUnavailable from exc
    return _parse_ticket(value)


def consume_bind_ticket(ticket: str) -> dict | None:
    """一次性消费绑定凭证。"""
    key = build_key(f"wechat:bind:{ticket}")
    try:
        value = redis_client.getdel(key)
    except RedisError as exc:
        raise WechatUnavailable from exc
    return _parse_ticket(value)


def _parse_ticket(value: str | None) -> dict | None:
    if not value:
        return None
    try:
        data = json.loads(value)
    except (TypeError, ValueError):
        return None
    if not isinstance(data, dict) or not data.get("openid"):
        return None
    return data
