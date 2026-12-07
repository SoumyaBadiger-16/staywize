"""Initial organization and identity schema.

Revision ID: 0001_phase1_identity
Revises:
"""

import sqlalchemy as sa

from alembic import op

revision = "0001_phase1_identity"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "organizations",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "organization_id",
            sa.Uuid(),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("email", sa.String(320), nullable=False, unique=True),
        sa.Column("full_name", sa.String(160), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column(
            "role",
            sa.Enum(
                "tenant", "manager", "owner", "admin", name="role", native_enum=False, length=16
            ),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_organization_id", "users", ["organization_id"])
    op.create_table(
        "refresh_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column(
            "organization_id",
            sa.Uuid(),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("token_jti", sa.String(36), unique=True, nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_refresh_sessions_user_id", "refresh_sessions", ["user_id"])
    op.create_index("ix_refresh_sessions_organization_id", "refresh_sessions", ["organization_id"])
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "organization_id",
            sa.Uuid(),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "actor_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
        ),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("entity", sa.String(80), nullable=False),
        sa.Column("entity_id", sa.String(36), nullable=False),
        sa.Column("diff", sa.JSON(), nullable=False),
        sa.Column("ip", sa.String(45), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_audit_logs_organization_id", "audit_logs", ["organization_id"])
    # PostgreSQL defense in depth. Requests set app.organization_id in their DB transaction.
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TABLE users ENABLE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY users_organization_isolation ON users "
            "USING (role = 'admin' "
            "OR id = NULLIF(current_setting('app.user_id', true), '')::uuid "
            "OR email = current_setting('app.login_email', true) "
            "OR organization_id = NULLIF(current_setting('app.organization_id', true), '')::uuid) "
            "WITH CHECK (role = 'admin' "
            "OR organization_id = NULLIF(current_setting('app.organization_id', true), '')::uuid)"
        )
        op.execute("ALTER TABLE refresh_sessions ENABLE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY refresh_sessions_user_isolation ON refresh_sessions "
            "USING (user_id = NULLIF(current_setting('app.user_id', true), '')::uuid) "
            "WITH CHECK (user_id = NULLIF(current_setting('app.user_id', true), '')::uuid)"
        )
        op.execute("ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY")
        op.execute(
            "CREATE POLICY audit_logs_organization_isolation ON audit_logs "
            "USING (actor_id = NULLIF(current_setting('app.user_id', true), '')::uuid "
            "OR organization_id = NULLIF(current_setting('app.organization_id', true), '')::uuid) "
            "WITH CHECK (actor_id = NULLIF(current_setting('app.user_id', true), '')::uuid "
            "AND organization_id IS NOT DISTINCT FROM "
            "NULLIF(current_setting('app.organization_id', true), '')::uuid)"
        )
        op.execute(
            "CREATE FUNCTION reject_audit_log_mutation() RETURNS trigger LANGUAGE plpgsql AS $$ "
            "BEGIN RAISE EXCEPTION 'audit_logs are append-only'; END; $$"
        )
        op.execute(
            "CREATE TRIGGER audit_logs_append_only BEFORE UPDATE OR DELETE ON audit_logs "
            "FOR EACH ROW EXECUTE FUNCTION reject_audit_log_mutation()"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP TRIGGER IF EXISTS audit_logs_append_only ON audit_logs")
        op.execute("DROP FUNCTION IF EXISTS reject_audit_log_mutation()")
        op.execute("DROP POLICY IF EXISTS audit_logs_organization_isolation ON audit_logs")
        op.execute("ALTER TABLE audit_logs DISABLE ROW LEVEL SECURITY")
        op.execute("DROP POLICY IF EXISTS refresh_sessions_user_isolation ON refresh_sessions")
        op.execute("ALTER TABLE refresh_sessions DISABLE ROW LEVEL SECURITY")
        op.execute("DROP POLICY IF EXISTS users_organization_isolation ON users")
        op.execute("ALTER TABLE users DISABLE ROW LEVEL SECURITY")
    op.drop_index("ix_audit_logs_organization_id", table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_index("ix_refresh_sessions_organization_id", table_name="refresh_sessions")
    op.drop_index("ix_refresh_sessions_user_id", table_name="refresh_sessions")
    op.drop_table("refresh_sessions")
    op.drop_index("ix_users_organization_id", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
    op.drop_table("organizations")
