"""H2T V5 initial schema and tenant RLS."""

from alembic import op
from sqlalchemy import text
from migrations.schema_v1 import Base


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    Base.metadata.create_all(connection)
    if connection.dialect.name != "postgresql":
        return
    for table in Base.metadata.sorted_tables:
        if "tenant_id" not in table.c or table.name == "tenant_members":
            continue
        name = table.name
        connection.execute(text(f'ALTER TABLE "{name}" ENABLE ROW LEVEL SECURITY'))
        connection.execute(text(f'ALTER TABLE "{name}" FORCE ROW LEVEL SECURITY'))
        connection.execute(
            text(
                f"CREATE POLICY tenant_scope ON {name} USING (tenant_id = nullif(current_setting('app.tenant_id', true), '')) WITH CHECK (tenant_id = nullif(current_setting('app.tenant_id', true), ''))"
            )
        )
    connection.execute(text("GRANT USAGE ON SCHEMA public TO h2t_app, h2t_worker"))
    connection.execute(
        text(
            "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO h2t_app, h2t_worker"
        )
    )
    connection.execute(text("REVOKE ALL ON alembic_version FROM h2t_app, h2t_worker"))


def downgrade():
    raise RuntimeError(
        "Destructive downgrade disabled. Restore a verified backup instead."
    )
