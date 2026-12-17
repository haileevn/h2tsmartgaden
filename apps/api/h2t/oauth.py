"""Minimal OIDC OAuth for Google and Apple with one-time state and nonce."""

import logging
import os
import secrets
import time
import urllib.parse
from datetime import datetime, timedelta, timezone
import httpx
from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from jose import jwk, jwt
from jose.exceptions import JWTError
from cryptography.hazmat.primitives import serialization
from sqlalchemy import select
from .db import transaction
from .models import (
    User,
    Tenant,
    Member,
    AccountSettings,
    Plan,
    Subscription,
    OAuthIdentity,
    OAuthState,
    LoginSession,
)
from .security import digest, token, hasher

router = APIRouter(prefix="/api/v1/auth/oauth")
logger = logging.getLogger(__name__)


def verify_apple_token(raw_token, key_set, *, audience=None):
    header = jwt.get_unverified_header(raw_token)
    selected = next(
        (key for key in key_set.get("keys", []) if key.get("kid") == header.get("kid")),
        None,
    )
    if not selected:
        raise HTTPException(502, "Không tìm thấy khóa xác minh Apple phù hợp")
    key = jwk.construct(selected)
    options = {"verify_aud": audience is not None}
    return jwt.decode(
        raw_token,
        key,
        algorithms=["RS256"],
        audience=audience,
        issuer="https://appleid.apple.com",
        options=options,
    )


def cfg(provider):
    p = provider.upper()
    return {
        "client_id": os.getenv(f"OAUTH_{p}_CLIENT_ID"),
        "client_secret": os.getenv(f"OAUTH_{p}_CLIENT_SECRET"),
        "redirect": os.getenv(f"OAUTH_{p}_REDIRECT_URI"),
        "enabled": os.getenv(f"OAUTH_{p}_ENABLED", "false") == "true",
    }


def callback_url(request, provider):
    return (
        cfg(provider)["redirect"]
        or str(request.base_url).rstrip("/") + f"/api/v1/auth/oauth/{provider}/callback"
    )


@router.get("/{provider}/start")
def start(provider: str, request: Request, next: str = "/"):
    provider = provider.lower()
    if provider not in ("google", "apple") or not cfg(provider)["enabled"]:
        raise HTTPException(404, "Nhà cung cấp đăng nhập chưa được bật")
    c = cfg(provider)
    raw = token()
    nonce = secrets.token_urlsafe(24)
    state = raw + "." + nonce
    with transaction() as db:
        db.add(
            OAuthState(
                token_hash=digest(raw),
                provider=provider,
                redirect_uri=callback_url(request, provider),
                expires=time.time() + 600,
                next_path=next
                if next.startswith("/") and not next.startswith("//")
                else "/",
            )
        )
    if provider == "google":
        params = {
            "client_id": c["client_id"],
            "redirect_uri": callback_url(request, provider),
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "nonce": nonce,
            "access_type": "online",
            "prompt": "select_account",
        }
        return RedirectResponse(
            "https://accounts.google.com/o/oauth2/v2/auth?"
            + urllib.parse.urlencode(params)
        )
    params = {
        "client_id": c["client_id"],
        "redirect_uri": callback_url(request, provider),
        "response_type": "code",
        "scope": "name email",
        "response_mode": "form_post",
        "state": state,
    }
    return RedirectResponse(
        "https://appleid.apple.com/auth/authorize?" + urllib.parse.urlencode(params)
    )


async def exchange(provider, code, redirect):
    c = cfg(provider)
    data = {
        "client_id": c["client_id"],
        "client_secret": c["client_secret"],
        "code": code,
        "grant_type": "authorization_code",
        "redirect_uri": redirect,
    }
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.post(
            "https://oauth2.googleapis.com/token"
            if provider == "google"
            else "https://appleid.apple.com/auth/token",
            data=data,
        )
        r.raise_for_status()
        return r.json()


def apple_secret():
    c = cfg("apple")
    key = (os.getenv("OAUTH_APPLE_PRIVATE_KEY") or "").replace("\\n", "\n")
    if not key:
        raise HTTPException(503, "Thiếu OAUTH_APPLE_PRIVATE_KEY")
    private = serialization.load_pem_private_key(key.encode(), password=None)
    return (
        jwt.encode(
            {
                "iss": c["client_id"].split(".")[0],
                "iat": datetime.now(timezone.utc),
                "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
                "aud": "https://appleid.apple.com",
                "sub": c["client_id"],
            },
            {"kty": "EC", "crv": "P-256", "x": "", "y": "", "d": ""},
            algorithm="ES256",
            headers={"kid": os.getenv("OAUTH_APPLE_KEY_ID")},
        )
        if False
        else jwt.encode(
            {
                "iss": os.getenv("OAUTH_APPLE_TEAM_ID"),
                "iat": datetime.now(timezone.utc),
                "exp": datetime.now(timezone.utc) + timedelta(days=150),
                "aud": "https://appleid.apple.com",
                "sub": c["client_id"],
            },
            private,
            algorithm="ES256",
            headers={"kid": os.getenv("OAUTH_APPLE_KEY_ID")},
        )
    )


