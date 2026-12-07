from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import RefreshSession, User


async def get_user_by_email(session: AsyncSession, email: str) -> User | None:
    if session.bind is not None and session.bind.dialect.name == "postgresql":
        await session.execute(
            text("SELECT set_config('app.login_email', :email, true)"), {"email": email.lower()}
        )
    return await session.scalar(select(User).where(User.email == email.lower()))


async def get_user_by_id(session: AsyncSession, user_id: UUID) -> User | None:
    return await session.get(User, user_id)


async def get_refresh_session(
    session: AsyncSession,
    token_jti: str,
    user_id: UUID,
    organization_id: UUID | None,
) -> RefreshSession | None:
    statement = select(RefreshSession).where(
        RefreshSession.token_jti == token_jti,
        RefreshSession.user_id == user_id,
    )
    if organization_id is None:
        statement = statement.where(RefreshSession.organization_id.is_(None))
    else:
        statement = statement.where(RefreshSession.organization_id == organization_id)
    return await session.scalar(statement)
