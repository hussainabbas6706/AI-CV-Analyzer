"""Runtime configuration read from environment variables."""

from dataclasses import dataclass
import os


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Required environment variable is missing: {name}")
    return value


@dataclass(frozen=True)
class Settings:
    app_env: str
    database_url: str
    rabbitmq_url: str
    redis_url: str
    processing_queue: str


def get_settings() -> Settings:
    """Load settings without logging sensitive connection values."""
    return Settings(
        app_env=os.getenv("APP_ENV", "development"),
        database_url=_required("DATABASE_URL"),
        rabbitmq_url=_required("RABBITMQ_URL"),
        redis_url=_required("REDIS_URL"),
        processing_queue=os.getenv("PROCESSING_QUEUE", "cv.processing"),
    )
