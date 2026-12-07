from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import set_tenant_context
from app.modules.auth.audit import record_auth_event
from app.modules.auth.models import Organization, RefreshSession, Role, User
from app.modules.auth.repository import get_refresh_session, get_user_by_email, get_user_by_id
from app.modules.auth.schemas import TokenResponse
from app.modules.auth.security import create_token, decode_token, hash_password, verify_password


async def register(
    session: AsyncSession, full_name: str, organization_name: str, email: str, password: str
) -> None:
    normalized_email = email.lower()
    if await get_user_by_email(session, normalized_email) is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    organization = Organization(name=organization_name.strip())
    session.add(organization)
    await session.flush()
    new_user = User(
        id=uuid4(),
        organization_id=organization.id,
        email=normalized_email,
        full_name=full_name.strip(),
        password_hash=hash_password(password),
        role=Role.OWNER,
        is_active=True,
    )
    await set_tenant_context(session, str(new_user.id), str(organization.id))
    session.add(new_user)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=409, detail="An account with this email already exists"
        ) from None


def _new_tokens(user: User) -> tuple[TokenResponse, str, datetime]:
    settings = get_settings()
    access, _, _ = create_token(user, "access", timedelta(minutes=settings.access_token_minutes))
    refresh, jti, expires_at = create_token(
        user, "refresh", timedelta(days=settings.refresh_token_days)
    )
    return TokenResponse(access_token=access, refresh_token=refresh), jti, expires_at


async def login(
    session: AsyncSession, email: str, password: str, ip: str | None = None
) -> TokenResponse:
    user = await get_user_by_email(session, email.lower())
    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    await set_tenant_context(
        session,
        str(user.id),
        str(user.organization_id) if user.organization_id else None,
    )
    response, jti, expires_at = _new_tokens(user)
    session.add(
        RefreshSession(
            user_id=user.id,
            organization_id=user.organization_id,
            token_jti=jti,
            expires_at=expires_at,
        )
    )
    record_auth_event(
        session,
        organization_id=user.organization_id,
        actor_id=user.id,
        action="auth.login",
        ip=ip,
    )
    await session.commit()
    return response


async def refresh(session: AsyncSession, token: str, ip: str | None = None) -> TokenResponse:
    try:
        payload = decode_token(token, "refresh")
        jti, subject = str(payload["jti"]), str(payload["sub"])
    except (jwt.InvalidTokenError, KeyError):
        raise HTTPException(status_code=401, detail="Invalid refresh token") from None
    try:
        user_id = UUID(subject)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid refresh token") from None
    organization_id = str(payload["org"]) if payload.get("org") is not None else None
    await set_tenant_context(session, subject, organization_id)
    org_uuid = UUID(organization_id) if organization_id else None
    stored = await get_refresh_session(session, jti, user_id, org_uuid)
    user = await get_user_by_id(session, user_id)
    now = datetime.now(UTC)
    expires_at = stored.expires_at if stored is not None else now
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if (
        stored is None
        or stored.revoked_at is not None
        or expires_at <= now
        or user is None
        or not user.is_active
    ):
        raise HTTPException(status_code=401, detail="Refresh token has expired or been revoked")
    if organization_id != (str(user.organization_id) if user.organization_id else None):
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    stored.revoked_at = now
    response, new_jti, expires_at = _new_tokens(user)
    session.add(
        RefreshSession(
            user_id=user.id,
            organization_id=user.organization_id,
            token_jti=new_jti,
            expires_at=expires_at,
        )
    )
    record_auth_event(
        session,
        organization_id=user.organization_id,
        actor_id=user.id,
        action="auth.refresh",
        ip=ip,
    )
    await session.commit()
    return response


async def logout(session: AsyncSession, token: str, ip: str | None = None) -> None:
    try:
        payload = decode_token(token, "refresh")
        jti = str(payload["jti"])
        user_id = UUID(str(payload["sub"]))
        organization_id = str(payload["org"]) if payload.get("org") is not None else None
    except (jwt.InvalidTokenError, KeyError):
        return
    except ValueError:
        return
    await set_tenant_context(session, str(user_id), organization_id)
    org_uuid = UUID(organization_id) if organization_id else None
    stored = await get_refresh_session(session, jti, user_id, org_uuid)
    if stored is not None and stored.revoked_at is None:
        stored.revoked_at = datetime.now(UTC)
        record_auth_event(
            session,
            organization_id=stored.organization_id,
            actor_id=stored.user_id,
            action="auth.logout",
            ip=ip,
        )
        await session.commit()
