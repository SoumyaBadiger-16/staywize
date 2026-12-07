from fastapi import APIRouter, Depends

from app.modules.auth.dependencies import current_user, require_roles
from app.modules.auth.models import Role, User

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/me")
async def my_dashboard(user: User = Depends(current_user)) -> dict[str, str | None]:
    return {
        "role": user.role.value if isinstance(user.role, Role) else str(user.role),
        "name": user.full_name,
        "email": user.email,
        "organization_id": str(user.organization_id) if user.organization_id else None,
        "message": f"Welcome, {user.full_name}",
    }


@router.get("/owner/summary")
async def owner_summary(
    user: User = Depends(require_roles(Role.OWNER, Role.ADMIN)),
) -> dict[str, str]:
    return {"organization_id": str(user.organization_id or "platform"), "status": "ready"}
