"""Run inside API container. Creates isolated test tenants, never physical devices."""

import json
import os
import sys
import time
import uuid
from pathlib import Path
import httpx
from sqlalchemy import select, text
from h2t.db import transaction, scope
from h2t.models import House

path = Path("/tmp/h2t-verification.json")


def request(client, method, path, expected=200, **kwargs):
    response = client.request(method, "http://localhost:8000/api/v1" + path, **kwargs)
    assert response.status_code == expected, (path, response.status_code, response.text)
    return response.json()


if sys.argv[1] == "prepare":
    clients = []
    saved = []
    for name in ("alice", "bob"):
        client = httpx.Client(timeout=10)
        account = {
            "name": "Kiểm thử " + name,
            "email": f"{name}-{uuid.uuid4().hex[:10]}@example.test",
            "password": uuid.uuid4().hex,
        }
        account["confirm_password"] = account["password"]
        registration = request(client, "POST", "/auth/register", 201, json=account)
        request(
            client,
            "POST",
            "/auth/login",
            json={k: account[k] for k in ("email", "password")},
        )
        client.headers["X-Tenant-ID"] = registration["tenant_id"]
        clients.append(client)
        saved.append({**account, **registration})
    a, b = clients
    house = request(a, "POST", "/houses", 201, json={"name": "Nhà kiểm thử A"})
    zone = request(
        a, "POST", "/zones", 201, json={"name": "Ban công", "house_id": house["id"]}
    )
    plant = request(
        a,
        "POST",
        "/plants",
        201,
        json={"name": "Mai kiểm thử", "house_id": house["id"], "zone_id": zone["id"]},
    )
    pair = request(a, "POST", "/devices/claim-sessions", 201, json={})
    device = request(
        a,
        "POST",
        "/devices/claim",
        201,
        json={
            "pairing_token": pair["pairing_token"],
            "hardware_id": "SIM-SMOKE-" + uuid.uuid4().hex,
            "factory_secret": os.environ["SIMULATOR_FACTORY_SECRET"],
        },
    )
    request(
        a, "POST", f"/devices/{device['id']}/assign", json={"plant_id": plant["id"]}
    )
    request(
        a,
        "PUT",
        f"/devices/{device['id']}/simulation-config",
        json={"mode": "SEMI_AUTO", "calibrated": True, "commissioned": True},
    )
    request(b, "POST", f"/devices/{device['id']}/emergency-stop", 404, json={})
    assert request(b, "GET", "/dashboard")["devices"] == []
    request(a, "GET", "/dashboard", 403, headers={"X-Tenant-ID": saved[1]["tenant_id"]})
    with transaction() as db:
        role = db.execute(text("SELECT current_user")).scalar()
        assert role == "h2t_app"
        assert (
            db.execute(
                text(
                    "SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user"
                )
            ).scalar()
            is False
        )
        scope(db, saved[1]["tenant_id"])
        assert db.scalar(select(House).where(House.id == house["id"])) is None
        scope(db, saved[0]["tenant_id"])
        assert db.scalar(select(House).where(House.id == house["id"])) is not None
    path.write_text(json.dumps({"accounts": saved, "device": device}))
    path.chmod(0o600)
    print(
        "Registration, login, garden, simulated claim, assignment and PostgreSQL RLS verified with two independent accounts."
    )
else:
    state = json.loads(path.read_text())
    account = state["accounts"][0]
    client = httpx.Client(timeout=10)
    request(
        client,
        "POST",
        "/auth/login",
        json={k: account[k] for k in ("email", "password")},
    )
    client.headers["X-Tenant-ID"] = account["tenant_id"]
    approval = None
    for _ in range(40):
        dashboard = request(client, "GET", "/dashboard")
        approval = next(
            (a for a in dashboard["approvals"] if a["status"] == "PENDING"), None
        )
        if approval:
            break
        time.sleep(1)
    assert approval, "No MQTT telemetry/approval received"
    command = request(
        client, "POST", f"/watering-approvals/{approval['id']}/approve", json={}
    )
    seen = {command["status"]}
    for _ in range(30):
        command = request(client, "GET", f"/commands/{command['id']}")
        seen.add(command["status"])
        if command["status"] == "COMPLETED":
            break
        time.sleep(1)
    assert command["status"] == "COMPLETED", command
    dashboard = request(client, "GET", "/dashboard")
    assert dashboard["sessions"]
    device = next(d for d in dashboard["devices"] if d["id"] == state["device"]["id"])
    assert device["valve_commanded_state"] is False
    print(
        "MQTT telemetry → approval → outbox → MQTT command → simulator ACK → irrigation result verified."
    )
    print("Observed command statuses:", ",".join(sorted(seen)))
