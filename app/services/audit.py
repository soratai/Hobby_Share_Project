import json
import logging
from typing import Any, Optional

from fastapi import Request

from app.db.session import SessionLocal
from app.models.audit_log import AuditLog

logger = logging.getLogger(__name__)

MAX_BODY_LOG_SIZE = 64 * 1024
SENSITIVE_KEYS = {
    "password",
    "old_password",
    "new_password",
    "confirm_password",
    "hashed_password",
    "token",
    "access_token",
    "refresh_token",
    "authorization",
    "secret",
    "secret_key",
}


def sanitize_params(value: Any) -> Any:
    """递归脱敏，避免密码、令牌等敏感信息进入日志。"""
    if isinstance(value, dict):
        return {
            key: "***" if key.lower() in SENSITIVE_KEYS else sanitize_params(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [sanitize_params(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def _query_params(request: Request) -> dict:
    params: dict[str, list[str]] = {}
    for key, value in request.query_params.multi_items():
        params.setdefault(key, []).append(value)
    return sanitize_params(
        {key: values[0] if len(values) == 1 else values for key, values in params.items()}
    )


async def extract_request_params(request: Request) -> dict:
    """提取查询参数和 JSON 请求体；不读取上传文件内容。"""
    params: dict[str, Any] = {}
    query = _query_params(request)
    if query:
        params["query"] = query

    content_type = request.headers.get("content-type", "").lower()
    if "json" not in content_type:
        if "multipart/form-data" in content_type:
            params["body"] = {"_note": "文件上传内容不记录"}
        return params

    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > MAX_BODY_LOG_SIZE:
        params["body"] = {"_note": "请求体超过 64KB，未记录"}
        return params

    body = await request.body()
    if len(body) > MAX_BODY_LOG_SIZE:
        params["body"] = {"_note": "请求体超过 64KB，未记录"}
    elif body:
        try:
            params["body"] = sanitize_params(json.loads(body))
        except (json.JSONDecodeError, UnicodeDecodeError):
            params["body"] = {"_note": "请求体不是有效 JSON，未记录"}
    return params


def record_audit_log(
    *,
    request: Request,
    user_id: str,
    username: Optional[str],
    event_type: str,
    params: Optional[dict] = None,
) -> None:
    """独立会话写入日志，日志失败不影响正常业务请求。"""
    db = SessionLocal()
    try:
        db.add(
            AuditLog(
                user_id=user_id,
                username=username or "",
                event_type=event_type,
                method=request.method,
                path=request.url.path,
                params=sanitize_params(params or {}),
                client_ip=request.client.host if request.client else None,
                user_agent=request.headers.get("user-agent", "")[:512],
            )
        )
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("写入操作日志失败")
    finally:
        db.close()
