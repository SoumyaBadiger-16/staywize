from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.modules.auth.dependencies import current_user, require_roles
from app.modules.auth.models import Role, User
from app.modules.property.models import Bed, Complaint, Invoice, Property, Room, Tenant

router = APIRouter(prefix="/property", tags=["property"])
staff = Depends(require_roles(Role.MANAGER, Role.OWNER, Role.ADMIN))


class PropertyIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    address: str = Field(default="", max_length=300)


class RoomIn(BaseModel):
    property_id: UUID
    label: str = Field(min_length=1, max_length=40)
    floor: str = Field(default="Ground floor", max_length=40)
    sharing: int = Field(ge=1, le=12)
    monthly_rent: int = Field(gt=0, description="Monthly rent in INR")


class TenantIn(BaseModel):
    property_id: UUID
    bed_id: UUID
    full_name: str = Field(min_length=2, max_length=160)
    email: str = Field(min_length=3, max_length=320)
    phone: str = Field(default="", max_length=32)
    move_in: date


class InvoiceIn(BaseModel):
    period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    due_date: date


class ComplaintIn(BaseModel):
    tenant_id: UUID
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=3, max_length=2000)
    category: str = Field(default="general", max_length=40)


async def scoped_property(session: AsyncSession, property_id: UUID, org_id: UUID) -> Property:
    result = await session.scalar(
        select(Property).where(Property.id == property_id, Property.organization_id == org_id)
    )
    if result is None:
        raise HTTPException(404, "Property not found")
    return result


@router.get("/overview")
async def overview(
    user: User = Depends(current_user), session: AsyncSession = Depends(get_session)
) -> dict[str, object]:
    if user.organization_id is None:
        return {"properties": [], "rooms": [], "tenants": [], "invoices": [], "complaints": []}
    properties = (
        await session.scalars(
            select(Property).where(Property.organization_id == user.organization_id)
        )
    ).all()
    rooms = (
        await session.scalars(
            select(Room).where(Room.organization_id == user.organization_id).order_by(Room.label)
        )
    ).all()
    beds = (
        await session.scalars(select(Bed).where(Bed.organization_id == user.organization_id))
    ).all()
    tenant_query = select(Tenant).where(
        Tenant.organization_id == user.organization_id, Tenant.status == "active"
    )
    if user.role == Role.TENANT:
        tenant_query = tenant_query.where(Tenant.email == user.email.lower())
    tenants = (await session.scalars(tenant_query.order_by(Tenant.full_name))).all()
    tenant_ids = [t.id for t in tenants]
    invoices = (
        (
            await session.scalars(
                select(Invoice)
                .where(
                    Invoice.organization_id == user.organization_id,
                    Invoice.tenant_id.in_(tenant_ids),
                )
                .order_by(Invoice.due_date.desc())
                .limit(30)
            )
        ).all()
        if tenant_ids
        else []
    )
    complaints = (
        (
            await session.scalars(
                select(Complaint)
                .where(
                    Complaint.organization_id == user.organization_id,
                    Complaint.tenant_id.in_(tenant_ids),
                )
                .order_by(Complaint.created_at.desc())
                .limit(30)
            )
        ).all()
        if tenant_ids
        else []
    )
    if user.role == Role.TENANT:
        property_ids = {t.property_id for t in tenants}
        properties = [p for p in properties if p.id in property_ids]
        own_bed_ids = {t.bed_id for t in tenants}
        own_room_ids = {b.room_id for b in beds if b.id in own_bed_ids}
        rooms = [r for r in rooms if r.id in own_room_ids]
        room_ids = {r.id for r in rooms}
        beds = [b for b in beds if b.room_id in room_ids and b.id in own_bed_ids]
    bed_room = {b.id: b.room_id for b in beds}
    room_map = {r.id: r for r in rooms}
    tenant_rows: list[dict[str, object]] = []
    for tenant in tenants:
        room_id = bed_room.get(tenant.bed_id)
        room = room_map.get(room_id) if room_id is not None else None
        tenant_rows.append(
            {
                "id": str(tenant.id),
                "property_id": str(tenant.property_id),
                "bed_id": str(tenant.bed_id),
                "full_name": tenant.full_name,
                "email": tenant.email,
                "phone": tenant.phone,
                "move_in": tenant.move_in.isoformat(),
                "monthly_rent": tenant.monthly_rent_paise // 100,
                "room": room.label if room is not None else "",
            }
        )
    return {
        "properties": [{"id": str(p.id), "name": p.name, "address": p.address} for p in properties],
        "rooms": [
            {
                "id": str(r.id),
                "property_id": str(r.property_id),
                "label": r.label,
                "floor": r.floor,
                "sharing": r.sharing,
                "monthly_rent": r.rent_paise // 100,
                "beds": [
                    {"id": str(b.id), "label": b.label, "status": b.status}
                    for b in beds
                    if b.room_id == r.id
                ],
            }
            for r in rooms
        ],
        "tenants": tenant_rows,
        "invoices": [
            {
                "id": str(i.id),
                "tenant_id": str(i.tenant_id),
                "period": i.period,
                "rent": i.rent_paise // 100,
                "status": i.status,
                "due_date": i.due_date.isoformat(),
                "tenant": next((t.full_name for t in tenants if t.id == i.tenant_id), "Resident"),
            }
            for i in invoices
        ],
        "complaints": [
            {
                "id": str(c.id),
                "tenant_id": str(c.tenant_id),
                "title": c.title,
                "description": c.description,
                "category": c.category,
                "status": c.status,
                "tenant": next((t.full_name for t in tenants if t.id == c.tenant_id), "Resident"),
            }
            for c in complaints
        ],
    }


