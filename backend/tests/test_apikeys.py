"""Unit tests for API key helpers and the rate limiter."""

import uuid

from app.core import ratelimit
from app.modules.apikeys import service


def test_key_hashing():
    raw = service.PREFIX + "abc"
    assert service.looks_like_api_key(raw)
    assert not service.looks_like_api_key("eyJhbGciOi...")  # a JWT
    assert service.hash_key(raw) == service.hash_key(raw)
    assert service.hash_key(raw) != service.hash_key(raw + "x")
    assert len(service.hash_key(raw)) == 64


def test_rate_limit_window():
    bucket = f"test-{uuid.uuid4()}"
    results = [ratelimit.hit(bucket, limit=3, window=60) for _ in range(5)]
    assert results[:3] == [None, None, None]
    assert all(isinstance(r, int) and 0 < r <= 60 for r in results[3:])
