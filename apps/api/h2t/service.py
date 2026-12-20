import time
from sqlalchemy import select
from fastapi import HTTPException
from .models import Notification, TaskEvidence
from .models import Device, Approval, Task, Command, Telemetry, IrrigationSession, Audit
from .irrigation_config import RuleInput

ACTIVE = ("SNOOZED", "PENDING", "DISPATCHED", "ACKNOWLEDGED", "EXECUTING")


def device_rule(device):
    return RuleInput.model_validate(device.irrigation_config or {}).model_dump()


def audit(db, tenant, actor, action, **detail):
    db.add(
        Audit(
            tenant_id=tenant,
            actor=actor,
            action=action,
            created=time.time(),
            detail=detail,
        )
    )


def precheck(device):
    if device.locked or not device.commissioned or not device.calibrated:
        raise HTTPException(409, "Thiết bị chưa đủ điều kiện an toàn")
    if device.mode != "SEMI_AUTO":
        raise HTTPException(409, "Chế độ không cho phép phê duyệt")
    if (
        not device.last_seen
        or time.time() - device.last_seen > 90
        or device.sensor_quality != "VALID"
    ):
        raise HTTPException(409, "Thiết bị offline hoặc cảm biến không hợp lệ")
    if (
        device.moisture is None
        or device.moisture >= device_rule(device)["start_threshold"]
    ):
        raise HTTPException(409, "Đất không còn thiếu ẩm")


def ingest(db, device_id, payload):
    device = db.scalar(select(Device).where(Device.id == device_id).with_for_update())
    if not device:
        raise ValueError("Unknown device")
    if payload.get("schema_version") != 1:
        raise ValueError("Unsupported schema")
    event_id = str(payload["event_id"])
    if db.scalar(
        select(Telemetry).where(
            Telemetry.device_id == device_id, Telemetry.event_id == event_id
        )
    ):
        return
    db.add(
        Telemetry(
            tenant_id=device.tenant_id,
            device_id=device_id,
            event_id=event_id,
            received_at=time.time(),
            payload=payload,
        )
    )
    moisture = payload.get("moisture_percent")
    if moisture is not None:
        moisture = float(moisture)
    if moisture is not None and not 0 <= moisture <= 100:
        raise ValueError("Invalid moisture")
    # Historical/offline batches are stored but never used as live approval evidence.
    timestamp = float(payload["timestamp"])
    if (
        payload.get("timestamp_quality") != "SYNCED"
        or abs(time.time() - timestamp) > 90
    ):
        return
    boot = str(payload["boot_id"])
    seq = int(payload["sequence"])
    if boot == device.boot_id and seq <= device.sequence:
        return
    device.boot_id, device.sequence = boot, seq
    device.last_seen = time.time()
    device.sensor_quality = payload.get("sensor_quality", "UNKNOWN")
    if payload.get("sample_age_ms", 0) > 15000:
        device.sensor_quality = "STALE"
    if moisture is None and device.sensor_quality == "VALID":
        device.sensor_quality = "INVALID"
    device.moisture = moisture if device.sensor_quality == "VALID" else None
    # A platform lock is cleared only by a pre-authorized physical USB recovery
    # ticket and a fresh DISABLED/non-commissioned report. A plain false report
    # never clears an emergency lock.
    recovery_id = str(payload.get("lock_recovery_id") or "")
    if (
        device.locked
        and recovery_id
        and payload.get("emergency_locked") is False
        and payload.get("mode") == "DISABLED"
        and payload.get("commissioned") is False
        and payload.get("calibrated") is True
        and device.sensor_quality == "VALID"
        and payload.get("sample_age_ms") is not None
        and payload["sample_age_ms"] <= 3000
        and payload.get("valve_commanded_state") is False
    ):
        recovery = db.scalar(
            select(Command)
            .where(
                Command.tenant_id == device.tenant_id,
                Command.device_id == device_id,
                Command.kind == "LOCK_RECOVERY",
                Command.id == recovery_id,
                Command.status == "READY_USB",
            )
            .with_for_update()
        )
        if (
            recovery
            and recovery.expires >= time.time()
            and recovery.payload.get("hardware_id") == device.hardware_id
        ):
            device.locked = False
            recovery.status = "USB_CONFIRMED"
            audit(
                db,
                device.tenant_id,
                "device",
                "device.lock_recovery.usb_confirmed",
                device_id=device_id,
                recovery_id=recovery_id,
            )

    if (
        not device.locked
        and recovery_id
        and payload.get("lock_recovery_ack") == recovery_id
        and payload.get("mode") == "DISABLED"
        and payload.get("commissioned") is False
        and payload.get("emergency_locked") is False
        and payload.get("valve_commanded_state") is False
        and payload.get("calibrated") is True
        and device.sensor_quality == "VALID"
        and payload.get("sample_age_ms") is not None
        and payload["sample_age_ms"] <= 3000
    ):
        confirmed = db.scalar(
            select(Command)
            .where(
                Command.tenant_id == device.tenant_id,
                Command.device_id == device_id,
                Command.id == recovery_id,
                Command.kind == "LOCK_RECOVERY",
                Command.status == "USB_CONFIRMED",
            )
            .with_for_update()
        )
        if confirmed:
            confirmed.status = "COMPLETED"
            audit(
                db,
                device.tenant_id,
                "device",
                "device.lock_recovery.completed",
                device_id=device_id,
                recovery_id=recovery_id,
            )

    # These are reported facts, not a cloud-side instruction to enable a valve.
    for field in ("mode", "calibrated", "commissioned"):
        if payload.get(field) is not None:
            setattr(device, field, payload[field])
    if payload.get("irrigation_config") is not None:
        reported = RuleInput.model_validate(payload["irrigation_config"]).model_dump()
        if reported["irrigation_mode"] != device.mode:
            raise ValueError("Reported mode/config mismatch")
        device.irrigation_config = reported
    rule = device_rule(device)
    # A device cannot clear a platform emergency lock by reporting false.
    if payload.get("emergency_locked") is True:
        device.locked = True
    device.valve_commanded_state = bool(payload.get("valve_commanded_state", False))
    if device.sensor_quality != "VALID":
        return
    pending = db.scalars(
        select(Approval).where(
            Approval.tenant_id == device.tenant_id,
            Approval.device_id == device_id,
            Approval.status.in_(ACTIVE),
        )
    ).all()
    for approval in pending:
        if approval.expires < time.time() and approval.status in ("PENDING", "SNOOZED"):
            approval.status = "EXPIRED"
        elif (
            moisture is not None
            and moisture >= rule["start_threshold"]
            and approval.status in ("PENDING", "SNOOZED")
        ):
            approval.status = "CANCELLED"
    if moisture is not None and moisture >= rule["target_moisture"]:
        for task in db.scalars(
            select(Task).where(
                Task.tenant_id == device.tenant_id,
                Task.device_id == device_id,
                Task.status != "RESOLVED",
            )
        ):
            evidence = db.scalar(
                select(TaskEvidence)
                .where(
                    TaskEvidence.tenant_id == device.tenant_id,
                    TaskEvidence.task_id == task.id,
                    TaskEvidence.status == "PENDING",
                )
                .order_by(TaskEvidence.reported_at.desc())
            )
            if evidence and (
                time.time() < evidence.verify_after or timestamp < evidence.verify_after
            ):
                continue
            task.status = "RESOLVED"
            if evidence:
                evidence.status = "VERIFIED"
    if (
        moisture is not None
        and moisture < rule["start_threshold"]
        and device.mode == "SEMI_AUTO"
        and not device.locked
        and device.calibrated
        and device.commissioned
    ):
        if not any(a.status in ACTIVE for a in pending):
            db.add(
                Notification(
                    tenant_id=device.tenant_id,
                    event_key="dry:" + device_id,
                    message="Cây cần được chăm sóc. Độ ẩm đang dưới ngưỡng.",
                    created=time.time(),
                )
            )
            db.add(
                Approval(
                    tenant_id=device.tenant_id,
                    device_id=device_id,
                    expires=time.time() + 900,
                )
            )
        if not db.scalar(
            select(Task).where(
                Task.tenant_id == device.tenant_id,
                Task.device_id == device_id,
                Task.status != "RESOLVED",
            )
        ):
            db.add(
                Task(
                    tenant_id=device.tenant_id, device_id=device_id, created=time.time()
                )
            )


