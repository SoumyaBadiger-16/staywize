"""Create the first organization and owner from environment-provided credentials."""

import asyncio
import os
from uuid import uuid4

from sqlalchemy import select

from app.core.database import SessionFactory
from app.modules.auth.models import Organization, Role, User
from app.modules.auth.security import hash_password


async def main() -> None:
    owner_email = os.environ["BOOTSTRAP_OWNER_EMAIL"].strip().lower()
    owner_password = os.environ["BOOTSTRAP_OWNER_PASSWORD"]
    name = os.environ.get("BOOTSTRAP_ORGANIZATION_NAME", "Demo Organization")
    async with SessionFactory() as session:
        if await session.scalar(select(User.id).where(User.email == owner_email)):
            raise SystemExit("A user with the bootstrap owner email already exists")
        organization = Organization(id=uuid4(), name=name)
        session.add(organization)
        session.add(
            User(
                organization_id=organization.id,
                email=owner_email,
                full_name="Organization Owner",
                password_hash=hash_password(owner_password),
                role=Role.OWNER,
            )
        )
        for role, label in ((Role.MANAGER, "Manager"), (Role.TENANT, "Tenant")):
            email = os.environ.get(f"BOOTSTRAP_{role.value.upper()}_EMAIL", "").strip().lower()
            password = os.environ.get(f"BOOTSTRAP_{role.value.upper()}_PASSWORD", "")
            if email and password:
                if await session.scalar(select(User.id).where(User.email == email)):
                    raise SystemExit(f"A user with the bootstrap {role.value} email already exists")
                session.add(
                    User(
                        organization_id=organization.id,
                        email=email,
                        full_name=f"Demo {label}",
                        password_hash=hash_password(password),
                        role=role,
                    )
                )
        admin_email = os.environ.get("BOOTSTRAP_ADMIN_EMAIL", "").strip().lower()
        admin_password = os.environ.get("BOOTSTRAP_ADMIN_PASSWORD", "")
        if admin_email and admin_password:
            if await session.scalar(select(User.id).where(User.email == admin_email)):
                raise SystemExit("A user with the bootstrap admin email already exists")
            session.add(
                User(
                    organization_id=None,
                    email=admin_email,
                    full_name="Platform Admin",
                    password_hash=hash_password(admin_password),
                    role=Role.ADMIN,
                )
            )
        await session.commit()


if __name__ == "__main__":
    asyncio.run(main())
