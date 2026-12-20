import json
import os
import time
from contextlib import contextmanager
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field
from sqlalchemy import create_engine, select, func, delete
from sqlalchemy.orm import Session
from argon2.exceptions import VerificationError
from .db import transaction, scope
from .main import identity, context, own, serialize, Input, Named
from .models import (
    User,
    Tenant,
    Member,
    LoginSession,
    AccountSettings,
    ActionToken,
    MailOutbox,
    PlatformRole,
    Plan,
    Subscription,
    Invitation,
    Device,
    House,
    Plant,
    Audit,
    Notification,
    TelegramLink,
)
from .security import hasher, digest, token, encrypt, limit
from .service import audit

router = APIRouter(prefix="/api/v1")
admin_engine = None


@contextmanager
def admin_transaction():
    global admin_engine
    url = os.getenv("PLATFORM_DATABASE_URL")
    if not url:
        raise HTTPException(503, "Chưa cấu hình database role quản trị")
    if admin_engine is None:
        admin_engine = create_engine(url, pool_pre_ping=True)
    with Session(admin_engine, expire_on_commit=False) as db:
        with db.begin():
            yield db


def platform(user=Depends(identity)):
    with transaction() as db:
        role = db.get(PlatformRole, user)
        if not role or role.role not in ("SUPER_ADMIN", "PLATFORM_ADMIN"):
            raise HTTPException(403, "Cần quyền quản trị nền tảng")
    return user


def owner(ctx):
    if ctx[2] != "OWNER":
        raise HTTPException(403, "Cần quyền chủ sở hữu")


def manage(ctx):
    if ctx[2] not in ("OWNER", "ADMIN"):
        raise HTTPException(403, "Cần quyền quản lý tài nguyên")


def issue_mail(db, user, kind):
    raw = token()
    db.add(
        ActionToken(
            token_hash=digest(raw),
            user_id=user.id,
            kind=kind,
            expires=time.time() + 1800,
        )
    )
    db.add(
        MailOutbox(
            user_id=user.id,
            kind=kind,
            encrypted_payload=encrypt(json.dumps({"token": raw, "email": user.email})),
            created=time.time(),
        )
    )


class EmailInput(Input):
    email: str = Field(max_length=254)


class TokenInput(Input):
    token: str = Field(min_length=20, max_length=200)


class ResetInput(TokenInput):
    password: str = Field(min_length=12, max_length=256)


class PasswordInput(Input):
    current_password: str = Field(max_length=256)
    new_password: str = Field(min_length=12, max_length=256)


class ProfileInput(Named):
    timezone: str = Field(default="Asia/Ho_Chi_Minh", max_length=80)
    language: str = Field(default="vi", pattern="^(vi|en)$")


class InviteInput(EmailInput):
    role: str = Field(pattern="^(ADMIN|OPERATOR|VIEWER)$")


class OwnerInput(Input):
    new_owner_user_id: str


class PlanInput(Named):
    device_quota: int = Field(ge=1, le=100000)
    house_quota: int = Field(ge=1, le=10000)
    member_quota: int = Field(ge=1, le=10000)
    retention_days: int = Field(ge=1, le=3650)
    price_vnd: int | None = Field(default=None, ge=0)
    features: dict = Field(default_factory=dict)


class SubscriptionInput(Input):
    tenant_id: str
    plan_id: str
    expires: float | None = None
    status: str = Field(
        default="ACTIVE",
        pattern="^(TRIALING|ACTIVE|PAST_DUE|GRACE_PERIOD|EXPIRED|CANCELLED)$",
    )
    reason: str = Field(min_length=5, max_length=500)


