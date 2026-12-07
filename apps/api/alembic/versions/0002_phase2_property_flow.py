"""Phase 2 property, room, tenant, billing, and complaint tables."""

import sqlalchemy as sa

from alembic import op

revision = "0002_phase2_property_flow"
down_revision = "0001_phase1_identity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "properties",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "organization_id",
            sa.Uuid(),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("address", sa.String(300), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_properties_organization_id", "properties", ["organization_id"])
    op.create_table(
        "rooms",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "property_id",
            sa.Uuid(),
            sa.ForeignKey("properties.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("label", sa.String(40), nullable=False),
        sa.Column("floor", sa.String(40), nullable=False),
        sa.Column("sharing", sa.Integer(), nullable=False),
        sa.Column("rent_paise", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_rooms_property_id", "rooms", ["property_id"])
    op.create_index("ix_rooms_organization_id", "rooms", ["organization_id"])
    op.create_table(
        "beds",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "room_id", sa.Uuid(), sa.ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("label", sa.String(40), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
    )
    op.create_index("ix_beds_room_id", "beds", ["room_id"])
    op.create_index("ix_beds_organization_id", "beds", ["organization_id"])
    op.create_table(
        "tenants",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("property_id", sa.Uuid(), sa.ForeignKey("properties.id"), nullable=False),
        sa.Column("bed_id", sa.Uuid(), sa.ForeignKey("beds.id"), nullable=False),
        sa.Column("full_name", sa.String(160), nullable=False),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("phone", sa.String(32), nullable=False),
        sa.Column("move_in", sa.Date(), nullable=False),
        sa.Column("monthly_rent_paise", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    for name, table in (
        ("ix_tenants_organization_id", "tenants"),
        ("ix_tenants_property_id", "tenants"),
        ("ix_tenants_bed_id", "tenants"),
    ):
        op.create_index(name, table, [name.removeprefix("ix_tenants_")])
    op.create_table(
        "invoices",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("period", sa.String(7), nullable=False),
        sa.Column("rent_paise", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("tenant_id", "period", name="uq_invoice_tenant_period"),
    )
    op.create_index("ix_invoices_organization_id", "invoices", ["organization_id"])
    op.create_index("ix_invoices_tenant_id", "invoices", ["tenant_id"])
    op.create_table(
        "complaints",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("property_id", sa.Uuid(), sa.ForeignKey("properties.id"), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("description", sa.String(2000), nullable=False),
        sa.Column("category", sa.String(40), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    for name in ("organization_id", "property_id", "tenant_id"):
        op.create_index(f"ix_complaints_{name}", "complaints", [name])


def downgrade() -> None:
    for name in (
        "ix_complaints_tenant_id",
        "ix_complaints_property_id",
        "ix_complaints_organization_id",
    ):
        op.drop_index(name, table_name="complaints")
    op.drop_table("complaints")
    op.drop_index("ix_invoices_tenant_id", table_name="invoices")
    op.drop_index("ix_invoices_organization_id", table_name="invoices")
    op.drop_table("invoices")
    for name in ("ix_tenants_bed_id", "ix_tenants_property_id", "ix_tenants_organization_id"):
        op.drop_index(name, table_name="tenants")
    op.drop_table("tenants")
    op.drop_index("ix_beds_organization_id", table_name="beds")
    op.drop_index("ix_beds_room_id", table_name="beds")
    op.drop_table("beds")
    op.drop_index("ix_rooms_organization_id", table_name="rooms")
    op.drop_index("ix_rooms_property_id", table_name="rooms")
    op.drop_table("rooms")
    op.drop_index("ix_properties_organization_id", table_name="properties")
    op.drop_table("properties")
