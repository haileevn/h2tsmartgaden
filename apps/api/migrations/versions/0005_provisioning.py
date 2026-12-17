"""Hardware-bound, expiring device bootstrap tickets with encrypted retry receipts."""

from alembic import op
from sqlalchemy import text
from h2t.models import ProvisionTicket

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade():
    db = op.get_bind()
    ProvisionTicket.__table__.create(db)
    if db.dialect.name == "postgresql":
        db.execute(
            text("ALTER TABLE device_provision_tickets ENABLE ROW LEVEL SECURITY")
        )
        db.execute(
            text("ALTER TABLE device_provision_tickets FORCE ROW LEVEL SECURITY")
        )
        db.execute(
            text(
                "CREATE POLICY tenant_scope ON device_provision_tickets USING (tenant_id = current_setting('app.tenant_id', true)) WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
            )
        )
        db.execute(text("GRANT SELECT,INSERT ON device_provision_tickets TO h2t_app"))
        db.execute(
            text(
                "GRANT SELECT,INSERT,UPDATE,DELETE ON device_provision_tickets TO h2t_worker"
            )
        )


def downgrade():
    raise RuntimeError("Destructive downgrade disabled. Restore a verified backup.")
