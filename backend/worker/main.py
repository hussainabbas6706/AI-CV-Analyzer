"""RabbitMQ worker bootstrap for asynchronous CV processing."""

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

import aio_pika
from aio_pika.abc import AbstractIncomingMessage

from app.config import get_settings
from app.core.cache import (
    CV_ANALYSIS_TTL_SECONDS,
    CV_TEXT_TTL_SECONDS,
    JOB_CRITERIA_TTL_SECONDS,
    acquire_lock,
    analysis_lock_key,
    create_redis_client,
    cv_analysis_key,
    cv_text_key,
    get_json,
    get_text,
    job_criteria_key,
    release_lock,
    set_json,
    set_text,
    sha256_bytes,
)
from app.core.cv_parser import parse_cv_bytes
from app.core.errors import AppError
from app.core.groq import analyze_cv
from app.core.rabbitmq import declare_processing_queues
from app.core.rate_limit import RateLimitUnavailableError, consume_fixed_window
from app.db.session import get_session_factory
from app.models.core import AnalysisResult, Resume
from app.repositories.cv_repository import CvRepository
from app.repositories.job_repository import JobRepository
from app.schemas.analysis import CandidateAnalysis
from app.services.storage_service import StorageService


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def get_or_parse_cv_text(*, content: bytes, mime_type: str) -> str:
    file_hash = sha256_bytes(content)
    key = cv_text_key(file_hash)
    cached = await get_text(key)
    if cached is not None:
        logger.info("Cache HIT for parsed CV text key=%s", key)
        return cached
    logger.info("Cache MISS for parsed CV text key=%s", key)
    text = parse_cv_bytes(content=content, mime_type=mime_type)
    await set_text(key, text, ttl_seconds=CV_TEXT_TTL_SECONDS)
    return text


async def check_groq_rate_limit() -> None:
    settings = get_settings()
    redis = create_redis_client()
    try:
        await consume_fixed_window(
            redis,
            key="rate_limit:groq:global",
            limit=settings.groq_rate_limit,
            window_seconds=settings.groq_rate_window_seconds,
        )
    except RateLimitUnavailableError:
        logger.warning("Redis unavailable for Groq rate limit; failing open")
    except AppError as exc:
        raise RuntimeError("Groq outbound rate limit exceeded; retry shortly") from exc
    finally:
        try:
            await redis.aclose()
        except Exception:
            pass


async def get_or_analyze_cv(
    *,
    file_hash: str,
    job_public_id: str,
    criteria_version: int,
    cv_text: str,
    criteria: dict[str, Any],
) -> CandidateAnalysis:
    key = cv_analysis_key(
        file_hash=file_hash,
        job_public_id=job_public_id,
        criteria_version=criteria_version,
    )
    cached = await get_json(key)
    if cached is not None:
        logger.info("Cache HIT for CV analysis key=%s", key)
        return CandidateAnalysis.model_validate(cached)

    lock_key = analysis_lock_key(
        file_hash=file_hash,
        job_public_id=job_public_id,
        criteria_version=criteria_version,
    )
    lock_token = await acquire_lock(lock_key)
    try:
        if lock_token is not None:
            # Re-check cache in case another worker populated it before we acquired the lock.
            cached = await get_json(key)
            if cached is not None:
                logger.info("Cache HIT after lock for CV analysis key=%s", key)
                return CandidateAnalysis.model_validate(cached)

        logger.info("Cache MISS for CV analysis key=%s", key)
        await check_groq_rate_limit()
        analysis = await analyze_cv(cv_text=cv_text, criteria=criteria)
        await set_json(
            key,
            analysis.model_dump(mode="json"),
            ttl_seconds=CV_ANALYSIS_TTL_SECONDS,
        )
        return analysis
    finally:
        if lock_token is not None:
            await release_lock(lock_key, lock_token)


