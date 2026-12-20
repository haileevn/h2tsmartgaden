import time
import uuid
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from h2t.main import app
from h2t.db import transaction
from h2t.models import User, Device, Pairing, Member
from h2t.service import ingest, ack


def reading(moisture=22, **extra):
    return {
        "schema_version": 1,
        "event_id": str(uuid.uuid4()),
        "boot_id": "test-boot",
        "sequence": 1,
        "timestamp": time.time(),
        "timestamp_quality": "SYNCED",
        "moisture_percent": moisture,
        "sensor_quality": "VALID",
        **extra,
    }


def dry(garden):
    device = garden[5]
    with transaction() as db:
        ingest(db, device["id"], reading())
    return garden[0].get("/api/v1/dashboard").json()["approvals"][0]


def test_registration_personal_tenant_password_hash(accounts):
    with transaction() as db:
        users = db.scalars(select(User)).all()
        assert len(users) == 2
        assert all(u.password_hash.startswith("$argon2id$") for u in users)
        assert len(db.scalars(select(Member)).all()) == 2


def test_anonymous_denied():
    client = TestClient(app)
    assert (
        client.get("/api/v1/dashboard", headers={"X-Tenant-ID": "random"}).status_code
        == 401
    )


def test_tenant_header_cannot_select_another_account(accounts):
    (a, ta), (b, tb) = accounts
    assert a.get("/api/v1/dashboard", headers={"X-Tenant-ID": tb}).status_code == 403
    assert b.get("/api/v1/dashboard", headers={"X-Tenant-ID": ta}).status_code == 403
    assert len(a.get("/api/v1/tenants").json()) == 1


def test_cross_tenant_resources_and_control(garden, accounts):
    a, ta, house, zone, plant, device, _ = garden
    b, tb = accounts[1]
    assert b.get("/api/v1/dashboard").json()["devices"] == []
    assert (
        b.post("/api/v1/zones", json={"name": "x", "house_id": house["id"]}).status_code
        == 404
    )
    assert (
        b.post(
            f"/api/v1/devices/{device['id']}/assign", json={"plant_id": plant["id"]}
        ).status_code
        == 404
    )
    assert (
        b.post(f"/api/v1/devices/{device['id']}/emergency-stop", json={}).status_code
        == 404
    )
    approval = dry(garden)
    assert (
        b.post(
            f"/api/v1/watering-approvals/{approval['id']}/approve", json={}
        ).status_code
        == 404
    )


def test_cross_tenant_foreign_key(garden, accounts):
    with pytest.raises(IntegrityError):
        with transaction() as db:
            db.add(
                Device(
                    tenant_id=accounts[1][1],
                    hardware_id="SIM-CROSS-DB",
                    code="test-cross-db",
                    credential_hash="x",
                    credential_encrypted="x",
                    plant_id=garden[4]["id"],
                )
            )


def test_claim_single_use_and_global_identity(garden, accounts):
    client, _, _, _, _, device, payload = garden
    assert client.post("/api/v1/devices/claim", json=payload).status_code == 409
    b, _ = accounts[1]
    pair = b.post("/api/v1/devices/claim-sessions", json={}).json()
    assert (
        b.post(
            "/api/v1/devices/claim",
            json={**payload, "pairing_token": pair["pairing_token"]},
        ).status_code
        == 409
    )
    with transaction() as db:
        assert len(db.scalars(select(Device)).all()) == 1


def test_expired_claim_token_and_factory_proof(accounts):
    client, tenant = accounts[0]
    pair = client.post("/api/v1/devices/claim-sessions", json={}).json()
    with transaction() as db:
        db.scalar(select(Pairing)).expires = time.time() - 1
    payload = {
        "pairing_token": pair["pairing_token"],
        "hardware_id": "SIM-EXPIRED",
        "factory_secret": "test-only-factory-secret-long-enough",
    }
    assert client.post("/api/v1/devices/claim", json=payload).status_code == 409
    assert (
        client.post(
            "/api/v1/devices/claim",
            json={
                **payload,
                "factory_secret": "wrong-secret-that-has-thirty-two-chars",
            },
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/devices/claim",
            json={**payload, "hardware_id": "AA:BB:CC:DD:EE:FF"},
        ).status_code
        == 403
    )


