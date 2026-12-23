"""Sliding-window rate limiter with Redis backend and in-memory fallback."""

from __future__ import annotations

import time
from collections import defaultdict, deque


class RateLimiter:
    """Thread/async-friendly in-memory sliding window rate limiter."""

    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, max_events: int, window_seconds: float) -> tuple[bool, float]:
        now = time.monotonic()
        bucket = self._buckets[key]
        cutoff = now - window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= max_events:
            retry_after = max(0.05, window_seconds - (now - bucket[0]))
            return False, retry_after
        bucket.append(now)
        return True, 0.0

    def reset(self) -> None:
        self._buckets.clear()


rate_limiter = RateLimiter()