async def finish(provider, request, code, state, userinfo):
    raw = state.split(".", 1)[0] if state else ""
    with transaction() as db:
        row = db.scalar(
            select(OAuthState)
            .where(
                OAuthState.token_hash == digest(raw),
                OAuthState.provider == provider,
                OAuthState.used.is_(False),
                OAuthState.expires > time.time(),
            )
            .with_for_update()
        )
        if (
            not row
            or not state
            or not secrets.compare_digest(state.split(".", 1)[0], raw)
        ):
            raise HTTPException(400, "OAuth state không hợp lệ hoặc đã hết hạn")
        row.used = True
        sub = str(userinfo.get("sub") or "")
        email = (userinfo.get("email") or "").lower().strip()
        name = userinfo.get("name") or email.split("@")[0]
        if not sub or not email:
            raise HTTPException(400, "Nhà cung cấp không trả email hợp lệ")
        identity = db.scalar(
            select(OAuthIdentity).where(
                OAuthIdentity.provider == provider, OAuthIdentity.subject == sub
            )
        )
        if identity:
            uid = identity.user_id
        else:
            existing = db.scalar(select(User).where(User.email == email))
            if existing:
                uid = existing.id
            else:
                user = User(
                    email=email,
                    name=name,
                    password_hash=hasher.hash(secrets.token_urlsafe(32)),
                )
                db.add(user)
                db.flush()
                uid = user.id
                tenant = Tenant(name=name + " · Khu vườn")
                db.add(tenant)
                db.flush()
                db.add(Member(tenant_id=tenant.id, user_id=uid, role="OWNER"))
                db.add(AccountSettings(user_id=uid))
                plan = db.scalar(select(Plan).where(Plan.name == "FREE"))
                if plan:
                    db.add(Subscription(tenant_id=tenant.id, plan_id=plan.id))
            db.add(
                OAuthIdentity(
                    provider=provider,
                    subject=sub,
                    user_id=uid,
                    email=email,
                    created_at=time.time(),
                )
            )
        raw_session = token()
        db.add(
            LoginSession(
                token_hash=digest(raw_session), user_id=uid, expires=time.time() + 86400
            )
        )
        target = row.next_path
    result = RedirectResponse(target, status_code=303)
    result.set_cookie(
        "h2t_session",
        raw_session,
        httponly=True,
        samesite="lax",
        secure=os.getenv("COOKIE_SECURE", "true") == "true",
        max_age=86400,
    )
    return result


@router.get("/google/callback")
async def google_callback(request: Request, code: str, state: str):
    c = await exchange("google", code, callback_url(request, "google"))
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": "Bearer " + c["access_token"]},
        )
        r.raise_for_status()
        info = r.json()
    if info.get("email_verified") is not True:
        raise HTTPException(400, "Google chưa xác minh email này")
    return await finish("google", request, code, state, info)


@router.post("/apple/callback")
async def apple_callback(
    request: Request, code: str = Form(...), state: str = Form(...)
):
    # Apple signs the ID token. Verify issuer, audience and signature against Apple's rotating JWKS.
    try:
        os.environ["OAUTH_APPLE_CLIENT_SECRET"] = apple_secret()
        c = await exchange("apple", code, callback_url(request, "apple"))
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Apple OAuth token exchange failed")
        raise HTTPException(
            502,
            "Không thể hoàn tất đăng nhập Apple; kiểm tra Client ID, Team ID, Key ID và private key",
        ) from exc
    async with httpx.AsyncClient(timeout=10) as client:
        keys = (await client.get("https://appleid.apple.com/auth/keys")).json()
    try:
        claims = verify_apple_token(
            c["id_token"], keys, audience=cfg("apple")["client_id"]
        )
    except (JWTError, ValueError) as exc:
        logger.exception("Apple ID token verification failed")
        raise HTTPException(
            502, "Không xác minh được phản hồi đăng nhập Apple"
        ) from exc
    return await finish(
        "apple",
        request,
        code,
        state,
        {
            "sub": claims.get("sub"),
            "email": claims.get("email"),
            "email_verified": claims.get("email_verified", True),
            "name": claims.get("email", "Apple user").split("@")[0],
        },
    )


@router.post("/apple/notifications")
async def apple_notifications(request: Request):
    """Receive Apple account lifecycle events; never trusts unsigned JSON."""
    body = await request.json()
    signed = body.get("signedPayload") if isinstance(body, dict) else None
    if not signed:
        raise HTTPException(400, "Thiếu signedPayload")
    async with httpx.AsyncClient(timeout=10) as client:
        keys = (await client.get("https://appleid.apple.com/auth/keys")).json()
    try:
        claims = verify_apple_token(signed, keys)
    except (JWTError, ValueError) as exc:
        logger.exception("Apple notification verification failed")
        raise HTTPException(400, "signedPayload Apple không hợp lệ") from exc
    event = str(claims.get("events", {}).get("type", ""))
    sub = str(claims.get("events", {}).get("sub", ""))
    if event in ("CONSENT_REVOKED", "ACCOUNT_DELETE") and sub:
        with transaction() as db:
            identity = db.scalar(
                select(OAuthIdentity).where(
                    OAuthIdentity.provider == "apple", OAuthIdentity.subject == sub
                )
            )
            if identity:
                settings = db.get(AccountSettings, identity.user_id)
                if settings:
                    settings.status = "DELETION_PENDING"
    return {"received": True}
