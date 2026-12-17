"""PostgreSQL bootstrap + real local MQTT TLS. Simulated hardware only; no USB."""

import json
import os
import secrets
import tempfile
import threading
import time
import uuid
from pathlib import Path
import httpx
import paho.mqtt.client as mqtt
from sqlalchemy import select, text
from h2t.db import transaction, scope
from h2t.models import ProvisionTicket

accounts = json.loads(Path("/tmp/h2t-flash-e2e.json").read_text())
clients = {}
for role in ("admin", "blocked"):
    client = httpx.Client(base_url="http://localhost:8000/api/v1", timeout=20)
    account = accounts[role]
    response = client.post(
        "/auth/login", json={key: account[key] for key in ("email", "password")}
    )
    assert response.status_code == 200, response.status_code
    client.headers["X-Tenant-ID"] = account["tenant_id"]
    clients[role] = client
hardware = "ESP32C3-" + uuid.uuid4().hex[:12].upper()
proof = secrets.token_hex(32)
registry = {"hardware_id": hardware, "factory_secret": proof}
admin, owner = clients["admin"], clients["blocked"]
assert owner.post("/firmware/factory-register", json=registry).status_code == 403
assert admin.post("/firmware/factory-register", json=registry).status_code == 200
pairing = owner.post("/provisioning/tickets", json={"hardware_id": hardware})
assert pairing.status_code == 201, pairing.status_code
payload = {**registry, "pairing_token": pairing.json()["pairing_token"]}
with httpx.Client(base_url="http://localhost:8000/api/v1", timeout=20) as board:
    assert (
        board.post(
            "/provisioning/bootstrap", json={**payload, "factory_secret": "0" * 64}
        ).status_code
        == 403
    )
    response = board.post("/provisioning/bootstrap", json=payload)
    assert response.status_code == 200, response.status_code
    result = response.json()
    assert board.post("/provisioning/bootstrap", json=payload).json() == result
    other = admin.post("/provisioning/tickets", json={"hardware_id": hardware})
    assert other.status_code == 201
    assert (
        board.post(
            "/provisioning/bootstrap",
            json={**registry, "pairing_token": other.json()["pairing_token"]},
        ).status_code
        == 409
    )
with transaction() as db:
    assert db.execute(text("SELECT current_user")).scalar() == "h2t_app"
    scope(db, accounts["admin"]["tenant_id"])
    assert (
        db.scalar(
            select(ProvisionTicket).where(
                ProvisionTicket.token_hash != "",
                ProvisionTicket.hardware_id == hardware,
                ProvisionTicket.tenant_id == accounts["blocked"]["tenant_id"],
            )
        )
        is None
    )
    scope(db, accounts["blocked"]["tenant_id"])
    saved = db.scalar(
        select(ProvisionTicket).where(ProvisionTicket.hardware_id == hardware)
    )
    assert (
        saved
        and saved.receipt_encrypted
        and result["mqtt_pass"] not in saved.receipt_encrypted
    )
connected = threading.Event()
ack = threading.Event()
event = str(uuid.uuid4())


def on_connect(client, userdata, flags, reason, properties):
    if reason == 0:
        client.subscribe(
            f"h2t/smartgarden/v1/devices/{result['device_id']}/sync/ack", 1
        )
        connected.set()


def on_message(client, userdata, message):
    if json.loads(message.payload).get("event_id") == event:
        ack.set()


with tempfile.NamedTemporaryFile(mode="w", suffix=".pem") as ca:
    ca.write(result["ca"])
    ca.flush()
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="h2t-bootstrap-smoke-" + uuid.uuid4().hex[:8],
    )
    client.username_pw_set(result["device_id"], result["mqtt_pass"])
    client.tls_set(ca.name)
    client.on_connect = on_connect
    client.on_message = on_message
    # Allow the automatic credential watcher to install new ACL/password records.
    deadline = time.monotonic() + 20
    while not connected.is_set() and time.monotonic() < deadline:
        try:
            client.connect(os.getenv("MQTT_HOST", "mosquitto"), 8883)
            client.loop_start()
            if connected.wait(3):
                break
            client.disconnect()
            client.loop_stop()
        except OSError:
            time.sleep(1)
    assert connected.is_set(), "New device credentials not accepted by broker"
    client.publish(
        f"h2t/smartgarden/v1/devices/{result['device_id']}/telemetry",
        json.dumps(
            {
                "schema_version": 1,
                "event_id": event,
                "boot_id": "bootstrap-smoke",
                "sequence": 1,
                "timestamp": time.time(),
                "timestamp_quality": "SYNCED",
                "moisture_percent": 0,
                "sensor_quality": "INVALID",
                "valve_commanded_state": False,
            }
        ),
        1,
    ).wait_for_publish(timeout=5)
    assert ack.wait(10), "Missing application-level telemetry ACK"
    client.disconnect()
    client.loop_stop()
dashboard = owner.get("/dashboard").json()
device = next(d for d in dashboard["devices"] if d["id"] == result["device_id"])
assert (
    device["last_seen"] and device["mode"] == "DISABLED" and not device["commissioned"]
)
assert device["sensor_quality"] == "INVALID" and not device["valve_commanded_state"]
assert all(
    d["id"] != result["device_id"] for d in admin.get("/dashboard").json()["devices"]
)
for client in clients.values():
    client.close()
print(
    "SIMULATION_VERIFIED: hardware-bound bootstrap, retry receipt, ownership conflict, PostgreSQL RLS, automatic MQTT credentials, TLS telemetry/ACK and management dashboard. No hardware accessed."
)
