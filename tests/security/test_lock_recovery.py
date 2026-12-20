import json
import time
import uuid
from unittest.mock import Mock
import pytest
from h2t.db import transaction
from h2t.models import Device, Command, Member
from h2t.service import ingest, ack
from h2t.lock_recovery_worker import sync_lock_recoveries


def proof(recovery_id, **overrides):
    payload = dict(
        schema_version=1,
        event_id=str(uuid.uuid4()),
        boot_id="recover-boot",
        sequence=1,
        timestamp=time.time(),
        timestamp_quality="SYNCED",
        moisture_percent=30,
        sensor_quality="VALID",
        sample_age_ms=100,
        raw_adc=2400,
        mode="DISABLED",
        calibrated=True,
        commissioned=False,
        valve_commanded_state=False,
        emergency_locked=False,
        lock_recovery_id=recovery_id,
    )
    payload.update(overrides)
    return payload


def broker(confirmed=True):
    client = Mock()
    client.publish.return_value.rc = 0
    client.publish.return_value.is_published.return_value = confirmed
    return client


def prepare(garden):
    client, tenant, _, _, _, device, _ = garden
    response = client.post(
        f"/api/v1/devices/{device['id']}/lock-recovery",
        json={
            "hardware_id": device["hardware_id"],
            "confirm_valve_power_off": True,
            "confirm_fault_reviewed": True,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()["recovery_id"]


def ready(garden):
    id = prepare(garden)
    with transaction() as db:
        assert garden[5]["id"] in sync_lock_recoveries(db, broker())
        assert db.get(Command, id).status == "READY_USB"
        assert db.get(Device, garden[5]["id"]).locked
    return id


def test_owner_prepares_but_does_not_clear_or_publish_remote_unlock(garden, accounts):
    client, tenant, _, _, _, device, _ = garden
    other, _ = accounts[1]
    body = {
        "hardware_id": device["hardware_id"],
        "confirm_valve_power_off": True,
        "confirm_fault_reviewed": True,
    }
    path = f"/api/v1/devices/{device['id']}/lock-recovery"
    assert other.post(path, json=body).status_code == 404
    assert (
        client.post(
            path, json={**body, "hardware_id": "SIM-WRONG-HARDWARE"}
        ).status_code
        == 409
    )
    assert (
        client.post(path, json={**body, "confirm_fault_reviewed": False}).status_code
        == 400
    )
    id = prepare(garden)
    mqtt = broker(False)
    with transaction() as db:
        assert db.get(Device, device["id"]).locked
        assert db.get(Command, id).status == "WAITING_USB"
        sync_lock_recoveries(db, mqtt)
        assert db.get(Command, id).status == "WAITING_USB"
    args, kwargs = mqtt.publish.call_args
    assert args == (f"h2t/smartgarden/v1/devices/{device['id']}/config/desired", b"")
    assert kwargs == {"qos": 1, "retain": True}
    # Operators cannot prepare recovery.
    with transaction() as db:
        member = db.query(Member).filter_by(tenant_id=tenant).one()
        member.role = "OPERATOR"
    assert client.post(path, json=body).status_code == 403


def test_fresh_matching_usb_proof_clears_then_worker_removes_retained_lock(garden):
    id = ready(garden)
    device_id = garden[5]["id"]
    with transaction() as db:
        ingest(db, device_id, proof(id))
        assert not db.get(Device, device_id).locked
        assert db.get(Device, device_id).mode == "DISABLED"
        assert not db.get(Device, device_id).commissioned
        assert db.get(Command, id).status == "USB_CONFIRMED"
    mqtt = broker()
    with transaction() as db:
        assert not sync_lock_recoveries(db, mqtt)
        assert db.get(Command, id).status == "USB_CONFIRMED"
        calls = mqtt.publish.call_args_list
        assert calls[0].args == (
            f"h2t/smartgarden/v1/devices/{device_id}/config/desired",
            b"",
        )
        assert calls[0].kwargs == {"qos": 1, "retain": True}
        assert json.loads(calls[1].args[1]) == {
            "schema_version": 1,
            "lock_recovery_confirmed": id,
        }
        assert calls[1].kwargs == {"qos": 1, "retain": False}
        # Publishing is not completion; even repeated worker delivery waits for ACK.
        sync_lock_recoveries(db, mqtt)
        assert db.get(Command, id).status == "USB_CONFIRMED"
        # Firmware receives the non-retained confirmation and reports a fresh ACK.
        ack_report = proof(
            id, event_id=str(uuid.uuid4()), sequence=2, lock_recovery_ack=id
        )
        ingest(db, device_id, ack_report)
        assert db.get(Command, id).status == "COMPLETED"
        assert not db.get(Device, device_id).locked
        # A new lock cannot be cleared by replaying an already completed receipt.
        db.get(Device, device_id).locked = True
        report = proof(id)
        report["sequence"] = 3
        ingest(db, device_id, report)
        assert db.get(Device, device_id).locked


@pytest.mark.parametrize(
    "change",
    [
        {"mode": "AUTO"},
        {"commissioned": True},
        {"calibrated": False},
        {"sample_age_ms": 4000},
        {"sensor_quality": "INVALID"},
        {"valve_commanded_state": True},
        {"timestamp": time.time() - 1000},
        {"timestamp_quality": "UNKNOWN"},
        {"lock_recovery_id": ""},
    ],
)
def test_unsafe_stale_or_ordinary_false_report_never_clears(garden, change):
    id = ready(garden)
    report = proof(id)
    report.update(change)
    with transaction() as db:
        ingest(db, garden[5]["id"], report)
        assert db.get(Device, garden[5]["id"]).locked
        assert db.get(Command, id).status == "READY_USB"


def test_expiry_and_new_stop_cancel_recovery(garden):
    id = ready(garden)
    device_id = garden[5]["id"]
    with transaction() as db:
        db.get(Command, id).expires = time.time() - 1
        ingest(db, device_id, proof(id))
        assert db.get(Device, device_id).locked
        sync_lock_recoveries(db, broker())
        assert db.get(Command, id).status == "EXPIRED"
    id = ready(garden)
    assert (
        garden[0]
        .post(f"/api/v1/devices/{device_id}/emergency-stop", json={})
        .status_code
        == 200
    )
    with transaction() as db:
        assert db.get(Command, id).status == "EXPIRED"
        report = proof(id)
        report["sequence"] = 2
        ingest(db, device_id, report)
        assert db.get(Device, device_id).locked


def test_new_emergency_after_usb_confirmation_cannot_clear_retained_stop(garden):
    id = ready(garden)
    with transaction() as db:
        ingest(db, garden[5]["id"], proof(id))
        db.get(Device, garden[5]["id"]).locked = True
        mqtt = broker()
        sync_lock_recoveries(db, mqtt)
        assert db.get(Command, id).status == "EXPIRED"
        mqtt.publish.assert_not_called()


def test_wrong_device_and_generic_ack_are_rejected(garden, accounts):
    id = ready(garden)
    other, _ = accounts[1]
    session = other.post("/api/v1/devices/claim-sessions", json={}).json()
    import os

    device = other.post(
        "/api/v1/devices/claim",
        json={
            "pairing_token": session["pairing_token"],
            "hardware_id": "SIM-OTHER-RECOVERY",
            "factory_secret": os.environ["SIMULATOR_FACTORY_SECRET"],
        },
    ).json()
    with transaction() as db:
        db.get(Device, device["id"]).locked = True
        ingest(db, device["id"], proof(id))
        assert db.get(Device, device["id"]).locked
        with pytest.raises(ValueError, match="physical USB"):
            ack(db, garden[5]["id"], {"command_id": id, "status": "COMPLETED"})
