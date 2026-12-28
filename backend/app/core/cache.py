"""可选的 Redis 缓存。

Redis 不可用时所有函数安静地退化为 no-op，不影响 SQLite / MySQL 主流程。
缓存键使用 tide: 前缀，事件相关缓存使用 tide:events: 前缀。
"""

from __future__ import annotations

import json
from typing import Any

try:
    import redis
except Exception:  # redis 未安装时也可以运行
    redis = None

from app.core.config import get_settings

_client: Any = None
_checked = False
_CLIENT_PREFIX = "tide:events:"


def _get_client():
    global _client, _checked
    if _checked:
        return _client
    _checked = True

    settings = get_settings()
    if not settings.redis_cache_enabled or redis is None:
        return None
    try:
        client = redis.Redis.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=0.3,
            socket_timeout=0.3,
        )
        client.ping()
        _client = client
    except Exception:
        _client = None
    return _client


def cache_get(key: str) -> Any | None:
    client = _get_client()
    if client is None:
        return None
    try:
        raw = client.get(key)
    except Exception:
        return None
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except Exception:
        return None


def cache_set(key: str, value: Any, ttl_seconds: int | None = None) -> None:
    client = _get_client()
    if client is None:
        return
    ttl = ttl_seconds or get_settings().redis_cache_ttl_seconds
    try:
        client.setex(key, max(1, ttl), json.dumps(value, ensure_ascii=False))
    except Exception:
        return


def invalidate_event_cache() -> None:
    """事件/指标变化后清掉事件相关缓存。"""
    client = _get_client()
    if client is None:
        return
    try:
        keys = list(client.scan_iter(match=_CLIENT_PREFIX + "*"))
        if keys:
            client.delete(*keys)
    except Exception:
        return
