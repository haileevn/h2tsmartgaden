import os
import tempfile
import pytest
from cryptography.fernet import Fernet

os.environ["DATABASE_URL"] = "sqlite:///" + tempfile.mktemp(
    prefix="h2t-test-", suffix=".db"
)
os.environ["COOKIE_SECURE"] = "false"
os.environ.pop("REDIS_URL", None)
os.environ["CREDENTIAL_KEY"] = Fernet.generate_key().decode()
os.environ["ALLOW_SIMULATOR_CLAIM"] = "true"
os.environ["SIMULATOR_FACTORY_SECRET"] = "test-only-factory-secret-long-enough"

from fastapi.testclient import TestClient
from h2t.main import app
from h2t.db import Base, engine
from h2t.security import attempts


@pytest.fixture(autouse=True)
def database():
    Base.metadata.create_all(engine)
    attempts.clear()
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def accounts():
    result = []
    for name in ("alice", "bob"):
        client = TestClient(app)
        account = {
            "name": name,
            "email": name + "@example.test",
            "password": "strong-test-password-2026",
            "confirm_password": "strong-test-password-2026",
        }
        response = client.post("/api/v1/auth/register", json=account)
        assert response.status_code == 201, response.text
        tenant = response.json()["tenant_id"]
        assert (
            client.post(
                "/api/v1/auth/login",
                json={k: account[k] for k in ("email", "password")},
            ).status_code
            == 200
        )
        client.headers["X-Tenant-ID"] = tenant
        result.append((client, tenant))
    yield result
    for client, _ in result:
        client.close()


@pytest.fixture
def garden(accounts):
    client, tenant = accounts[0]
    house = client.post("/api/v1/houses", json={"name": "Nhà A"}).json()
    zone = client.post(
        "/api/v1/zones", json={"name": "Sân thượng", "house_id": house["id"]}
    ).json()
    plant = client.post(
        "/api/v1/plants",
        json={"name": "Mai vàng", "house_id": house["id"], "zone_id": zone["id"]},
    ).json()
    pair = client.post("/api/v1/devices/claim-sessions", json={}).json()
    payload = {
        "pairing_token": pair["pairing_token"],
        "hardware_id": "SIM-ESP32-001",
        "factory_secret": os.environ["SIMULATOR_FACTORY_SECRET"],
    }
    device = client.post("/api/v1/devices/claim", json=payload).json()
    assert "id" in device, device
    assert (
        client.post(
            f"/api/v1/devices/{device['id']}/assign", json={"plant_id": plant["id"]}
        ).status_code
        == 200
    )
    assert (
        client.put(
            f"/api/v1/devices/{device['id']}/simulation-config",
            json={"mode": "SEMI_AUTO", "calibrated": True, "commissioned": True},
        ).status_code
        == 200
    )
    return client, tenant, house, zone, plant, device, payload
