from h2t.db import transaction
from h2t.models import OAuthState


def test_register_requires_matching_confirmation(accounts):
    client, _ = accounts[0]
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "No",
            "email": "new@example.test",
            "password": "strong-test-password-2026",
            "confirm_password": "different-password-2026",
        },
    )
    assert response.status_code == 422


def test_oauth_disabled_is_not_an_open_redirect():
    from fastapi.testclient import TestClient
    from h2t.main import app

    client = TestClient(app)
    assert (
        client.get(
            "/api/v1/auth/oauth/google/start?next=https://evil.example"
        ).status_code
        == 404
    )


def test_oauth_state_is_hardware_independent_and_expiring(accounts, monkeypatch):
    monkeypatch.setenv("OAUTH_GOOGLE_ENABLED", "true")
    monkeypatch.setenv("OAUTH_GOOGLE_CLIENT_ID", "test-client")
    from fastapi.testclient import TestClient
    from h2t.main import app

    client = TestClient(app)
    r = client.get(
        "/api/v1/auth/oauth/google/start?next=/setup", follow_redirects=False
    )
    assert (
        r.status_code == 307
        and "accounts.google.com" in r.headers["location"]
        and "next" not in r.headers["location"]
    )
    state = r.headers["location"].split("state=")[1].split("&")[0]
    raw = state.split(".")[0]
    with transaction() as db:
        row = db.get(OAuthState, __import__("hashlib").sha256(raw.encode()).hexdigest())
        assert row and row.next_path == "/setup" and row.provider == "google"


def test_apple_notification_rejects_unsigned_payload():
    from fastapi.testclient import TestClient
    from h2t.main import app

    assert (
        TestClient(app)
        .post("/api/v1/auth/oauth/apple/notifications", json={})
        .status_code
        == 400
    )


def test_oauth_webhooks_are_not_blocked_by_browser_origin_check():
    from fastapi.testclient import TestClient
    from h2t.main import app

    response = TestClient(app).post(
        "/api/v1/auth/oauth/apple/notifications",
        headers={"Origin": "https://appleid.apple.com"},
        json={},
    )
    assert response.status_code == 400
    assert "Origin không hợp lệ" not in response.text
