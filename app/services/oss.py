import base64
import hashlib
import hmac
import json
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from app.core.config import settings


class OssNotConfigured(Exception):
    """OSS 参数未配置"""


ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "gif"}


def _post_host() -> str:
    endpoint = settings.OSS_ENDPOINT.strip()
    bucket = settings.OSS_BUCKET.strip()
    if not endpoint or not bucket:
        raise OssNotConfigured

    host = (
        urlparse(endpoint).netloc
        if "://" in endpoint
        else endpoint.strip().strip("/")
    )
    if not host:
        raise OssNotConfigured
    if host.startswith(f"{bucket}."):
        return f"https://{host}"
    return f"https://{bucket}.{host}"


def create_post_policy(user_id: str, filename: str) -> dict:
    """生成 OSS PostObject 直传策略，长期密钥不下发到小程序。"""
    access_key_id = settings.OSS_ACCESS_KEY_ID.strip()
    access_key_secret = settings.OSS_ACCESS_KEY_SECRET.strip()
    if not access_key_id or not access_key_secret:
        raise OssNotConfigured

    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("仅支持 jpg、jpeg、png、webp、gif 图片")
    if extension == "jpeg":
        extension = "jpg"

    now = datetime.now(timezone.utc)
    expire = now + timedelta(seconds=settings.OSS_POLICY_EXPIRE_SECONDS)
    expiration = expire.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    prefix = f"{settings.OSS_UPLOAD_DIR.strip('/')}/{user_id}/"
    key = f"{prefix}{now.strftime('%Y%m%d')}/{uuid.uuid4().hex}.{extension}"
    max_size = max(1, settings.OSS_MAX_SIZE_MB) * 1024 * 1024

    policy_document = {
        "expiration": expiration,
        "conditions": [
            ["content-length-range", 0, max_size],
            ["starts-with", "$key", prefix],
        ],
    }
    policy = base64.b64encode(
        json.dumps(policy_document, separators=(",", ":")).encode("utf-8")
    ).decode("utf-8")
    signature = base64.b64encode(
        hmac.new(
            access_key_secret.encode("utf-8"),
            policy.encode("utf-8"),
            hashlib.sha1,
        ).digest()
    ).decode("utf-8")

    host = _post_host()
    public_base = (settings.OSS_PUBLIC_BASE_URL.strip() or host).rstrip("/")
    return {
        "host": host,
        "key": key,
        "policy": policy,
        "access_key_id": access_key_id,
        "signature": signature,
        "public_url": f"{public_base}/{key}",
        "expire_at": expiration,
        "max_size": max_size,
    }
