import time
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select
from .db import transaction, scope
from .main import Input, context, own, serialize, write
from .saas import manage
from .models import (
    Approval,
    ApprovalTiming,
    Task,
    TaskEvidence,
    Device,
    Plant,
    IrrigationRule,
    Command,
)
from .service import audit, device_rule
from .irrigation_config import RuleInput

router = APIRouter(prefix="/api/v1")


class SnoozeInput(Input):
    minutes: int = Field(ge=1, le=1440)


@router.post("/watering-approvals/{id}/reject")
def reject(id: str, ctx=Depends(context)):
    write(ctx)
    with transaction() as db:
        approval = own(db, Approval, id, ctx[0], True)
        if approval.status == "REJECTED":
            return serialize(approval)
        if approval.status not in ("PENDING", "SNOOZED"):
            raise HTTPException(409, "Yêu cầu đã được xử lý")
        approval.status = "REJECTED"
        audit(db, ctx[0], ctx[1], "approval.reject", approval_id=id)
        return serialize(approval)


@router.post("/watering-approvals/{id}/snooze")
def snooze(id: str, data: SnoozeInput, ctx=Depends(context)):
    write(ctx)
    with transaction() as db:
        approval = own(db, Approval, id, ctx[0], True)
        if (
            approval.status not in ("PENDING", "SNOOZED")
            or approval.expires < time.time()
        ):
            raise HTTPException(409, "Yêu cầu không còn hiệu lực")
        approval.status = "SNOOZED"
        timing = db.get(ApprovalTiming, id)
        if not timing:
            timing = ApprovalTiming(
                approval_id=id,
                tenant_id=ctx[0],
                remind_at=time.time() + data.minutes * 60,
            )
            db.add(timing)
        else:
            timing.remind_at = time.time() + data.minutes * 60
        audit(
            db, ctx[0], ctx[1], "approval.snooze", approval_id=id, minutes=data.minutes
        )
        return serialize(approval)


@router.post("/watering-tasks/{id}/manual-watered")
def manual_watered(id: str, ctx=Depends(context)):
    write(ctx)
    with transaction() as db:
        task = own(db, Task, id, ctx[0], True)
        if task.status == "RESOLVED":
            return serialize(task)
        if task.status == "PENDING_VERIFICATION":
            return serialize(task)
        task.status = "PENDING_VERIFICATION"
        db.add(
            TaskEvidence(
                tenant_id=ctx[0],
                task_id=id,
                device_id=task.device_id,
                reported_by=ctx[1],
                reported_at=time.time(),
                verify_after=time.time()
                + device_rule(own(db, Device, task.device_id, ctx[0]))["soak_seconds"],
            )
        )
        audit(db, ctx[0], ctx[1], "task.manual_watered", task_id=id)
        return serialize(task)


@router.post("/watering-tasks/{id}/verify")
def verify_task(id: str, ctx=Depends(context)):
    write(ctx)
    with transaction() as db:
        task = own(db, Task, id, ctx[0], True)
        device = own(db, Device, task.device_id, ctx[0])
        evidence = db.scalar(
            select(TaskEvidence)
            .where(TaskEvidence.tenant_id == ctx[0], TaskEvidence.task_id == id)
            .order_by(TaskEvidence.reported_at.desc())
        )
        if not evidence:
            raise HTTPException(409, "Chưa có báo cáo tưới tay")
        if (
            time.time() < evidence.verify_after
            or not device.last_seen
            or device.last_seen < evidence.verify_after
            or time.time() - device.last_seen > 90
            or device.sensor_quality != "VALID"
        ):
            task.status = "PENDING_VERIFICATION"
        elif (
            device.moisture is not None
            and device.moisture >= device_rule(device)["target_moisture"]
        ):
            task.status = "RESOLVED"
            evidence.status = "VERIFIED"
        else:
            task.status = "OPEN"
            evidence.status = "NOT_RECOVERED"
        audit(db, ctx[0], ctx[1], "task.verify", task_id=id, status=task.status)
        return serialize(task)


@router.put("/plants/{id}/irrigation-rule")
def set_rule(id: str, data: RuleInput, ctx=Depends(context)):
    manage(ctx)
    with transaction() as db:
        own(db, Plant, id, ctx[0])
        device = db.scalar(
            select(Device)
            .where(Device.tenant_id == ctx[0], Device.plant_id == id)
            .with_for_update()
        )
        if (
            device
            and data.irrigation_mode != "DISABLED"
            and (device.locked or not device.calibrated or not device.commissioned)
        ):
            raise HTTPException(409, "Thiết bị chưa đủ điều kiện commissioning")
        rule = db.scalar(
            select(IrrigationRule)
            .where(IrrigationRule.tenant_id == ctx[0], IrrigationRule.plant_id == id)
            .with_for_update()
        )
        if not rule:
            rule = IrrigationRule(
                tenant_id=ctx[0], plant_id=id, config=data.model_dump()
            )
            db.add(rule)
            db.flush()
        else:
            rule.config = data.model_dump()
            rule.version += 1
        if device:
            if not device.hardware_id.startswith("SIM-"):
                raise HTTPException(
                    409,
                    "Đồng bộ cấu hình phần cứng cần config-reported ACK, hiện chưa được nghiệm thu",
                )
            device.mode = data.irrigation_mode
        audit(
            db,
            ctx[0],
            ctx[1],
            "irrigation_rule.update",
            plant_id=id,
            version=rule.version,
        )
        return serialize(rule)