def test_telemetry_dedup_and_approval_idempotency(garden):
    payload = reading()
    with transaction() as db:
        ingest(db, garden[5]["id"], payload)
    with transaction() as db:
        ingest(db, garden[5]["id"], payload)
    client = garden[0]
    dashboard = client.get("/api/v1/dashboard").json()
    assert len(dashboard["approvals"]) == 1 and len(dashboard["tasks"]) == 1
    id = dashboard["approvals"][0]["id"]
    first = client.post(f"/api/v1/watering-approvals/{id}/approve", json={})
    second = client.post(f"/api/v1/watering-approvals/{id}/approve", json={})
    assert first.status_code == second.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    assert first.json()["status"] == "QUEUED"


def test_stale_sensor_and_offline_cannot_approve(garden):
    approval = dry(garden)
    with transaction() as db:
        db.get(Device, garden[5]["id"]).last_seen = time.time() - 100
    assert (
        garden[0]
        .post(f"/api/v1/watering-approvals/{approval['id']}/approve", json={})
        .status_code
        == 409
    )


def test_skip_keeps_task(garden):
    approval = dry(garden)
    assert (
        garden[0]
        .post(f"/api/v1/watering-approvals/{approval['id']}/skip", json={})
        .status_code
        == 200
    )
    tasks = garden[0].get("/api/v1/dashboard").json()["tasks"]
    assert len(tasks) == 1 and tasks[0]["status"] == "OPEN"


def test_historical_telemetry_not_live(garden):
    with transaction() as db:
        ingest(db, garden[5]["id"], reading(timestamp=time.time() - 3600))
    dashboard = garden[0].get("/api/v1/dashboard").json()
    assert dashboard["approvals"] == []
    assert dashboard["devices"][0]["last_seen"] is None


def test_invalid_sensor_telemetry_keeps_device_online_without_fake_moisture(garden):
    with transaction() as db:
        ingest(
            db,
            garden[5]["id"],
            reading(moisture=None, sensor_quality="INVALID", raw_adc=0),
        )
    device = garden[0].get("/api/v1/dashboard").json()["devices"][0]
    assert device["last_seen"] is not None
    assert device["moisture"] is None
    assert device["sensor_quality"] == "INVALID"


def test_reported_calibration_does_not_unlock_or_create_watering_tasks(
    garden, accounts
):
    id = garden[5]["id"]
    with transaction() as db:
        db.get(Device, id).locked = True
        ingest(
            db,
            id,
            reading(
                mode="DISABLED",
                calibrated=True,
                commissioned=False,
                emergency_locked=False,
            ),
        )
    dashboard = garden[0].get("/api/v1/dashboard").json()
    device = dashboard["devices"][0]
    assert device["mode"] == "DISABLED"
    assert device["calibrated"] and not device["commissioned"] and device["locked"]
    assert not dashboard["approvals"] and not dashboard["tasks"]
    assert not accounts[1][0].get("/api/v1/dashboard").json()["devices"]
    with transaction() as db:
        ingest(db, id, reading(mode="AUTO", commissioned=True, sequence=0))
        ingest(
            db,
            id,
            reading(
                mode="AUTO", commissioned=True, sequence=2, timestamp=time.time() - 3600
            ),
        )
    assert garden[0].get("/api/v1/dashboard").json()["devices"][0]["mode"] == "DISABLED"


def test_stale_sample_is_online_but_cannot_be_watering_evidence(garden):
    with transaction() as db:
        ingest(db, garden[5]["id"], reading(sample_age_ms=16000))
    dashboard = garden[0].get("/api/v1/dashboard").json()
    assert dashboard["devices"][0]["last_seen"] is not None
    assert dashboard["devices"][0]["sensor_quality"] == "STALE"
    assert dashboard["devices"][0]["moisture"] is None
    assert not dashboard["approvals"] and not dashboard["tasks"]


def test_emergency_stop_requires_ack_and_blocks_open(garden):
    approval = dry(garden)
    stopped = (
        garden[0]
        .post(f"/api/v1/devices/{garden[5]['id']}/emergency-stop", json={})
        .json()
    )
    assert stopped["confirmation"] == "PENDING_DEVICE_ACK"
    assert (
        garden[0]
        .post(f"/api/v1/watering-approvals/{approval['id']}/approve", json={})
        .status_code
        == 409
    )


