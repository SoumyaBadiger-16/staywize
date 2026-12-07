from collections.abc import Callable, Coroutine
from typing import Any
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session, set_tenant_context
from app.modules.auth.models import Role, User
from app.modules.auth.repository import get_user_by_id
from app.modules.auth.security import decode_token

bearer = HTTPBearer(auto_error=False)


async def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    session: AsyncSession = Depends(get_session),
) -> User:
    unauthorized = HTTPException(status_code=401, detail="Valid access token required")
    if credentials is None:
        raise unauthorized
    try:
        payload = decode_token(credentials.credentials, "access")
        user_id = UUID(str(payload["sub"]))
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise unauthorized from None
    token_organization_id = str(payload["org"]) if payload.get("org") is not None else None
    await set_tenant_context(session, str(user_id), token_organization_id)
    user = await get_user_by_id(session, user_id)
    if user is None or not user.is_active:
        raise unauthorized
    current_organization_id = str(user.organization_id) if user.organization_id else None
    if current_organization_id != token_organization_id:
        raise unauthorized
    return user


def require_roles(*roles: Role) -> Callable[..., Coroutine[Any, Any, User]]:
    async def role_guard(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions"
            )
        return user

    return role_guard
