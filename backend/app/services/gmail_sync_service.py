"""Gmail CV ingestion pipeline (M11).

Reuses the exact same validation, Backblaze B2 upload, PostgreSQL record creation,
and RabbitMQ publishing path as manual CV uploads.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.cache import acquire_lock, release_lock
from app.core.file_validation import FileValidationError, validate_cv_file
from app.core.gmail_client import (
    GmailConfigError,
    GmailTokenRevokedError,
    build_credentials,
    download_attachment,
    list_messages_with_cv_attachments,
)
from app.core.rabbitmq import publish_json
from app.core.token_crypto import TokenCryptoError, decrypt_token, encrypt_token
from app.models.gmail import GmailAccount
from app.repositories.cv_repository import CvRepository
from app.repositories.gmail_repository import GmailRepository
from app.repositories.job_repository import JobRepository
from app.services.storage_service import StorageService

logger = logging.getLogger(__name__)

GMAIL_SYNC_LOCK_KEY = "lock:gmail:sync"
GMAIL_SYNC_LOCK_TTL_SECONDS = 240


async def _resolve_target_job_id(session: AsyncSession, account: GmailAccount) -> int | None:
    if account.default_job_id is not None:
        return account.default_job_id
    jobs = await JobRepository(session).list_for_owner(account.user_id)
    return jobs[0].id if jobs else None


async def sync_gmail_account(
    session: AsyncSession,
    *,
    account: GmailAccount,
    storage_service: StorageService | None = None,
) -> dict[str, int]:
    """Poll one active Gmail account and queue any new PDF/DOCX CV attachments."""
    gmail_repo = GmailRepository(session)
    cv_repo = CvRepository(session)
    settings = get_settings()
    stats = {"emails_checked": 0, "queued": 0, "skipped_duplicates": 0, "skipped_invalid": 0}

    target_job_id = await _resolve_target_job_id(session, account)
    if target_job_id is None:
        logger.info("Skipping Gmail sync for account=%s (no jobs exist for user_id=%s)", account.public_id, account.user_id)
        return stats

    if not account.encrypted_access_token and not account.encrypted_refresh_token:
        await gmail_repo.mark_status(account=account, status="revoked")
        await session.commit()
        return stats

    try:
        access_token = decrypt_token(account.encrypted_access_token) if account.encrypted_access_token else None
        refresh_token = decrypt_token(account.encrypted_refresh_token) if account.encrypted_refresh_token else None
        creds = await asyncio.to_thread(
            build_credentials,
            access_token=access_token,
            refresh_token=refresh_token,
            token_expiry=account.token_expiry,
        )
        if creds.token and creds.token != access_token:
            expiry = creds.expiry.replace(tzinfo=UTC) if creds.expiry and creds.expiry.tzinfo is None else creds.expiry
            await gmail_repo.update_tokens(
                account=account,
                encrypted_access_token=encrypt_token(creds.token),
                token_expiry=expiry,
            )
        messages = await asyncio.to_thread(list_messages_with_cv_attachments, creds)
    except GmailTokenRevokedError:
        logger.warning("Gmail OAuth token revoked/expired for account=%s", account.public_id)
        await gmail_repo.mark_status(account=account, status="revoked")
        await session.commit()
        return stats
    except (GmailConfigError, TokenCryptoError) as exc:
        logger.warning("Gmail sync skipped for account=%s: %s", account.public_id, exc)
        return stats

    storage = storage_service or StorageService()
    queue_payloads: list[dict[str, object]] = []

    for msg in messages:
        stats["emails_checked"] += 1
        email_record = await gmail_repo.get_or_create_email(
            gmail_account_id=account.id,
            gmail_message_id=msg.message_id,
            subject=msg.subject,
            sender=msg.sender,
            received_at=msg.received_at,
        )

        for attachment in msg.attachments:
            if await gmail_repo.attachment_exists(
                gmail_email_id=email_record.id,
                gmail_attachment_id=attachment.attachment_id,
            ):
                stats["skipped_duplicates"] += 1
                continue

            raw_bytes = await asyncio.to_thread(
                download_attachment,
                creds,
                message_id=msg.message_id,
                attachment_id=attachment.attachment_id,
            )

            try:
                extension, normalized_content_type = validate_cv_file(
                    filename=attachment.filename,
                    content_type=attachment.mime_type,
                    size=len(raw_bytes),
                )
            except FileValidationError:
                stats["skipped_invalid"] += 1
                await gmail_repo.create_attachment(
                    gmail_email_id=email_record.id,
                    gmail_attachment_id=attachment.attachment_id,
                    filename=attachment.filename,
                    mime_type=attachment.mime_type,
                    cv_file_id=None,
                    processing_status="skipped",
                )
                continue

            key = storage.cv_key(public_id=uuid4(), extension=extension)
            storage.upload_bytes(
                key=key,
                content=raw_bytes,
                content_type=normalized_content_type,
            )
            cv_file = await cv_repo.create(
                owner_id=account.user_id,
                storage_key=key,
                original_filename=attachment.filename,
                mime_type=normalized_content_type,
                size_bytes=len(raw_bytes),
                source="gmail",
            )
            await cv_repo.create_processing_job(cv_file_id=cv_file.id, job_id=target_job_id)
            await gmail_repo.create_attachment(
                gmail_email_id=email_record.id,
                gmail_attachment_id=attachment.attachment_id,
                filename=attachment.filename,
                mime_type=normalized_content_type,
                cv_file_id=cv_file.id,
                processing_status="pending",
            )
            queue_payloads.append(
                {
                    "cv_public_id": str(cv_file.public_id),
                    "owner_id": account.user_id,
                    "storage_key": key,
                    "source": "gmail",
                }
            )
            stats["queued"] += 1

    await session.commit()

    for payload in queue_payloads:
        await publish_json(queue_name=settings.processing_queue, payload=payload)

    return stats


async def sync_all_active_accounts(session_factory) -> dict[str, int]:
    """Run one overlap-protected sync pass over every active Gmail account."""
    lock_token = await acquire_lock(GMAIL_SYNC_LOCK_KEY, ttl_seconds=GMAIL_SYNC_LOCK_TTL_SECONDS)
    if lock_token is None:
        logger.info("Gmail sync already running or Redis lock unavailable; proceeding carefully")
    totals = {"accounts": 0, "emails_checked": 0, "queued": 0, "skipped_duplicates": 0, "skipped_invalid": 0}
    try:
        async with session_factory() as session:
            accounts = await GmailRepository(session).list_active_accounts()
            for account in accounts:
                totals["accounts"] += 1
                try:
                    result = await sync_gmail_account(session, account=account)
                    for key in ("emails_checked", "queued", "skipped_duplicates", "skipped_invalid"):
                        totals[key] += result[key]
                except Exception:
                    logger.exception("Gmail sync failed for account=%s", account.public_id)
                    await session.rollback()
        return totals
    finally:
        if lock_token is not None:
            await release_lock(GMAIL_SYNC_LOCK_KEY, lock_token)