@router.get("/auth/me")
def me(user=Depends(identity)):
    with transaction() as db:
        u = db.get(User, user)
        settings = db.get(AccountSettings, user)
        role = db.get(PlatformRole, user)
        can_configure_devices = (
            bool(role and role.role in ("SUPER_ADMIN", "PLATFORM_ADMIN"))
            or db.scalar(
                select(Member.user_id).where(
                    Member.user_id == user, Member.role.in_(("OWNER", "ADMIN"))
                )
            )
            is not None
        )
        return {
            "id": u.id,
            "email": u.email,
            "name": u.name,
            "settings": serialize(settings) if settings else None,
            "platform_role": role.role if role else None,
            "can_configure_devices": can_configure_devices,
        }


@router.put("/auth/profile")
def profile(data: ProfileInput, user=Depends(identity)):
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

    try:
        ZoneInfo(data.timezone)
    except ZoneInfoNotFoundError:
        raise HTTPException(422, "Timezone không hợp lệ")
    with transaction() as db:
        db.get(User, user).name = data.name
        settings = db.get(AccountSettings, user)
        if not settings:
            settings = AccountSettings(user_id=user)
            db.add(settings)
        settings.language = data.language
        settings.timezone = data.timezone
    return {"ok": True}


@router.post("/auth/change-password")
def change_password(data: PasswordInput, user=Depends(identity)):
    with transaction() as db:
        u = db.get(User, user)
        try:
            hasher.verify(u.password_hash, data.current_password)
        except VerificationError:
            raise HTTPException(403, "Mật khẩu hiện tại không đúng")
        u.password_hash = hasher.hash(data.new_password)
        db.execute(delete(LoginSession).where(LoginSession.user_id == user))
    return {"ok": True, "requires_login": True}


@router.get("/auth/sessions")
def sessions(user=Depends(identity)):
    with transaction() as db:
        return [
            {"session_id": s.token_hash[:16], "expires": s.expires}
            for s in db.scalars(
                select(LoginSession).where(
                    LoginSession.user_id == user, LoginSession.expires > time.time()
                )
            )
        ]


@router.post("/auth/logout-all")
def logout_all(user=Depends(identity)):
    with transaction() as db:
        db.execute(delete(LoginSession).where(LoginSession.user_id == user))
    return {"ok": True}


@router.post("/auth/forgot-password")
def forgot(data: EmailInput, request: Request):
    limit("forgot:" + request.client.host, 5, 300)
    with transaction() as db:
        u = db.scalar(select(User).where(User.email == data.email.lower().strip()))
        if u:
            issue_mail(db, u, "RESET_PASSWORD")
    return {"message": "Nếu email tồn tại, yêu cầu đặt lại mật khẩu đã được ghi nhận."}


@router.post("/auth/reset-password")
def reset(data: ResetInput):
    with transaction() as db:
        t = db.scalar(
            select(ActionToken)
            .where(
                ActionToken.token_hash == digest(data.token),
                ActionToken.kind == "RESET_PASSWORD",
            )
            .with_for_update()
        )
        if not t or t.used or t.expires < time.time():
            raise HTTPException(409, "Mã hết hạn hoặc đã dùng")
        t.used = True
        db.get(User, t.user_id).password_hash = hasher.hash(data.password)
        db.execute(delete(LoginSession).where(LoginSession.user_id == t.user_id))
    return {"ok": True}


@router.post("/auth/request-verification")
def request_verification(user=Depends(identity)):
    limit("verify:" + user, 3, 300)
    with transaction() as db:
        issue_mail(db, db.get(User, user), "VERIFY_EMAIL")
    return {"ok": True}


@router.post("/auth/verify-email")
def verify_email(data: TokenInput):
    with transaction() as db:
        t = db.scalar(
            select(ActionToken)
            .where(
                ActionToken.token_hash == digest(data.token),
                ActionToken.kind == "VERIFY_EMAIL",
            )
            .with_for_update()
        )
        if not t or t.used or t.expires < time.time():
            raise HTTPException(409, "Mã hết hạn hoặc đã dùng")
        t.used = True
        settings = db.get(AccountSettings, t.user_id)
        if not settings:
            settings = AccountSettings(user_id=t.user_id)
            db.add(settings)
        settings.verified = True
        settings.status = "ACTIVE"
    return {"ok": True}


