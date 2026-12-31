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
    processing_retry_queue: str
    processing_dead_letter_queue: str
    processing_retry_attempts: int
    processing_retry_delay_seconds: int
    processing_stale_timeout_seconds: int
    processing_recovery_interval_seconds: int
    groq_api_key: str | None
    groq_model: str
    jwt_secret: str
    jwt_expire_minutes: int
    auth_rate_limit: int
    auth_rate_window_seconds: int
    upload_rate_limit: int
    upload_rate_window_seconds: int
    groq_rate_limit: int
    groq_rate_window_seconds: int
    cors_origins: tuple[str, ...]
    b2_endpoint: str | None
    b2_bucket: str | None
    b2_access_key: str | None
    b2_secret_key: str | None
    cv_max_size_bytes: int
    google_client_id: str | None
    google_client_secret: str | None
    google_redirect_uri: str | None
    oauth_encryption_key: str | None
    gmail_poll_interval_minutes: int
    gmail_search_query: str


def get_settings() -> Settings:
    """Load settings without logging sensitive connection values."""
    return Settings(
        app_env=os.getenv("APP_ENV", "development"),
        database_url=_required("DATABASE_URL"),
        rabbitmq_url=_required("RABBITMQ_URL"),
        redis_url=_required("REDIS_URL"),
        processing_queue=os.getenv("PROCESSING_QUEUE", "cv.processing"),
        processing_retry_queue=os.getenv("PROCESSING_RETRY_QUEUE", "cv.processing.retry"),
        processing_dead_letter_queue=os.getenv(
            "PROCESSING_DEAD_LETTER_QUEUE",
            "cv.processing.dlq",
        ),
        processing_retry_attempts=int(os.getenv("PROCESSING_RETRY_ATTEMPTS", "3")),
        processing_retry_delay_seconds=int(
            os.getenv("PROCESSING_RETRY_DELAY_SECONDS", "5")
        ),
        processing_stale_timeout_seconds=int(
            os.getenv("PROCESSING_STALE_TIMEOUT_SECONDS", "300")
        ),
        processing_recovery_interval_seconds=int(
            os.getenv("PROCESSING_RECOVERY_INTERVAL_SECONDS", "30")
        ),
        groq_api_key=os.getenv("GROQ_API_KEY"),
        groq_model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
        jwt_secret=_required("JWT_SECRET"),
        jwt_expire_minutes=int(os.getenv("JWT_EXPIRE_MINUTES", "60")),
        auth_rate_limit=int(os.getenv("AUTH_RATE_LIMIT", "5")),
        auth_rate_window_seconds=int(os.getenv("AUTH_RATE_WINDOW_SECONDS", "60")),
        upload_rate_limit=int(os.getenv("UPLOAD_RATE_LIMIT", "10")),
        upload_rate_window_seconds=int(os.getenv("UPLOAD_RATE_WINDOW_SECONDS", "60")),
        groq_rate_limit=int(os.getenv("GROQ_RATE_LIMIT", "20")),
        groq_rate_window_seconds=int(os.getenv("GROQ_RATE_WINDOW_SECONDS", "60")),
        cors_origins=tuple(
            origin.strip()
            for origin in os.getenv(
                "CORS_ORIGINS",
                "http://127.0.0.1:5173,http://localhost:5173",
            ).split(",")
            if origin.strip()
        ),
        b2_endpoint=os.getenv("B2_ENDPOINT"),
        b2_bucket=os.getenv("B2_BUCKET"),
        b2_access_key=os.getenv("B2_ACCESS_KEY"),
        b2_secret_key=os.getenv("B2_SECRET_KEY"),
        cv_max_size_bytes=int(os.getenv("CV_MAX_SIZE_MB", "15")) * 1024 * 1024,
        google_client_id=os.getenv("GOOGLE_CLIENT_ID"),
        google_client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
        google_redirect_uri=os.getenv(
            "GOOGLE_REDIRECT_URI",
            "http://localhost:8000/api/v1/gmail/callback",
        ),
        oauth_encryption_key=os.getenv("OAUTH_ENCRYPTION_KEY"),
        gmail_poll_interval_minutes=int(os.getenv("GMAIL_POLL_INTERVAL_MINUTES", "5")),
        gmail_search_query=os.getenv(
            "GMAIL_SEARCH_QUERY",
            "has:attachment (resume OR cv OR application OR job OR hiring)",
        ),
    )
