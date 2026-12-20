import os
import time
import secrets
from typing import Annotated
from fastapi import (
    FastAPI,
    Depends,
    Header,
    HTTPException,
    Request,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ConfigDict, model_validator
from sqlalchemy import select, func, update
from sqlalchemy.exc import IntegrityError
from argon2.exceptions import VerificationError, InvalidHashError
from .db import transaction, scope
from .models import (
    User,
    Tenant,
    Member,
    LoginSession,
    House,
    Zone,
    Plant,
    Pairing,
    Device,
    Approval,
    Task,
    Command,
    IrrigationSession,
    uid,
)
from .security import hasher, digest, token, encrypt, limit
from .service import audit, precheck, enforce_addition, device_rule
from .models import AccountSettings, Subscription, Plan, DeviceLocation, FactoryIdentity

app = FastAPI(title="H2T Smart Garden IoT", version="5.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("WEB_ORIGIN", "http://localhost:3300")],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["Content-Type", "X-Tenant-ID"],
)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Register(Input):
    email: str = Field(
        min_length=5, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$"
    )
    password: str = Field(min_length=12, max_length=256)
    confirm_password: str = Field(min_length=12, max_length=256)
    name: str = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Mật khẩu xác nhận không khớp")
        return self


class Login(Input):
    email: str
    password: str = Field(max_length=256)


class Named(Input):
    name: str = Field(min_length=1, max_length=100)


class ZoneInput(Named):
    house_id: str


class PlantInput(ZoneInput):
    zone_id: str


class Claim(Input):
    pairing_token: str
    hardware_id: str = Field(min_length=8, max_length=100)
    factory_secret: str = Field(min_length=32)


class Assign(Input):
    plant_id: str


class Configure(Input):
    mode: str = Field(pattern="^(DISABLED|SEMI_AUTO)$")
    calibrated: bool
    commissioned: bool


def identity(request: Request):
    raw = request.cookies.get("h2t_session", "")
    with transaction() as db:
        session = db.get(LoginSession, digest(raw))
        if not session or session.expires < time.time():
            raise HTTPException(401, "Cần đăng nhập")
        settings = db.get(AccountSettings, session.user_id)
        if settings and settings.status in (
            "SUSPENDED",
            "DISABLED",
            "DELETION_PENDING",
        ):
            raise HTTPException(403, "Tài khoản không hoạt động")
        return session.user_id


def context(
    user: Annotated[str, Depends(identity)], x_tenant_id: Annotated[str, Header()]
):
    with transaction() as db:
        membership = db.get(Member, (x_tenant_id, user))
        if not membership:
            raise HTTPException(403, "Không có quyền truy cập tenant")
        return (x_tenant_id, user, membership.role)


def write(ctx):
    if ctx[2] not in ("OWNER", "ADMIN", "OPERATOR"):
        raise HTTPException(403, "Không có quyền thao tác")


def own(db, model, id, tenant, lock=False):
    scope(db, tenant)
    q = select(model).where(model.id == id, model.tenant_id == tenant)
    if lock:
        q = q.with_for_update()
    item = db.scalar(q)
    if not item:
        raise HTTPException(404, "Không tìm thấy tài nguyên")
    return item


def serialize(item):
    hidden = {"credential_hash", "credential_encrypted", "password_hash", "token_hash"}
    return {
        c.name: getattr(item, c.name)
        for c in item.__table__.columns
        if c.name not in hidden
    }


@app.exception_handler(IntegrityError)
async def conflict(request, exc):
    from fastapi.responses import JSONResponse

    return JSONResponse(
        status_code=409,
        content={"detail": "Tài nguyên trùng hoặc liên kết không hợp lệ"},
    )


@app.middleware("http")
async def csrf(request, call_next):
    origin = request.headers.get("origin")
    oauth_callback = request.url.path.startswith("/api/v1/auth/oauth/")
    if (
        request.method in ("POST", "PUT", "DELETE", "PATCH")
        and origin
        and origin != os.getenv("WEB_ORIGIN", "http://localhost:3300")
        and not oauth_callback
    ):
        from fastapi.responses import JSONResponse

        return JSONResponse(status_code=403, content={"detail": "Origin không hợp lệ"})
    return await call_next(request)


@app.get("/health")
def health():
    with transaction() as db:
        db.execute(select(1))
    return {"status": "ok", "version": "5"}


@app.post("/api/v1/auth/register", status_code=201)
def register(data: Register, request: Request):
    limit("register:" + request.client.host, 10)
    with transaction() as db:
        user = User(
            email=data.email.lower().strip(),
            name=data.name,
            password_hash=hasher.hash(data.password),
        )
        db.add(user)
        db.flush()
        tenant = Tenant(name=data.name + " · Khu vườn")
        db.add(tenant)
        db.flush()
        db.add(Member(tenant_id=tenant.id, user_id=user.id, role="OWNER"))
        db.add(AccountSettings(user_id=user.id))
        plan = db.scalar(select(Plan).where(Plan.name == "FREE"))
        if plan:
            scope(db, tenant.id)
            db.add(Subscription(tenant_id=tenant.id, plan_id=plan.id))
        scope(db, tenant.id)
        audit(db, tenant.id, user.id, "account.register")
        return {"user_id": user.id, "tenant_id": tenant.id}


@app.post("/api/v1/auth/login")
def login(data: Login, request: Request):
    from fastapi.responses import JSONResponse

    limit("login:" + request.client.host)
    with transaction() as db:
        user = db.scalar(select(User).where(User.email == data.email.lower().strip()))
        try:
            hasher.verify(
                user.password_hash if user else hasher.hash("dummy-password"),
                data.password,
            )
        except (VerificationError, InvalidHashError):
            raise HTTPException(401, "Email hoặc mật khẩu không đúng")
        if not user:
            raise HTTPException(401, "Email hoặc mật khẩu không đúng")
        raw = token()
        db.add(
            LoginSession(
                token_hash=digest(raw), user_id=user.id, expires=time.time() + 86400
            )
        )
        result = JSONResponse({"user_id": user.id})
        result.set_cookie(
            "h2t_session",
            raw,
            httponly=True,
            samesite="strict",
            secure=os.getenv("COOKIE_SECURE", "true") == "true",
            max_age=86400,
        )
        return result


@app.post("/api/v1/auth/logout")
def logout(request: Request, user=Depends(identity)):
    from fastapi.responses import JSONResponse

    with transaction() as db:
        session = db.get(LoginSession, digest(request.cookies.get("h2t_session", "")))
        if session:
            db.delete(session)
    result = JSONResponse({"ok": True})
    result.delete_cookie("h2t_session")
    return result


@app.get("/api/v1/tenants")
def tenants(user=Depends(identity)):
    with transaction() as db:
        return [
            serialize(t)
            for t in db.scalars(
                select(Tenant)
                .join(Member, Member.tenant_id == Tenant.id)
                .where(Member.user_id == user)
            )
        ]


@app.get("/api/v1/dashboard")
def dashboard(ctx=Depends(context)):
    with transaction() as db:
        scope(db, ctx[0])
        result = {}
        for name, model in (
            ("houses", House),
            ("zones", Zone),
            ("plants", Plant),
            ("devices", Device),
            ("approvals", Approval),
            ("tasks", Task),
            ("commands", Command),
            ("sessions", IrrigationSession),
        ):
            result[name] = [
                serialize(x)
                for x in db.scalars(
                    select(model).where(model.tenant_id == ctx[0]).limit(200)
                )
            ]
        return result


@app.post("/api/v1/houses", status_code=201)
def create_house(data: Named, ctx=Depends(context)):
    manage(ctx)
    with transaction() as db:
        scope(db, ctx[0])
        tenant = db.scalar(select(Tenant).where(Tenant.id == ctx[0]).with_for_update())
        enforce_addition(db, ctx[0])
        if (
            db.scalar(
                select(func.count()).select_from(House).where(House.tenant_id == ctx[0])
            )
            >= tenant.house_quota
        ):
            raise HTTPException(409, "Đã đạt quota nhà")
        item = House(tenant_id=ctx[0], name=data.name)
        db.add(item)
        db.flush()
        return serialize(item)


@app.post("/api/v1/zones", status_code=201)
def create_zone(data: ZoneInput, ctx=Depends(context)):
    manage(ctx)
    with transaction() as db:
        own(db, House, data.house_id, ctx[0])
        item = Zone(tenant_id=ctx[0], **data.model_dump())
        db.add(item)
        db.flush()
        return serialize(item)


@app.post("/api/v1/plants", status_code=201)
def create_plant(data: PlantInput, ctx=Depends(context)):
    manage(ctx)
    with transaction() as db:
        zone = own(db, Zone, data.zone_id, ctx[0])
        if zone.house_id != data.house_id:
            raise HTTPException(409, "Khu vực không thuộc nhà")
        item = Plant(tenant_id=ctx[0], **data.model_dump())
        db.add(item)
        db.flush()
        return serialize(item)


@app.post("/api/v1/devices/claim-sessions", status_code=201)
def pairing(ctx=Depends(context)):
    manage(ctx)
    raw = token()
    with transaction() as db:
        scope(db, ctx[0])
        db.add(
            Pairing(tenant_id=ctx[0], token_hash=digest(raw), expires=time.time() + 300)
        )
    return {"pairing_token": raw, "expires_in": 300}


@app.post("/api/v1/devices/claim", status_code=201)
def claim(data: Claim, request: Request, ctx=Depends(context)):
    write(ctx)
    limit("claim:" + request.client.host, 10)
    # Factory proof is separate from hardware identity.
    manage(ctx)
    if data.hardware_id.startswith("SIM-"):
        expected = os.getenv("SIMULATOR_FACTORY_SECRET", "")
        if (
            os.getenv("ALLOW_SIMULATOR_CLAIM") != "true"
            or not expected
            or not secrets.compare_digest(data.factory_secret, expected)
        ):
            raise HTTPException(403, "Factory proof mô phỏng không hợp lệ")
    else:
        with transaction() as registry:
            factory = registry.get(FactoryIdentity, data.hardware_id)
            if (
                not factory
                or factory.revoked
                or not secrets.compare_digest(
                    factory.secret_hash, digest(data.factory_secret)
                )
            ):
                raise HTTPException(403, "Factory proof không hợp lệ")
    with transaction() as db:
        scope(db, ctx[0])
        tenant = db.scalar(select(Tenant).where(Tenant.id == ctx[0]).with_for_update())
        enforce_addition(db, ctx[0])
        if (
            db.scalar(
                select(func.count())
                .select_from(Device)
                .where(Device.tenant_id == ctx[0])
            )
            >= tenant.device_quota
        ):
            raise HTTPException(409, "Đã đạt quota thiết bị")
        consumed = db.execute(
            update(Pairing)
            .where(
                Pairing.tenant_id == ctx[0],
                Pairing.token_hash == digest(data.pairing_token),
                Pairing.used.is_(False),
                Pairing.expires > time.time(),
            )
            .values(used=True)
        )
        if consumed.rowcount != 1:
            raise HTTPException(409, "Mã ghép nối hết hạn hoặc đã sử dụng")
        raw = token()
        device = Device(
            tenant_id=ctx[0],
            hardware_id=data.hardware_id,
            code="H2T-SP-" + uid().replace("-", "").upper(),
            credential_hash=digest(raw),
            credential_encrypted=encrypt(raw),
        )
        db.add(device)
        db.flush()
        audit(db, ctx[0], ctx[1], "device.claim", device_id=device.id)
        return {**serialize(device), "mqtt_password": raw}


@app.post("/api/v1/devices/{id}/assign")
def assign(id: str, data: Assign, ctx=Depends(context)):
    manage(ctx)
    with transaction() as db:
        device = own(db, Device, id, ctx[0], True)
        own(db, Plant, data.plant_id, ctx[0])
        active = db.scalar(
            select(Command).where(
                Command.tenant_id == ctx[0],
                Command.device_id == id,
                Command.status.in_(
                    ("QUEUED", "PUBLISHED", "ACKNOWLEDGED", "EXECUTING")
                ),
            )
        )
        if active or device.valve_commanded_state:
            raise HTTPException(409, "Dừng phiên đang hoạt động trước khi đổi vị trí")
        device.plant_id = data.plant_id
        db.add(
            DeviceLocation(
                tenant_id=ctx[0],
                device_id=id,
                plant_id=data.plant_id,
                actor=ctx[1],
                created=time.time(),
            )
        )
        audit(db, ctx[0], ctx[1], "device.assign", device_id=id, plant_id=data.plant_id)
        return serialize(device)


@app.put("/api/v1/devices/{id}/simulation-config")
def configure(id: str, data: Configure, ctx=Depends(context)):
    manage(ctx)
    with transaction() as db:
        device = own(db, Device, id, ctx[0], True)
        if not device.hardware_id.startswith("SIM-"):
            raise HTTPException(403, "Chỉ áp dụng mô phỏng")
        if device.locked:
            raise HTTPException(409, "Đang khóa khẩn cấp")
        device.mode = data.mode
        device.calibrated = data.calibrated
        device.commissioned = data.commissioned
        audit(db, ctx[0], ctx[1], "simulation.configure", device_id=id)
        return serialize(device)


@app.post("/api/v1/watering-approvals/{id}/approve")
def approve(id: str, ctx=Depends(context)):
    write(ctx)
    with transaction() as db:
        approval = own(db, Approval, id, ctx[0], True)
        if approval.command_id:
            return serialize(own(db, Command, approval.command_id, ctx[0]))
        if approval.status != "PENDING" or approval.expires < time.time():
            raise HTTPException(409, "Yêu cầu không còn hiệu lực")
        device = own(db, Device, approval.device_id, ctx[0], True)
        precheck(device)
        command = Command(
            tenant_id=ctx[0],
            device_id=device.id,
            kind="APPROVE_WATERING",
            expires=time.time() + 30,
            payload={
                "max_seconds": 10,
                "target": device_rule(device)["target_moisture"],
                "assignment_snapshot": {"plant_id": device.plant_id},
                "moisture_before": device.moisture,
            },
        )
        db.add(command)
        db.flush()
        approval.command_id = command.id
        approval.status = "DISPATCHED"
        audit(
            db,
            ctx[0],
            ctx[1],
            "approval.approve",
            approval_id=id,
            command_id=command.id,
        )
        return serialize(command)


@app.post("/api/v1/watering-approvals/{id}/skip")
def skip(id: str, ctx=Depends(context)):
    write(ctx)
    with transaction() as db:
        approval = own(db, Approval, id, ctx[0], True)
        if approval.status != "PENDING":
            raise HTTPException(409, "Yêu cầu đã xử lý")
        approval.status = "SKIPPED"
        audit(db, ctx[0], ctx[1], "approval.skip", approval_id=id)
        return serialize(approval)


@app.post("/api/v1/devices/{id}/emergency-stop")
def stop(id: str, ctx=Depends(context)):
    write(ctx)
    with transaction() as db:
        device = own(db, Device, id, ctx[0], True)
        device.locked = True
        for recovery in db.scalars(
            select(Command).where(
                Command.tenant_id == ctx[0],
                Command.device_id == id,
                Command.kind == "LOCK_RECOVERY",
                Command.status.in_(("WAITING_USB", "READY_USB", "USB_CONFIRMED")),
            )
        ):
            recovery.status = "EXPIRED"
        for c in db.scalars(
            select(Command).where(
                Command.tenant_id == ctx[0],
                Command.device_id == id,
                Command.status.in_(("QUEUED", "PUBLISHED")),
            )
        ):
            c.status = "EXPIRED"
        command = Command(
            tenant_id=ctx[0],
            device_id=id,
            kind="EMERGENCY_STOP",
            expires=time.time() + 86400,
            payload={},
        )
        db.add(command)
        db.flush()
        audit(db, ctx[0], ctx[1], "device.emergency_stop", device_id=id)
        return {"command": serialize(command), "confirmation": "PENDING_DEVICE_ACK"}


@app.get("/api/v1/commands/{id}")
def get_command(id: str, ctx=Depends(context)):
    with transaction() as db:
        return serialize(own(db, Command, id, ctx[0]))


@app.websocket("/api/v1/ws/{tenant_id}")
async def realtime(websocket: WebSocket, tenant_id: str):
    import asyncio

    origin = websocket.headers.get("origin")
    if origin and origin != os.getenv("WEB_ORIGIN", "http://localhost:3300"):
        await websocket.close(code=4403)
        return
    await websocket.accept()
    try:
        while True:
            with transaction() as db:
                session = db.get(
                    LoginSession, digest(websocket.cookies.get("h2t_session", ""))
                )
                if (
                    not session
                    or session.expires < time.time()
                    or not db.get(Member, (tenant_id, session.user_id))
                ):
                    await websocket.close(code=4403)
                    return
            await websocket.send_json({"type": "invalidate", "tenant_id": tenant_id})
            await asyncio.sleep(3)
    except WebSocketDisconnect:
        pass


from .saas import router as saas_router, manage  # noqa: E402

app.include_router(saas_router)
from .workflows import router as workflow_router  # noqa: E402

app.include_router(workflow_router)
from .flashing import router as flash_router  # noqa: E402

app.include_router(flash_router)


@app.middleware("http")
async def private_firmware_responses(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith(("/api/v1/firmware", "/api/v1/provisioning")):
        response.headers["Cache-Control"] = "private, no-store, max-age=0"
        response.headers["Vary"] = "Cookie"
    return response


from .provisioning import router as provision_router  # noqa: E402

app.include_router(provision_router)

from .oauth import router as oauth_router  # noqa: E402

app.include_router(oauth_router)

from .firmware_studio import router as studio_router  # noqa: E402

from .lock_recovery import router as lock_recovery_router  # noqa: E402

app.include_router(studio_router)

app.include_router(lock_recovery_router)
