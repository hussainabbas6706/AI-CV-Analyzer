from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.cvs import router as cvs_router
from app.api.v1.gmail import router as gmail_router
from app.api.v1.jobs import router as jobs_router


router = APIRouter(prefix="/api/v1")
router.include_router(auth_router)
router.include_router(jobs_router)
router.include_router(cvs_router)
router.include_router(gmail_router)


@router.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
