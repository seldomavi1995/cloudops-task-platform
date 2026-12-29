import json
import logging
from typing import Any

import redis

from app.config import get_settings
from app.metrics import CACHE_OPERATIONS_TOTAL

logger = logging.getLogger(__name__)


class CacheClient:
    """Resilient Redis cache wrapper that fails open if Redis is unavailable."""

    def __init__(self, redis_url: str | None = None) -> None:
        url = redis_url or get_settings().redis_url
        self._client: redis.Redis | None = None
        try:
            self._client = redis.from_url(url, decode_responses=True, socket_connect_timeout=1.5, socket_timeout=1.5)
        except Exception as exc:  # pragma: no cover - defensive init
            logger.warning("Redis client initialization failed: %s", exc)
            self._client = None

    def ping(self) -> bool:
        if not self._client:
            return False
        try:
            return bool(self._client.ping())
        except Exception:
            return False

    def get_json(self, key: str) -> Any | None:
        if not self._client:
            CACHE_OPERATIONS_TOTAL.labels(operation="get", result="bypass").inc()
            return None
        try:
            raw = self._client.get(key)
            if raw is None:
                CACHE_OPERATIONS_TOTAL.labels(operation="get", result="miss").inc()
                return None
            CACHE_OPERATIONS_TOTAL.labels(operation="get", result="hit").inc()
            return json.loads(raw)
        except Exception as exc:
            logger.warning("Redis GET failed for key %s: %s", key, exc)
            CACHE_OPERATIONS_TOTAL.labels(operation="get", result="error").inc()
            return None

    def set_json(self, key: str, value: Any, ttl_seconds: int | None = None) -> None:
        if not self._client:
            return
        ttl = ttl_seconds if ttl_seconds is not None else get_settings().cache_ttl_seconds
        try:
            self._client.setex(key, ttl, json.dumps(value, default=str))
            CACHE_OPERATIONS_TOTAL.labels(operation="set", result="ok").inc()
        except Exception as exc:
            logger.warning("Redis SET failed for key %s: %s", key, exc)
            CACHE_OPERATIONS_TOTAL.labels(operation="set", result="error").inc()

    def invalidate_prefix(self, prefix: str) -> None:
        if not self._client:
            return
        try:
            keys = list(self._client.scan_iter(match=f"{prefix}*"))
            if keys:
                self._client.delete(*keys)
            CACHE_OPERATIONS_TOTAL.labels(operation="invalidate", result="ok").inc()
        except Exception as exc:
            logger.warning("Redis invalidation failed for prefix %s: %s", prefix, exc)
            CACHE_OPERATIONS_TOTAL.labels(operation="invalidate", result="error").inc()


cache_client = CacheClient()


def get_cache() -> CacheClient:
    return cache_client