def test_ack_not_publish_and_task_needs_fresh_evidence(garden):
    approval = dry(garden)
    command = (
        garden[0]
        .post(f"/api/v1/watering-approvals/{approval['id']}/approve", json={})
        .json()
    )
    with transaction() as db:
        ack(
            db,
            garden[5]["id"],
            {"command_id": command["id"], "status": "COMPLETED", "moisture_after": 60},
        )
    assert garden[0].get("/api/v1/dashboard").json()["tasks"][0]["status"] == "OPEN"
    with transaction() as db:
        ingest(db, garden[5]["id"], reading(65, sequence=2))
    assert garden[0].get("/api/v1/dashboard").json()["tasks"][0]["status"] == "RESOLVED"
    with transaction() as db:
        ack(
            db, garden[5]["id"], {"command_id": command["id"], "status": "ACKNOWLEDGED"}
        )
    assert (
        garden[0].get(f"/api/v1/commands/{command['id']}").json()["status"]
        == "COMPLETED"
    )


def test_cross_tenant_websocket(accounts):
    (a, ta), (b, tb) = accounts
    with pytest.raises(WebSocketDisconnect):
        with a.websocket_connect("/api/v1/ws/" + tb) as ws:
            ws.receive_json()


def test_logout_revokes_session(accounts):
    client, _ = accounts[0]
    assert client.post("/api/v1/auth/logout", json={}).status_code == 200
    assert client.get("/api/v1/tenants").status_code == 401


def test_viewer_and_operator_permissions(garden, accounts):
    from h2t.models import Member

    a, tenant, *_ = garden
    b, _ = accounts[1]
    with transaction() as db:
        user = db.scalar(select(User).where(User.email == "bob@example.test"))
        db.add(Member(tenant_id=tenant, user_id=user.id, role="VIEWER"))
    b.headers["X-Tenant-ID"] = tenant
    assert b.get("/api/v1/dashboard").status_code == 200
    assert b.post("/api/v1/houses", json={"name": "forbidden"}).status_code == 403
    assert (
        b.post(f"/api/v1/devices/{garden[5]['id']}/emergency-stop", json={}).status_code
        == 403
    )
    with transaction() as db:
        db.get(Member, (tenant, user.id)).role = "OPERATOR"
    assert b.post("/api/v1/houses", json={"name": "forbidden"}).status_code == 403
    assert (
        b.post(f"/api/v1/devices/{garden[5]['id']}/emergency-stop", json={}).status_code
        == 200
    )


def test_invitation_bound_to_email_single_use(accounts):
    (a, tenant), (b, _) = accounts
    invitation = a.post(
        f"/api/v1/tenants/{tenant}/invite",
        json={"email": "bob@example.test", "role": "VIEWER"},
    ).json()
    body = {"token": invitation["invitation_token"]}
    assert (
        a.post(f"/api/v1/tenants/{tenant}/accept-invitation", json=body).status_code
        == 403
    )
    assert (
        b.post(f"/api/v1/tenants/{tenant}/accept-invitation", json=body).status_code
        == 200
    )
    assert (
        b.post(f"/api/v1/tenants/{tenant}/accept-invitation", json=body).status_code
        == 403
    )
    b.headers["X-Tenant-ID"] = tenant
    assert b.get("/api/v1/dashboard").status_code == 200
    assert b.post("/api/v1/houses", json={"name": "forbidden"}).status_code == 403


def test_password_reset_single_use_revokes_sessions(accounts):
    import json
    import os
    from cryptography.fernet import Fernet
    from h2t.models import MailOutbox

    a, _ = accounts[0]
    assert (
        a.post(
            "/api/v1/auth/forgot-password", json={"email": "alice@example.test"}
        ).status_code
        == 200
    )
    with transaction() as db:
        mail = db.scalar(select(MailOutbox))
        payload = json.loads(
            Fernet(os.environ["CREDENTIAL_KEY"].encode()).decrypt(
                mail.encrypted_payload.encode()
            )
        )
    body = {"token": payload["token"], "password": "new-secure-password-2026"}
    assert a.post("/api/v1/auth/reset-password", json=body).status_code == 200
    assert a.get("/api/v1/tenants").status_code == 401
    assert a.post("/api/v1/auth/reset-password", json=body).status_code == 409
    assert (
        a.post(
            "/api/v1/auth/login",
            json={"email": "alice@example.test", "password": body["password"]},
        ).status_code
        == 200
    )


def test_platform_denied_without_platform_role(accounts):
    a, _ = accounts[0]
    assert a.get("/api/v1/platform/health").status_code == 403
    assert (
        a.post(
            "/api/v1/platform/plans",
            json={
                "name": "PRO",
                "device_quota": 100,
                "house_quota": 10,
                "member_quota": 10,
                "retention_days": 30,
            },
        ).status_code
        == 403
    )


