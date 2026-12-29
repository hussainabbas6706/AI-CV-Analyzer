from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.database import get_db_session
from app.models.core import Job, User
from app.schemas.job import JobCreate, JobResponse, JobUpdate
from app.services.job_service import JobService


router = APIRouter(prefix="/jobs", tags=["jobs"])


def _response(job: Job) -> JobResponse:
    active = next((criteria for criteria in job.criteria if criteria.is_active), None)
    criteria_response = None
    if active is not None:
        criteria_response = {
            "public_id": active.public_id,
            "version": active.version,
            "criteria": active.criteria,
            "is_active": active.is_active,
            "requirements": [
                {
                    "public_id": requirement.public_id,
                    "requirement_text": requirement.requirement_text,
                    "requirement_type": requirement.requirement_type,
                    "importance": requirement.importance,
                }
                for requirement in active.requirements
            ],
        }

    return JobResponse(
        public_id=job.public_id,
        title=job.title,
        description=job.description,
        status=job.status,
        created_at=job.created_at,
        updated_at=job.updated_at,
        criteria=criteria_response,
    )


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    request: JobCreate,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> JobResponse:
    service = JobService(session)
    job = await service.create(owner_id=user.id, request=request)
    await session.commit()
    job = await service.get(public_id=job.public_id, owner_id=user.id)
    return _response(job)


@router.get("", response_model=list[JobResponse])
async def list_jobs(
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> list[JobResponse]:
    jobs = await JobService(session).list(owner_id=user.id)
    return [_response(job) for job in jobs]


@router.get("/{public_id}", response_model=JobResponse)
async def get_job(
    public_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> JobResponse:
    job = await JobService(session).get(public_id=public_id, owner_id=user.id)
    return _response(job)


@router.patch("/{public_id}", response_model=JobResponse)
async def update_job(
    public_id: UUID,
    request: JobUpdate,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> JobResponse:
    job = await JobService(session).update(public_id=public_id, owner_id=user.id, request=request)
    await session.commit()
    job = await JobService(session).get(public_id=public_id, owner_id=user.id)
    return _response(job)


@router.delete("/{public_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(
    public_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> None:
    await JobService(session).delete(public_id=public_id, owner_id=user.id)
    await session.commit()
