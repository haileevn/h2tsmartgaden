"""Apple callback tests use generated keys; never contact Apple or use real credentials."""

import asyncio
import base64
import hashlib
import time
from urllib.parse import parse_qs, urlparse
import pytest
import httpx
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from fastapi import HTTPException
from fastapi.testclient import TestClient
from jose import jwt
from sqlalchemy import func, select
from h2t.main import app
from h2t import oauth
from h2t.db import transaction
from h2t.models import User, Plan, Subscription, OAuthIdentity, OAuthState, LoginSession


def unsigned(value):
    return (
        base64.urlsafe_b64encode(value.to_bytes((value.bit_length() + 7) // 8, "big"))
        .rstrip(b"=")
        .decode()
    )


@pytest.fixture
def apple(monkeypatch):
    key = ec.generate_private_key(ec.SECP256R1())
    pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()
    for name, value in {
        "OAUTH_APPLE_ENABLED": "true",
        "OAUTH_APPLE_CLIENT_ID": "dev.h2t.test.web",
        "OAUTH_APPLE_TEAM_ID": "TESTTEAM",
        "OAUTH_APPLE_KEY_ID": "TESTKEY",
        "OAUTH_APPLE_PRIVATE_KEY": pem,
        "OAUTH_APPLE_REDIRECT_URI": "http://testserver/api/v1/auth/oauth/apple/callback",
    }.items():
        monkeypatch.setenv(name, value)
    signing = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    numbers = signing.public_key().public_numbers()
    keys = {
        "keys": [
            {
                "kty": "RSA",
                "kid": "apple-test-signing-key",
                "alg": "RS256",
                "use": "sig",
                "n": unsigned(numbers.n),
                "e": unsigned(numbers.e),
            }
        ]
    }
    claims = {
        "iss": "https://appleid.apple.com",
        "aud": "dev.h2t.test.web",
        "sub": "test-apple-subject",
        "iat": int(time.time()),
        "exp": int(time.time()) + 300,
        "email": "apple-callback@example.test",
        "email_verified": "true",
        "at_hash": base64.urlsafe_b64encode(
            hashlib.sha256(b"test-apple-access-token").digest()[:16]
        )
        .rstrip(b"=")
        .decode(),
    }
    token_response = {"access_token": "test-apple-access-token"}

    async def fake_exchange(provider, code, redirect, **kwargs):
        assert provider == "apple"
        assert kwargs.get("client_secret")
        private = signing.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
        return {
            **token_response,
            "id_token": jwt.encode(
                claims,
                private,
                algorithm="RS256",
                headers={"kid": "apple-test-signing-key"},
            ),
        }

    async def fake_keys():
        return keys

    monkeypatch.setattr(oauth, "exchange", fake_exchange)
    monkeypatch.setattr(oauth, "apple_keys", fake_keys)
    with transaction() as db:
        db.add(Plan(name="FREE"))
    return {
        "key": key,
        "pem": pem,
        "claims": claims,
        "keys": keys,
        "token_response": token_response,
    }


def begin(client):
    response = client.get(
        "/api/v1/auth/oauth/apple/start?next=/setup", follow_redirects=False
    )
    assert response.status_code == 307
    return parse_qs(urlparse(response.headers["location"]).query)["state"][0]


def post(client, state):
    return client.post(
        "/api/v1/auth/oauth/apple/callback",
        headers={"Origin": "https://appleid.apple.com"},
        data={"state": state, "code": "test-authorization-code"},
        follow_redirects=False,
    )


def test_new_apple_login_creates_free_subscription_and_session(apple):
    client = TestClient(app)
    state = begin(client)
    response = post(client, state)
    assert response.status_code == 303, response.text
    assert response.headers["location"] == "/setup"
    assert response.cookies.get("h2t_session")
    with transaction() as db:
        user = db.scalar(
            select(User).where(User.email == "apple-callback@example.test")
        )
        assert user
        assert db.scalar(select(func.count()).select_from(OAuthIdentity)) == 1
        assert db.scalar(select(func.count()).select_from(Subscription)) == 1
        assert db.scalar(select(func.count()).select_from(LoginSession)) == 1
        assert db.scalar(select(OAuthState.used))
    assert post(client, state).status_code == 400
    with transaction() as db:
        assert db.scalar(select(func.count()).select_from(User)) == 1


def test_invalid_state_does_not_call_apple_or_parse_private_key(apple, monkeypatch):
    monkeypatch.setenv("OAUTH_APPLE_PRIVATE_KEY", "not-a-key")
    response = post(TestClient(app), "unissued-state")
    assert response.status_code == 400


@pytest.mark.parametrize("access_token", [None, "different-apple-access-token"])
def test_at_hash_rejects_missing_or_mismatched_access_token(apple, access_token):
    if access_token is None:
        apple["token_response"].pop("access_token")
    else:
        apple["token_response"]["access_token"] = access_token
    client = TestClient(app)
    response = post(client, begin(client))
    assert response.status_code == 502
    assert "test-apple-access-token" not in response.text
    assert "different-apple-access-token" not in response.text
    with transaction() as db:
        assert db.scalar(select(func.count()).select_from(User)) == 0
        assert db.scalar(select(func.count()).select_from(LoginSession)) == 0


def test_id_token_without_optional_at_hash_is_accepted(apple):
    apple["claims"].pop("at_hash")
    client = TestClient(app)
    assert post(client, begin(client)).status_code == 303


@pytest.mark.parametrize("style", ["pem", "escaped", "quoted"])
def test_client_secret_is_es256_team_services_id_and_key_id(apple, monkeypatch, style):
    value = apple["pem"]
    if style == "escaped":
        value = value.replace("\n", "\\n")
    if style == "quoted":
        value = '"' + value.replace("\n", "\\n") + '"'
    monkeypatch.setenv("OAUTH_APPLE_PRIVATE_KEY", value)
    signed = oauth.apple_secret()
    public = (
        apple["key"]
        .public_key()
        .public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
    )
    claims = jwt.decode(
        signed,
        public,
        algorithms=["ES256"],
        audience="https://appleid.apple.com",
        issuer="TESTTEAM",
    )
    assert claims["sub"] == "dev.h2t.test.web"
    assert claims["exp"] - claims["iat"] == 300
    assert jwt.get_unverified_header(signed)["kid"] == "TESTKEY"


def test_missing_config_and_malformed_key_return_diagnostics_without_secrets(
    apple, monkeypatch
):
    client = TestClient(app)
    monkeypatch.delenv("OAUTH_APPLE_TEAM_ID")
    response = post(client, begin(client))
    assert response.status_code == 503 and "OAUTH_APPLE_TEAM_ID" in response.text
    monkeypatch.setenv("OAUTH_APPLE_TEAM_ID", "TESTTEAM")
    monkeypatch.setenv("OAUTH_APPLE_PRIVATE_KEY", "DO-NOT-LOG-THIS-INVALID-KEY")
    response = post(client, begin(client))
    assert response.status_code == 503 and ".p8" in response.text
    assert "DO-NOT-LOG" not in response.text


@pytest.mark.parametrize(
    "change",
    [{"aud": "wrong-service"}, {"iss": "https://not-apple.example"}, {"exp": 1}],
)
def test_wrong_audience_issuer_or_expired_id_token_is_not_accepted(apple, change):
    apple["claims"].update(change)
    client = TestClient(app)
    assert post(client, begin(client)).status_code == 502
    with transaction() as db:
        assert db.scalar(select(func.count()).select_from(User)) == 0
        assert db.scalar(select(func.count()).select_from(LoginSession)) == 0


def test_apple_unavailable_and_error_response_do_not_expose_tokens(monkeypatch):
    # Use the real exchange function without provider-specific test fixtures.
    original = httpx.AsyncClient

    def respond(request):
        return httpx.Response(
            400, json={"error": "invalid_client", "secret": "never-return-this"}
        )

    monkeypatch.setattr(
        oauth.httpx,
        "AsyncClient",
        lambda **kwargs: original(transport=httpx.MockTransport(respond), **kwargs),
    )
    with pytest.raises(HTTPException) as error:
        asyncio.run(
            oauth.exchange(
                "apple",
                "private-auth-code",
                "https://sg.h2t.dev/api/v1/auth/oauth/apple/callback",
                client_secret="private-client-secret",
            )
        )
    assert error.value.status_code == 502
    assert (
        "private-" not in error.value.detail
        and "never-return" not in error.value.detail
    )
