"""Account-specific USB flash permission managed by platform admins."""

from alembic import op
from sqlalchemy import text
from h2t.models import FlashAccessGrant, FlashAccessAudit

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    db = op.get_bind()
    FlashAccessGrant.__table__.create(db)
    FlashAccessAudit.__table__.create(db)
    if db.dialect.name == "postgresql":
        db.execute(text("GRANT SELECT ON flash_access_grants TO h2t_app"))
        db.execute(text("GRANT SELECT,INSERT ON flash_access_audit TO h2t_app"))
        db.execute(
            text(
                "GRANT SELECT,INSERT,UPDATE,DELETE ON flash_access_grants TO h2t_worker"
            )
        )
        db.execute(text("GRANT SELECT,INSERT ON flash_access_audit TO h2t_worker"))


def downgrade():
    raise RuntimeError("Destructive downgrade disabled. Restore a verified backup.")
