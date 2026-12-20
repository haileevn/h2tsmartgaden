"""Trusted worker: clear retained delivery state, never issue a remote unlock."""

import time
import json
from sqlalchemy import select
from .models import Command, Device


def sync_lock_recoveries(db, client):
    states = ("WAITING_USB", "READY_USB", "USB_CONFIRMED")
    rows = db.execute(
        select(Command.id, Command.device_id, Command.tenant_id).where(
            Command.kind == "LOCK_RECOVERY", Command.status.in_(states)
        )
    ).all()
    pending_devices = set()
    for id, device_id, tenant_id in rows:
        # Match API/ingest lock order to prevent racing a new emergency stop.
        device = db.scalar(
            select(Device)
            .where(Device.id == device_id, Device.tenant_id == tenant_id)
            .with_for_update(skip_locked=True)
        )
        if not device:
            continue
        recovery = db.scalar(
            select(Command)
            .where(
                Command.id == id,
                Command.tenant_id == tenant_id,
                Command.device_id == device_id,
                Command.kind == "LOCK_RECOVERY",
                Command.status.in_(states),
            )
            .with_for_update(skip_locked=True)
        )
        if not recovery:
            continue
        if (
            recovery.expires < time.time()
            and recovery.status != "USB_CONFIRMED"
            or recovery.payload.get("hardware_id") != device.hardware_id
            or (recovery.status == "USB_CONFIRMED" and device.locked)
        ):
            recovery.status = "EXPIRED"
            continue
        info = client.publish(
            f"h2t/smartgarden/v1/devices/{device_id}/config/desired",
            b"",
            qos=1,
            retain=True,
        )
        if info.rc == 0:
            info.wait_for_publish(timeout=2)
            if info.is_published():
                if recovery.status == "USB_CONFIRMED":
                    client.publish(
                        f"h2t/smartgarden/v1/devices/{device_id}/config/desired",
                        json.dumps(
                            {"schema_version": 1, "lock_recovery_confirmed": id}
                        ),
                        qos=1,
                        retain=False,
                    )
                else:
                    recovery.status = "READY_USB"
        if recovery.status in ("WAITING_USB", "READY_USB"):
            pending_devices.add(device_id)
    return pending_devices
