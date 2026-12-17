"""Verify platform plan assignment, quotas and claim race on PostgreSQL."""

import json
import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from h2t.models import PlatformRole

state = json.loads(Path("/tmp/h2t-verification.json").read_text())
accounts = state["accounts"]
clients = []
for account in accounts:
    client = httpx.Client(base_url="http://localhost:8000/api/v1", timeout=10)
    assert (
        client.post(
            "/auth/login", json={k: account[k] for k in ("email", "password")}
        ).status_code
        == 200
    )
    client.headers["X-Tenant-ID"] = account["tenant_id"]
    clients.append(client)
admin, other = clients
engine = create_engine(os.environ["MIGRATION_DATABASE_URL"])
with Session(engine) as db, db.begin():
    if not db.get(PlatformRole, accounts[0]["user_id"]):
        db.add(PlatformRole(user_id=accounts[0]["user_id"], role="SUPER_ADMIN"))
assert other.get("/platform/health").status_code == 403
health = admin.get("/platform/health")
assert health.status_code == 200, health.text
plan = admin.post(
    "/platform/plans",
    json={
        "name": "TEST-" + uuid.uuid4().hex[:8],
        "device_quota": 2,
        "house_quota": 1,
        "member_quota": 2,
        "retention_days": 7,
        "price_vnd": None,
    },
)
assert plan.status_code == 201, plan.text
subscription = admin.post(
    "/platform/subscriptions",
    json={
        "tenant_id": accounts[0]["tenant_id"],
        "plan_id": plan.json()["id"],
        "reason": "Automated local acceptance test",
    },
)
assert subscription.status_code == 200, subscription.text
assert admin.post("/houses", json={"name": "Exceeds quota"}).status_code == 409
assert (
    admin.post(
        f"/devices/{state['device']['id']}/emergency-stop",
        headers={"X-Tenant-ID": accounts[1]["tenant_id"]},
        json={},
    ).status_code
    == 403
)
pairs = [c.post("/devices/claim-sessions", json={}).json() for c in clients]
hardware = "SIM-RACE-" + uuid.uuid4().hex
with ThreadPoolExecutor(2) as pool:
    futures = [
        pool.submit(
            c.post,
            "/devices/claim",
            json={
                "pairing_token": pair["pairing_token"],
                "hardware_id": hardware,
                "factory_secret": os.environ["SIMULATOR_FACTORY_SECRET"],
            },
        )
        for c, pair in zip(clients, pairs)
    ]
    responses = [f.result() for f in futures]
assert sorted(r.status_code for r in responses) == [201, 409], [
    (r.status_code, r.text) for r in responses
]
expired = admin.post(
    "/platform/subscriptions",
    json={
        "tenant_id": accounts[0]["tenant_id"],
        "plan_id": plan.json()["id"],
        "expires": time.time() - 1,
        "status": "EXPIRED",
        "reason": "Expiry safety acceptance test",
    },
)
assert expired.status_code == 200
assert admin.post("/houses", json={"name": "Expired plan"}).status_code == 409
# Expiration must not lock the existing device or alter its local mode.
dashboard = admin.get("/dashboard").json()
existing = next(d for d in dashboard["devices"] if d["id"] == state["device"]["id"])
assert existing["mode"] == "SEMI_AUTO" and not existing["locked"]
print(
    "Platform authorization, manual plans, quota, subscription expiry safety and concurrent claim race verified on PostgreSQL."
)
