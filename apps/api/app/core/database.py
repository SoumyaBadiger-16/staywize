from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

engine = create_async_engine(get_settings().database_url, pool_pre_ping=True)
SessionFactory = async_sessionmaker(engine, expire_on_commit=False)


async def set_tenant_context(
    session: AsyncSession, user_id: str, organization_id: str | None
) -> None:
    """Set transaction-local PostgreSQL RLS context after authenticating a signed token."""
    if session.bind is not None and session.bind.dialect.name == "postgresql":
        await session.execute(
            text("SELECT set_config('app.user_id', :user_id, true)"), {"user_id": user_id}
        )
        if organization_id is not None:
            await session.execute(
                text("SELECT set_config('app.organization_id', :org_id, true)"),
                {"org_id": organization_id},
            )


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with SessionFactory() as session:
        yield session
