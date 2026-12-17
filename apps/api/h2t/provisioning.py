"""Device bootstrap uses a narrow trusted lookup; all ownership comes from a ticket."""

import json
import os
import secrets
import time
from pathlib import Path
from cryptography.fernet import Fernet
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import Field
from sqlalchemy import select, func
from .db import transaction, scope
from .main import Input, context
from .saas import admin_transaction, manage
from .flashing import require_flash, record, PRIVATE_HEADERS
from .models import (
    FactoryIdentity,
    ProvisionTicket,
    Tenant,
    Device,
    Member,
    AccountSettings,
    uid,
)
from .security import digest, token, encrypt, limit
from .service import audit, enforce_addition

router = APIRouter(prefix="/api/v1")


class Hardware(Input):
    hardware_id: str = Field(pattern=r"^ESP32(?:C3|S2|S3)?-[0-9A-F]{12}$")


class FactoryInput(Hardware):
    factory_secret: str = Field(min_length=43, max_length=64, pattern=r"^[a-f0-9]+$")


class BootstrapInput(FactoryInput):
    pairing_token: str = Field(min_length=40, max_length=64)


@router.post("/firmware/factory-register")
def register_factory(data: FactoryInput, actor=Depends(require_flash)):
    with admin_transaction() as db:
        # Serialize creation for the same hardware across API processes.
        if db.bind.dialect.name == "postgresql":
            from sqlalchemy import text

            db.execute(
                text("SELECT pg_advisory_xact_lock(hashtextextended(:id,0))"),
                {"id": data.hardware_id},
            )
        factory = db.get(FactoryIdentity, data.hardware_id)
        proof = digest(data.factory_secret)
        if factory:
            if factory.revoked or not secrets.compare_digest(
                factory.secret_hash, proof
            ):
                raise HTTPException(
                    409, "Thiết bị đã có định danh khác; cần quản trị viên xử lý"
                )
            return {"registered": True}
        if db.scalar(select(Device.id).where(Device.hardware_id == data.hardware_id)):
            raise HTTPException(409, "Thiết bị đã có chủ sở hữu")
        db.add(FactoryIdentity(hardware_id=data.hardware_id, secret_hash=proof))
        record(db, actor, actor, "factory.register", hardware_id=data.hardware_id)
    return {"registered": True}


@router.post("/provisioning/tickets", status_code=201)
def issue_ticket(data: Hardware, ctx=Depends(context)):
    manage(ctx)
    limit("provision-ticket:" + ctx[1], 10)
    raw = token()
    with transaction() as db:
        scope(db, ctx[0])
        factory = db.get(FactoryIdentity, data.hardware_id)
        if not factory or factory.revoked:
            raise HTTPException(
                409,
                "Thiết bị cần được tài khoản có quyền flash đăng ký định danh trước",
            )
        db.add(
            ProvisionTicket(
                tenant_id=ctx[0],
                hardware_id=data.hardware_id,
                issued_by=ctx[1],
                token_hash=digest(raw),
                expires=time.time() + 600,
            )
        )
        audit(
            db, ctx[0], ctx[1], "device.provision.ticket", hardware_id=data.hardware_id
        )
    return JSONResponse(
        {"pairing_token": raw, "expires_in": 600, "server_url": "https://sg.h2t.dev"},
        status_code=201,
        headers=PRIVATE_HEADERS,
    )


@router.post("/provisioning/bootstrap")
def bootstrap(data: BootstrapInput, request: Request):
    limit("bootstrap:" + request.client.host, 60)
    with admin_transaction() as db:
        factory = db.scalar(
            select(FactoryIdentity)
            .where(FactoryIdentity.hardware_id == data.hardware_id)
            .with_for_update()
        )
        if (
            not factory
            or factory.revoked
            or not secrets.compare_digest(
                factory.secret_hash, digest(data.factory_secret)
            )
        ):
            raise HTTPException(403, "Định danh thiết bị không hợp lệ")
        ticket = db.scalar(
            select(ProvisionTicket)
            .where(ProvisionTicket.token_hash == digest(data.pairing_token))
            .with_for_update()
        )
        if (
            not ticket
            or ticket.expires <= time.time()
            or ticket.hardware_id != data.hardware_id
        ):
            raise HTTPException(409, "Mã ghép nối hết hạn hoặc không thuộc thiết bị")
        member = db.get(Member, (ticket.tenant_id, ticket.issued_by))
        account = db.get(AccountSettings, ticket.issued_by)
        if (
            not member
            or member.role not in ("OWNER", "ADMIN")
            or (
                account
                and account.status in ("SUSPENDED", "DISABLED", "DELETION_PENDING")
            )
        ):
            raise HTTPException(403, "Quyền ghép nối đã bị thu hồi")
        # Same proof + same ticket can retry only within the original 10 minute window.
        if ticket.receipt_encrypted:
            result = json.loads(
                Fernet(os.environ["CREDENTIAL_KEY"].encode()).decrypt(
                    ticket.receipt_encrypted.encode()
                )
            )
            return JSONResponse(result, headers=PRIVATE_HEADERS)
        if db.scalar(select(Device.id).where(Device.hardware_id == data.hardware_id)):
            raise HTTPException(
                409, "Thiết bị đã thuộc một không gian quản lý; không thể ghép lại"
            )
        tenant = db.scalar(
            select(Tenant).where(Tenant.id == ticket.tenant_id).with_for_update()
        )
        scope(db, tenant.id)
        enforce_addition(db, tenant.id)
        count = db.scalar(
            select(func.count())
            .select_from(Device)
            .where(Device.tenant_id == tenant.id)
        )
        if count >= tenant.device_quota:
            raise HTTPException(409, "Đã đạt quota thiết bị")
        ca_path = Path(
            os.getenv("DEVICE_MQTT_CA", os.getenv("MQTT_CA", "/certs/ca.crt"))
        )
        if not ca_path.is_file():
            raise HTTPException(503, "Chưa cấu hình CA của MQTT cho thiết bị")
        ca = ca_path.read_text()
        if "-----BEGIN CERTIFICATE-----" not in ca or len(ca) > 8192:
            raise HTTPException(503, "CA của MQTT không hợp lệ")
        raw = token()
        device = Device(
            tenant_id=tenant.id,
            hardware_id=data.hardware_id,
            code="H2T-SP-" + uid().replace("-", "").upper(),
            credential_hash=digest(raw),
            credential_encrypted=encrypt(raw),
        )
        db.add(device)
        db.flush()
        result = {
            "device_id": device.id,
            "code": device.code,
            "mqtt_host": os.getenv("DEVICE_MQTT_HOST", "sg.h2t.dev"),
            "mqtt_port": int(os.getenv("DEVICE_MQTT_PORT", "8883")),
            "mqtt_pass": raw,
            "ca": ca,
            "server_url": "https://sg.h2t.dev",
        }
        ticket.receipt_encrypted = encrypt(json.dumps(result))
        audit(db, tenant.id, ticket.issued_by, "device.bootstrap", device_id=device.id)
        return JSONResponse(result, headers=PRIVATE_HEADERS)