@router.post("/properties", status_code=201)
async def create_property(
    payload: PropertyIn, user: User = staff, session: AsyncSession = Depends(get_session)
) -> dict[str, str]:
    if user.organization_id is None:
        raise HTTPException(400, "Admin must select an organization before creating a property")
    item = Property(
        organization_id=user.organization_id, name=payload.name, address=payload.address
    )
    session.add(item)
    await session.commit()
    return {"id": str(item.id), "name": item.name}


@router.post("/rooms", status_code=201)
async def create_room(
    payload: RoomIn, user: User = staff, session: AsyncSession = Depends(get_session)
) -> dict[str, int | str]:
    if user.organization_id is None:
        raise HTTPException(400, "An organization is required")
    await scoped_property(session, payload.property_id, user.organization_id)
    room = Room(
        property_id=payload.property_id,
        organization_id=user.organization_id,
        label=payload.label,
        floor=payload.floor,
        sharing=payload.sharing,
        rent_paise=payload.monthly_rent * 100,
    )
    session.add(room)
    await session.flush()
    session.add_all(
        [
            Bed(room_id=room.id, organization_id=user.organization_id, label=f"Bed {n + 1}")
            for n in range(payload.sharing)
        ]
    )
    await session.commit()
    return {"id": str(room.id), "beds_created": payload.sharing}


@router.post("/tenants", status_code=201)
async def onboard_tenant(
    payload: TenantIn, user: User = staff, session: AsyncSession = Depends(get_session)
) -> dict[str, str]:
    if user.organization_id is None:
        raise HTTPException(400, "An organization is required")
    await scoped_property(session, payload.property_id, user.organization_id)
    bed = await session.scalar(
        select(Bed).where(Bed.id == payload.bed_id, Bed.organization_id == user.organization_id)
    )
    if bed is None or bed.status != "available":
        raise HTTPException(409, "That bed is no longer available")
    room = await session.scalar(
        select(Room).where(Room.id == bed.room_id, Room.property_id == payload.property_id)
    )
    if room is None:
        raise HTTPException(400, "Bed does not belong to this property")
    allocated = await session.scalar(
        update(Bed)
        .where(Bed.id == bed.id, Bed.status == "available")
        .values(status="occupied")
        .returning(Bed.id)
    )
    if allocated is None:
        await session.rollback()
        raise HTTPException(409, "That bed was just allocated to another resident")
    tenant = Tenant(
        organization_id=user.organization_id,
        property_id=payload.property_id,
        bed_id=bed.id,
        full_name=payload.full_name,
        email=payload.email.lower(),
        phone=payload.phone,
        move_in=payload.move_in,
        monthly_rent_paise=room.rent_paise,
    )
    session.add(tenant)
    await session.commit()
    return {"id": str(tenant.id), "status": tenant.status}


