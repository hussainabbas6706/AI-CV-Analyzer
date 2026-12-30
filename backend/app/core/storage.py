from functools import lru_cache

import boto3
from botocore.client import BaseClient

from app.config import get_settings


@lru_cache
def get_storage_client() -> BaseClient:
    settings = get_settings()
    if not all(
        (
            settings.b2_endpoint,
            settings.b2_bucket,
            settings.b2_access_key,
            settings.b2_secret_key,
        )
    ):
        raise RuntimeError("Backblaze B2 storage settings are missing")

    return boto3.client(
        "s3",
        endpoint_url=settings.b2_endpoint,
        aws_access_key_id=settings.b2_access_key,
        aws_secret_access_key=settings.b2_secret_key,
        region_name="ca-east-006",
    )
