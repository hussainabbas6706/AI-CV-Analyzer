from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class CvFileResponse(BaseModel):
    public_id: UUID
    original_filename: str
    mime_type: str
    size_bytes: int
    source: str
    created_at: datetime
    processing_status: str | None = None
    processing_error: str | None = None
    processing_started_at: datetime | None = None
    heartbeat_at: datetime | None = None

    model_config = {"from_attributes": True}


class SignedDownloadResponse(BaseModel):
    download_url: str


class DashboardCvItemResponse(BaseModel):
    cv_public_id: UUID
    original_filename: str
    mime_type: str
    size_bytes: int
    source: str
    created_at: datetime
    processing_status: str | None = None
    processing_error: str | None = None
    candidate_name: str | None = None
    match_score: float | None = None
    sender_email: str | None = None
    email_subject: str | None = None
    email_received_at: datetime | None = None
    gmail_message_id: str | None = None