@router.post("/tenants/{tenant_id}/checkout")
async def checkout_tenant(
    tenant_id: UUID, user: User = staff, session: AsyncSession = Depends(get_session)
) -> dict[str, str]:
    tenant = await session.scalar(
        select(Tenant).where(
            Tenant.id == tenant_id,
            Tenant.organization_id == user.organization_id,
            Tenant.status == "active",
        )
    )
    if tenant is None:
        raise HTTPException(404, "Active resident not found")
    bed = await session.scalar(
        select(Bed).where(Bed.id == tenant.bed_id, Bed.organization_id == user.organization_id)
    )
    tenant.status = "exited"
    if bed is not None:
        bed.status = "available"
    await session.commit()
    return {"id": str(tenant.id), "status": tenant.status}


@router.post("/invoices/generate", status_code=201)
async def generate_invoices(
    payload: InvoiceIn, user: User = staff, session: AsyncSession = Depends(get_session)
) -> dict[str, int]:
    if user.organization_id is None:
        raise HTTPException(400, "An organization is required")
    tenants = (
        await session.scalars(
            select(Tenant).where(
                Tenant.organization_id == user.organization_id, Tenant.status == "active"
            )
        )
    ).all()
    existing = set(
        (
            await session.scalars(
                select(Invoice.tenant_id).where(
                    Invoice.organization_id == user.organization_id,
                    Invoice.period == payload.period,
                )
            )
        ).all()
    )
    created = [
        Invoice(
            organization_id=user.organization_id,
            tenant_id=t.id,
            period=payload.period,
            rent_paise=t.monthly_rent_paise,
            due_date=payload.due_date,
        )
        for t in tenants
        if t.id not in existing
    ]
    session.add_all(created)
    await session.commit()
    return {"created": len(created), "skipped_existing": len(existing)}


@router.post("/complaints", status_code=201)
async def create_complaint(
    payload: ComplaintIn,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    if user.organization_id is None:
        raise HTTPException(400, "An organization is required")
    tenant = await session.scalar(
        select(Tenant).where(
            Tenant.id == payload.tenant_id,
            Tenant.organization_id == user.organization_id,
            Tenant.status == "active",
        )
    )
    if tenant is None:
        raise HTTPException(404, "Active tenant not found")
    if user.role == Role.TENANT and tenant.email.lower() != user.email.lower():
        raise HTTPException(403, "You can only raise a complaint for your own account")
    complaint = Complaint(
        organization_id=user.organization_id,
        property_id=tenant.property_id,
        tenant_id=tenant.id,
        title=payload.title,
        description=payload.description,
        category=payload.category,
    )
    session.add(complaint)
    await session.commit()
    return {"id": str(complaint.id), "status": complaint.status}


@router.patch("/complaints/{complaint_id}")
async def update_complaint(
    complaint_id: UUID,
    status: str,
    user: User = staff,
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    if status not in {"open", "in_progress", "resolved", "closed"}:
        raise HTTPException(422, "Unsupported complaint status")
    item = await session.scalar(
        select(Complaint).where(
            Complaint.id == complaint_id, Complaint.organization_id == user.organization_id
        )
    )
    if item is None:
        raise HTTPException(404, "Complaint not found")
    item.status = status
    await session.commit()
    return {"id": str(item.id), "status": item.status}
