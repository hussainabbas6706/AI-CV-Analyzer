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

    model_config = {"from_attributes": True}


class SignedDownloadResponse(BaseModel):
    download_url: str
