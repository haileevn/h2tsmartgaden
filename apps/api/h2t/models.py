import uuid
from sqlalchemy import (
    String,
    Float,
    ForeignKey,
    UniqueConstraint,
    ForeignKeyConstraint,
    JSON,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base


def uid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(String(100))


class Tenant(Base):
    __tablename__ = "tenants"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(100))
    device_quota: Mapped[int] = mapped_column(default=30)
    house_quota: Mapped[int] = mapped_column(default=5)
    plan: Mapped[str] = mapped_column(default="FREE")


class Member(Base):
    __tablename__ = "tenant_members"
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    role: Mapped[str] = mapped_column(default="OWNER")


class LoginSession(Base):
    __tablename__ = "user_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    expires: Mapped[float] = mapped_column(Float)


class Scoped:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)


class House(Scoped, Base):
    __tablename__ = "houses"
    __table_args__ = (UniqueConstraint("tenant_id", "id"),)
    name: Mapped[str] = mapped_column(String(100))
    timezone: Mapped[str] = mapped_column(default="Asia/Ho_Chi_Minh")


class Zone(Scoped, Base):
    __tablename__ = "zones"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint("tenant_id", "house_id", "id"),
        ForeignKeyConstraint(
            ["tenant_id", "house_id"], ["houses.tenant_id", "houses.id"]
        ),
    )
    house_id: Mapped[str] = mapped_column(String(36))
    name: Mapped[str] = mapped_column(String(100))


class Plant(Scoped, Base):
    __tablename__ = "plants"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(
            ["tenant_id", "house_id", "zone_id"],
            ["zones.tenant_id", "zones.house_id", "zones.id"],
        ),
    )
    house_id: Mapped[str] = mapped_column(String(36))
    zone_id: Mapped[str] = mapped_column(String(36))
    name: Mapped[str] = mapped_column(String(100))


class Pairing(Scoped, Base):
    __tablename__ = "device_claim_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires: Mapped[float] = mapped_column(Float)
    used: Mapped[bool] = mapped_column(default=False)


class Device(Scoped, Base):
    __tablename__ = "devices"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(
            ["tenant_id", "plant_id"], ["plants.tenant_id", "plants.id"]
        ),
    )
    hardware_id: Mapped[str] = mapped_column(String(100), unique=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    credential_hash: Mapped[str] = mapped_column(String(64))
    credential_encrypted: Mapped[str] = mapped_column(Text)
    plant_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    mode: Mapped[str] = mapped_column(default="DISABLED")
    irrigation_config: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    commissioned: Mapped[bool] = mapped_column(default=False)
    calibrated: Mapped[bool] = mapped_column(default=False)
    locked: Mapped[bool] = mapped_column(default=False)
    moisture: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_seen: Mapped[float | None] = mapped_column(Float, nullable=True)
    sensor_quality: Mapped[str] = mapped_column(default="UNKNOWN")
    valve_commanded_state: Mapped[bool] = mapped_column(default=False)
    sequence: Mapped[int] = mapped_column(default=-1)
    boot_id: Mapped[str] = mapped_column(default="")


class Approval(Scoped, Base):
    __tablename__ = "watering_approval_requests"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "device_id"], ["devices.tenant_id", "devices.id"]
        ),
    )
    device_id: Mapped[str] = mapped_column(String(36))
    status: Mapped[str] = mapped_column(default="PENDING")
    expires: Mapped[float] = mapped_column(Float)
    command_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class Task(Scoped, Base):
    __tablename__ = "watering_tasks"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "device_id"], ["devices.tenant_id", "devices.id"]
        ),
    )
    device_id: Mapped[str] = mapped_column(String(36))
    status: Mapped[str] = mapped_column(default="OPEN")
    created: Mapped[float] = mapped_column(Float)


class Command(Scoped, Base):
    __tablename__ = "device_commands"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "device_id"], ["devices.tenant_id", "devices.id"]
        ),
    )
    device_id: Mapped[str] = mapped_column(String(36))
    kind: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(default="QUEUED")
    expires: Mapped[float] = mapped_column(Float)
    published_at: Mapped[float | None] = mapped_column(Float, nullable=True)
    payload: Mapped[dict] = mapped_column(JSON, default=dict)


