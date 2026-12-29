from uuid import UUID

import jwt
from fastapi import Depends, Header

from app.core.errors import AppError
from app.core.security import decode_access_token
from app.api.dependencies.database import get_db_session
from app.models.core import User
from app.repositories.user_repository import UserRepository
from sqlalchemy.ext.asyncio import AsyncSession


async def get_current_user(
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_db_session),
) -> User:
    if authorization is None or not authorization.lower().startswith("bearer "):
        raise AppError(code="AUTH_REQUIRED", detail="Bearer authentication required", status_code=401)

    token = authorization[7:].strip()
    try:
        public_id: UUID = decode_access_token(token)
    except (jwt.InvalidTokenError, ValueError):
        raise AppError(code="INVALID_TOKEN", detail="Invalid or expired token", status_code=401)

    user = await UserRepository(session).get_by_public_id(public_id)
    if user is None or not user.is_active:
        raise AppError(code="USER_NOT_FOUND", detail="User is unavailable", status_code=401)
    return user
