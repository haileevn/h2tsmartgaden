"""Task verification, reminder timing and irrigation rules."""

from alembic import op
from sqlalchemy import text
from h2t.models import ApprovalTiming, TaskEvidence, IrrigationRule

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    db = op.get_bind()
    for model in (ApprovalTiming, TaskEvidence, IrrigationRule):
        table = model.__table__
        table.create(db, checkfirst=True)
        if db.dialect.name == "postgresql":
            db.execute(text(f"ALTER TABLE {table.name} ENABLE ROW LEVEL SECURITY"))
            db.execute(text(f"ALTER TABLE {table.name} FORCE ROW LEVEL SECURITY"))
            db.execute(
                text(
                    f"CREATE POLICY tenant_scope ON {table.name} USING (tenant_id = nullif(current_setting('app.tenant_id',true),'')) WITH CHECK (tenant_id = nullif(current_setting('app.tenant_id',true),''))"
                )
            )
            db.execute(
                text(
                    f"GRANT SELECT,INSERT,UPDATE,DELETE ON {table.name} TO h2t_app,h2t_worker"
                )
            )


def downgrade():
    raise RuntimeError("Restore a verified backup instead of destructive downgrade.")
