from fastapi.testclient import TestClient

from app.main import app
from app.schemas.job import JobCreate


client = TestClient(app)


def test_job_routes_require_authentication() -> None:
    response = client.get("/api/v1/jobs")

    assert response.status_code == 401
    assert response.json()["code"] == "AUTH_REQUIRED"


def test_job_criteria_validation_distinguishes_importance() -> None:
    request = JobCreate(
        title="Full-Stack Developer",
        criteria={
            "minimum_years_experience": 3,
            "required_skills": ["JavaScript", "TypeScript", "PostgreSQL"],
            "preferred_skills": ["NestJS"],
            "not_required": ["Python"],
            "other_requirements": [
                {
                    "requirement_text": "Scalable applications",
                    "requirement_type": "experience",
                    "importance": "mandatory",
                }
            ],
        },
    )

    assert request.criteria.minimum_years_experience == 3
    assert "Python" in request.criteria.not_required
    assert request.criteria.other_requirements[0].importance == "mandatory"