def test_manual_watered_needs_soak_and_fresh_evidence(garden):
    from h2t.models import TaskEvidence

    dry(garden)
    client = garden[0]
    task = client.get("/api/v1/dashboard").json()["tasks"][0]
    assert (
        client.post(
            f"/api/v1/watering-tasks/{task['id']}/manual-watered", json={}
        ).json()["status"]
        == "PENDING_VERIFICATION"
    )
    with transaction() as db:
        ingest(db, garden[5]["id"], reading(65, sequence=2))
    assert (
        client.get("/api/v1/dashboard").json()["tasks"][0]["status"]
        == "PENDING_VERIFICATION"
    )
    with transaction() as db:
        db.scalar(select(TaskEvidence)).verify_after = time.time() - 1
        ingest(db, garden[5]["id"], reading(65, sequence=3))
    assert client.get("/api/v1/dashboard").json()["tasks"][0]["status"] == "RESOLVED"


def test_snooze_deduplicates_active_dry_event(garden):
    approval = dry(garden)
    client = garden[0]
    assert (
        client.post(
            f"/api/v1/watering-approvals/{approval['id']}/snooze", json={"minutes": 15}
        ).status_code
        == 200
    )
    with transaction() as db:
        ingest(db, garden[5]["id"], reading(sequence=2))
    assert len(client.get("/api/v1/dashboard").json()["approvals"]) == 1


def test_telegram_callback_requires_current_membership(garden, accounts):
    from fastapi import HTTPException
    from h2t.models import TelegramAccount
    from h2t.telegram import approval_context

    approval = dry(garden)
    with transaction() as db:
        user = db.scalar(select(User).where(User.email == "bob@example.test"))
        db.add(TelegramAccount(telegram_id="1234", user_id=user.id))
    with pytest.raises(HTTPException):
        approval_context("1234", approval["id"])


def test_invalid_irrigation_limits_rejected(garden):
    client = garden[0]
    plant = garden[4]
    assert (
        client.put(
            f"/api/v1/plants/{plant['id']}/irrigation-rule", json={"pulse_seconds": 31}
        ).status_code
        == 422
    )
    assert (
        client.put(
            f"/api/v1/plants/{plant['id']}/irrigation-rule",
            json={"start_threshold": 80, "target_moisture": 60},
        ).status_code
        == 422
    )


def test_sensor_nan_and_future_timestamp_rejected(garden):
    with pytest.raises(ValueError):
        with transaction() as db:
            ingest(db, garden[5]["id"], reading(float("nan")))
    with transaction() as db:
        ingest(db, garden[5]["id"], reading(timestamp=time.time() + 3600))
    assert garden[0].get("/api/v1/dashboard").json()["approvals"] == []


def test_manual_mode_has_same_safety_and_dedup(garden):
    client = garden[0]
    device = garden[5]
    plant = garden[4]
    with transaction() as db:
        db.get(Device, device["id"]).mode = "MANUAL"
        ingest(db, device["id"], reading())
    first = client.post(f"/api/v1/plants/{plant['id']}/water", json={})
    assert first.status_code == 200, first.text
    second = client.post(f"/api/v1/plants/{plant['id']}/water", json={})
    assert second.json()["id"] == first.json()["id"]
    assert (
        client.post(f"/api/v1/plants/{plant['id']}/stop", json={}).json()[
            "confirmation"
        ]
        == "PENDING_DEVICE_ACK"
    )
    with transaction() as db:
        db.get(Device, device["id"]).locked = True
    assert (
        client.post(f"/api/v1/plants/{plant['id']}/water", json={}).status_code == 409
    )


def test_refresh_rotates_and_revokes_old_session(accounts):
    client, _ = accounts[0]
    old = client.cookies.get("h2t_session")
    assert client.post("/api/v1/auth/refresh", json={}).status_code == 200
    assert client.cookies.get("h2t_session") != old
    assert client.get("/api/v1/tenants").status_code == 200
    anonymous = TestClient(app)
    anonymous.cookies.set("h2t_session", old)
    assert anonymous.get("/api/v1/tenants").status_code == 401


def test_emergency_ack_does_not_create_irrigation_session(garden):
    response = (
        garden[0]
        .post(f"/api/v1/devices/{garden[5]['id']}/emergency-stop", json={})
        .json()
    )
    with transaction() as db:
        ack(
            db,
            garden[5]["id"],
            {
                "command_id": response["command"]["id"],
                "status": "COMPLETED",
                "valve_commanded_state": False,
            },
        )
    dashboard = garden[0].get("/api/v1/dashboard").json()
    assert dashboard["sessions"] == []
    assert dashboard["devices"][0]["valve_commanded_state"] is False
