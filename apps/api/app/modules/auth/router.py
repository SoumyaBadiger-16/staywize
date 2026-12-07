from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.modules.auth.dependencies import current_user
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    LoginRequest,
    RefreshRequest,
    RegistrationRequest,
    TokenResponse,
    UserResponse,
)
from app.modules.auth.service import login, logout, refresh, register

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login_route(
    data: LoginRequest, request: Request, session: AsyncSession = Depends(get_session)
) -> TokenResponse:
    return await login(
        session,
        str(data.email),
        data.password,
        request.client.host if request.client else None,
    )


@router.post("/register", status_code=201)
async def register_route(
    data: RegistrationRequest, session: AsyncSession = Depends(get_session)
) -> dict[str, str]:
    await register(session, data.full_name, data.organization_name, str(data.email), data.password)
    return {"message": "Registration complete. Sign in with your email and password."}


@router.post("/refresh", response_model=TokenResponse)
async def refresh_route(
    data: RefreshRequest, request: Request, session: AsyncSession = Depends(get_session)
) -> TokenResponse:
    return await refresh(
        session, data.refresh_token, request.client.host if request.client else None
    )


@router.post("/logout", status_code=204)
async def logout_route(
    data: RefreshRequest, request: Request, session: AsyncSession = Depends(get_session)
) -> None:
    await logout(session, data.refresh_token, request.client.host if request.client else None)


@router.get("/me", response_model=UserResponse)
async def me(user: User = Depends(current_user)) -> User:
    return user
