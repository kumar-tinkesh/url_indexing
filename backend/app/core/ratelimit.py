"""Fixed-window rate limiting in Redis."""

import time

from app.core.redis import get_redis


def hit(bucket: str, limit: int, window: int = 60) -> int | None:
    """Count one request. Returns None if allowed, else seconds until the window resets."""
    now = int(time.time())
    window_start = now - now % window
    key = f"rl:{bucket}:{window_start}"
    r = get_redis()
    count = r.incr(key)
    if count == 1:
        r.expire(key, window + 5)
    if count > limit:
        return window_start + window - now
    return None


def blocked_for(bucket: str, limit: int, window: int = 60) -> int | None:
    """Like hit() but doesn't count: seconds left if the bucket is already full, else None."""
    now = int(time.time())
    window_start = now - now % window
    count = int(get_redis().get(f"rl:{bucket}:{window_start}") or 0)
    return window_start + window - now if count >= limit else None
