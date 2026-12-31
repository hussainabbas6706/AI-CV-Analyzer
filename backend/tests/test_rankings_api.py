from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.database import get_db_session
from app.core.errors import AppError
from app.main import app


client = TestClient(app)


def override_database(session):
    async def dependency():
        yield session

    return dependency


def override_user(user):
    async def dependency():
        return user

    return dependency


def test_list_job_rankings_returns_candidates_sorted_with_explanation(monkeypatch) -> None:
    job_public_id = uuid4()
    analysis_id = uuid4()
    cv_id = uuid4()
    now = datetime.now(UTC)

    class FakeJobService:
        def __init__(self, _: object) -> None:
            pass

        async def get(self, *, public_id, owner_id):
            assert public_id == job_public_id
            assert owner_id == 7
            return SimpleNamespace(id=55, public_id=job_public_id)

    class FakeCvRepo:
        def __init__(self, _: object) -> None:
            pass

        async def list_rankings_for_job(self, *, job_id, owner_id):
            assert job_id == 55
            assert owner_id == 7
            analysis = SimpleNamespace(
                public_id=analysis_id,
                score=92.5,
                explanation="Strong full-stack match",
                structured_output={
                    "requirement_results": [
                        {
                            "requirement_text": "TypeScript",
                            "importance": "mandatory",
                            "status": "matched",
                            "evidence": "4 years TypeScript",
                            "reasoning": "Meets requirement",
                            "score": 1.0,
                        }
                    ],
                    "score_breakdown": {"mandatory": 92.5},
                },
                created_at=now,
            )
            cv_file = SimpleNamespace(
                public_id=cv_id,
                original_filename="jane_doe.pdf",
                source="manual",
            )
            resume = SimpleNamespace(
                name="Jane Doe",
                email="jane@example.com",
                phone="555-0100",
                extracted_data={"skills": ["TypeScript", "React"]},
            )
            return [(analysis, cv_file, resume)]

    monkeypatch.setattr("app.api.v1.jobs.JobService", FakeJobService)
    monkeypatch.setattr("app.api.v1.jobs.CvRepository", FakeCvRepo)
    app.dependency_overrides[get_db_session] = override_database(SimpleNamespace())
    app.dependency_overrides[get_current_user] = override_user(SimpleNamespace(id=7))

    try:
        response = client.get(f"/api/v1/jobs/{job_public_id}/rankings")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["candidate_name"] == "Jane Doe"
    assert body[0]["score"] == 92.5
    assert body[0]["cv_public_id"] == str(cv_id)
    assert body[0]["requirement_results"][0]["status"] == "matched"
    assert body[0]["extracted_data"]["skills"] == ["TypeScript", "React"]


def test_list_job_rankings_returns_404_when_job_not_found(monkeypatch) -> None:
    class FakeJobService:
        def __init__(self, _: object) -> None:
            pass

        get = AsyncMock(
            side_effect=AppError(code="JOB_NOT_FOUND", detail="Job not found", status_code=404)
        )

    monkeypatch.setattr("app.api.v1.jobs.JobService", FakeJobService)
    app.dependency_overrides[get_db_session] = override_database(SimpleNamespace())
    app.dependency_overrides[get_current_user] = override_user(SimpleNamespace(id=7))

    try:
        response = client.get(f"/api/v1/jobs/{uuid4()}/rankings")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 404
    assert response.json()["code"] == "JOB_NOT_FOUND"
