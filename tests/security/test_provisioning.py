import os
import time
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from h2t.main import app
from h2t import saas
from h2t.db import transaction
from h2t.models import (
    FactoryIdentity,
    User,
    PlatformRole,
    ProvisionTicket,
    Device,
    Member,
)
from h2t.security import digest

HARDWARE = "ESP32C3-AABBCCDDEEFF"
SECRET = "ab" * 32


@pytest.fixture
def provisioning(accounts, monkeypatch, tmp_path):
    monkeypatch.setenv("PLATFORM_DATABASE_URL", os.environ["DATABASE_URL"])
    ca = tmp_path / "ca.pem"
    ca.write_text(
        (
            Path(__file__).resolve().parents[2]
            / "firmware/h2t-smart-pot-c3/src/cloud_ca.h"
        )
        .read_text()
        .split('R"PEM(')[1]
        .split(')PEM"')[0]
    )
    monkeypatch.setenv("DEVICE_MQTT_CA", str(ca))
    saas.admin_engine = None
    with transaction() as db:
        db.add(FactoryIdentity(hardware_id=HARDWARE, secret_hash=digest(SECRET)))
    yield accounts
    if saas.admin_engine:
        saas.admin_engine.dispose()
        saas.admin_engine = None


def ticket(client, hardware=HARDWARE):
    r = client.post("/api/v1/provisioning/tickets", json={"hardware_id": hardware})
    assert r.status_code == 201, r.text
    return {
        "hardware_id": hardware,
        "factory_secret": SECRET,
        "pairing_token": r.json()["pairing_token"],
    }


def test_bootstrap_retry_and_ownership_isolation(provisioning):
    a, b = [entry[0] for entry in provisioning]
    request = ticket(a)
    device_client = TestClient(app)
    first = device_client.post("/api/v1/provisioning/bootstrap", json=request)
    assert first.status_code == 200, first.text
    assert "no-store" in first.headers["cache-control"]
    result = first.json()
    assert result["mqtt_host"] == "sg.h2t.dev"
    assert len(result["mqtt_pass"]) >= 40
    assert "CERTIFICATE" in result["ca"]
    assert (
        device_client.post("/api/v1/provisioning/bootstrap", json=request).json()
        == result
    )
    with transaction() as db:
        devices = db.scalars(select(Device)).all()
        assert len(devices) == 1
        assert devices[0].tenant_id == provisioning[0][1]
        assert devices[0].mode == "DISABLED" and not devices[0].commissioned
    other = ticket(b)
    assert (
        device_client.post("/api/v1/provisioning/bootstrap", json=other).status_code
        == 409
    )
    other["tenant_id"] = provisioning[0][1]
    assert (
        device_client.post("/api/v1/provisioning/bootstrap", json=other).status_code
        == 422
    )


def test_proof_hardware_expiry_and_revocation(provisioning):
    client, tenant = provisioning[0]
    payload = ticket(client)
    device = TestClient(app)
    bad = {**payload, "factory_secret": "cc" * 32}
    assert device.post("/api/v1/provisioning/bootstrap", json=bad).status_code == 403
    with transaction() as db:
        db.scalar(select(ProvisionTicket)).expires = time.time() - 1
    assert (
        device.post("/api/v1/provisioning/bootstrap", json=payload).status_code == 409
    )
    payload = ticket(client)
    with transaction() as db:
        member = db.scalar(select(Member).where(Member.tenant_id == tenant))
        member.role = "VIEWER"
    assert (
        client.post(
            "/api/v1/provisioning/tickets", json={"hardware_id": HARDWARE}
        ).status_code
        == 403
    )
    assert (
        device.post("/api/v1/provisioning/bootstrap", json=payload).status_code == 403
    )
    with transaction() as db:
        db.get(FactoryIdentity, HARDWARE).revoked = True
    assert (
        device.post("/api/v1/provisioning/bootstrap", json=payload).status_code == 403
    )


def test_hardware_binding_and_quota_do_not_consume_ticket(provisioning):
    client, tenant = provisioning[0]
    payload = ticket(client)
    with transaction() as db:
        db.add(
            FactoryIdentity(
                hardware_id="ESP32C3-112233445566", secret_hash=digest(SECRET)
            )
        )
    device = TestClient(app)
    assert (
        device.post(
            "/api/v1/provisioning/bootstrap",
            json={**payload, "hardware_id": "ESP32C3-112233445566"},
        ).status_code
        == 409
    )
    from h2t.models import Tenant

    with transaction() as db:
        db.get(Tenant, tenant).device_quota = 0
    assert (
        device.post("/api/v1/provisioning/bootstrap", json=payload).status_code == 409
    )
    with transaction() as db:
        assert not db.scalar(select(ProvisionTicket)).receipt_encrypted
        db.get(Tenant, tenant).device_quota = 30
    assert (
        device.post("/api/v1/provisioning/bootstrap", json=payload).status_code == 200
    )


def test_factory_registration_requires_flash_permission_and_never_rotates(provisioning):
    client = provisioning[0][0]
    payload = {"hardware_id": "ESP32C3-112233445566", "factory_secret": SECRET}
    url = "/api/v1/firmware/factory-register"
    assert client.post(url, json=payload).status_code == 403
    with transaction() as db:
        user = db.scalar(select(User).where(User.email == "alice@example.test"))
        db.add(PlatformRole(user_id=user.id, role="SUPER_ADMIN"))
    assert client.post(url, json=payload).status_code == 200
    assert client.post(url, json=payload).status_code == 200
    assert (
        client.post(url, json={**payload, "factory_secret": "cc" * 32}).status_code
        == 409
    )
    assert (
        client.post(url, json={**payload, "hardware_id": "../../foo"}).status_code
        == 422
    )


@pytest.mark.parametrize("prefix", ["ESP32", "ESP32S2", "ESP32S3"])
def test_bootstrap_accepts_all_supported_hardware_families(provisioning, prefix):
    client = provisioning[0][0]
    hardware = prefix + "-112233445566"
    with transaction() as db:
        db.add(FactoryIdentity(hardware_id=hardware, secret_hash=digest(SECRET)))
    payload = ticket(client, hardware)
    response = TestClient(app).post("/api/v1/provisioning/bootstrap", json=payload)
    assert response.status_code == 200, response.text
