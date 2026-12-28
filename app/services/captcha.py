import base64
import secrets
import uuid
from xml.sax.saxutils import escape

from redis.exceptions import RedisError

from app.core.config import settings
from app.services.cache import build_key, redis_client

CAPTCHA_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CAPTCHA_LENGTH = 4
CAPTCHA_COLORS = ("#315EFB", "#7C3AED", "#EA580C", "#0F766E")


class CaptchaUnavailableError(Exception):
    """Redis 不可用，验证码服务必须明确失败，不能跳过校验。"""


def _svg_data_uri(code: str) -> str:
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="132" height="48" viewBox="0 0 132 48">',
        '<rect width="132" height="48" rx="8" fill="#F5F6FA"/>',
    ]
    for index in range(5):
        x1, y1 = secrets.randbelow(132), secrets.randbelow(48)
        x2, y2 = secrets.randbelow(132), secrets.randbelow(48)
        color = CAPTCHA_COLORS[index % len(CAPTCHA_COLORS)]
        parts.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="{color}" stroke-opacity="0.25" stroke-width="1"/>'
        )

    for index, char in enumerate(code):
        x = 18 + index * 27
        y = 31 + secrets.randbelow(6)
        rotation = secrets.randbelow(31) - 15
        color = CAPTCHA_COLORS[secrets.randbelow(len(CAPTCHA_COLORS))]
        parts.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-size="26" '
            f'font-family="monospace" font-weight="700" '
            f'transform="rotate({rotation} {x} {y})">{escape(char)}</text>'
        )

    parts.append("</svg>")
    encoded = base64.b64encode("".join(parts).encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def create_login_captcha() -> dict:
    captcha_id = uuid.uuid4().hex
    code = "".join(secrets.choice(CAPTCHA_ALPHABET) for _ in range(CAPTCHA_LENGTH))
    try:
        redis_client.set(
            build_key(f"captcha:login:{captcha_id}"),
            code.lower(),
            ex=settings.CAPTCHA_TTL_SECONDS,
        )
    except RedisError as exc:
        raise CaptchaUnavailableError from exc

    return {
        "captcha_id": captcha_id,
        "image": _svg_data_uri(code),
        "expires_in": settings.CAPTCHA_TTL_SECONDS,
    }


def consume_login_captcha(captcha_id: str, captcha_code: str) -> bool:
    """GETDEL 原子消费验证码，无论答案是否正确都不可再次使用。"""
    try:
        expected = redis_client.getdel(build_key(f"captcha:login:{captcha_id}"))
    except RedisError as exc:
        raise CaptchaUnavailableError from exc

    if expected is None:
        return False
    return secrets.compare_digest(expected, captcha_code.strip().lower())