@router.post("/auth/request-deletion")
def request_deletion(user=Depends(identity)):
    with transaction() as db:
        memberships = db.scalars(
            select(Member).where(Member.user_id == user, Member.role == "OWNER")
        ).all()
        if memberships:
            raise HTTPException(
                409, "Cần chuyển quyền sở hữu tenant trước khi yêu cầu xóa tài khoản"
            )
        settings = db.get(AccountSettings, user)
        if not settings:
            settings = AccountSettings(user_id=user)
            db.add(settings)
        settings.status = "DELETION_PENDING"
        db.execute(delete(LoginSession).where(LoginSession.user_id == user))
    return {"status": "DELETION_PENDING"}


@router.post("/tenants", status_code=201)
def create_tenant(data: Named, user=Depends(identity)):
    with transaction() as db:
        tenant = Tenant(name=data.name)
        db.add(tenant)
        db.flush()
        db.add(Member(tenant_id=tenant.id, user_id=user, role="OWNER"))
        scope(db, tenant.id)
        plan = db.scalar(select(Plan).where(Plan.name == "FREE"))
        if plan:
            db.add(Subscription(tenant_id=tenant.id, plan_id=plan.id))
        audit(db, tenant.id, user, "tenant.create")
        return serialize(tenant)


@router.get("/tenants/{id}/members")
def members(id: str, ctx=Depends(context)):
    if id != ctx[0]:
        raise HTTPException(403, "Tenant không hợp lệ")
    with transaction() as db:
        return [
            {"user_id": m.user_id, "role": m.role, "name": u.name}
            for m, u in db.execute(
                select(Member, User)
                .join(User, User.id == Member.user_id)
                .where(Member.tenant_id == id)
            )
        ]


@router.post("/tenants/{id}/invite", status_code=201)
def invite(id: str, data: InviteInput, ctx=Depends(context)):
    owner(ctx)
    if id != ctx[0]:
        raise HTTPException(403, "Tenant không hợp lệ")
    raw = token()
    with transaction() as db:
        scope(db, id)
        db.add(
            Invitation(
                tenant_id=id,
                email=data.email.lower().strip(),
                role=data.role,
                token_hash=digest(raw),
                expires=time.time() + 86400,
            )
        )
        audit(db, id, ctx[1], "member.invite", role=data.role)
    return {"invitation_token": raw, "expires_in": 86400}


@router.post("/tenants/{id}/accept-invitation")
def accept(id: str, data: TokenInput, user=Depends(identity)):
    with transaction() as db:
        scope(db, id)
        invitation = db.scalar(
            select(Invitation)
            .where(
                Invitation.tenant_id == id, Invitation.token_hash == digest(data.token)
            )
            .with_for_update()
        )
        u = db.get(User, user)
        if (
            not invitation
            or invitation.used
            or invitation.expires < time.time()
            or invitation.email != u.email
        ):
            raise HTTPException(403, "Lời mời không hợp lệ")
        db.scalar(select(Tenant).where(Tenant.id == id).with_for_update())
        sub = db.scalar(select(Subscription).where(Subscription.tenant_id == id))
        plan = db.get(Plan, sub.plan_id) if sub else None
        quota = plan.member_quota if plan else 5
        if (
            db.scalar(
                select(func.count()).select_from(Member).where(Member.tenant_id == id)
            )
            >= quota
        ):
            raise HTTPException(409, "Đã đạt quota thành viên")
        if db.get(Member, (id, user)):
            raise HTTPException(409, "Đã là thành viên")
        invitation.used = True
        db.add(Member(tenant_id=id, user_id=user, role=invitation.role))
        audit(db, id, user, "member.accept")
    return {"ok": True}


