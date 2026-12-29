from fastapi import Request
from redis.asyncio import Redis

from app.config import get_settings
from app.core.rate_limit import consume_fixed_window


def _redis_client() -> Redis:
    settings = get_settings()
    return Redis.from_url(settings.redis_url, decode_responses=True)


async def enforce_auth_rate_limit(request: Request) -> None:
    settings = get_settings()
    client_ip = request.client.host if request.client else "unknown"
    key = f"rate_limit:auth:{client_ip}"
    redis = _redis_client()

    try:
        await consume_fixed_window(
            redis,
            key=key,
            limit=settings.auth_rate_limit,
            window_seconds=settings.auth_rate_window_seconds,
        )
    finally:
        await redis.aclose()
