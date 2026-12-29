import asyncio
from unittest.mock import AsyncMock

from app.core.errors import AppError
from app.core.rate_limit import consume_fixed_window


def test_fixed_window_allows_requests_under_limit() -> None:
    redis = AsyncMock()
    redis.eval.return_value = [3, 42]

    current, ttl = asyncio.run(
        consume_fixed_window(redis, key="test", limit=5, window_seconds=60)
    )

    assert current == 3
    assert ttl == 42


def test_fixed_window_rejects_requests_over_limit() -> None:
    redis = AsyncMock()
    redis.eval.return_value = [6, 42]

    try:
        asyncio.run(consume_fixed_window(redis, key="test", limit=5, window_seconds=60))
    except AppError as exc:
        assert exc.status_code == 429
        assert exc.headers == {"Retry-After": "42"}
    else:
        raise AssertionError("Expected rate-limit error")


def test_fixed_window_reports_redis_failure() -> None:
    redis = AsyncMock()
    redis.eval.side_effect = ConnectionError("Redis unavailable")

    try:
        asyncio.run(consume_fixed_window(redis, key="test", limit=5, window_seconds=60))
    except AppError as exc:
        assert exc.status_code == 503
    else:
        raise AssertionError("Expected rate-limiter unavailable error")
