"""SaaS plans, accounts, notifications, identity registry."""

from alembic import op
from sqlalchemy import text
from h2t.models import (
    PlatformRole,
    Plan,
    Subscription,
    AccountSettings,
    ActionToken,
    MailOutbox,
    Invitation,
    DeviceLocation,
    FactoryIdentity,
    Notification,
    TelegramAccount,
    TelegramLink,
)

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    classes = (
        PlatformRole,
        Plan,
        Subscription,
        AccountSettings,
        ActionToken,
        MailOutbox,
        Invitation,
        DeviceLocation,
        FactoryIdentity,
        Notification,
        TelegramAccount,
        TelegramLink,
    )
    for model in classes:
        table = model.__table__
        table.create(connection, checkfirst=True)
        if connection.dialect.name != "postgresql":
            continue
        if "tenant_id" in table.c:
            connection.execute(
                text(f"ALTER TABLE {table.name} ENABLE ROW LEVEL SECURITY")
            )
            connection.execute(
                text(f"ALTER TABLE {table.name} FORCE ROW LEVEL SECURITY")
            )
            connection.execute(
                text(
                    f"CREATE POLICY tenant_scope ON {table.name} USING (tenant_id = nullif(current_setting('app.tenant_id', true), '')) WITH CHECK (tenant_id = nullif(current_setting('app.tenant_id', true), ''))"
                )
            )
        connection.execute(
            text(
                f"GRANT SELECT,INSERT,UPDATE,DELETE ON {table.name} TO h2t_app,h2t_worker"
            )
        )
    if connection.dialect.name == "postgresql":
        connection.execute(
            text(
                "REVOKE INSERT,UPDATE,DELETE ON platform_roles,factory_identities,plans FROM h2t_app"
            )
        )
    connection.execute(
        Plan.__table__.insert(),
        [
            {
                "id": "free",
                "name": "FREE",
                "device_quota": 30,
                "house_quota": 5,
                "member_quota": 5,
                "retention_days": 30,
                "enabled": True,
                "features": {},
            }
        ],
    )


def downgrade():
    raise RuntimeError("Restore a verified backup instead of destructive downgrade.")
