"""Platform-admin firmware templates, separate from customer Wi-Fi data."""

from alembic import op
from sqlalchemy import text
from h2t.models import FirmwareStudioProfile

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade():
    db = op.get_bind()
    table = FirmwareStudioProfile.__table__
    table.create(db)
    if db.dialect.name == "postgresql":
        db.execute(text(f"REVOKE ALL ON {table.name} FROM h2t_app"))
        db.execute(
            text(f"GRANT SELECT,INSERT,UPDATE,DELETE ON {table.name} TO h2t_worker")
        )


def downgrade():
    raise RuntimeError("Destructive downgrade disabled. Restore a verified backup.")
