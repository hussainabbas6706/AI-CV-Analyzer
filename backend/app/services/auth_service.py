from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = UserRepository(session)

    async def register(self, request: RegisterRequest):
        existing = await self.repository.get_by_email(str(request.email))
        if existing is not None:
            raise AppError(code="EMAIL_ALREADY_EXISTS", detail="Email is already registered", status_code=409)

        user = await self.repository.create(
            email=str(request.email),
            display_name=request.display_name,
            password_hash=hash_password(request.password),
        )
        return user

    async def login(self, request: LoginRequest):
        user = await self.repository.get_by_email(str(request.email))
        if user is None or not user.is_active or user.password_hash is None:
            raise AppError(code="INVALID_CREDENTIALS", detail="Invalid email or password", status_code=401)
        if not verify_password(request.password, user.password_hash):
            raise AppError(code="INVALID_CREDENTIALS", detail="Invalid email or password", status_code=401)
        return create_access_token(user_public_id=user.public_id)
