"""Ephemeral session state store backed by Redis with graceful in-memory fallback."""

from __future__ import annotations

import json
import time
from typing import Any

from app.core.logging import get_logger

logger = get_logger(__name__)


class EphemeralStateStore:
    """Stores ephemeral realtime state (last frame hash, sequence, reconnect markers)."""

    def __init__(self, redis_url: str = "", enabled: bool = False) -> None:
        self._redis_url = redis_url
        self._enabled = enabled
        self._redis: Any = None
        self._local: dict[str, tuple[str, float]] = {}

    async def connect(self) -> None:
        if not self._enabled or not self._redis_url:
            return
        try:
            import redis.asyncio as aioredis

            client = aioredis.from_url(self._redis_url, decode_responses=True)
            await client.ping()
            self._redis = client
            logger.info("Connected to Redis", extra={"structured": {"url": self._redis_url}})
        except Exception as exc:
            logger.warning(
                "Redis unavailable; falling back to in-memory ephemeral store",
                extra={"structured": {"error": str(exc)}},
            )
            self._redis = None

    async def close(self) -> None:
        if self._redis is not None:
            await self._redis.aclose()
            self._redis = None

    async def set_json(self, key: str, value: dict[str, Any], ttl_seconds: int = 3600) -> None:
        serialized = json.dumps(value)
        if self._redis is not None:
            await self._redis.set(key, serialized, ex=ttl_seconds)
            return
        self._local[key] = (serialized, time.monotonic() + ttl_seconds)

    async def get_json(self, key: str) -> dict[str, Any] | None:
        if self._redis is not None:
            raw = await self._redis.get(key)
            return json.loads(raw) if raw else None
        entry = self._local.get(key)
        if not entry:
            return None
        serialized, expires_at = entry
        if time.monotonic() > expires_at:
            self._local.pop(key, None)
            return None
        return json.loads(serialized)

    async def delete(self, key: str) -> None:
        if self._redis is not None:
            await self._redis.delete(key)
            return
        self._local.pop(key, None)

    @property
    def is_redis_connected(self) -> bool:
        return self._redis is not None
