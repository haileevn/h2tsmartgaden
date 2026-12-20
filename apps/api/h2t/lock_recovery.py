import time
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select
from .main import Input, context, own
from .saas import manage
from .db import transaction
from .models import Command, Device
from .service import audit

router = APIRouter(prefix="/api/v1/devices")


class LockRecoveryInput(Input):
    hardware_id: str = Field(min_length=8, max_length=100)
    confirm_valve_power_off: bool
    confirm_fault_reviewed: bool


@router.post("/{id}/lock-recovery")
def prepare(id: str, data: LockRecoveryInput, ctx=Depends(context)):
    manage(ctx)
    if not data.confirm_valve_power_off or not data.confirm_fault_reviewed:
        raise HTTPException(
            400, "Cần xác nhận ngắt nguồn van và kiểm tra nguyên nhân khóa"
        )
    with transaction() as db:
        device = own(db, Device, id, ctx[0], True)
        if data.hardware_id != device.hardware_id:
            raise HTTPException(
                409, "Thiết bị USB không khớp thiết bị trong không gian"
            )
        device.locked = (
            True  # USB may report a local lock before MQTT telemetry arrives.
        )
        now = time.time()
        for old in db.scalars(
            select(Command).where(
                Command.tenant_id == ctx[0],
                Command.device_id == id,
                Command.status.in_(
                    ("QUEUED", "PUBLISHED", "WAITING_USB", "READY_USB", "USB_CONFIRMED")
                ),
            )
        ):
            old.status = "EXPIRED"
        command = Command(
            tenant_id=ctx[0],
            device_id=id,
            kind="LOCK_RECOVERY",
            status="WAITING_USB",
            expires=now + 300,
            payload={"hardware_id": device.hardware_id},
        )
        db.add(command)
        db.flush()
        audit(
            db,
            ctx[0],
            ctx[1],
            "device.lock_recovery.prepare",
            device_id=id,
            recovery_id=command.id,
        )
        return {"recovery_id": command.id, "expires": command.expires}