async def process_cv_payload(payload: dict[str, Any]) -> None:
    cv_public_id = payload["cv_public_id"]
    owner_id = payload["owner_id"]
    session_factory = get_session_factory()

    async with session_factory() as session:
        repository = CvRepository(session)
        processing_job = await repository.get_processing_job_for_cv(
            cv_public_id=cv_public_id,
            owner_id=owner_id,
        )
        if processing_job is None or processing_job.cv_file is None:
            raise LookupError("CV record was not found")
        if processing_job.job_id is None:
            raise LookupError("CV processing job has no associated job")
        storage_key = processing_job.cv_file.storage_key
        mime_type = processing_job.cv_file.mime_type
        job = await JobRepository(session).get_by_id_for_owner(
            job_id=processing_job.job_id,
            owner_id=owner_id,
        )
        if job is None:
            raise LookupError("Job was not found")
        active_criteria = next(
            (criteria for criteria in job.criteria if criteria.is_active),
            None,
        )
        if active_criteria is None:
            raise LookupError("Job has no active criteria")
        job_public_id = str(job.public_id)
        criteria_version = active_criteria.version
        criteria_cache_key = job_criteria_key(
            job_public_id=job_public_id,
            criteria_version=criteria_version,
        )
        criteria = await get_json(criteria_cache_key)
        if criteria is None:
            logger.info("Cache MISS for job criteria key=%s", criteria_cache_key)
            criteria = {
                **active_criteria.criteria,
                "requirements": [
                    {
                        "requirement_text": requirement.requirement_text,
                        "requirement_type": requirement.requirement_type,
                        "importance": requirement.importance,
                    }
                    for requirement in active_criteria.requirements
                ],
            }
            await set_json(
                criteria_cache_key,
                criteria,
                ttl_seconds=JOB_CRITERIA_TTL_SECONDS,
            )
        else:
            logger.info("Cache HIT for job criteria key=%s", criteria_cache_key)

    content = StorageService().download_bytes(key=storage_key)
    file_hash = sha256_bytes(content)
    cv_text = await get_or_parse_cv_text(content=content, mime_type=mime_type)
    analysis = await get_or_analyze_cv(
        file_hash=file_hash,
        job_public_id=job_public_id,
        criteria_version=criteria_version,
        cv_text=cv_text,
        criteria=criteria,
    )

    async with session_factory() as session:
        repository = CvRepository(session)
        processing_job = await repository.get_processing_job_for_cv(
            cv_public_id=cv_public_id,
            owner_id=owner_id,
        )
        if processing_job is None or processing_job.cv_file is None:
            raise LookupError("CV record disappeared")
        existing_analysis = await repository.get_analysis_for_processing_job(
            processing_job_id=processing_job.id
        )
        if existing_analysis is not None:
            return

        resume = Resume(
            name=analysis.candidate_name,
            email=analysis.candidate_email,
            phone=analysis.candidate_phone,
            extracted_data=analysis.extracted_data,
        )
        session.add(resume)
        await session.flush()

        processing_job.cv_file.resume_id = resume.id
        session.add(
            AnalysisResult(
                processing_job_id=processing_job.id,
                resume_id=resume.id,
                job_id=processing_job.job_id,
                score=analysis.match_score,
                structured_output=analysis.model_dump(mode="json"),
                explanation=analysis.reasoning_summary,
            )
        )
        await session.commit()


async def recover_stale_jobs_periodically(
    *,
    stale_after_seconds: int,
    interval_seconds: int,
) -> None:
    session_factory = get_session_factory()
    while True:
        try:
            async with session_factory() as session:
                recovered = await CvRepository(session).recover_stale_processing_jobs(
                    stale_after_seconds=stale_after_seconds
                )
                await session.commit()
                if recovered:
                    logger.warning("Recovered %s stale processing jobs", recovered)
        except Exception:
            logger.exception("Periodic stale processing-job recovery failed")
        await asyncio.sleep(interval_seconds)


async def republish_for_retry(
    message: AbstractIncomingMessage,
    *,
    retry_queue_name: str,
    retry_count: int,
) -> None:
    await message.channel.default_exchange.publish(
        aio_pika.Message(
            body=message.body,
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            content_type="application/json",
            headers={"x-retry-count": retry_count},
        ),
        routing_key=retry_queue_name,
    )
    await message.ack()


