from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.core import CriteriaRequirement, Job, JobCriteria


class JobRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, *, owner_id: int, title: str, description: str | None) -> Job:
        job = Job(owner_id=owner_id, title=title, description=description)
        self.session.add(job)
        await self.session.flush()
        return job

    async def list_for_owner(self, owner_id: int) -> list[Job]:
        result = await self.session.execute(
            select(Job)
            .where(Job.owner_id == owner_id)
            .options(selectinload(Job.criteria).selectinload(JobCriteria.requirements))
            .order_by(Job.created_at.desc())
        )
        return list(result.scalars().unique())

    async def get_for_owner(
        self,
        public_id,
        owner_id: int,
        *,
        include_criteria: bool = True,
    ) -> Job | None:
        statement = select(Job).where(
            Job.public_id == public_id,
            Job.owner_id == owner_id,
        )
        if include_criteria:
            statement = statement.options(
                selectinload(Job.criteria).selectinload(JobCriteria.requirements)
            )
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_by_id_for_owner(
        self,
        *,
        job_id: int,
        owner_id: int,
    ) -> Job | None:
        result = await self.session.execute(
            select(Job)
            .where(Job.id == job_id, Job.owner_id == owner_id)
            .options(
                selectinload(Job.criteria).selectinload(JobCriteria.requirements)
            )
        )
        return result.scalar_one_or_none()

    async def create_criteria(self, *, job_id: int, criteria: dict, requirements: list[dict]) -> JobCriteria:
        latest = await self.session.execute(
            select(JobCriteria.version)
            .where(JobCriteria.job_id == job_id)
            .order_by(JobCriteria.version.desc())
            .limit(1)
        )
        version = (latest.scalar_one_or_none() or 0) + 1

        await self.session.execute(
            text("UPDATE job_criteria SET is_active = false WHERE job_id = :job_id"),
            {"job_id": job_id},
        )

        job_criteria = JobCriteria(
            job_id=job_id,
            version=version,
            criteria=criteria,
            is_active=True,
        )
        self.session.add(job_criteria)
        await self.session.flush()

        for requirement in requirements:
            self.session.add(
                CriteriaRequirement(
                    criteria_id=job_criteria.id,
                    requirement_text=requirement["requirement_text"],
                    requirement_type=requirement["requirement_type"],
                    importance=requirement["importance"],
                )
            )
        await self.session.flush()
        return job_criteria

    async def delete(self, job: Job) -> None:
        await self.session.execute(
            text("DELETE FROM jobs WHERE id = :job_id"),
            {"job_id": job.id},
        )
