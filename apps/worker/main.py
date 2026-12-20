import json
import logging
import os
import time
import paho.mqtt.client as mqtt
from sqlalchemy import select
from h2t.db import transaction, scope
from h2t.models import Device, Command
from h2t.service import ingest, ack
from h2t.contracts import TelemetryContract, AckContract
from h2t.lock_recovery_worker import sync_lock_recoveries

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="h2t-worker")
client.username_pw_set(
    os.environ["MQTT_WORKER_USER"], os.environ["MQTT_WORKER_PASSWORD"]
)
if os.getenv("MQTT_CA"):
    client.tls_set(os.environ["MQTT_CA"])


def connected(c, userdata, flags, reason, properties):
    if reason.is_failure:
        logging.error("MQTT worker connection rejected: %s", reason)
        return
    logging.info("MQTT worker connected; subscribing telemetry and command ACK")
    c.subscribe("h2t/smartgarden/v1/devices/+/telemetry", qos=1)
    c.subscribe("h2t/smartgarden/v1/devices/+/commands/ack", qos=1)


def subscribed(c, userdata, mid, reasons, properties):
    if any(reason.is_failure for reason in reasons):
        logging.error("MQTT subscription rejected mid=%s reasons=%s", mid, reasons)
    else:
        logging.info("MQTT subscription confirmed mid=%s", mid)


def disconnected(c, userdata, flags, reason, properties):
    logging.warning("MQTT worker disconnected: %s", reason)


def received(c, userdata, message):
    try:
        parts = message.topic.split("/")
        device_id = parts[4]
        if len(message.payload) > 8192:
            raise ValueError("Payload too large")
        payload = json.loads(message.payload)
        contract = TelemetryContract if parts[-1] == "telemetry" else AckContract
        payload = contract.model_validate(payload).model_dump(exclude_none=True)
        with transaction() as db:
            # Worker is a trusted service role; registry is the source of tenant ownership.
            device = db.scalar(select(Device).where(Device.id == device_id))
            if not device:
                return
            scope(db, device.tenant_id)
            if parts[-1] == "telemetry":
                ingest(db, device_id, payload)
                if payload.get("lock_recovery_id"):
                    recovery = db.get(Command, payload["lock_recovery_id"])
                    logging.info(
                        "Recovery telemetry device=%s live=%s locked=%s ticket=%s",
                        device_id,
                        bool(device.last_seen and time.time() - device.last_seen < 90),
                        device.locked,
                        recovery.status if recovery else "UNKNOWN",
                    )
            else:
                ack(db, device_id, payload)
        if payload.get("event_id"):
            c.publish(
                f"h2t/smartgarden/v1/devices/{device_id}/sync/ack",
                json.dumps({"event_id": payload["event_id"]}),
                qos=1,
                retain=False,
            )
    except Exception:
        logging.exception("MQTT message rejected")


client.on_connect = connected
client.on_message = received
client.on_subscribe = subscribed
client.on_disconnect = disconnected
client.connect(
    os.getenv("MQTT_HOST", "mosquitto"), int(os.getenv("MQTT_PORT", "1883")), 30
)
client.loop_start()
last_sweep = 0
while True:
    try:
        with transaction() as db:
            if time.time() - last_sweep > 30:
                from h2t.maintenance import sweep

                sweep(db)
                last_sweep = time.time()
            recovery_devices = sync_lock_recoveries(db, client)
            for locked_device in db.scalars(
                select(Device).where(Device.locked.is_(True))
            ):
                if locked_device.id in recovery_devices:
                    continue
                client.publish(
                    f"h2t/smartgarden/v1/devices/{locked_device.id}/config/desired",
                    json.dumps({"schema_version": 1, "emergency_locked": True}),
                    qos=1,
                    retain=True,
                )
            commands = db.scalars(
                select(Command)
                .where(Command.status.in_(("QUEUED", "PUBLISHED")))
                .with_for_update(skip_locked=True)
            ).all()
            for command in commands:
                if command.expires < time.time():
                    command.status = "EXPIRED"
                    continue
                if command.published_at and time.time() - command.published_at < 5:
                    continue
                device = db.get(Device, command.device_id)
                if command.kind not in ("EMERGENCY_STOP", "STOP_WATERING") and (
                    device.locked
                    or not device.last_seen
                    or time.time() - device.last_seen > 90
                ):
                    command.status = "REJECTED"
                    continue
                payload = {
                    "schema_version": 1,
                    "command_id": command.id,
                    "kind": command.kind,
                    "expires": command.expires,
                    **command.payload,
                }
                info = client.publish(
                    f"h2t/smartgarden/v1/devices/{command.device_id}/commands",
                    json.dumps(payload),
                    qos=1,
                    retain=False,
                )
                if info.rc == 0:
                    command.status = "PUBLISHED"
                    command.published_at = time.time()
    except Exception:
        logging.exception("Outbox dispatch failed")
    time.sleep(1)
