"""Async Redis cache-aside helpers and distributed lock utilities.

All cache operations fail open: if Redis is unreachable or errors, a warning is
logged and callers fall back to computing directly from PostgreSQL, parsing,
or Groq. PostgreSQL remains the single source of truth.
"""

from __future__ import annotations

import hashlib
import json
import logging
from typing import Any
from uuid import uuid4

from redis.asyncio import Redis

from app.config import get_settings

logger = logging.getLogger(__name__)

CV_TEXT_TTL_SECONDS = 24 * 60 * 60        # 24 hours
CV_ANALYSIS_TTL_SECONDS = 7 * 24 * 60 * 60  # 7 days
JOB_CRITERIA_TTL_SECONDS = 60 * 60          # 1 hour
ANALYSIS_LOCK_TTL_SECONDS = 60              # 60 seconds
REDIS_TIMEOUT_SECONDS = 2.0

_RELEASE_LOCK_SCRIPT = """
if redis.call("GET", KEYS[1]) == ARGV[1] then
    return redis.call("DEL", KEYS[1])
end
return 0
"""


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def cv_text_key(file_hash: str) -> str:
    return f"cv:text:{file_hash}"


def cv_analysis_key(*, file_hash: str, job_public_id: str, criteria_version: int) -> str:
    return f"cv:analysis:{file_hash}:{job_public_id}:{criteria_version}"


def job_criteria_key(*, job_public_id: str, criteria_version: int) -> str:
    return f"job:criteria:{job_public_id}:v{criteria_version}"


def analysis_lock_key(*, file_hash: str, job_public_id: str, criteria_version: int) -> str:
    return f"lock:cv:analysis:{file_hash}:{job_public_id}:{criteria_version}"


def create_redis_client() -> Redis:
    settings = get_settings()
    return Redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=REDIS_TIMEOUT_SECONDS,
        socket_timeout=REDIS_TIMEOUT_SECONDS,
    )


async def get_text(key: str, *, client: Redis | None = None) -> str | None:
    owns_client = client is None
    redis = client or create_redis_client()
    try:
        return await redis.get(key)
    except Exception:
        logger.warning("Redis GET failed for key '%s'; treating as cache miss", key, exc_info=True)
        return None
    finally:
        if owns_client:
            await _safe_close(redis)


async def set_text(
    key: str,
    value: str,
    *,
    ttl_seconds: int,
    client: Redis | None = None,
) -> bool:
    owns_client = client is None
    redis = client or create_redis_client()
    try:
        await redis.set(key, value, ex=ttl_seconds)
        return True
    except Exception:
        logger.warning("Redis SET failed for key '%s'; continuing without cache", key, exc_info=True)
        return False
    finally:
        if owns_client:
            await _safe_close(redis)


async def get_json(key: str, *, client: Redis | None = None) -> dict[str, Any] | None:
    raw = await get_text(key, client=client)
    if raw is None:
        return None
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        logger.warning("Invalid JSON in Redis key '%s'; treating as cache miss", key)
        return None


async def set_json(
    key: str,
    value: dict[str, Any],
    *,
    ttl_seconds: int,
    client: Redis | None = None,
) -> bool:
    return await set_text(key, json.dumps(value), ttl_seconds=ttl_seconds, client=client)


async def delete_key(key: str, *, client: Redis | None = None) -> bool:
    owns_client = client is None
    redis = client or create_redis_client()
    try:
        await redis.delete(key)
        return True
    except Exception:
        logger.warning("Redis DELETE failed for key '%s'; relying on TTL expiry", key, exc_info=True)
        return False
    finally:
        if owns_client:
            await _safe_close(redis)


async def acquire_lock(
    key: str,
    *,
    ttl_seconds: int = ANALYSIS_LOCK_TTL_SECONDS,
    client: Redis | None = None,
) -> str | None:
    """Attempt to acquire a short Redis lock via SET NX EX.

    Returns the lock token if acquired, None if held by another worker or if
    Redis is unavailable (fail-open).
    """
    owns_client = client is None
    redis = client or create_redis_client()
    token = uuid4().hex
    try:
        acquired = await redis.set(key, token, nx=True, ex=ttl_seconds)
        return token if acquired else None
    except Exception:
        logger.warning("Redis lock acquire failed for '%s'; proceeding unlocked", key, exc_info=True)
        return None
    finally:
        if owns_client:
            await _safe_close(redis)


async def release_lock(key: str, token: str, *, client: Redis | None = None) -> None:
    owns_client = client is None
    redis = client or create_redis_client()
    try:
        await redis.eval(_RELEASE_LOCK_SCRIPT, 1, key, token)
    except Exception:
        logger.warning("Redis lock release failed for '%s'; lock will auto-expire", key, exc_info=True)
    finally:
        if owns_client:
            await _safe_close(redis)


async def _safe_close(redis: Redis) -> None:
    try:
        await redis.aclose()
    except Exception:
        pass
