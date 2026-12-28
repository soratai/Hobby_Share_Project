import json
import logging
from typing import Any, Optional

import redis
from redis.exceptions import RedisError

from app.core.config import settings

logger = logging.getLogger(__name__)

redis_client = redis.Redis(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    db=settings.REDIS_DB,
    password=settings.REDIS_PASSWORD or None,
    decode_responses=True,
    socket_connect_timeout=settings.REDIS_SOCKET_TIMEOUT,
    socket_timeout=settings.REDIS_SOCKET_TIMEOUT,
)


def build_key(key: str) -> str:
    return f"{settings.REDIS_KEY_PREFIX}:{key}"


def get_json(key: str) -> Optional[Any]:
    """读取 JSON 缓存；Redis 故障时返回未命中，由业务层回源数据库。"""
    try:
        value = redis_client.get(build_key(key))
        return json.loads(value) if value is not None else None
    except (RedisError, json.JSONDecodeError) as exc:
        logger.warning("Redis 缓存读取失败：%s", exc)
        return None


def set_json(key: str, value: Any, ttl: int) -> None:
    """写入 JSON 缓存；缓存失败不影响数据库查询结果返回。"""
    try:
        redis_client.set(build_key(key), json.dumps(value, ensure_ascii=False), ex=ttl)
    except (RedisError, TypeError, ValueError) as exc:
        logger.warning("Redis 缓存写入失败：%s", exc)


def delete_pattern(pattern: str) -> None:
    """按业务前缀精确失效缓存，避免 FLUSHDB 影响其他数据。"""
    try:
        keys = list(redis_client.scan_iter(match=build_key(pattern), count=100))
        if keys:
            redis_client.delete(*keys)
    except RedisError as exc:
        logger.warning("Redis 缓存失效失败：%s", exc)
