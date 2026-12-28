from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI

from app.config import get_settings


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    logger.info("Starting API in %s environment", settings.app_env)
    yield


app = FastAPI(
    title="AI CV Analyzer API",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    """Return a lightweight service-health response."""
    return {"status": "ok"}