@router.post("/tenants/{id}/transfer-owner")
def transfer_owner(id: str, data: OwnerInput, ctx=Depends(context)):
    owner(ctx)
    if id != ctx[0] or data.new_owner_user_id == ctx[1]:
        raise HTTPException(409, "Người nhận không hợp lệ")
    with transaction() as db:
        db.scalar(select(Tenant).where(Tenant.id == id).with_for_update())
        scope(db, id)
        recipient = db.get(Member, (id, data.new_owner_user_id))
        if not recipient:
            raise HTTPException(409, "Người nhận phải là thành viên")
        db.get(Member, (id, ctx[1])).role = "ADMIN"
        recipient.role = "OWNER"
        audit(db, id, ctx[1], "tenant.transfer_owner", recipient=data.new_owner_user_id)
    return {"ok": True}


@router.get("/tenants/{id}/subscription")
def subscription(id: str, ctx=Depends(context)):
    if id != ctx[0]:
        raise HTTPException(403, "Tenant không hợp lệ")
    with transaction() as db:
        scope(db, id)
        tenant = db.get(Tenant, id)
        sub = db.scalar(
            select(Subscription)
            .where(Subscription.tenant_id == id)
            .order_by(Subscription.id)
        )
        return {
            "plan": tenant.plan,
            "device_quota": tenant.device_quota,
            "house_quota": tenant.house_quota,
            "subscription": serialize(sub) if sub else None,
        }


@router.get("/tenants/{id}/usage")
def usage(id: str, ctx=Depends(context)):
    if id != ctx[0]:
        raise HTTPException(403, "Tenant không hợp lệ")
    with transaction() as db:
        scope(db, id)
        return {
            name: db.scalar(
                select(func.count()).select_from(model).where(model.tenant_id == id)
            )
            for name, model in [
                ("devices", Device),
                ("houses", House),
                ("members", Member),
            ]
        }


@router.get("/notifications")
def notifications(ctx=Depends(context)):
    with transaction() as db:
        scope(db, ctx[0])
        return [
            serialize(n)
            for n in db.scalars(
                select(Notification)
                .where(Notification.tenant_id == ctx[0])
                .order_by(Notification.created.desc())
                .limit(100)
            )
        ]


@router.post("/notifications/{id}/read")
def read_notification(id: str, ctx=Depends(context)):
    with transaction() as db:
        own(db, Notification, id, ctx[0]).read = True
    return {"ok": True}


@router.post("/telegram/link-token")
def telegram_link(user=Depends(identity)):
    raw = token()
    with transaction() as db:
        db.add(
            TelegramLink(
                token_hash=digest(raw), user_id=user, expires=time.time() + 300
            )
        )
    return {"token": raw, "expires_in": 300}


@router.get("/platform/health")
def platform_health(user=Depends(platform)):
    with admin_transaction() as db:
        return {
            name: db.scalar(select(func.count()).select_from(model))
            for name, model in [
                ("users", User),
                ("tenants", Tenant),
                ("devices", Device),
                ("houses", House),
                ("plants", Plant),
            ]
        }


@router.get("/platform/tenants")
def platform_tenants(user=Depends(platform)):
    with admin_transaction() as db:
        return [serialize(t) for t in db.scalars(select(Tenant).limit(100))]


@router.get("/platform/plans")
def platform_plans(user=Depends(platform)):
    with transaction() as db:
        return [serialize(p) for p in db.scalars(select(Plan))]


@router.post("/platform/plans", status_code=201)
def save_plan(data: PlanInput, user=Depends(platform)):
    with admin_transaction() as db:
        plan = db.scalar(select(Plan).where(Plan.name == data.name).with_for_update())
        if not plan:
            plan = Plan(**data.model_dump())
            db.add(plan)
        else:
            for key, value in data.model_dump().items():
                setattr(plan, key, value)
        db.flush()
        return serialize(plan)


