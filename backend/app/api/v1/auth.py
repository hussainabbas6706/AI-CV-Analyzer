from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.database import get_db_session
from app.api.dependencies.rate_limit import enforce_auth_rate_limit
from app.models.core import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.services.auth_service import AuthService


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
async def register(request: RegisterRequest, session: AsyncSession = Depends(get_db_session)) -> User:
    user = await AuthService(session).register(request)
    await session.commit()
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
async def login(request: LoginRequest, session: AsyncSession = Depends(get_db_session)) -> TokenResponse:
    token = await AuthService(session).login(request)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserResponse)
async def me(user: User = Depends(get_current_user)) -> User:
    return user
