import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.api.dependencies.rate_limit import enforce_upload_rate_limit
from app.core import cache
from app.core.errors import AppError
from app.schemas.analysis import CandidateAnalysis
from worker import main as worker_main


class FakeRedis:
    """Minimal async in-memory Redis fake for cache and lock tests."""

    def __init__(self, *, fail: bool = False) -> None:
        self.store: dict[str, str] = {}
        self.ttls: dict[str, int] = {}
        self.fail = fail

    async def get(self, key: str):
        if self.fail:
            raise ConnectionError("Redis unavailable")
        return self.store.get(key)

    async def set(self, key: str, value: str, *, ex: int | None = None, nx: bool = False):
        if self.fail:
            raise ConnectionError("Redis unavailable")
        if nx and key in self.store:
            return False
        self.store[key] = value
        if ex is not None:
            self.ttls[key] = ex
        return True

    async def delete(self, key: str):
        if self.fail:
            raise ConnectionError("Redis unavailable")
        self.store.pop(key, None)
        return 1

    async def eval(self, script: str, numkeys: int, key: str, arg):
        if self.fail:
            raise ConnectionError("Redis unavailable")
        if "INCR" in script:
            current = int(self.store.get(key, "0")) + 1
            self.store[key] = str(current)
            if current == 1:
                self.ttls[key] = int(arg)
            return [current, self.ttls.get(key, int(arg))]
        if self.store.get(key) == arg:
            self.store.pop(key, None)
            return 1
        return 0

    async def aclose(self) -> None:
        pass


def _sample_analysis(score: float = 88.0) -> CandidateAnalysis:
    return CandidateAnalysis(
        candidate_name="Alex Doe",
        candidate_email="alex@example.com",
        candidate_phone=None,
        extracted_data={"skills": ["TypeScript", "React"]},
        match_score=score,
        requirement_results=[
            {
                "requirement_text": "React",
                "importance": "mandatory",
                "status": "matched",
                "evidence": "React experience",
                "reasoning": "Matches clearly",
                "score": 1.0,
            }
        ],
        reasoning_summary="Strong match",
        score_breakdown={"mandatory": score, "preferred": 0},
    )


def test_analysis_cache_hit_skips_groq_and_version_bump_causes_miss(monkeypatch) -> None:
    fake_redis = FakeRedis()
    groq_calls = 0

    async def fake_analyze(*, cv_text: str, criteria: dict):
        nonlocal groq_calls
        groq_calls += 1
        return _sample_analysis(score=88.0 if groq_calls == 1 else 62.0)

    monkeypatch.setattr(cache, "create_redis_client", lambda: fake_redis)
    monkeypatch.setattr(worker_main, "create_redis_client", lambda: fake_redis)
    monkeypatch.setattr(worker_main, "analyze_cv", fake_analyze)
    monkeypatch.setattr(
        worker_main,
        "get_settings",
        lambda: SimpleNamespace(groq_rate_limit=20, groq_rate_window_seconds=60),
    )

    file_hash = cache.sha256_bytes(b"%PDF-same-bytes")

    # 1st call: miss -> calls Groq and caches result
    first = asyncio.run(
        worker_main.get_or_analyze_cv(
            file_hash=file_hash,
            job_public_id="job-1",
            criteria_version=1,
            cv_text="Alex Doe React",
            criteria={"required_skills": ["React"]},
        )
    )
    assert first.match_score == 88.0
    assert groq_calls == 1

    # 2nd call with identical file bytes & criteria version: hit -> skips Groq
    second = asyncio.run(
        worker_main.get_or_analyze_cv(
            file_hash=file_hash,
            job_public_id="job-1",
            criteria_version=1,
            cv_text="Alex Doe React",
            criteria={"required_skills": ["React"]},
        )
    )
    assert second.match_score == 88.0
    assert groq_calls == 1

    # 3rd call after criteria edit (version 1 -> 2): miss -> calls Groq again
    third = asyncio.run(
        worker_main.get_or_analyze_cv(
            file_hash=file_hash,
            job_public_id="job-1",
            criteria_version=2,
            cv_text="Alex Doe React",
            criteria={"required_skills": ["React", "Go"]},
        )
    )
    assert third.match_score == 62.0
    assert groq_calls == 2


