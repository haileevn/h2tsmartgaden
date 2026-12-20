import time
import uuid
import pytest
from pydantic import ValidationError
from h2t.db import transaction
from h2t.models import Device
from h2t.service import ingest
from h2t.contracts import TelemetryContract
from h2t.irrigation_config import RuleInput


def sample(config, seq=1, moisture=35, **extra):
    return {
        "schema_version": 1,
        "event_id": str(uuid.uuid4()),
        "boot_id": "rules-test",
        "sequence": seq,
        "timestamp": time.time(),
        "timestamp_quality": "SYNCED",
        "sensor_quality": "VALID",
        "mode": config["irrigation_mode"],
        "commissioned": True,
        "calibrated": True,
        "moisture_percent": moisture,
        "irrigation_config": config,
        **extra,
    }


def test_reported_thresholds_create_approval_and_target_is_tenant_scoped(
    garden, accounts
):
    client, _, _, _, _, device, _ = garden
    config = RuleInput(
        irrigation_mode="SEMI_AUTO",
        start_threshold=40,
        target_moisture=70,
        pulse_seconds=5,
    ).model_dump()
    with transaction() as db:
        ingest(db, device["id"], sample(config))
    dashboard = client.get("/api/v1/dashboard").json()
    assert (
        len(dashboard["approvals"]) == 1
    )  # 35% is below 40%, despite being above old 30%.
    assert dashboard["devices"][0]["irrigation_config"]["target_moisture"] == 70
    assert accounts[1][0].get("/api/v1/dashboard").json()["devices"] == []
    approval = dashboard["approvals"][0]
    assert (
        accounts[1][0]
        .post(f"/api/v1/watering-approvals/{approval['id']}/approve", json={})
        .status_code
        == 404
    )
    command = client.post(
        f"/api/v1/watering-approvals/{approval['id']}/approve", json={}
    ).json()
    assert command["payload"]["target"] == 70
    with transaction() as db:
        ingest(db, device["id"], sample(config, 2, 65))
    assert client.get("/api/v1/dashboard").json()["tasks"][0]["status"] != "RESOLVED"
    with transaction() as db:
        ingest(db, device["id"], sample(config, 3, 70))
    assert client.get("/api/v1/dashboard").json()["tasks"][0]["status"] == "RESOLVED"


def test_historical_replay_and_invalid_settings_cannot_replace_reported_config(garden):
    device_id = garden[5]["id"]
    config = RuleInput(
        irrigation_mode="SEMI_AUTO", start_threshold=40, target_moisture=70
    ).model_dump()
    with transaction() as db:
        ingest(db, device_id, sample(config, 2))
        ingest(db, device_id, sample({**config, "start_threshold": 20}, 1))
        ingest(
            db,
            device_id,
            sample({**config, "start_threshold": 20}, 3, timestamp=time.time() - 200),
        )
        assert db.get(Device, device_id).irrigation_config == config
    with pytest.raises(ValueError):
        with transaction() as db:
            ingest(db, device_id, sample(config, 4, mode="AUTO"))
    with pytest.raises(ValidationError):
        TelemetryContract.model_validate(sample({**config, "pulse_seconds": 31}, 5))