@router.get("/plants/{id}/irrigation-rule")
def get_rule(id: str, ctx=Depends(context)):
    with transaction() as db:
        own(db, Plant, id, ctx[0])
        rule = db.scalar(
            select(IrrigationRule).where(
                IrrigationRule.tenant_id == ctx[0], IrrigationRule.plant_id == id
            )
        )
        return serialize(rule) if rule else None


@router.get("/houses")
def houses(ctx=Depends(context)):
    from .models import House

    with transaction() as db:
        scope(db, ctx[0])
        return [
            serialize(x)
            for x in db.scalars(
                select(House).where(House.tenant_id == ctx[0]).limit(200)
            )
        ]


@router.get("/devices")
def devices(ctx=Depends(context)):
    with transaction() as db:
        scope(db, ctx[0])
        return [
            serialize(x)
            for x in db.scalars(
                select(Device).where(Device.tenant_id == ctx[0]).limit(200)
            )
        ]


@router.get("/devices/unassigned")
def unassigned(ctx=Depends(context)):
    with transaction() as db:
        scope(db, ctx[0])
        return [
            serialize(x)
            for x in db.scalars(
                select(Device)
                .where(Device.tenant_id == ctx[0], Device.plant_id.is_(None))
                .limit(200)
            )
        ]


@router.get("/watering-approvals")
def approvals(ctx=Depends(context)):
    with transaction() as db:
        scope(db, ctx[0])
        return [
            serialize(x)
            for x in db.scalars(
                select(Approval).where(Approval.tenant_id == ctx[0]).limit(200)
            )
        ]


@router.get("/watering-tasks")
def tasks(ctx=Depends(context)):
    with transaction() as db:
        scope(db, ctx[0])
        return [
            serialize(x)
            for x in db.scalars(select(Task).where(Task.tenant_id == ctx[0]).limit(200))
        ]


@router.post("/plants/{id}/water")
def water(id: str, ctx=Depends(context)):
    write(ctx)
    with transaction() as db:
        own(db, Plant, id, ctx[0])
        device = db.scalar(
            select(Device)
            .where(Device.tenant_id == ctx[0], Device.plant_id == id)
            .with_for_update()
        )
        if not device:
            raise HTTPException(409, "Cây chưa được gán thiết bị")
        if (
            device.mode != "MANUAL"
            or device.locked
            or not device.calibrated
            or not device.commissioned
        ):
            raise HTTPException(409, "Thiết bị chưa ở chế độ thủ công an toàn")
        if (
            not device.last_seen
            or time.time() - device.last_seen > 90
            or device.sensor_quality != "VALID"
            or device.moisture is None
            or device.moisture >= device_rule(device)["start_threshold"]
        ):
            raise HTTPException(
                409, "Thiết bị offline, cảm biến không hợp lệ hoặc đất đủ ẩm"
            )
        existing = db.scalar(
            select(Command).where(
                Command.tenant_id == ctx[0],
                Command.device_id == device.id,
                Command.kind == "WATER_NOW",
                Command.status.in_(
                    ("QUEUED", "PUBLISHED", "ACKNOWLEDGED", "EXECUTING")
                ),
            )
        )
        if existing:
            return serialize(existing)
        command = Command(
            tenant_id=ctx[0],
            device_id=device.id,
            kind="WATER_NOW",
            expires=time.time() + 30,
            payload={
                "max_seconds": 10,
                "target": device_rule(device)["target_moisture"],
                "assignment_snapshot": {"plant_id": id},
                "moisture_before": device.moisture,
            },
        )
        db.add(command)
        db.flush()
        audit(
            db, ctx[0], ctx[1], "plant.manual_water", plant_id=id, command_id=command.id
        )
        return serialize(command)


@router.post("/plants/{id}/stop")
def stop_plant(id: str, ctx=Depends(context)):
    write(ctx)
    with transaction() as db:
        own(db, Plant, id, ctx[0])
        device = db.scalar(
            select(Device)
            .where(Device.tenant_id == ctx[0], Device.plant_id == id)
            .with_for_update()
        )
        if not device:
            raise HTTPException(409, "Cây chưa được gán thiết bị")
        for command in db.scalars(
            select(Command).where(
                Command.tenant_id == ctx[0],
                Command.device_id == device.id,
                Command.status.in_(("QUEUED", "PUBLISHED")),
            )
        ):
            command.status = "EXPIRED"
        command = Command(
            tenant_id=ctx[0],
            device_id=device.id,
            kind="STOP_WATERING",
            expires=time.time() + 86400,
            payload={},
        )
        db.add(command)
        db.flush()
        audit(db, ctx[0], ctx[1], "plant.stop", plant_id=id, command_id=command.id)
        return {"command": serialize(command), "confirmation": "PENDING_DEVICE_ACK"}
