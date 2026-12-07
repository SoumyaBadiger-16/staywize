from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.modules.auth.models import Base, Organization, Role, User
from app.modules.auth.org_repository import list_users_for_organization
from app.modules.auth.security import hash_password


@pytest.mark.asyncio
async def test_registration_can_sign_in_with_same_email_and_password(client) -> None:
    credentials = {"email": "new-owner@example.com", "password": "correct horse battery staple"}
    registered = await client.post(
        "/api/v1/auth/register",
        json={
            **credentials,
            "full_name": "New Owner",
            "organization_name": "New Property",
        },
    )
    assert registered.status_code == 201

    signed_in = await client.post("/api/v1/auth/login", json=credentials)
    assert signed_in.status_code == 200
    assert signed_in.json()["access_token"]

    duplicate = await client.post(
        "/api/v1/auth/register",
        json={
            **credentials,
            "full_name": "New Owner",
            "organization_name": "New Property",
        },
    )
    assert duplicate.status_code == 409


@pytest.mark.asyncio
async def test_health_checks_database_readiness(client) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


@pytest.mark.asyncio
async def test_property_resident_billing_complaint_and_checkout_flow(client) -> None:
    credentials = {
        "email": "property-owner@example.com",
        "password": "correct horse battery staple",
    }
    registered = await client.post(
        "/api/v1/auth/register",
        json={
            **credentials,
            "full_name": "Property Owner",
            "organization_name": "Integration Property",
        },
    )
    assert registered.status_code == 201
    login = await client.post("/api/v1/auth/login", json=credentials)
    assert login.status_code == 200
    owner_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    property_response = await client.post(
        "/api/v1/property/properties",
        headers=owner_headers,
        json={"name": "Integration House", "address": "Test address"},
    )
    assert property_response.status_code == 201
    property_id = property_response.json()["id"]
    room_response = await client.post(
        "/api/v1/property/rooms",
        headers=owner_headers,
        json={"property_id": property_id, "label": "101", "sharing": 2, "monthly_rent": 9000},
    )
    assert room_response.status_code == 201
    assert room_response.json()["beds_created"] == 2

    initial_overview = await client.get("/api/v1/property/overview", headers=owner_headers)
    beds = initial_overview.json()["rooms"][0]["beds"]
    assert len(beds) == 2
    assert all(bed["status"] == "available" for bed in beds)
    resident_email = "integration-resident@example.com"
    onboarding = await client.post(
        "/api/v1/property/tenants",
        headers=owner_headers,
        json={
            "property_id": property_id,
            "bed_id": beds[0]["id"],
            "full_name": "Integration Resident",
            "email": resident_email,
            "phone": "1234567890",
            "move_in": "2026-01-01",
        },
    )
    assert onboarding.status_code == 201
    tenant_id = onboarding.json()["id"]

    first_invoice = await client.post(
        "/api/v1/property/invoices/generate",
        headers=owner_headers,
        json={"period": "2026-01", "due_date": "2026-01-05"},
    )
    duplicate_invoice = await client.post(
        "/api/v1/property/invoices/generate",
        headers=owner_headers,
        json={"period": "2026-01", "due_date": "2026-01-05"},
    )
    assert first_invoice.status_code == duplicate_invoice.status_code == 201
    assert first_invoice.json()["created"] == 1
    assert duplicate_invoice.json()["created"] == 0
    assert duplicate_invoice.json()["skipped_existing"] == 1

    complaint = await client.post(
        "/api/v1/property/complaints",
        headers=owner_headers,
        json={
            "tenant_id": tenant_id,
            "title": "Water issue",
            "description": "No water in bathroom",
        },
    )
    assert complaint.status_code == 201
    complaint_id = complaint.json()["id"]
    update = await client.patch(
        f"/api/v1/property/complaints/{complaint_id}?status=in_progress",
        headers=owner_headers,
    )
    assert update.status_code == 200
    assert update.json()["status"] == "in_progress"

    owner = await client.get("/api/v1/dashboard/me", headers=owner_headers)
    factory = client._transport.app.state.test_session_factory
    async with factory() as session:
        session.add(
            User(
                organization_id=UUID(owner.json()["organization_id"]),
                email=resident_email,
                full_name="Integration Resident",
                password_hash=hash_password("correct horse battery staple"),
                role=Role.TENANT,
            )
        )
        await session.commit()
    tenant_login = await client.post(
        "/api/v1/auth/login",
        json={"email": resident_email, "password": "correct horse battery staple"},
    )
    tenant_headers = {"Authorization": f"Bearer {tenant_login.json()['access_token']}"}
    tenant_overview = await client.get("/api/v1/property/overview", headers=tenant_headers)
    assert tenant_overview.status_code == 200
    assert [item["id"] for item in tenant_overview.json()["tenants"]] == [tenant_id]
    assert len(tenant_overview.json()["invoices"]) == 1
    assert tenant_overview.json()["complaints"][0]["status"] == "in_progress"
    denied = await client.patch(
        f"/api/v1/property/complaints/{complaint_id}?status=closed",
        headers=tenant_headers,
    )
    assert denied.status_code == 403

    checkout = await client.post(
        f"/api/v1/property/tenants/{tenant_id}/checkout", headers=owner_headers
    )
    assert checkout.status_code == 200
    final_overview = await client.get("/api/v1/property/overview", headers=owner_headers)
    assert final_overview.json()["rooms"][0]["beds"][0]["status"] == "available"


