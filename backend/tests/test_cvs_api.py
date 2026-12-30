from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.database import get_db_session
from app.main import app
from app.models.core import CvFile


client = TestClient(app)


def override_database(session):
    async def dependency():
        yield session

    return dependency


def override_user(user):
    async def dependency():
        return user

    return dependency


def test_upload_cv_rejects_unsupported_file(monkeypatch) -> None:
    session = SimpleNamespace(commit=AsyncMock())
    app.dependency_overrides[get_db_session] = override_database(session)
    app.dependency_overrides[get_current_user] = override_user(SimpleNamespace(id=7))

    class FakeStorage:
        def __init__(self) -> None:
            pass

    monkeypatch.setattr("app.api.v1.cvs.StorageService", FakeStorage)

    try:
        response = client.post(
            "/api/v1/cvs/upload",
            files={"files": ("resume.txt", b"resume", "text/plain")},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 400
    assert response.json()["code"] == "INVALID_CV_FILE"


def test_upload_cv_stores_object_and_returns_metadata(monkeypatch) -> None:
    public_id = uuid4()
    session = SimpleNamespace(commit=AsyncMock())
    user = SimpleNamespace(id=7)
    uploaded = []
    publish = AsyncMock()

    class FakeStorage:
        def __init__(self) -> None:
            pass

        @staticmethod
        def cv_key(*, public_id, extension) -> str:
            return f"cv/{public_id}{extension}"

        def upload_bytes(self, *, key, content, content_type) -> str:
            uploaded.append((key, content, content_type))
            return key

    class FakeRepository:
        def __init__(self, _: object) -> None:
            pass

        async def create(self, **values) -> CvFile:
            cv_file = CvFile(
                id=101,
                public_id=public_id,
                owner_id=values["owner_id"],
                storage_key=values["storage_key"],
                original_filename=values["original_filename"],
                mime_type=values["mime_type"],
                size_bytes=values["size_bytes"],
                source=values["source"],
                created_at=datetime.now(UTC),
            )
            return cv_file

        async def create_processing_job(self, *, cv_file_id):
            assert cv_file_id == 101
            return SimpleNamespace(
                status="pending",
                error_message=None,
                processing_started_at=None,
                heartbeat_at=None,
            )

    monkeypatch.setattr("app.api.v1.cvs.StorageService", FakeStorage)
    monkeypatch.setattr("app.api.v1.cvs.CvRepository", FakeRepository)
    monkeypatch.setattr(
        "app.api.v1.cvs.get_settings",
        lambda: SimpleNamespace(processing_queue="cv.processing"),
    )
    monkeypatch.setattr("app.api.v1.cvs.publish_json", publish)
    app.dependency_overrides[get_db_session] = override_database(session)
    app.dependency_overrides[get_current_user] = override_user(user)

    try:
        response = client.post(
            "/api/v1/cvs/upload",
            files={"files": ("resume.pdf", b"%PDF-1.4 test", "application/pdf")},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()[0]["public_id"] == str(public_id)
    assert response.json()[0]["original_filename"] == "resume.pdf"
    assert uploaded[0][1] == b"%PDF-1.4 test"
    assert uploaded[0][2] == "application/pdf"
    session.commit.assert_awaited_once()
    publish.assert_awaited_once()
    assert publish.await_args.kwargs["queue_name"] == "cv.processing"
    assert publish.await_args.kwargs["payload"]["cv_public_id"] == str(public_id)
    assert publish.await_args.kwargs["payload"]["owner_id"] == 7


def test_download_cv_generates_signed_url_for_owner(monkeypatch) -> None:
    requested_public_id = uuid4()
    session = SimpleNamespace()
    owner = SimpleNamespace(id=7)

    class FakeRepository:
        def __init__(self, _: object) -> None:
            pass

        async def get_for_owner(self, *, public_id, owner_id):
            assert public_id == requested_public_id
            assert owner_id == 7
            return SimpleNamespace(storage_key="cv/resume.pdf")

    class FakeStorage:
        def __init__(self) -> None:
            pass

        def generate_signed_url(self, *, key) -> str:
            assert key == "cv/resume.pdf"
            return "https://storage.example/signed"

    monkeypatch.setattr("app.api.v1.cvs.CvRepository", FakeRepository)
    monkeypatch.setattr("app.api.v1.cvs.StorageService", FakeStorage)
    app.dependency_overrides[get_db_session] = override_database(session)
    app.dependency_overrides[get_current_user] = override_user(owner)

    try:
        response = client.get(f"/api/v1/cvs/{requested_public_id}/download")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["download_url"] == "https://storage.example/signed"


def test_list_cvs_returns_only_owner_records(monkeypatch) -> None:
    public_id = uuid4()
    session = SimpleNamespace()
    owner = SimpleNamespace(id=7)

    class FakeRepository:
        def __init__(self, _: object) -> None:
            pass

        async def list_for_owner(self, *, owner_id):
            assert owner_id == 7
            return [
                CvFile(
                    public_id=public_id,
                    owner_id=owner_id,
                    storage_key="cv/resume.pdf",
                    original_filename="resume.pdf",
                    mime_type="application/pdf",
                    size_bytes=100,
                    source="manual",
                    created_at=datetime.now(UTC),
                )
            ]

    monkeypatch.setattr("app.api.v1.cvs.CvRepository", FakeRepository)
    app.dependency_overrides[get_db_session] = override_database(session)
    app.dependency_overrides[get_current_user] = override_user(owner)

    try:
        response = client.get("/api/v1/cvs")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()[0]["public_id"] == str(public_id)
    assert response.json()[0]["processing_status"] is None