async def handle_message(
    message: AbstractIncomingMessage,
    *,
    processor: Callable[[dict[str, Any]], Awaitable[None]] = process_cv_payload,
) -> None:
    processing_job = None
    payload: dict[str, Any] | None = None

    try:
        payload = json.loads(message.body)
        if not isinstance(payload, dict):
            raise ValueError("Queue payload must be a JSON object")

        cv_public_id = payload.get("cv_public_id")
        owner_id = payload.get("owner_id")
        if not cv_public_id or not isinstance(owner_id, int):
            raise ValueError("Queue payload is missing cv_public_id or owner_id")

        session_factory = get_session_factory()
        async with session_factory() as session:
            repository = CvRepository(session)
            processing_job = await repository.get_processing_job_for_cv(
                cv_public_id=cv_public_id,
                owner_id=owner_id,
            )
            if processing_job is None:
                raise LookupError("Processing job or CV was not found")
            if processing_job.status == "processed":
                await message.ack()
                return
            if processing_job.status == "processing":
                await message.nack(requeue=True)
                return
            if processing_job.status != "pending":
                raise LookupError(f"Processing job is already {processing_job.status}")

            claimed = await repository.claim_processing_job(
                processing_job_id=processing_job.id
            )
            if not claimed:
                await message.nack(requeue=True)
                return
            await session.commit()

            await repository.heartbeat_processing_job(
            processing_job_id=processing_job.id
            )
            await session.commit()

        await processor(payload)

        async with session_factory() as session:
            repository = CvRepository(session)
            processing_job = await repository.get_processing_job_for_cv(
                cv_public_id=cv_public_id,
                owner_id=owner_id,
            )
            if processing_job is None:
                raise LookupError("Processing job disappeared")
            await repository.mark_processed(processing_job=processing_job)
            await session.commit()

        await message.ack()
    except Exception as exc:
        retry_count = int((message.headers or {}).get("x-retry-count", 0))
        settings = get_settings()
        can_retry = payload is not None and processing_job is not None

        if can_retry and retry_count < settings.processing_retry_attempts:
            try:
                async with session_factory() as session:
                    repository = CvRepository(session)
                    processing_job = await repository.get_processing_job_for_cv(
                        cv_public_id=payload.get("cv_public_id"),
                        owner_id=payload.get("owner_id"),
                    )
                    if processing_job is not None:
                        await repository.mark_pending(
                            processing_job=processing_job,
                            error_message=str(exc),
                        )
                        await session.commit()
                await republish_for_retry(
                    message,
                    retry_queue_name=settings.processing_retry_queue,
                    retry_count=retry_count + 1,
                )
                return
            except Exception:
                logger.exception("Unable to publish retry")

        if payload is not None and processing_job is not None:
            try:
                async with session_factory() as session:
                    repository = CvRepository(session)
                    processing_job = await repository.get_processing_job_for_cv(
                        cv_public_id=payload.get("cv_public_id"),
                        owner_id=payload.get("owner_id"),
                    )
                    if processing_job is not None:
                        await repository.mark_failed(
                            processing_job=processing_job,
                            error_message=str(exc),
                        )
                        await session.commit()
            except Exception:
                logger.exception("Unable to mark processing job failed")

        logger.exception("CV processing failed")
        await message.nack(requeue=False)


async def run() -> None:
    """Consume CV-processing jobs."""
    settings = get_settings()
    connection = await aio_pika.connect_robust(settings.rabbitmq_url)

    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=1)
        await declare_processing_queues(
            channel,
            main_queue_name=settings.processing_queue,
            retry_queue_name=settings.processing_retry_queue,
            dead_letter_queue_name=settings.processing_dead_letter_queue,
            retry_delay_seconds=settings.processing_retry_delay_seconds,
        )
        session_factory = get_session_factory()
        async with session_factory() as session:
            recovered = await CvRepository(session).recover_stale_processing_jobs(
                stale_after_seconds=settings.processing_stale_timeout_seconds
            )
            await session.commit()
            if recovered:
                logger.warning("Recovered %s stale processing jobs", recovered)
        recovery_task = asyncio.create_task(
            recover_stale_jobs_periodically(
                stale_after_seconds=settings.processing_stale_timeout_seconds,
                interval_seconds=settings.processing_recovery_interval_seconds,
            )
        )
        queue = await channel.get_queue(settings.processing_queue)
        await queue.consume(handle_message)
        logger.info("Worker connected and waiting on queue '%s'", settings.processing_queue)
        try:
            await asyncio.Future()
        finally:
            recovery_task.cancel()


if __name__ == "__main__":
    asyncio.run(run())