class Telemetry(Scoped, Base):
    __tablename__ = "sensor_readings"
    __table_args__ = (
        UniqueConstraint("device_id", "event_id"),
        ForeignKeyConstraint(
            ["tenant_id", "device_id"], ["devices.tenant_id", "devices.id"]
        ),
    )
    device_id: Mapped[str] = mapped_column(String(36))
    event_id: Mapped[str] = mapped_column(String(36))
    received_at: Mapped[float] = mapped_column(Float)
    payload: Mapped[dict] = mapped_column(JSON)


class IrrigationSession(Scoped, Base):
    __tablename__ = "irrigation_sessions"
    __table_args__ = (
        UniqueConstraint("command_id"),
        ForeignKeyConstraint(
            ["tenant_id", "device_id"], ["devices.tenant_id", "devices.id"]
        ),
    )
    device_id: Mapped[str] = mapped_column(String(36))
    command_id: Mapped[str] = mapped_column(String(36))
    completed_at: Mapped[float] = mapped_column(Float)
    result: Mapped[dict] = mapped_column(JSON)


class Audit(Scoped, Base):
    __tablename__ = "audit_logs"
    actor: Mapped[str] = mapped_column(String(100))
    action: Mapped[str] = mapped_column(String(100))
    created: Mapped[float] = mapped_column(Float)
    detail: Mapped[dict] = mapped_column(JSON, default=dict)


class PlatformRole(Base):
    __tablename__ = "platform_roles"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    role: Mapped[str] = mapped_column(String(30))


class Plan(Base):
    __tablename__ = "plans"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(60), unique=True)
    device_quota: Mapped[int] = mapped_column(default=30)
    house_quota: Mapped[int] = mapped_column(default=5)
    member_quota: Mapped[int] = mapped_column(default=5)
    retention_days: Mapped[int] = mapped_column(default=30)
    price_vnd: Mapped[int | None] = mapped_column(nullable=True)
    enabled: Mapped[bool] = mapped_column(default=True)
    features: Mapped[dict] = mapped_column(JSON, default=dict)


class Subscription(Scoped, Base):
    __tablename__ = "subscriptions"
    plan_id: Mapped[str] = mapped_column(ForeignKey("plans.id"))
    status: Mapped[str] = mapped_column(default="ACTIVE")
    expires: Mapped[float | None] = mapped_column(Float, nullable=True)


class AccountSettings(Base):
    __tablename__ = "account_settings"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    verified: Mapped[bool] = mapped_column(default=False)
    status: Mapped[str] = mapped_column(default="PENDING_VERIFICATION")
    language: Mapped[str] = mapped_column(default="vi")
    timezone: Mapped[str] = mapped_column(default="Asia/Ho_Chi_Minh")


class ActionToken(Base):
    __tablename__ = "account_action_tokens"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    kind: Mapped[str] = mapped_column(String(30))
    expires: Mapped[float] = mapped_column(Float)
    used: Mapped[bool] = mapped_column(default=False)


class MailOutbox(Base):
    __tablename__ = "mail_outbox"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    kind: Mapped[str] = mapped_column(String(30))
    encrypted_payload: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(default="QUEUED")
    created: Mapped[float] = mapped_column(Float)


class Invitation(Scoped, Base):
    __tablename__ = "tenant_invitations"
    email: Mapped[str] = mapped_column(String(254))
    role: Mapped[str] = mapped_column(String(30))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires: Mapped[float] = mapped_column(Float)
    used: Mapped[bool] = mapped_column(default=False)


class DeviceLocation(Scoped, Base):
    __tablename__ = "device_location_history"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "device_id"], ["devices.tenant_id", "devices.id"]
        ),
    )
    device_id: Mapped[str] = mapped_column(String(36))
    plant_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    actor: Mapped[str] = mapped_column(String(36))
    created: Mapped[float] = mapped_column(Float)


