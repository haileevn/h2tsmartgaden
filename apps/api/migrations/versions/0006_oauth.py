"""Google and Apple OAuth identities/state."""

from alembic import op
from h2t.models import OAuthIdentity, OAuthState
from sqlalchemy import text

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade():
    db = op.get_bind()
    OAuthIdentity.__table__.create(db)
    OAuthState.__table__.create(db)
    if db.dialect.name == "postgresql":
        db.execute(
            text(
                "GRANT SELECT,INSERT,UPDATE ON oauth_identities, oauth_states TO h2t_app"
            )
        )
        db.execute(
            text(
                "GRANT SELECT,INSERT,UPDATE,DELETE ON oauth_identities, oauth_states TO h2t_worker"
            )
        )


def downgrade():
    raise RuntimeError("Destructive downgrade disabled. Restore a verified backup.")
