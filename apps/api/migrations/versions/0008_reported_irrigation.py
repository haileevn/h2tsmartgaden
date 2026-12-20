"""Reported irrigation settings, scoped by the existing devices RLS policy."""

from alembic import op
import sqlalchemy as sa

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("devices", sa.Column("irrigation_config", sa.JSON(), nullable=True))


def downgrade():
    raise RuntimeError("Destructive downgrade disabled. Restore a verified backup.")
