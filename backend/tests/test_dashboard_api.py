from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.database import get_db_session
from app.main import app

client = TestClient(app)


def test_dashboard_returns_unified_manual_and_gmail_cvs(monkeypatch) -> None:
    now = datetime.now(UTC)
    manual_id = uuid4()
    gmail_id = uuid4()

    class FakeRepository:
        def __init__(self, _: object) -> None:
            pass

        async def list_dashboard_items_for_owner(self, *, owner_id):
            assert owner_id == 7
            manual_cv = SimpleNamespace(
                public_id=manual_id,
                original_filename="manual_cv.pdf",
                mime_type="application/pdf",
                size_bytes=2048,
                source="manual",
                created_at=now,
            )
            gmail_cv = SimpleNamespace(
                public_id=gmail_id,
                original_filename="emailed_cv.docx",
                mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                size_bytes=4096,
                source="gmail",
                created_at=now,
            )
            return [
                (
                    manual_cv,
                    SimpleNamespace(status="processed", error_message=None),
                    SimpleNamespace(score=88.5),
                    SimpleNamespace(name="Alice Manual"),
                    None,
                ),
                (
                    gmail_cv,
                    SimpleNamespace(status="pending", error_message=None),
                    None,
                    None,
                    SimpleNamespace(
                        sender="bob@example.com",
                        subject="Full-Stack Application",
                        received_at=now,
                        gmail_message_id="msg-12345",
                    ),
                ),
            ]

    monkeypatch.setattr("app.api.v1.cvs.CvRepository", FakeRepository)
    app.dependency_overrides[get_db_session] = lambda: (yield SimpleNamespace())
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=7)

    try:
        response = client.get("/api/v1/cvs/dashboard")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 2

    assert body[0]["cv_public_id"] == str(manual_id)
    assert body[0]["source"] == "manual"
    assert body[0]["candidate_name"] == "Alice Manual"
    assert body[0]["match_score"] == 88.5
    assert body[0]["sender_email"] is None

    assert body[1]["cv_public_id"] == str(gmail_id)
    assert body[1]["source"] == "gmail"
    assert body[1]["sender_email"] == "bob@example.com"
    assert body[1]["email_subject"] == "Full-Stack Application"
    assert body[1]["gmail_message_id"] == "msg-12345"
    assert body[1]["processing_status"] == "pending"
