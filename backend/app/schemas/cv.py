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
