"""Minimal OIDC OAuth for Google and Apple with one-time state and nonce."""

import logging
import os
import secrets
import time
import urllib.parse
import httpx
from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from jose import jwk, jwt
from jose.exceptions import JWTError
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from sqlalchemy import select
from .db import scope, transaction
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


def verify_apple_token(raw_token, key_set, *, audience=None, access_token=None):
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
        access_token=access_token,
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


async def exchange(provider, code, redirect, *, client_secret=None):
    c = cfg(provider)
    data = {
        "client_id": c["client_id"],
        "client_secret": client_secret
        if client_secret is not None
        else c["client_secret"],
        "code": code,
        "grant_type": "authorization_code",
        "redirect_uri": redirect,
    }
    endpoint = (
        "https://oauth2.googleapis.com/token"
        if provider == "google"
        else "https://appleid.apple.com/auth/token"
    )
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(endpoint, data=data)
            response.raise_for_status()
            result = response.json()
        if not isinstance(result, dict):
            raise ValueError("Invalid provider response")
        return result
    except httpx.HTTPStatusError as exc:
        # Never log authorization codes, token bodies or client secrets.
        logger.warning(
            "OAuth exchange rejected: provider=%s status=%s",
            provider,
            exc.response.status_code,
        )
        raise HTTPException(
            502,
            "Nhà cung cấp từ chối mã đăng nhập. Hãy bắt đầu đăng nhập lại; nếu vẫn lỗi, kiểm tra Client ID, Team ID, Key ID và Return URL.",
        ) from None
    except (httpx.RequestError, ValueError):
        logger.warning("OAuth exchange unavailable: provider=%s", provider)
        raise HTTPException(
            502, "Không kết nối được dịch vụ đăng nhập. Hãy thử lại sau."
        ) from None


def apple_secret():
    required = (
        "OAUTH_APPLE_CLIENT_ID",
        "OAUTH_APPLE_TEAM_ID",
        "OAUTH_APPLE_KEY_ID",
        "OAUTH_APPLE_PRIVATE_KEY",
    )
    missing = [name for name in required if not os.getenv(name, "").strip()]
    if missing:
        raise HTTPException(503, "Thiếu cấu hình Apple: " + ", ".join(missing))
    key = os.environ["OAUTH_APPLE_PRIVATE_KEY"].strip().replace("\\n", "\n")
    # Coolify multiline editors and single-line env values are both supported.
    if len(key) >= 2 and key[0] == key[-1] and key[0] in ("'", '"'):
        key = key[1:-1].strip()
    try:
        private = serialization.load_pem_private_key(key.encode(), password=None)
    except (TypeError, ValueError):
        raise HTTPException(
            503,
            "OAUTH_APPLE_PRIVATE_KEY không phải private key PEM hợp lệ. Dùng đầy đủ nội dung file .p8, gồm BEGIN/END PRIVATE KEY.",
        ) from None
    if not isinstance(private, ec.EllipticCurvePrivateKey) or not isinstance(
        private.curve, ec.SECP256R1
    ):
        raise HTTPException(
            503, "Apple yêu cầu private key EC P-256 từ file .p8 Sign in with Apple."
        )
    now = int(time.time())
    return jwt.encode(
        {
            "iss": os.environ["OAUTH_APPLE_TEAM_ID"].strip(),
            "iat": now,
            "exp": now + 300,
            "aud": "https://appleid.apple.com",
            "sub": os.environ["OAUTH_APPLE_CLIENT_ID"].strip(),
        },
        key,
        algorithm="ES256",
        headers={"kid": os.environ["OAUTH_APPLE_KEY_ID"].strip()},
    )


async def apple_keys():
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get("https://appleid.apple.com/auth/keys")
            response.raise_for_status()
            result = response.json()
        if not isinstance(result, dict) or not isinstance(result.get("keys"), list):
            raise ValueError("Invalid Apple key set")
        return result
    except (httpx.HTTPError, ValueError):
        logger.warning("Apple signing keys unavailable")
        raise HTTPException(
            502, "Chưa tải được khóa xác minh Apple. Hãy thử đăng nhập lại sau."
        ) from None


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
                    scope(db, tenant.id)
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
    # Validate a one-use state before signing or sending the authorization code.
    if not cfg("apple")["enabled"]:
        raise HTTPException(404, "Nhà cung cấp đăng nhập chưa được bật")
    raw = state.split(".", 1)[0]
    with transaction() as db:
        row = db.scalar(
            select(OAuthState).where(
                OAuthState.token_hash == digest(raw),
                OAuthState.provider == "apple",
                OAuthState.used.is_(False),
                OAuthState.expires > time.time(),
            )
        )
        if not row:
            raise HTTPException(
                400,
                "Phiên đăng nhập Apple hết hạn hoặc đã dùng. Hãy bấm nút Apple trên trang đăng nhập để bắt đầu lại.",
            )
        redirect = row.redirect_uri
    secret = apple_secret()
    result = await exchange("apple", code, redirect, client_secret=secret)
    keys = await apple_keys()
    try:
        claims = verify_apple_token(
            result["id_token"],
            keys,
            audience=cfg("apple")["client_id"],
            access_token=result.get("access_token"),
        )
    except (JWTError, KeyError, TypeError, ValueError):
        logger.warning("Apple ID token verification rejected")
        raise HTTPException(
            502,
            "Không xác minh được phản hồi đăng nhập Apple. Kiểm tra Services ID và bắt đầu đăng nhập lại.",
        ) from None
    return await finish(
        "apple",
        request,
        code,
        state,
        {
            "sub": claims.get("sub"),
            "email": claims.get("email"),
            "email_verified": claims.get("email_verified"),
            "name": (claims.get("email") or "Apple user").split("@")[0],
        },
    )


@router.post("/apple/notifications")
async def apple_notifications(request: Request):
    """Receive Apple account lifecycle events; never trusts unsigned JSON."""
    body = await request.json()
    signed = body.get("signedPayload") if isinstance(body, dict) else None
    if not signed:
        raise HTTPException(400, "Thiếu signedPayload")
    keys = await apple_keys()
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