class FactoryIdentity(Base):
    __tablename__ = "factory_identities"
    hardware_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    secret_hash: Mapped[str] = mapped_column(String(64))
    revoked: Mapped[bool] = mapped_column(default=False)


class Notification(Scoped, Base):
    __tablename__ = "notifications"
    event_key: Mapped[str] = mapped_column(String(100))
    message: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(default="WARNING")
    created: Mapped[float] = mapped_column(Float)
    read: Mapped[bool] = mapped_column(default=False)


class TelegramAccount(Base):
    __tablename__ = "telegram_accounts"
    telegram_id: Mapped[str] = mapped_column(String(40), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), unique=True)


class TelegramLink(Base):
    __tablename__ = "telegram_link_tokens"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    expires: Mapped[float] = mapped_column(Float)
    used: Mapped[bool] = mapped_column(default=False)


class ApprovalTiming(Base):
    __tablename__ = "approval_timing"
    approval_id: Mapped[str] = mapped_column(
        ForeignKey("watering_approval_requests.id"), primary_key=True
    )
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    remind_at: Mapped[float] = mapped_column(Float)
    reminders: Mapped[int] = mapped_column(default=0)


class TaskEvidence(Scoped, Base):
    __tablename__ = "watering_task_verifications"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "device_id"], ["devices.tenant_id", "devices.id"]
        ),
    )
    task_id: Mapped[str] = mapped_column(String(36))
    device_id: Mapped[str] = mapped_column(String(36))
    reported_by: Mapped[str] = mapped_column(String(36))
    reported_at: Mapped[float] = mapped_column(Float)
    verify_after: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(default="PENDING")


class IrrigationRule(Scoped, Base):
    __tablename__ = "irrigation_rules"
    __table_args__ = (
        UniqueConstraint("tenant_id", "plant_id"),
        ForeignKeyConstraint(
            ["tenant_id", "plant_id"], ["plants.tenant_id", "plants.id"]
        ),
    )
    plant_id: Mapped[str] = mapped_column(String(36))
    version: Mapped[int] = mapped_column(default=1)
    config: Mapped[dict] = mapped_column(JSON)


class FlashAccessGrant(Base):
    __tablename__ = "flash_access_grants"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    enabled: Mapped[bool] = mapped_column(default=False)
    granted_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[float] = mapped_column(Float)


class FlashAccessAudit(Base):
    __tablename__ = "flash_access_audit"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    target_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(50))
    created_at: Mapped[float] = mapped_column(Float)
    detail: Mapped[dict] = mapped_column(JSON, default=dict)


class ProvisionTicket(Scoped, Base):
    __tablename__ = "device_provision_tickets"
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    hardware_id: Mapped[str] = mapped_column(String(100))
    issued_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    expires: Mapped[float] = mapped_column(Float)
    receipt_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)


class OAuthIdentity(Base):
    __tablename__ = "oauth_identities"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    provider: Mapped[str] = mapped_column(String(20))
    subject: Mapped[str] = mapped_column(String(255))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    email: Mapped[str] = mapped_column(String(254))
    created_at: Mapped[float] = mapped_column(Float)
    __table_args__ = (UniqueConstraint("provider", "subject"),)


class OAuthState(Base):
    __tablename__ = "oauth_states"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    provider: Mapped[str] = mapped_column(String(20))
    redirect_uri: Mapped[str] = mapped_column(Text)
    expires: Mapped[float] = mapped_column(Float)
    used: Mapped[bool] = mapped_column(default=False)
    next_path: Mapped[str] = mapped_column(String(200), default="/")


class FirmwareStudioProfile(Base):
    """Platform firmware catalog configuration, never customer Wi-Fi or tenant data."""
    __tablename__ = "firmware_studio_profiles"
    board_id: Mapped[str] = mapped_column(String(40), primary_key=True)
    config: Mapped[dict] = mapped_column(JSON)
    revision: Mapped[int] = mapped_column(default=1)
    updated_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[float] = mapped_column(Float)
