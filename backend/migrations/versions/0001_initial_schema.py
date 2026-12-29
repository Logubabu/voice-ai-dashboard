"""Initial normalized schema with PostgreSQL Row-Level Security policies.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-29
"""

from collections.abc import Sequence

from alembic import op

from app.database.base import Base
import app.models  # noqa: F401

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TENANT_SCOPED_TABLES: tuple[str, ...] = (
    "agents",
    "tools",
    "tool_execution_logs",
    "conversations",
    "knowledge_bases",
    "documents",
    "document_chunks",
    "api_keys",
    "integrations",
    "provider_configurations",
    "usage_records",
    "subscriptions",
    "payments",
)


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)

    if bind.dialect.name == "postgresql":
        for table in TENANT_SCOPED_TABLES:
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            op.execute(
                f"""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM pg_policies WHERE tablename = '{table}' AND policyname = 'tenant_isolation_{table}'
                    ) THEN
                        CREATE POLICY tenant_isolation_{table} ON {table}
                        USING (
                            current_setting('app.current_org_id', true) IS NULL
                            OR current_setting('app.current_org_id', true) = ''
                            OR organization_id = current_setting('app.current_org_id', true)
                        );
                    END IF;
                END
                $$;
                """
            )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table in TENANT_SCOPED_TABLES:
            op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table}")
            op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
    Base.metadata.drop_all(bind=bind)
