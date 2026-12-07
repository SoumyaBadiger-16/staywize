from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import AuditLog


def record_auth_event(
    session: AsyncSession,
    *,
    organization_id: UUID | None,
    actor_id: UUID,
    action: str,
    ip: str | None,
) -> None:
    session.add(
        AuditLog(
            organization_id=organization_id,
            actor_id=actor_id,
            action=action,
            entity="user",
            entity_id=str(actor_id),
            diff={},
            ip=ip,
        )
    )