@router.post("/platform/subscriptions")
def grant_subscription(data: SubscriptionInput, user=Depends(platform)):
    with admin_transaction() as db:
        tenant = db.get(Tenant, data.tenant_id)
        plan = db.get(Plan, data.plan_id)
        if not tenant or not plan:
            raise HTTPException(404, "Không tìm thấy tenant hoặc gói")
        scope(db, tenant.id)
        db.execute(delete(Subscription).where(Subscription.tenant_id == tenant.id))
        subscription = Subscription(
            tenant_id=tenant.id,
            plan_id=plan.id,
            status=data.status,
            expires=data.expires,
        )
        db.add(subscription)
        tenant.plan = plan.name
        tenant.device_quota = plan.device_quota
        tenant.house_quota = plan.house_quota
        audit(
            db,
            tenant.id,
            user,
            "subscription.grant",
            plan=plan.name,
            reason=data.reason,
        )
        db.flush()
        return serialize(subscription)


@router.get("/platform/audit-logs")
def platform_audit(user=Depends(platform)):
    with admin_transaction() as db:
        return [
            serialize(a)
            for a in db.scalars(select(Audit).order_by(Audit.created.desc()).limit(100))
        ]


@router.get("/account/export")
def export_account(user=Depends(identity)):
    from .models import Zone, Approval, Task, IrrigationSession, DeviceLocation

    with transaction() as db:
        u = db.get(User, user)
        result = {"user": {"id": u.id, "email": u.email, "name": u.name}, "tenants": []}
        for member in db.scalars(select(Member).where(Member.user_id == user)):
            scope(db, member.tenant_id)
            item = {
                "tenant": serialize(db.get(Tenant, member.tenant_id)),
                "role": member.role,
            }
            for model in (
                House,
                Zone,
                Plant,
                Device,
                Approval,
                Task,
                IrrigationSession,
                DeviceLocation,
            ):
                item[model.__tablename__] = [
                    serialize(x)
                    for x in db.scalars(
                        select(model)
                        .where(model.tenant_id == member.tenant_id)
                        .limit(10000)
                    )
                ]
            result["tenants"].append(item)
        return result


@router.get("/devices/{id}/location-history")
def location_history(id: str, ctx=Depends(context)):
    from .models import DeviceLocation

    with transaction() as db:
        own(db, Device, id, ctx[0])
        return [
            serialize(x)
            for x in db.scalars(
                select(DeviceLocation)
                .where(
                    DeviceLocation.tenant_id == ctx[0], DeviceLocation.device_id == id
                )
                .order_by(DeviceLocation.created.desc())
                .limit(100)
            )
        ]


@router.get("/plants/{id}/telemetry")
def plant_telemetry(id: str, ctx=Depends(context)):
    from .models import Telemetry

    with transaction() as db:
        own(db, Plant, id, ctx[0])
        device = db.scalar(
            select(Device).where(Device.tenant_id == ctx[0], Device.plant_id == id)
        )
        if not device:
            return []
        return [
            serialize(x)
            for x in db.scalars(
                select(Telemetry)
                .where(Telemetry.tenant_id == ctx[0], Telemetry.device_id == device.id)
                .order_by(Telemetry.received_at.desc())
                .limit(200)
            )
        ]


@router.post("/auth/refresh")
def refresh(request: Request, user=Depends(identity)):
    from fastapi.responses import JSONResponse

    raw = token()
    with transaction() as db:
        old = db.scalar(
            select(LoginSession)
            .where(
                LoginSession.token_hash
                == digest(request.cookies.get("h2t_session", ""))
            )
            .with_for_update()
        )
        if not old or old.expires < time.time():
            raise HTTPException(401, "Phiên không còn hiệu lực")
        db.delete(old)
        db.add(
            LoginSession(
                token_hash=digest(raw), user_id=user, expires=time.time() + 86400
            )
        )
    response = JSONResponse({"ok": True})
    response.set_cookie(
        "h2t_session",
        raw,
        httponly=True,
        samesite="strict",
        secure=os.getenv("COOKIE_SECURE", "true") == "true",
        max_age=86400,
    )
    return response
