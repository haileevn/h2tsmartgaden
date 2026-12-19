import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from h2t.main import app
from h2t import saas
from h2t.db import transaction
from h2t.models import PlatformRole, User


@pytest.fixture
def studio_admin(accounts, monkeypatch):
    monkeypatch.setenv("PLATFORM_DATABASE_URL", os.environ["DATABASE_URL"])
    saas.admin_engine = None
    client, _ = accounts[0]
    with transaction() as db:
        user = db.scalar(select(User).where(User.email == "alice@example.test"))
        db.add(PlatformRole(user_id=user.id, role="PLATFORM_ADMIN"))
    yield client
    if saas.admin_engine:
        saas.admin_engine.dispose()
        saas.admin_engine = None


def test_firmware_studio_is_platform_admin_only(accounts, studio_admin):
    anonymous = TestClient(app)
    for client, expected in ((anonymous, 401), (accounts[1][0], 403)):
        assert client.get("/api/v1/firmware/studio/access").status_code == expected
        assert client.get("/api/v1/firmware/studio/profiles").status_code == expected
    assert studio_admin.get("/api/v1/firmware/studio/access").json() == {
        "allowed": True
    }
    response = studio_admin.get("/api/v1/firmware/studio/profiles")
    assert response.status_code == 200 and len(response.json()) == 4
    assert "no-store" in response.headers["cache-control"]


def test_studio_profile_revision_and_safe_display_validation(studio_admin):
    profiles = studio_admin.get("/api/v1/firmware/studio/profiles").json()
    board = profiles[0]
    config = board["config"]
    config["display"]["title"] = "H2T ADMIN"
    saved = studio_admin.put(
        "/api/v1/firmware/studio/profiles/" + board["board"]["id"],
        json={"expected_revision": board["revision"], "config": config},
    )
    assert saved.status_code == 200 and saved.json()["revision"] == 1
    assert (
        studio_admin.put(
            "/api/v1/firmware/studio/profiles/" + board["board"]["id"],
            json={"expected_revision": 0, "config": config},
        ).status_code
        == 409
    )
    config["display"]["title"] = "Độ ẩm"
    assert (
        studio_admin.put(
            "/api/v1/firmware/studio/profiles/" + board["board"]["id"],
            json={"expected_revision": 1, "config": config},
        ).status_code
        == 422
    )


def test_prepare_requires_platform_admin_and_matching_hardware(studio_admin, accounts):
    payload = {
        "board_id": "esp32-c3-super-mini",
        "hardware_id": "ESP32-AABBCCDDEEFF",
        "config": {
            "schema_version": 1,
            "label": "Box",
            "telemetry_seconds": 60,
            "display": {
                "title": "H2T",
                "footer": "sg.h2t.dev",
                "show_ip": True,
                "enabled": True,
                "brightness": 127,
                "refresh_seconds": 1,
            },
        },
    }
    assert (
        studio_admin.post("/api/v1/firmware/studio/prepare", json=payload).status_code
        == 409
    )
    assert (
        accounts[1][0].post("/api/v1/firmware/studio/prepare", json=payload).status_code
        == 403
    )
