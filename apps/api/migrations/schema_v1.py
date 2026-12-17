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
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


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
