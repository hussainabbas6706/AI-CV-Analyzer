from redis.asyncio import Redis

from app.core.errors import AppError


class RateLimitUnavailableError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code="RATE_LIMITER_UNAVAILABLE",
            detail="Rate limiter is temporarily unavailable",
            status_code=503,
        )


async def consume_fixed_window(
    redis: Redis,
    *,
    key: str,
    limit: int,
    window_seconds: int,
) -> tuple[int, int]:
    script = """
local current = redis.call("INCR", KEYS[1])
if current == 1 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
end
local ttl = redis.call("TTL", KEYS[1])
return {current, ttl}
"""

    try:
        result = await redis.eval(script, 1, key, window_seconds)
    except Exception as exc:
        raise RateLimitUnavailableError() from exc

    current = int(result[0])
    ttl = max(int(result[1]), 0)
    if current > limit:
        raise AppError(
            code="RATE_LIMITED",
            detail="Too many requests",
            status_code=429,
            headers={"Retry-After": str(max(ttl, 1))},
        )
    return current, ttl
