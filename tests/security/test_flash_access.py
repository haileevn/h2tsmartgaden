import os
import json
from pathlib import Path
import pytest
from sqlalchemy import select
from h2t import saas
from h2t.db import transaction
from h2t.models import User, PlatformRole, FlashAccessAudit, Member


@pytest.fixture
def admin(accounts, monkeypatch):
    monkeypatch.setenv("PLATFORM_DATABASE_URL", os.environ["DATABASE_URL"])
    saas.admin_engine = None
    client, _ = accounts[0]
    with transaction() as db:
        user = db.scalar(select(User).where(User.email == "alice@example.test"))
        db.add(PlatformRole(user_id=user.id, role="SUPER_ADMIN"))
    yield client
    if saas.admin_engine:
        saas.admin_engine.dispose()
        saas.admin_engine = None


def user_id(email):
    with transaction() as db:
        return db.scalar(select(User.id).where(User.email == email))


def test_anonymous_manifest_files_and_authorize_require_login():
    from fastapi.testclient import TestClient
    from h2t.main import app

    client = TestClient(app)
    for path in [
        "/api/v1/firmware/access",
        "/api/v1/firmware/manifest",
        "/api/v1/firmware/files/41409ae769047f23/firmware.bin",
    ]:
        response = client.get(path)
        assert response.status_code == 401
        assert "no-store" in response.headers["cache-control"]
    assert (
        client.post(
            "/api/v1/firmware/authorize", json={"release_id": "41409ae769047f23"}
        ).status_code
        == 401
    )


def test_default_owner_and_tenant_admin_have_no_flash_permission(accounts):
    client, tenant = accounts[0]
    assert client.get("/api/v1/firmware/access").status_code == 403
    with transaction() as db:
        db.get(Member, (tenant, user_id("alice@example.test"))).role = "ADMIN"
    assert client.get("/api/v1/firmware/manifest").status_code == 403
    assert client.get("/api/v1/platform/flash-access").status_code == 403


def test_only_platform_admin_can_grant_and_grant_does_not_change_role(accounts, admin):
    target = user_id("bob@example.test")
    ordinary = accounts[1][0]
    url = f"/api/v1/platform/users/{target}/flash-access"
    assert ordinary.put(url, json={"enabled": True}).status_code == 403
    assert admin.put(url, json={"enabled": True}).status_code == 200
    assert ordinary.get("/api/v1/firmware/access").json() == {
        "allowed": True,
        "can_manage": False,
    }
    assert ordinary.get("/api/v1/platform/flash-access").status_code == 403
    assert ordinary.put(url, json={"enabled": False}).status_code == 403
    with transaction() as db:
        assert db.get(PlatformRole, target) is None


def test_grant_and_revoke_apply_to_existing_session_and_all_assets(accounts, admin):
    client = accounts[1][0]
    target = user_id("bob@example.test")
    root = Path(__file__).resolve().parents[2] / "firmware/releases/h2t-smart-pot-c3"
    manifest = json.loads((root / "manifest.json").read_text())
    assert (
        admin.put(
            f"/api/v1/platform/users/{target}/flash-access", json={"enabled": True}
        ).status_code
        == 200
    )
    response = client.get("/api/v1/firmware/manifest")
    assert response.status_code == 200
    for file in manifest["files"]:
        response = client.get(file["url"])
        assert response.status_code == 200
        assert (
            "private" in response.headers["cache-control"]
            and "no-store" in response.headers["cache-control"]
        )
        assert (
            response.content
            == (root / manifest["release_id"] / file["name"]).read_bytes()
        )
    assert (
        client.post(
            "/api/v1/firmware/authorize", json={"release_id": manifest["release_id"]}
        ).status_code
        == 200
    )
    assert (
        admin.put(
            f"/api/v1/platform/users/{target}/flash-access", json={"enabled": False}
        ).status_code
        == 200
    )
    assert client.get("/api/v1/firmware/access").status_code == 403
    assert client.get("/api/v1/firmware/manifest").status_code == 403
    assert client.get(manifest["files"][0]["url"]).status_code == 403
    assert (
        client.post(
            "/api/v1/firmware/authorize", json={"release_id": manifest["release_id"]}
        ).status_code
        == 403
    )
    with transaction() as db:
        actions = list(
            db.scalars(
                select(FlashAccessAudit.action).where(
                    FlashAccessAudit.target_user_id == target
                )
            )
        )
        assert actions == ["flash.grant", "flash.authorize", "flash.revoke"]


def test_admin_access_automatic_and_cannot_revoke_platform_role(admin):
    assert admin.get("/api/v1/firmware/access").json()["can_manage"] is True
    assert admin.get("/api/v1/firmware/manifest").status_code == 200
    assert (
        admin.put(
            f"/api/v1/platform/users/{user_id('alice@example.test')}/flash-access",
            json={"enabled": False},
        ).status_code
        == 409
    )


def test_unknown_account_and_release_rejected(admin):
    assert (
        admin.put(
            "/api/v1/platform/users/unknown/flash-access", json={"enabled": True}
        ).status_code
        == 404
    )
    assert (
        admin.get("/api/v1/firmware/files/aaaaaaaaaaaaaaaa/firmware.bin").status_code
        == 404
    )
    assert (
        admin.get("/api/v1/firmware/files/41409ae769047f23/../../.env").status_code
        != 200
    )
    assert (
        admin.post(
            "/api/v1/firmware/authorize", json={"release_id": "aaaaaaaaaaaaaaaa"}
        ).status_code
        == 409
    )


def test_user_search_is_admin_only_and_scoped_to_query(accounts, admin):
    assert (
        accounts[1][0].get("/api/v1/platform/flash-access?q=alice").status_code == 403
    )
    data = admin.get("/api/v1/platform/flash-access?q=bob").json()
    assert [u["email"] for u in data["users"]] == ["bob@example.test"]
    assert "password_hash" not in data["users"][0]


def test_access_removed_after_logout(accounts, admin):
    client = accounts[1][0]
    assert (
        admin.put(
            f"/api/v1/platform/users/{user_id('bob@example.test')}/flash-access",
            json={"enabled": True},
        ).status_code
        == 200
    )
    assert client.get("/api/v1/firmware/access").status_code == 200
    client.post("/api/v1/auth/logout", json={})
    assert client.get("/api/v1/firmware/manifest").status_code == 401
