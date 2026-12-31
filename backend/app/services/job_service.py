from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import delete_key, job_criteria_key
from app.core.errors import AppError
from app.models.core import Job
from app.repositories.job_repository import JobRepository
from app.schemas.job import CriteriaInput, JobCreate, JobUpdate


class JobService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = JobRepository(session)

    async def create(self, *, owner_id: int, request: JobCreate) -> Job:
        job = await self.repository.create(
            owner_id=owner_id,
            title=request.title,
            description=request.description,
        )
        await self._create_criteria(job.id, request.criteria)
        return job

    async def list(self, *, owner_id: int) -> list[Job]:
        return await self.repository.list_for_owner(owner_id)

    async def get(self, *, public_id: UUID, owner_id: int) -> Job:
        job = await self.repository.get_for_owner(public_id, owner_id)
        if job is None:
            raise AppError(code="JOB_NOT_FOUND", detail="Job not found", status_code=404)
        return job

    async def update(self, *, public_id: UUID, owner_id: int, request: JobUpdate) -> Job:
        job = await self.repository.get_for_owner(public_id, owner_id, include_criteria=True)
        if job is None:
            raise AppError(code="JOB_NOT_FOUND", detail="Job not found", status_code=404)

        previous_version = self._active_criteria_version(job)
        if request.title is not None:
            job.title = request.title
        if request.description is not None:
            job.description = request.description
        if request.criteria is not None:
            await self._create_criteria(job.id, request.criteria)
        if previous_version is not None:
            await delete_key(
                job_criteria_key(job_public_id=str(public_id), criteria_version=previous_version)
            )
        return job

    async def delete(self, *, public_id: UUID, owner_id: int) -> None:
        job = await self.repository.get_for_owner(public_id, owner_id, include_criteria=True)
        if job is None:
            raise AppError(code="JOB_NOT_FOUND", detail="Job not found", status_code=404)
        previous_version = self._active_criteria_version(job)
        await self.repository.delete(job)
        if previous_version is not None:
            await delete_key(
                job_criteria_key(job_public_id=str(public_id), criteria_version=previous_version)
            )

    @staticmethod
    def _active_criteria_version(job: Job) -> int | None:
        active = next((criteria for criteria in job.criteria if criteria.is_active), None)
        return active.version if active is not None else None

    async def _create_criteria(self, job_id: int, criteria: CriteriaInput) -> None:
        await self.repository.create_criteria(
            job_id=job_id,
            criteria={
                "minimum_years_experience": criteria.minimum_years_experience,
                "required_skills": criteria.required_skills,
                "preferred_skills": criteria.preferred_skills,
                "education": criteria.education,
                "not_required": criteria.not_required,
            },
            requirements=[
                requirement.model_dump()
                for requirement in criteria.other_requirements
            ],
        )