@pytest.mark.asyncio
async def test_repository_never_returns_users_from_another_organization() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    organization_a, organization_b = uuid4(), uuid4()
    async with factory() as session:
        session.add_all(
            [Organization(id=organization_a, name="A"), Organization(id=organization_b, name="B")]
        )
        session.add_all(
            [
                User(
                    organization_id=organization_a,
                    email="a@example.com",
                    full_name="A",
                    password_hash=hash_password("correct horse battery staple"),
                    role=Role.TENANT,
                ),
                User(
                    organization_id=organization_b,
                    email="b@example.com",
                    full_name="B",
                    password_hash=hash_password("correct horse battery staple"),
                    role=Role.TENANT,
                ),
            ]
        )
        await session.commit()
        result = await list_users_for_organization(session, organization_a)
        assert [user.email for user in result] == ["a@example.com"]
    await engine.dispose()


@pytest.mark.asyncio
async def test_login_refresh_rotation_and_role_dashboard(client) -> None:
    from app.modules.auth.models import Organization

    factory = client._transport.app.state.test_session_factory
    async with factory() as session:
        organization = Organization(name="Owner Organization")
        session.add(organization)
        session.add(
            User(
                organization_id=organization.id,
                email="owner@example.com",
                full_name="Owner",
                password_hash=hash_password("correct horse battery staple"),
                role=Role.OWNER,
            )
        )
        await session.commit()

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "correct horse battery staple"},
    )
    assert response.status_code == 200
    tokens = response.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    identity = await client.get("/api/v1/auth/me", headers=headers)
    assert identity.status_code == 200
    assert identity.json()["email"] == "owner@example.com"
    dashboard = await client.get("/api/v1/dashboard/me", headers=headers)
    assert dashboard.status_code == 200
    assert dashboard.json()["role"] == "owner"
    owner_summary = await client.get("/api/v1/dashboard/owner/summary", headers=headers)
    assert owner_summary.status_code == 200

    rotated = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert rotated.status_code == 200
    rejected = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert rejected.status_code == 401
    logged_out = await client.post(
        "/api/v1/auth/logout", json={"refresh_token": rotated.json()["refresh_token"]}
    )
    assert logged_out.status_code == 204
    revoked = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": rotated.json()["refresh_token"]}
    )
    assert revoked.status_code == 401


@pytest.mark.asyncio
async def test_dashboard_requires_authentication(client) -> None:
    response = await client.get("/api/v1/dashboard/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


@pytest.mark.asyncio
async def test_owner_endpoint_rejects_tenant_role(client) -> None:
    factory = client._transport.app.state.test_session_factory
    async with factory() as session:
        organization = Organization(name="Tenant Organization")
        session.add(organization)
        session.add(
            User(
                organization_id=organization.id,
                email="tenant@example.com",
                full_name="Tenant",
                password_hash=hash_password("correct horse battery staple"),
                role=Role.TENANT,
            )
        )
        await session.commit()
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "tenant@example.com", "password": "correct horse battery staple"},
    )
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    denied = await client.get("/api/v1/dashboard/owner/summary", headers=headers)
    assert denied.status_code == 403


@pytest.mark.asyncio
async def test_all_roles_can_sign_in_and_login_is_audited(client) -> None:
    from sqlalchemy import select

    from app.modules.auth.models import AuditLog

    factory = client._transport.app.state.test_session_factory
    async with factory() as session:
        organization = Organization(id=uuid4(), name="Roles Organization")
        session.add(organization)
        for role in (Role.TENANT, Role.MANAGER, Role.OWNER):
            session.add(
                User(
                    organization_id=organization.id,
                    email=f"{role.value}@example.com",
                    full_name=role.value.title(),
                    password_hash=hash_password("correct horse battery staple"),
                    role=role,
                )
            )
        session.add(
            User(
                organization_id=None,
                email="admin@example.com",
                full_name="Platform Admin",
                password_hash=hash_password("correct horse battery staple"),
                role=Role.ADMIN,
            )
        )
        await session.commit()

    for role in (Role.TENANT, Role.MANAGER, Role.OWNER, Role.ADMIN):
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": f"{role.value}@example.com", "password": "correct horse battery staple"},
        )
        assert response.status_code == 200
        headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
        dashboard = await client.get("/api/v1/dashboard/me", headers=headers)
        assert dashboard.status_code == 200
        assert dashboard.json()["role"] == role.value
        if role == Role.TENANT:
            denied = await client.post(
                "/api/v1/property/properties",
                headers=headers,
                json={"name": "Blocked Property", "address": ""},
            )
            assert denied.status_code == 403
        elif role == Role.MANAGER:
            created = await client.post(
                "/api/v1/property/properties",
                headers=headers,
                json={"name": "Manager Property", "address": ""},
            )
            assert created.status_code == 201
        elif role == Role.OWNER:
            summary = await client.get("/api/v1/dashboard/owner/summary", headers=headers)
            assert summary.status_code == 200
        else:
            summary = await client.get("/api/v1/dashboard/owner/summary", headers=headers)
            assert summary.status_code == 200

    async with factory() as session:
        logs = await session.scalars(select(AuditLog).where(AuditLog.action == "auth.login"))
        assert len(list(logs.all())) == 4
