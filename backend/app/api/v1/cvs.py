from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.database import get_db_session
from app.core.errors import AppError
from app.core.file_validation import FileValidationError, validate_cv_file
from app.models.core import User
from app.repositories.cv_repository import CvRepository
from app.schemas.cv import CvFileResponse, SignedDownloadResponse
from app.services.storage_service import StorageService


router = APIRouter(prefix="/cvs", tags=["cvs"])


@router.get("", response_model=list[CvFileResponse])
async def list_cvs(
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> list[CvFileResponse]:
    return [
        CvFileResponse.model_validate(cv_file)
        for cv_file in await CvRepository(session).list_for_owner(owner_id=user.id)
    ]


@router.post("/upload", response_model=list[CvFileResponse])
async def upload_cvs(
    files: list[UploadFile] = File(...),
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> list[CvFileResponse]:
    if not files:
        raise AppError(code="NO_CV_FILES", detail="At least one CV file is required", status_code=400)

    try:
        storage = StorageService()
    except RuntimeError as exc:
        raise AppError(code="STORAGE_UNAVAILABLE", detail=str(exc), status_code=503) from exc

    repository = CvRepository(session)
    uploaded: list[CvFileResponse] = []

    for file in files:
        content = await file.read()
        try:
            extension, content_type = validate_cv_file(
                file.filename or "",
                file.content_type or "",
                len(content),
            )
        except FileValidationError as exc:
            raise AppError(code="INVALID_CV_FILE", detail=str(exc), status_code=400) from exc

        public_id = uuid4()
        storage_key = StorageService.cv_key(public_id=public_id, extension=extension)
        try:
            storage.upload_bytes(
                key=storage_key,
                content=content,
                content_type=content_type,
            )
        except Exception as exc:
            raise AppError(code="STORAGE_UPLOAD_FAILED", detail="Failed to upload CV", status_code=503) from exc

        cv_file = await repository.create(
            owner_id=user.id,
            storage_key=storage_key,
            original_filename=file.filename or "cv",
            mime_type=content_type,
            size_bytes=len(content),
            source="manual",
        )
        uploaded.append(CvFileResponse.model_validate(cv_file))

    await session.commit()
    return uploaded


@router.get("/{public_id}/download", response_model=SignedDownloadResponse)
async def download_cv(
    public_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> SignedDownloadResponse:
    cv_file = await CvRepository(session).get_for_owner(public_id=public_id, owner_id=user.id)
    if cv_file is None:
        raise AppError(code="CV_NOT_FOUND", detail="CV file not found", status_code=404)

    try:
        storage = StorageService()
        url = storage.generate_signed_url(key=cv_file.storage_key)
    except RuntimeError as exc:
        raise AppError(code="STORAGE_UNAVAILABLE", detail=str(exc), status_code=503) from exc
    except Exception as exc:
        raise AppError(code="STORAGE_DOWNLOAD_FAILED", detail="Failed to create download URL", status_code=503) from exc

    return SignedDownloadResponse(download_url=url)
