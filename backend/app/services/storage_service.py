from uuid import UUID

from app.config import get_settings
from app.core.storage import get_storage_client


class StorageService:
    def __init__(self) -> None:
        self.settings = get_settings()
        if not self.settings.b2_bucket:
            raise RuntimeError("Backblaze B2 bucket setting is missing")
        self.client = get_storage_client()

    def upload_bytes(
        self,
        *,
        key: str,
        content: bytes,
        content_type: str,
    ) -> str:
        self.client.put_object(
            Bucket=self.settings.b2_bucket,
            Key=key,
            Body=content,
            ContentType=content_type,
        )
        return key

    def generate_signed_url(self, *, key: str, expires_seconds: int = 3600) -> str:
        return self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.settings.b2_bucket, "Key": key},
            ExpiresIn=expires_seconds,
        )

    def download_bytes(self, *, key: str) -> bytes:
        response = self.client.get_object(
            Bucket=self.settings.b2_bucket,
            Key=key,
        )
        return response["Body"].read()

    def delete(self, *, key: str) -> None:
        self.client.delete_object(Bucket=self.settings.b2_bucket, Key=key)

    @staticmethod
    def cv_key(*, public_id: UUID, extension: str) -> str:
        return f"cv/{public_id}{extension}"
