import logging
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.database import get_db_session
from app.api.dependencies.rate_limit import enforce_upload_rate_limit
from app.config import get_settings
from app.core.errors import AppError
from app.core.file_validation import FileValidationError, validate_cv_file
from app.core.rabbitmq import publish_json
from app.models.core import User
from app.repositories.cv_repository import CvRepository
from app.repositories.job_repository import JobRepository
from app.schemas.analysis import AnalysisResponse
from app.schemas.cv import CvFileResponse, DashboardCvItemResponse, SignedDownloadResponse
from app.services.storage_service import StorageService

logger = logging.getLogger(__name__)


router = APIRouter(prefix="/cvs", tags=["cvs"])


def cv_response(cv_file, processing_job=None) -> CvFileResponse:
    processing_job = processing_job or (
        max(cv_file.processing_jobs, key=lambda item: item.id)
        if getattr(cv_file, "processing_jobs", None)
        else None
    )
    return CvFileResponse(
        public_id=cv_file.public_id,
        original_filename=cv_file.original_filename,
        mime_type=cv_file.mime_type,
        size_bytes=cv_file.size_bytes,
        source=cv_file.source,
        created_at=cv_file.created_at,
        processing_status=processing_job.status if processing_job else None,
        processing_error=processing_job.error_message if processing_job else None,
        processing_started_at=processing_job.processing_started_at if processing_job else None,
        heartbeat_at=processing_job.heartbeat_at if processing_job else None,
    )


@router.get("", response_model=list[CvFileResponse])
async def list_cvs(
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> list[CvFileResponse]:
    return [
        cv_response(cv_file)
        for cv_file in await CvRepository(session).list_for_owner(owner_id=user.id)
    ]


@router.get("/dashboard", response_model=list[DashboardCvItemResponse])
async def list_cv_dashboard(
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> list[DashboardCvItemResponse]:
    rows = await CvRepository(session).list_dashboard_items_for_owner(owner_id=user.id)
    items: list[DashboardCvItemResponse] = []
    for cv_file, processing_job, analysis, resume, gmail_email in rows:
        items.append(
            DashboardCvItemResponse(
                cv_public_id=cv_file.public_id,
                original_filename=cv_file.original_filename,
                mime_type=cv_file.mime_type,
                size_bytes=cv_file.size_bytes,
                source=cv_file.source,
                created_at=cv_file.created_at,
                processing_status=processing_job.status if processing_job is not None else None,
                processing_error=processing_job.error_message if processing_job is not None else None,
                candidate_name=resume.name if resume is not None else None,
                match_score=float(analysis.score) if analysis is not None and analysis.score is not None else None,
                sender_email=gmail_email.sender if gmail_email is not None else None,
                email_subject=gmail_email.subject if gmail_email is not None else None,
                email_received_at=gmail_email.received_at if gmail_email is not None else None,
                gmail_message_id=gmail_email.gmail_message_id if gmail_email is not None else None,
            )
        )
    return items


@router.post("/upload", response_model=list[CvFileResponse])
async def upload_cvs(
    files: list[UploadFile] = File(...),
    job_id: UUID = Form(...),
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
    _: None = Depends(enforce_upload_rate_limit),
) -> list[CvFileResponse]:
    if not files:
        raise AppError(code="NO_CV_FILES", detail="At least one CV file is required", status_code=400)

    try:
        storage = StorageService()
    except RuntimeError as exc:
        raise AppError(code="STORAGE_UNAVAILABLE", detail=str(exc), status_code=503) from exc

    repository = CvRepository(session)
    job = await JobRepository(session).get_for_owner(
        public_id=job_id,
        owner_id=user.id,
    )
    if job is None:
        raise AppError(code="JOB_NOT_FOUND", detail="Job not found", status_code=404)

    uploaded: list[CvFileResponse] = []
    queue_payloads: list[dict[str, object]] = []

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
        processing_job = await repository.create_processing_job(
            cv_file_id=cv_file.id,
            job_id=job.id,
        )
        uploaded.append(cv_response(cv_file, processing_job))
        queue_payloads.append(
            {
                "cv_public_id": str(cv_file.public_id),
                "owner_id": user.id,
                "storage_key": cv_file.storage_key,
                "source": cv_file.source,
                "job_id": str(job_id),
            }
        )

    await session.commit()

    try:
        settings_queue = get_settings().processing_queue
        for payload in queue_payloads:
            await publish_json(queue_name=settings_queue, payload=payload)
    except Exception as exc:
        raise AppError(
            code="CV_QUEUE_PUBLISH_FAILED",
            detail="CV files were stored, but processing could not be queued",
            status_code=503,
        ) from exc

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


@router.get("/{public_id}/analysis", response_model=AnalysisResponse)
async def get_cv_analysis(
    public_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> AnalysisResponse:
    analysis = await CvRepository(session).get_analysis_for_owner(
        cv_public_id=public_id,
        owner_id=user.id,
    )
    if analysis is None:
        raise AppError(code="CV_ANALYSIS_NOT_FOUND", detail="CV analysis not found", status_code=404)
    return AnalysisResponse(
        public_id=str(analysis.public_id),
        score=float(analysis.score) if analysis.score is not None else None,
        structured_output=analysis.structured_output,
        explanation=analysis.explanation,
    )


@router.delete("/{public_id}", status_code=204)
async def delete_cv(
    public_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> Response:
    repository = CvRepository(session)
    cv_file = await repository.get_for_owner(public_id=public_id, owner_id=user.id)
    if cv_file is None:
        raise AppError(code="CV_NOT_FOUND", detail="CV file not found", status_code=404)

    storage_key = cv_file.storage_key
    await repository.delete(cv_file=cv_file)
    await session.commit()

    try:
        StorageService().delete(key=storage_key)
    except Exception:
        logger.warning("Failed to delete CV object '%s' from storage", storage_key, exc_info=True)

    return Response(status_code=204)


@router.post("/{public_id}/retry", response_model=CvFileResponse)
async def retry_cv(
    public_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> CvFileResponse:
    repository = CvRepository(session)
    cv_file = await repository.get_for_owner(public_id=public_id, owner_id=user.id)
    if cv_file is None:
        raise AppError(code="CV_NOT_FOUND", detail="CV file not found", status_code=404)

    processing_job = await repository.retry_processing_job(
        cv_public_id=public_id,
        owner_id=user.id,
    )
    if processing_job is None:
        raise AppError(
            code="CV_NOT_RETRYABLE",
            detail="Only failed CV processing jobs can be retried",
            status_code=409,
        )

    await session.commit()
    try:
        await publish_json(
            queue_name=get_settings().processing_queue,
            payload={
                "cv_public_id": str(cv_file.public_id),
                "owner_id": user.id,
                "storage_key": cv_file.storage_key,
                "source": cv_file.source,
            },
        )
    except Exception as exc:
        raise AppError(
            code="CV_QUEUE_PUBLISH_FAILED",
            detail="CV was reset, but processing could not be queued",
            status_code=503,
        ) from exc

    return cv_response(cv_file, processing_job)
