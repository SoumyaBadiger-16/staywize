from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import User


async def list_users_for_organization(session: AsyncSession, organization_id: UUID) -> list[User]:
    """The required organization filter belongs in the repository, not the caller."""
    result = await session.scalars(select(User).where(User.organization_id == organization_id))
    return list(result.all())
