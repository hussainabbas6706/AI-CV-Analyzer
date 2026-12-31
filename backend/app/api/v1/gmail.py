import asyncio
import secrets
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.database import get_db_session
from app.core.cache import delete_key, get_json, set_json
from app.core.errors import AppError
from app.core.gmail_client import (
    GmailConfigError,
    build_authorization_url,
    exchange_code_for_tokens,
)
from app.core.token_crypto import TokenCryptoError, encrypt_token
from app.models.core import User
from app.repositories.gmail_repository import GmailRepository
from app.repositories.job_repository import JobRepository
from app.services.gmail_sync_service import sync_gmail_account

router = APIRouter(prefix="/gmail", tags=["gmail"])

OAUTH_STATE_TTL_SECONDS = 600


class GmailConnectResponse(BaseModel):
    authorization_url: str


class GmailAccountResponse(BaseModel):
    public_id: str
    email_address: str
    status: str
    default_job_id: int | None = None
    default_job_public_id: str | None = None
    created_at: str


class GmailDefaultJobRequest(BaseModel):
    job_public_id: UUID


def _state_key(state: str) -> str:
    return f"oauth:gmail:state:{state}"


@router.get("/connect", response_model=GmailConnectResponse)
async def connect_gmail(
    user: User = Depends(get_current_user),
) -> GmailConnectResponse:
    state = secrets.token_urlsafe(32)
    try:
        authorization_url, code_verifier = build_authorization_url(state=state)
    except GmailConfigError as exc:
        raise AppError(code="GMAIL_NOT_CONFIGURED", detail=str(exc), status_code=503) from exc

    stored = await set_json(
        _state_key(state),
        {"user_id": user.id, "code_verifier": code_verifier},
        ttl_seconds=OAUTH_STATE_TTL_SECONDS,
    )
    if not stored:
        raise AppError(
            code="OAUTH_STATE_UNAVAILABLE",
            detail="Unable to store OAuth CSRF state; ensure Redis is available",
            status_code=503,
        )
    return GmailConnectResponse(authorization_url=authorization_url)


@router.get("/callback")
async def gmail_callback(
    code: str = Query(...),
    state: str = Query(...),
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, str]:
    key = _state_key(state)
    state_payload = await get_json(key)
    await delete_key(key)
    if not state_payload or "user_id" not in state_payload:
        raise AppError(code="INVALID_OAUTH_STATE", detail="Invalid or expired OAuth state", status_code=400)

    try:
        tokens = await asyncio.to_thread(
            exchange_code_for_tokens,
            code=code,
            code_verifier=state_payload.get("code_verifier"),
        )
        encrypted_access = encrypt_token(tokens["access_token"]) if tokens.get("access_token") else None
        encrypted_refresh = encrypt_token(tokens["refresh_token"]) if tokens.get("refresh_token") else None
    except (GmailConfigError, TokenCryptoError) as exc:
        raise AppError(code="GMAIL_NOT_CONFIGURED", detail=str(exc), status_code=503) from exc

    account = await GmailRepository(session).upsert_account(
        user_id=int(state_payload["user_id"]),
        google_account_id=tokens["google_account_id"],
        email_address=tokens["email_address"],
        encrypted_access_token=encrypted_access,
        encrypted_refresh_token=encrypted_refresh,
        token_expiry=tokens["token_expiry"],
        scopes=tokens["scopes"],
    )
    await session.commit()
    return {
        "status": "connected",
        "email_address": account.email_address,
        "account_public_id": str(account.public_id),
    }


@router.get("/accounts", response_model=list[GmailAccountResponse])
async def list_gmail_accounts(
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> list[GmailAccountResponse]:
    accounts = await GmailRepository(session).list_for_user(user_id=user.id)
    jobs = await JobRepository(session).list_for_owner(user.id)
    job_id_to_public = {job.id: str(job.public_id) for job in jobs}
    return [
        GmailAccountResponse(
            public_id=str(account.public_id),
            email_address=account.email_address,
            status=account.status,
            default_job_id=account.default_job_id,
            default_job_public_id=job_id_to_public.get(account.default_job_id) if account.default_job_id else None,
            created_at=account.created_at.isoformat(),
        )
        for account in accounts
    ]


@router.patch("/accounts/{public_id}/default-job", response_model=GmailAccountResponse)
async def set_default_job(
    public_id: UUID,
    body: GmailDefaultJobRequest,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> GmailAccountResponse:
    account = await GmailRepository(session).get_for_user(public_id=public_id, user_id=user.id)
    if account is None:
        raise AppError(code="GMAIL_ACCOUNT_NOT_FOUND", detail="Gmail account not found", status_code=404)
    job = await JobRepository(session).get_for_owner(body.job_public_id, user.id, include_criteria=False)
    if job is None:
        raise AppError(code="JOB_NOT_FOUND", detail="Job not found", status_code=404)
    account.default_job_id = job.id
    await session.commit()
    return GmailAccountResponse(
        public_id=str(account.public_id),
        email_address=account.email_address,
        status=account.status,
        default_job_id=account.default_job_id,
        default_job_public_id=str(job.public_id),
        created_at=account.created_at.isoformat(),
    )


@router.post("/accounts/{public_id}/sync")
async def trigger_sync(
    public_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> dict[str, int]:
    account = await GmailRepository(session).get_for_user(public_id=public_id, user_id=user.id)
    if account is None:
        raise AppError(code="GMAIL_ACCOUNT_NOT_FOUND", detail="Gmail account not found", status_code=404)
    return await sync_gmail_account(session, account=account)


@router.delete("/accounts/{public_id}", status_code=204)
async def disconnect_gmail(
    public_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> Response:
    repo = GmailRepository(session)
    account = await repo.get_for_user(public_id=public_id, user_id=user.id)
    if account is None:
        raise AppError(code="GMAIL_ACCOUNT_NOT_FOUND", detail="Gmail account not found", status_code=404)
    await repo.delete_account(account=account)
    await session.commit()
    return Response(status_code=204)
