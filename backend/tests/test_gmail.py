import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.database import get_db_session
from app.core.gmail_client import (
    GmailAttachmentMeta,
    GmailMessageMeta,
    GmailTokenRevokedError,
    is_eligible_cv_attachment,
)
from app.core.token_crypto import TokenCryptoError, decrypt_token, encrypt_token
from app.main import app
from app.services import gmail_sync_service

client = TestClient(app)


def _patch_crypto_key(monkeypatch, key: str | None) -> None:
    monkeypatch.setattr(
        "app.core.token_crypto.get_settings",
        lambda: SimpleNamespace(oauth_encryption_key=key),
    )


def test_token_crypto_roundtrip_and_missing_key(monkeypatch) -> None:
    key = Fernet.generate_key().decode("utf-8")
    _patch_crypto_key(monkeypatch, key)

    encrypted = encrypt_token("secret-refresh-token")
    assert encrypted != "secret-refresh-token"
    assert decrypt_token(encrypted) == "secret-refresh-token"

    _patch_crypto_key(monkeypatch, None)
    with pytest.raises(TokenCryptoError, match="not configured"):
        encrypt_token("x")


def test_attachment_filter_accepts_only_pdf_and_docx() -> None:
    assert is_eligible_cv_attachment(filename="cv.pdf", mime_type="application/pdf") is True
    assert is_eligible_cv_attachment(
        filename="resume.DOCX",
        mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ) is True
    assert is_eligible_cv_attachment(filename="cv.pdf", mime_type="application/octet-stream") is True
    assert is_eligible_cv_attachment(filename="photo.png", mime_type="image/png") is False
    assert is_eligible_cv_attachment(filename="notes.txt", mime_type="text/plain") is False


def test_gmail_callback_rejects_invalid_state(monkeypatch) -> None:
    monkeypatch.setattr("app.api.v1.gmail.get_json", AsyncMock(return_value=None))
    monkeypatch.setattr("app.api.v1.gmail.delete_key", AsyncMock(return_value=True))
    app.dependency_overrides[get_db_session] = lambda: (yield SimpleNamespace())

    try:
        response = client.get("/api/v1/gmail/callback?code=abc&state=bad-state")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 400
    assert response.json()["code"] == "INVALID_OAUTH_STATE"


def test_gmail_connect_returns_503_when_google_not_configured(monkeypatch) -> None:
    monkeypatch.setattr("app.api.v1.gmail.set_json", AsyncMock(return_value=True))
    monkeypatch.setattr("app.api.v1.gmail.delete_key", AsyncMock(return_value=True))
    monkeypatch.setattr(
        "app.core.gmail_client.get_settings",
        lambda: SimpleNamespace(
            google_client_id=None,
            google_client_secret=None,
            google_redirect_uri=None,
        ),
    )
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=7)

    try:
        response = client.get("/api/v1/gmail/connect")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json()["code"] == "GMAIL_NOT_CONFIGURED"


def test_sync_deduplicates_existing_attachments_and_queues_new(monkeypatch) -> None:
    key = Fernet.generate_key().decode("utf-8")
    _patch_crypto_key(monkeypatch, key)

    account = SimpleNamespace(
        id=1,
        public_id=uuid4(),
        user_id=7,
        default_job_id=10,
        encrypted_access_token=encrypt_token("tok"),
        encrypted_refresh_token=encrypt_token("ref"),
        token_expiry=None,
        status="active",
    )
    msg = GmailMessageMeta(
        message_id="msg-1",
        subject="Application",
        sender="candidate@example.com",
        received_at=datetime.now(UTC),
        attachments=[
            GmailAttachmentMeta(attachment_id="att-dup", filename="dup.pdf", mime_type="application/pdf"),
            GmailAttachmentMeta(attachment_id="att-new", filename="new.pdf", mime_type="application/pdf"),
        ],
    )
    uploaded_keys = []
    published = []

    class FakeStorage:
        @staticmethod
        def cv_key(*, public_id, extension):
            return f"cv/{public_id}{extension}"

        def upload_bytes(self, *, key, content, content_type):
            uploaded_keys.append((key, len(content), content_type))
            return key

    class FakeGmailRepo:
        def __init__(self, _):
            pass

        async def get_or_create_email(self, **kwargs):
            return SimpleNamespace(id=99)

        async def attachment_exists(self, *, gmail_email_id, gmail_attachment_id):
            return gmail_attachment_id == "att-dup"

        async def create_attachment(self, **kwargs):
            return SimpleNamespace(id=1)

    class FakeCvRepo:
        def __init__(self, _):
            pass

        async def create(self, **kwargs):
            return SimpleNamespace(id=501, public_id=uuid4())

        async def create_processing_job(self, *, cv_file_id, job_id):
            assert cv_file_id == 501
            assert job_id == 10
            return SimpleNamespace(id=601)

    monkeypatch.setattr(gmail_sync_service, "GmailRepository", FakeGmailRepo)
    monkeypatch.setattr(gmail_sync_service, "CvRepository", FakeCvRepo)
    monkeypatch.setattr(
        gmail_sync_service,
        "get_settings",
        lambda: SimpleNamespace(processing_queue="cv.processing", cv_max_size_bytes=5 * 1024 * 1024),
    )
    monkeypatch.setattr(
        gmail_sync_service,
        "build_credentials",
        lambda **kwargs: SimpleNamespace(token="tok", expiry=None),
    )
    monkeypatch.setattr(gmail_sync_service, "list_messages_with_cv_attachments", lambda creds: [msg])
    monkeypatch.setattr(gmail_sync_service, "download_attachment", lambda creds, **kwargs: b"%PDF-1.4 fake")
    monkeypatch.setattr(
        gmail_sync_service,
        "publish_json",
        AsyncMock(side_effect=lambda **kwargs: published.append(kwargs)),
    )

    session = SimpleNamespace(commit=AsyncMock())
    stats = asyncio.run(gmail_sync_service.sync_gmail_account(session, account=account, storage_service=FakeStorage()))

    assert stats == {"emails_checked": 1, "queued": 1, "skipped_duplicates": 1, "skipped_invalid": 0}
    assert len(uploaded_keys) == 1
    assert len(published) == 1
    assert published[0]["payload"]["source"] == "gmail"
    session.commit.assert_awaited_once()


def test_sync_marks_account_revoked_when_token_invalid(monkeypatch) -> None:
    key = Fernet.generate_key().decode("utf-8")
    _patch_crypto_key(monkeypatch, key)

    marked = []

    class FakeGmailRepo:
        def __init__(self, _):
            pass

        async def mark_status(self, *, account, status):
            marked.append(status)
            account.status = status

    account = SimpleNamespace(
        id=1,
        public_id=uuid4(),
        user_id=7,
        default_job_id=10,
        encrypted_access_token=encrypt_token("old"),
        encrypted_refresh_token=encrypt_token("revoked"),
        token_expiry=None,
        status="active",
    )

    monkeypatch.setattr(gmail_sync_service, "GmailRepository", FakeGmailRepo)
    monkeypatch.setattr(
        gmail_sync_service,
        "get_settings",
        lambda: SimpleNamespace(processing_queue="cv.processing", cv_max_size_bytes=5 * 1024 * 1024),
    )
    monkeypatch.setattr(
        gmail_sync_service,
        "build_credentials",
        lambda **kwargs: (_ for _ in ()).throw(GmailTokenRevokedError("revoked")),
    )
    session = SimpleNamespace(commit=AsyncMock())
    asyncio.run(gmail_sync_service.sync_gmail_account(session, account=account))

    assert marked == ["revoked"]
    session.commit.assert_awaited_once()
