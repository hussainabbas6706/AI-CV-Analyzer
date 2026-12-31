from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.core import AnalysisResult, CvFile, ProcessingJob, Resume
from app.models.gmail import GmailAttachment, GmailEmail


class CvRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        *,
        owner_id: int,
        storage_key: str,
        original_filename: str,
        mime_type: str,
        size_bytes: int,
        source: str,
    ) -> CvFile:
        cv_file = CvFile(
            owner_id=owner_id,
            storage_key=storage_key,
            original_filename=original_filename,
            mime_type=mime_type,
            size_bytes=size_bytes,
            source=source,
        )
        self.session.add(cv_file)
        await self.session.flush()
        return cv_file

    async def get_for_owner(self, *, public_id, owner_id: int) -> CvFile | None:
        result = await self.session.execute(
            select(CvFile).where(
                CvFile.public_id == public_id,
                CvFile.owner_id == owner_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_for_owner(self, *, owner_id: int) -> list[CvFile]:
        result = await self.session.execute(
            select(CvFile)
            .where(CvFile.owner_id == owner_id)
            .options(selectinload(CvFile.processing_jobs))
            .order_by(CvFile.created_at.desc())
        )
        return list(result.scalars().all())

    async def create_processing_job(
        self,
        *,
        cv_file_id: int,
        job_id: int | None = None,
    ) -> ProcessingJob:
        processing_job = ProcessingJob(
            cv_file_id=cv_file_id,
            job_id=job_id,
            status="pending",
        )
        self.session.add(processing_job)
        await self.session.flush()
        return processing_job

    async def get_processing_job_for_cv(
        self,
        *,
        cv_public_id,
        owner_id: int,
    ) -> ProcessingJob | None:
        result = await self.session.execute(
            select(ProcessingJob)
            .join(CvFile, ProcessingJob.cv_file_id == CvFile.id)
            .where(
                CvFile.public_id == cv_public_id,
                CvFile.owner_id == owner_id,
            )
            .options(selectinload(ProcessingJob.cv_file))
        )
        return result.scalar_one_or_none()

    async def get_analysis_for_owner(
        self,
        *,
        cv_public_id,
        owner_id: int,
    ) -> AnalysisResult | None:
        result = await self.session.execute(
            select(AnalysisResult)
            .join(
                ProcessingJob,
                AnalysisResult.processing_job_id == ProcessingJob.id,
            )
            .join(CvFile, ProcessingJob.cv_file_id == CvFile.id)
            .where(
                CvFile.public_id == cv_public_id,
                CvFile.owner_id == owner_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_analysis_for_processing_job(
        self,
        *,
        processing_job_id: int,
    ) -> AnalysisResult | None:
        result = await self.session.execute(
            select(AnalysisResult).where(
                AnalysisResult.processing_job_id == processing_job_id
            )
        )
        return result.scalar_one_or_none()

    async def list_rankings_for_job(
        self,
        *,
        job_id: int,
        owner_id: int,
    ) -> list[tuple[AnalysisResult, CvFile, Resume]]:
        result = await self.session.execute(
            select(AnalysisResult, CvFile, Resume)
            .join(ProcessingJob, AnalysisResult.processing_job_id == ProcessingJob.id)
            .join(CvFile, ProcessingJob.cv_file_id == CvFile.id)
            .join(Resume, AnalysisResult.resume_id == Resume.id)
            .where(
                AnalysisResult.job_id == job_id,
                CvFile.owner_id == owner_id,
            )
            .order_by(
                AnalysisResult.score.desc().nulls_last(),
                AnalysisResult.created_at.desc(),
            )
        )
        return list(result.all())

    async def list_dashboard_items_for_owner(
        self,
        *,
        owner_id: int,
    ) -> list[tuple[CvFile, ProcessingJob | None, AnalysisResult | None, Resume | None, GmailEmail | None]]:
        result = await self.session.execute(
            select(CvFile, ProcessingJob, AnalysisResult, Resume, GmailEmail)
            .outerjoin(ProcessingJob, ProcessingJob.cv_file_id == CvFile.id)
            .outerjoin(AnalysisResult, AnalysisResult.processing_job_id == ProcessingJob.id)
            .outerjoin(Resume, CvFile.resume_id == Resume.id)
            .outerjoin(GmailAttachment, GmailAttachment.cv_file_id == CvFile.id)
            .outerjoin(GmailEmail, GmailAttachment.gmail_email_id == GmailEmail.id)
            .where(CvFile.owner_id == owner_id)
            .order_by(CvFile.created_at.desc())
        )
        return list(result.all())

    async def mark_processing(self, *, processing_job: ProcessingJob) -> None:
        processing_job.status = "processing"
        processing_job.error_message = None
        await self.session.flush()

    async def claim_processing_job(
        self,
        *,
        processing_job_id: int,
    ) -> bool:
        result = await self.session.execute(
            update(ProcessingJob)
            .where(
                ProcessingJob.id == processing_job_id,
                ProcessingJob.status == "pending",
            )
            .values(
                status="processing",
                error_message=None,
                processing_started_at=datetime.now(UTC),
                heartbeat_at=datetime.now(UTC),
            )
        )
        return result.rowcount == 1

    async def heartbeat_processing_job(self, *, processing_job_id: int) -> bool:
        result = await self.session.execute(
            update(ProcessingJob)
            .where(
                ProcessingJob.id == processing_job_id,
                ProcessingJob.status == "processing",
            )
            .values(heartbeat_at=datetime.now(UTC))
        )
        return result.rowcount == 1

    async def recover_stale_processing_jobs(
        self,
        *,
        stale_after_seconds: int,
    ) -> int:
        cutoff = datetime.now(UTC) - timedelta(seconds=stale_after_seconds)
        result = await self.session.execute(
            update(ProcessingJob)
            .where(
                ProcessingJob.status == "processing",
                ProcessingJob.heartbeat_at.is_not(None),
                ProcessingJob.heartbeat_at < cutoff,
            )
            .values(
                status="pending",
                processing_started_at=None,
                heartbeat_at=None,
                error_message="Recovered stale processing job",
            )
        )
        return result.rowcount

    async def mark_processed(self, *, processing_job: ProcessingJob) -> None:
        processing_job.status = "processed"
        await self.session.flush()

    async def mark_failed(
        self,
        *,
        processing_job: ProcessingJob,
        error_message: str,
    ) -> None:
        processing_job.status = "failed"
        processing_job.error_message = error_message[:2000]
        await self.session.flush()

    async def retry_processing_job(
        self,
        *,
        cv_public_id,
        owner_id: int,
    ) -> ProcessingJob | None:
        processing_job = await self.get_processing_job_for_cv(
            cv_public_id=cv_public_id,
            owner_id=owner_id,
        )
        if processing_job is None or processing_job.status != "failed":
            return None
        processing_job.status = "pending"
        processing_job.error_message = None
        processing_job.processing_started_at = None
        processing_job.heartbeat_at = None
        await self.session.flush()
        return processing_job

    async def delete(self, *, cv_file: CvFile) -> None:
        await self.session.delete(cv_file)
        await self.session.flush()

    async def mark_pending(
        self,
        *,
        processing_job: ProcessingJob,
        error_message: str,
    ) -> None:
        processing_job.status = "pending"
        processing_job.attempt_count += 1
        processing_job.error_message = error_message[:2000]
        await self.session.flush()
