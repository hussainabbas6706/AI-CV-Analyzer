import logging

from fastapi import Depends, Request
from redis.asyncio import Redis

from app.api.dependencies.auth import get_current_user
from app.config import get_settings
from app.core.cache import create_redis_client
from app.core.rate_limit import RateLimitUnavailableError, consume_fixed_window
from app.models.core import User

logger = logging.getLogger(__name__)


def _redis_client() -> Redis:
    return create_redis_client()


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


async def enforce_upload_rate_limit(
    user: User = Depends(get_current_user),
) -> None:
    settings = get_settings()
    key = f"rate_limit:upload:{user.id}"
    redis = _redis_client()

    try:
        await consume_fixed_window(
            redis,
            key=key,
            limit=settings.upload_rate_limit,
            window_seconds=settings.upload_rate_window_seconds,
        )
    except RateLimitUnavailableError:
        logger.warning("Redis unavailable for upload rate limit; failing open for user_id=%s", user.id)
    finally:
        try:
            await redis.aclose()
        except Exception:
            pass