def test_parsed_text_cache_hit_skips_parser(monkeypatch) -> None:
    fake_redis = FakeRedis()
    parse_calls = 0

    def fake_parse(*, content: bytes, mime_type: str) -> str:
        nonlocal parse_calls
        parse_calls += 1
        return "Parsed CV text"

    monkeypatch.setattr(cache, "create_redis_client", lambda: fake_redis)
    monkeypatch.setattr(worker_main, "parse_cv_bytes", fake_parse)

    first = asyncio.run(
        worker_main.get_or_parse_cv_text(content=b"abc", mime_type="application/pdf")
    )
    second = asyncio.run(
        worker_main.get_or_parse_cv_text(content=b"abc", mime_type="application/pdf")
    )

    assert first == second == "Parsed CV text"
    assert parse_calls == 1


def test_redis_down_degrades_gracefully_as_cache_miss(monkeypatch) -> None:
    broken_redis = FakeRedis(fail=True)
    groq_calls = 0

    async def fake_analyze(*, cv_text: str, criteria: dict):
        nonlocal groq_calls
        groq_calls += 1
        return _sample_analysis(score=91.0)

    monkeypatch.setattr(cache, "create_redis_client", lambda: broken_redis)
    monkeypatch.setattr(worker_main, "create_redis_client", lambda: broken_redis)
    monkeypatch.setattr(worker_main, "analyze_cv", fake_analyze)
    monkeypatch.setattr(
        worker_main,
        "get_settings",
        lambda: SimpleNamespace(groq_rate_limit=20, groq_rate_window_seconds=60),
    )

    result = asyncio.run(
        worker_main.get_or_analyze_cv(
            file_hash=cache.sha256_bytes(b"cv-bytes"),
            job_public_id="job-1",
            criteria_version=1,
            cv_text="CV text",
            criteria={},
        )
    )

    assert result.match_score == 91.0
    assert groq_calls == 1


def test_upload_rate_limit_returns_429_and_fails_open_when_redis_down(monkeypatch) -> None:
    fake_redis = FakeRedis()
    monkeypatch.setattr("app.api.dependencies.rate_limit.create_redis_client", lambda: fake_redis)
    monkeypatch.setattr(
        "app.api.dependencies.rate_limit.get_settings",
        lambda: SimpleNamespace(upload_rate_limit=2, upload_rate_window_seconds=60),
    )
    user = SimpleNamespace(id=42)

    asyncio.run(enforce_upload_rate_limit(user=user))
    asyncio.run(enforce_upload_rate_limit(user=user))
    with pytest.raises(AppError) as exc_info:
        asyncio.run(enforce_upload_rate_limit(user=user))
    assert exc_info.value.status_code == 429

    # Redis down -> fail open (does not raise)
    broken_redis = FakeRedis(fail=True)
    monkeypatch.setattr("app.api.dependencies.rate_limit.create_redis_client", lambda: broken_redis)
    asyncio.run(enforce_upload_rate_limit(user=user))


def test_lock_acquire_and_release(monkeypatch) -> None:
    fake_redis = FakeRedis()
    monkeypatch.setattr(cache, "create_redis_client", lambda: fake_redis)

    token = asyncio.run(cache.acquire_lock("lock:test", ttl_seconds=60))
    assert token is not None
    # Second acquire fails while held
    assert asyncio.run(cache.acquire_lock("lock:test", ttl_seconds=60)) is None
    # Wrong token cannot release
    asyncio.run(cache.release_lock("lock:test", "wrong-token"))
    assert "lock:test" in fake_redis.store
    # Matching token releases
    asyncio.run(cache.release_lock("lock:test", token))
    assert "lock:test" not in fake_redis.store
