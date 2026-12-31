"""Google OAuth 2.0 and Gmail API client helpers (least-privilege read-only)."""

from __future__ import annotations

import base64
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.config import get_settings

GMAIL_SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/gmail.readonly",
]

ALLOWED_ATTACHMENT_EXTENSIONS = (".pdf", ".docx")
ALLOWED_ATTACHMENT_MIMES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


class GmailConfigError(RuntimeError):
    """Raised when Google OAuth settings are not configured."""


class GmailTokenRevokedError(RuntimeError):
    """Raised when a user's Gmail OAuth grant has expired or been revoked."""


@dataclass(frozen=True)
class GmailAttachmentMeta:
    attachment_id: str
    filename: str
    mime_type: str


@dataclass(frozen=True)
class GmailMessageMeta:
    message_id: str
    subject: str | None
    sender: str | None
    received_at: datetime | None
    attachments: list[GmailAttachmentMeta]


def _client_config() -> dict[str, Any]:
    settings = get_settings()
    if not settings.google_client_id or not settings.google_client_secret or not settings.google_redirect_uri:
        raise GmailConfigError(
            "Google OAuth is not configured (set GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_REDIRECT_URI)"
        )
    return {
        "web": {
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.google_redirect_uri],
        }
    }


def build_authorization_url(*, state: str) -> tuple[str, str | None]:
    settings = get_settings()
    flow = Flow.from_client_config(
        _client_config(),
        scopes=GMAIL_SCOPES,
        redirect_uri=settings.google_redirect_uri,
    )
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
        state=state,
    )
    return auth_url, getattr(flow, "code_verifier", None)


def exchange_code_for_tokens(*, code: str, code_verifier: str | None = None) -> dict[str, Any]:
    settings = get_settings()
    flow = Flow.from_client_config(
        _client_config(),
        scopes=GMAIL_SCOPES,
        redirect_uri=settings.google_redirect_uri,
    )
    if code_verifier:
        flow.code_verifier = code_verifier
    flow.fetch_token(code=code)
    creds = flow.credentials

    profile_service = build("oauth2", "v2", credentials=creds, cache_discovery=False)
    profile = profile_service.userinfo().get().execute()

    return {
        "google_account_id": str(profile["id"]),
        "email_address": str(profile["email"]),
        "access_token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_expiry": creds.expiry.replace(tzinfo=UTC) if creds.expiry and creds.expiry.tzinfo is None else creds.expiry,
        "scopes": " ".join(creds.scopes or GMAIL_SCOPES),
    }


def build_credentials(*, access_token: str | None, refresh_token: str | None, token_expiry: datetime | None) -> Credentials:
    settings = get_settings()
    if not settings.google_client_id or not settings.google_client_secret:
        raise GmailConfigError("Google OAuth client credentials are missing")

    expiry_naive = token_expiry.astimezone(UTC).replace(tzinfo=None) if token_expiry else None
    creds = Credentials(
        token=access_token,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        scopes=GMAIL_SCOPES,
        expiry=expiry_naive,
    )
    if (not creds.valid or creds.expired) and creds.refresh_token:
        try:
            creds.refresh(GoogleAuthRequest())
        except RefreshError as exc:
            raise GmailTokenRevokedError("Gmail OAuth token has expired or been revoked") from exc
    if not creds.valid:
        raise GmailTokenRevokedError("Gmail OAuth credentials are invalid or missing refresh token")
    return creds


def is_eligible_cv_attachment(*, filename: str, mime_type: str | None) -> bool:
    lower_name = (filename or "").lower()
    if not lower_name.endswith(ALLOWED_ATTACHMENT_EXTENSIONS):
        return False
    if mime_type and mime_type not in ALLOWED_ATTACHMENT_MIMES and mime_type != "application/octet-stream":
        return False
    return True


def _extract_attachments(payload: dict[str, Any]) -> list[GmailAttachmentMeta]:
    found: list[GmailAttachmentMeta] = []

    def walk(part: dict[str, Any]) -> None:
        filename = part.get("filename") or ""
        mime_type = part.get("mimeType") or ""
        body = part.get("body") or {}
        attachment_id = body.get("attachmentId")
        if filename and attachment_id and is_eligible_cv_attachment(filename=filename, mime_type=mime_type):
            normalized_mime = (
                "application/pdf"
                if filename.lower().endswith(".pdf")
                else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            )
            found.append(
                GmailAttachmentMeta(
                    attachment_id=attachment_id,
                    filename=filename,
                    mime_type=normalized_mime,
                )
            )
        for child in part.get("parts") or []:
            walk(child)

    walk(payload)
    return found


def _header(headers: list[dict[str, str]], name: str) -> str | None:
    target = name.lower()
    for header in headers:
        if header.get("name", "").lower() == target:
            return header.get("value")
    return None


def list_messages_with_cv_attachments(
    creds: Credentials,
    *,
    max_results: int = 25,
) -> list[GmailMessageMeta]:
    """Fetch recent messages that contain at least one PDF/DOCX attachment."""
    try:
        search_query = get_settings().gmail_search_query
        service = build("gmail", "v1", credentials=creds, cache_discovery=False)
        response = (
            service.users()
            .messages()
            .list(userId="me", q=search_query, maxResults=max_results)
            .execute()
        )
        items = response.get("messages") or []
        results: list[GmailMessageMeta] = []
        for item in items:
            msg_id = item["id"]
            detail = (
                service.users()
                .messages()
                .get(userId="me", id=msg_id, format="full")
                .execute()
            )
            payload = detail.get("payload") or {}
            attachments = _extract_attachments(payload)
            if not attachments:
                continue
            headers = payload.get("headers") or []
            raw_date = _header(headers, "Date")
            received_at: datetime | None = None
            if raw_date:
                try:
                    received_at = parsedate_to_datetime(raw_date).astimezone(UTC)
                except Exception:
                    received_at = None
            results.append(
                GmailMessageMeta(
                    message_id=msg_id,
                    subject=_header(headers, "Subject"),
                    sender=_header(headers, "From"),
                    received_at=received_at,
                    attachments=attachments,
                )
            )
        return results
    except HttpError as exc:
        if getattr(exc.resp, "status", None) in (401, 403):
            raise GmailTokenRevokedError(f"Gmail API rejected credentials: {exc}") from exc
        raise


def download_attachment(
    creds: Credentials,
    *,
    message_id: str,
    attachment_id: str,
) -> bytes:
    service = build("gmail", "v1", credentials=creds, cache_discovery=False)
    attachment = (
        service.users()
        .messages()
        .attachments()
        .get(userId="me", messageId=message_id, id=attachment_id)
        .execute()
    )
    data = attachment.get("data") or ""
    return base64.urlsafe_b64decode(data.encode("utf-8"))