def ack(db, device_id, payload):
    command = db.scalar(
        select(Command)
        .where(Command.id == payload["command_id"], Command.device_id == device_id)
        .with_for_update()
    )
    if not command:
        raise ValueError("Unknown command")
    if command.kind == "LOCK_RECOVERY":
        raise ValueError("Lock recovery requires fresh physical USB telemetry")
    status = payload["status"]
    if status not in ("ACKNOWLEDGED", "EXECUTING", "COMPLETED", "REJECTED", "FAILED"):
        raise ValueError("Invalid ACK")
    if command.status in ("COMPLETED", "REJECTED", "FAILED", "EXPIRED"):
        return
    if command.expires < time.time() and status in ("ACKNOWLEDGED", "EXECUTING"):
        command.status = "EXPIRED"
        return
    rank = {
        "QUEUED": 0,
        "PUBLISHED": 1,
        "ACKNOWLEDGED": 2,
        "EXECUTING": 3,
        "COMPLETED": 4,
        "REJECTED": 4,
        "FAILED": 4,
    }
    if rank[status] < rank.get(command.status, 0):
        return
    command.status = status
    if "valve_commanded_state" in payload:
        device = db.get(Device, device_id)
        device.valve_commanded_state = bool(payload["valve_commanded_state"])
    approval = db.scalar(select(Approval).where(Approval.command_id == command.id))
    if approval:
        approval.status = status
    if status == "COMPLETED" and command.kind in ("APPROVE_WATERING", "WATER_NOW"):
        db.add(
            IrrigationSession(
                tenant_id=command.tenant_id,
                device_id=device_id,
                command_id=command.id,
                completed_at=time.time(),
                result={
                    **payload,
                    "assignment_snapshot": command.payload.get("assignment_snapshot"),
                    "moisture_before": command.payload.get("moisture_before"),
                },
            )
        )
        # Result ACK alone does not resolve watering task; fresh moisture evidence does.


def enforce_addition(db, tenant_id):
    from .models import Subscription

    sub = db.scalar(select(Subscription).where(Subscription.tenant_id == tenant_id))
    if sub and (
        sub.status in ("EXPIRED", "CANCELLED")
        or (sub.expires is not None and sub.expires < time.time())
    ):
        raise HTTPException(
            409,
            "Gói cloud đã hết hạn. Gia hạn trước khi thêm tài nguyên. Cơ chế tưới cục bộ được giữ nguyên.",
        )
