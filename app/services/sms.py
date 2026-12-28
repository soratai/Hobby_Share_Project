import base64
import hashlib
import hmac
import json
import logging
import secrets
import uuid
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from redis.exceptions import RedisError

from app.core.config import settings
from app.services.cache import build_key, redis_client

logger = logging.getLogger(__name__)

ALIYUN_SMS_ENDPOINT = "https://dypnsapi.aliyuncs.com/"
_SMS_SCENES = {"login", "register", "reset", "bind"}


class SmsError(Exception):
    """短信服务异常基类"""


class SmsNotConfigured(SmsError):
    """阿里云短信参数未配置"""


class SmsRateLimited(SmsError):
    """发送过于频繁"""


class SmsDailyLimitExceeded(SmsError):
    """当日发送次数超限"""


class SmsSendError(SmsError):
    """阿里云短信发送失败"""


class SmsUnavailable(SmsError):
    """Redis 不可用，无法读写验证码"""


def _percent_encode(value: str) -> str:
    """按阿里云 RPC 签名规范做百分号编码。"""
    encoded = quote(str(value), safe="")
    return encoded.replace("+", "%20").replace("*", "%2A").replace("%7E", "~")


def _template_code_for(scene: str) -> str:
    """登录/注册共用一个模板，重置密码和绑定手机号使用独立模板。"""
    if scene == "reset":
        return settings.ALIYUN_SMS_RESET_TEMPLATE_CODE
    if scene == "bind":
        return settings.ALIYUN_SMS_BIND_TEMPLATE_CODE or settings.ALIYUN_SMS_TEMPLATE_CODE
    return settings.ALIYUN_SMS_TEMPLATE_CODE


def _ensure_configured(scene: str) -> None:
    required = (
        settings.ALIYUN_SMS_ACCESS_KEY_ID,
        settings.ALIYUN_SMS_ACCESS_KEY_SECRET,
        settings.ALIYUN_SMS_SIGN_NAME,
        _template_code_for(scene),
    )
    if not all(str(value).strip() for value in required):
        raise SmsNotConfigured


def _send_via_aliyun(phone: str, code: str, template_code: str) -> None:
    """调用号码认证服务 SendSmsVerifyCode 发送验证码短信。"""
    valid_minutes = max(1, settings.SMS_CODE_TTL_SECONDS // 60)
    params = {
        "AccessKeyId": settings.ALIYUN_SMS_ACCESS_KEY_ID,
        "Action": "SendSmsVerifyCode",
        "CodeLength": settings.SMS_CODE_LENGTH,
        "CodeType": 1,
        "CountryCode": "86",
        "DuplicatePolicy": 1,
        "Format": "JSON",
        "Interval": settings.SMS_SEND_INTERVAL_SECONDS,
        "PhoneNumber": phone,
        "SignName": settings.ALIYUN_SMS_SIGN_NAME,
        "SignatureMethod": "HMAC-SHA1",
        "SignatureNonce": uuid.uuid4().hex,
        "SignatureVersion": "1.0",
        "TemplateCode": template_code,
        "TemplateParam": json.dumps(
            {"code": code, "min": str(valid_minutes)}, separators=(",", ":")
        ),
        "Timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ValidTime": settings.SMS_CODE_TTL_SECONDS,
        "Version": "2017-05-25",
    }

    canonical = "&".join(
        f"{_percent_encode(key)}={_percent_encode(value)}"
        for key, value in sorted(params.items())
    )
    string_to_sign = f"POST&%2F&{_percent_encode(canonical)}"
    signature = base64.b64encode(
        hmac.new(
            f"{settings.ALIYUN_SMS_ACCESS_KEY_SECRET}&".encode("utf-8"),
            string_to_sign.encode("utf-8"),
            hashlib.sha1,
        ).digest()
    ).decode("utf-8")
    params["Signature"] = signature

    body = urlencode(params).encode("utf-8")
    request = Request(
        ALIYUN_SMS_ENDPOINT,
        data=body,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urlopen(request, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        # 阿里云部分错误（如 AccessKey 无效）会返回 404，必须读取响应体才能看到真实原因
        detail = ""
        try:
            raw = exc.read().decode("utf-8", errors="replace")
            data = json.loads(raw)
            detail = f"{data.get('Code')}: {data.get('Message')}"
        except (ValueError, OSError):
            detail = ""
        logger.warning("阿里云短信 HTTP 错误：%s %s", exc.code, detail)
        raise SmsSendError("短信服务返回异常") from exc
    except (URLError, OSError, json.JSONDecodeError) as exc:
        logger.warning("阿里云短信请求失败：%s", exc)
        raise SmsSendError("短信服务网络异常") from exc

    if payload.get("Code") != "OK":
        logger.warning(
            "阿里云短信发送失败：%s %s",
            payload.get("Code"),
            payload.get("Message"),
        )
        raise SmsSendError(payload.get("Message") or "短信发送失败")


def _validate_scene(scene: str) -> None:
    if scene not in _SMS_SCENES:
        raise ValueError(f"不支持的短信场景：{scene}")


def create_and_send_code(phone: str, scene: str) -> dict:
    """生成指定场景的短信验证码，写入 Redis 后调用阿里云发送。"""
    _validate_scene(scene)
    _ensure_configured(scene)

    phone = phone.strip()
    cooldown_key = build_key(f"sms:cooldown:{scene}:{phone}")
    try:
        allowed = redis_client.set(
            cooldown_key, "1", ex=settings.SMS_SEND_INTERVAL_SECONDS, nx=True
        )
    except RedisError as exc:
        raise SmsUnavailable from exc
    if not allowed:
        raise SmsRateLimited

    daily_key = build_key(f"sms:daily:{phone}:{datetime.now().strftime('%Y-%m-%d')}")
    try:
        count = redis_client.incr(daily_key)
        if count == 1:
            redis_client.expire(daily_key, 86400)
    except RedisError as exc:
        redis_client.delete(cooldown_key)
        raise SmsUnavailable from exc
    if count > settings.SMS_DAILY_LIMIT:
        raise SmsDailyLimitExceeded

    length = settings.SMS_CODE_LENGTH
    code = f"{secrets.randbelow(10 ** length):0{length}d}"
    code_key = build_key(f"sms:code:{scene}:{phone}")
    try:
        redis_client.set(
            code_key,
            hashlib.sha256(code.encode("utf-8")).hexdigest(),
            ex=settings.SMS_CODE_TTL_SECONDS,
        )
    except RedisError as exc:
        redis_client.delete(cooldown_key)
        raise SmsUnavailable from exc

    try:
        _send_via_aliyun(phone, code, _template_code_for(scene))
    except SmsError:
        # 发送失败时立即释放冷却与验证码，允许用户重试
        redis_client.delete(code_key, cooldown_key)
        raise

    return {
        "expires_in": settings.SMS_CODE_TTL_SECONDS,
        "interval": settings.SMS_SEND_INTERVAL_SECONDS,
    }


def verify_code(phone: str, scene: str, code: str) -> bool:
    """一次性校验指定场景的短信验证码，无论对错都会删除。"""
    _validate_scene(scene)
    code = code.strip()
    if not code:
        return False

    key = build_key(f"sms:code:{scene}:{phone.strip()}")
    try:
        stored = redis_client.getdel(key)
    except RedisError as exc:
        raise SmsUnavailable from exc
    if not stored:
        return False
    return secrets.compare_digest(
        stored, hashlib.sha256(code.encode("utf-8")).hexdigest()
    )
