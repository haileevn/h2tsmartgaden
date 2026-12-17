import json
import os
import re
import time
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import Field
from sqlalchemy import select, or_
from .db import transaction
from .main import identity, Input
from .saas import platform, admin_transaction
from .models import User, PlatformRole, FlashAccessGrant, FlashAccessAudit

router = APIRouter(prefix="/api/v1")
PRIVATE_HEADERS = {
    "Cache-Control": "private, no-store, max-age=0",
    "Pragma": "no-cache",
    "Vary": "Cookie",
    "X-Content-Type-Options": "nosniff",
}


DEFAULT_BOARD = "esp32-c3-super-mini"


def board_catalog():
    configured = os.environ.get("FIRMWARE_RELEASE_DIR")
    path = (
        (Path(configured).parent / "boards.json")
        if configured
        else Path(__file__).resolve().parents[3] / "firmware/boards.json"
    )
    return json.loads(path.read_text())


def find_board(board_id):
    board = next((b for b in board_catalog() if b["id"] == board_id), None)
    if not board:
        raise HTTPException(404, "Không tìm thấy profile board")
    return board


def firmware_root(board_id=DEFAULT_BOARD):
    profile = find_board(board_id)
    configured = os.environ.get("FIRMWARE_RELEASE_DIR")
    if configured:
        return Path(configured).parent / profile["release_directory"]
    return (
        Path(__file__).resolve().parents[3]
        / "firmware/releases"
        / profile["release_directory"]
    )


def require_flash(user=Depends(identity)):
    with transaction() as db:
        role = db.get(PlatformRole, user)
        if role and role.role in ("SUPER_ADMIN", "PLATFORM_ADMIN"):
            return user
        grant = db.get(FlashAccessGrant, user)
        if not grant or not grant.enabled:
            raise HTTPException(403, "Tài khoản chưa được admin cấp quyền nạp firmware")
    return user


def record(db, actor, target, action, **detail):
    db.add(
        FlashAccessAudit(
            actor_id=actor,
            target_user_id=target,
            action=action,
            created_at=time.time(),
            detail=detail,
        )
    )


def manifest_data(board_id=DEFAULT_BOARD):
    path = firmware_root(board_id) / "manifest.json"
    if not path.is_file():
        raise HTTPException(503, "Chưa có gói firmware trên máy chủ")
    manifest = json.loads(path.read_text())
    board = find_board(board_id)
    if (
        manifest.get("board_id", DEFAULT_BOARD) != board_id
        or manifest["chip_id"] != board["chip_id"]
        or manifest["flash_bytes"] != board["flash_bytes"]
    ):
        raise HTTPException(503, "Gói firmware không khớp profile board")
    return manifest


class AccessInput(Input):
    enabled: bool


class FlashStartInput(Input):
    board_id: str = Field(default=DEFAULT_BOARD, max_length=40)
    release_id: str = Field(pattern=r"^[a-f0-9]{16}$")


@router.get("/firmware/access")
def access(user=Depends(require_flash)):
    with transaction() as db:
        role = db.get(PlatformRole, user)
        return {
            "allowed": True,
            "can_manage": bool(role and role.role in ("SUPER_ADMIN", "PLATFORM_ADMIN")),
        }


@router.get("/firmware/boards")
def boards(user=Depends(require_flash)):
    from fastapi.responses import JSONResponse

    result = []
    for profile in board_catalog():
        path = firmware_root(profile["id"]) / "manifest.json"
        result.append({**profile, "available": path.is_file()})
    return JSONResponse(result, headers=PRIVATE_HEADERS)


@router.get("/firmware/manifest")
def manifest(board_id: str = DEFAULT_BOARD, user=Depends(require_flash)):
    from fastapi.responses import JSONResponse

    return JSONResponse(manifest_data(board_id), headers=PRIVATE_HEADERS)


@router.get("/firmware/boards/{board_id}/files/{release_id}/{name}")
@router.get("/firmware/files/{release_id}/{name}")
def image(
    release_id: str,
    name: str,
    board_id: str = DEFAULT_BOARD,
    user=Depends(require_flash),
):
    if not re.fullmatch(r"[a-f0-9]{16}", release_id):
        raise HTTPException(404, "Không tìm thấy tệp firmware")
    manifest = manifest_data(board_id)
    file = next((f for f in manifest["files"] if f["name"] == name), None)
    if manifest["release_id"] != release_id or not file:
        raise HTTPException(404, "Không tìm thấy tệp firmware")
    path = firmware_root(board_id) / release_id / name
    if not path.is_file():
        raise HTTPException(404, "Không tìm thấy tệp firmware")
    return FileResponse(
        path,
        media_type="application/octet-stream",
        filename=name,
        headers=PRIVATE_HEADERS,
    )


@router.post("/firmware/authorize")
def authorize(data: FlashStartInput, user=Depends(require_flash)):
    if manifest_data(data.board_id)["release_id"] != data.release_id:
        raise HTTPException(
            409, "Gói firmware đã thay đổi. Tải lại trang trước khi nạp."
        )
    with transaction() as db:
        record(
            db,
            user,
            user,
            "flash.authorize",
            release_id=data.release_id,
            board_id=data.board_id,
        )
    return {"allowed": True, "release_id": data.release_id}


@router.get("/platform/flash-access")
def list_access(
    q: str = Query(default="", max_length=254),
    offset: int = Query(default=0, ge=0),
    user=Depends(platform),
):
    with admin_transaction() as db:
        query = select(User).order_by(User.email)
        if q:
            query = query.where(
                or_(User.email.ilike("%" + q + "%"), User.name.ilike("%" + q + "%"))
            )
        users = db.scalars(query.offset(offset).limit(50)).all()
        result = []
        for account in users:
            role = db.get(PlatformRole, account.id)
            grant = db.get(FlashAccessGrant, account.id)
            admin = bool(role and role.role in ("SUPER_ADMIN", "PLATFORM_ADMIN"))
            result.append(
                {
                    "id": account.id,
                    "email": account.email,
                    "name": account.name,
                    "is_platform_admin": admin,
                    "flash_enabled": admin or bool(grant and grant.enabled),
                    "updated_at": grant.updated_at if grant else None,
                }
            )
        return {
            "users": result,
            "offset": offset,
            "next_offset": offset + 50 if len(result) == 50 else None,
        }


@router.put("/platform/users/{user_id}/flash-access")
def update_access(user_id: str, data: AccessInput, actor=Depends(platform)):
    with admin_transaction() as db:
        account = db.scalar(select(User).where(User.id == user_id).with_for_update())
        if not account:
            raise HTTPException(404, "Không tìm thấy tài khoản")
        role = db.get(PlatformRole, user_id)
        if role and role.role in ("SUPER_ADMIN", "PLATFORM_ADMIN"):
            raise HTTPException(
                409,
                "Admin có quyền nạp theo vai trò nền tảng. Không chỉnh quyền vai trò tại đây.",
            )
        grant = db.get(FlashAccessGrant, user_id)
        if not grant:
            grant = FlashAccessGrant(
                user_id=user_id,
                enabled=data.enabled,
                granted_by=actor,
                updated_at=time.time(),
            )
            db.add(grant)
        else:
            grant.enabled = data.enabled
            grant.granted_by = actor
            grant.updated_at = time.time()
        record(db, actor, user_id, "flash.grant" if data.enabled else "flash.revoke")
        return {"user_id": user_id, "enabled": data.enabled}


@router.get("/platform/flash-audit")
def flash_audit(user=Depends(platform)):
    with admin_transaction() as db:
        return [
            {
                "id": event.id,
                "actor_id": event.actor_id,
                "target_user_id": event.target_user_id,
                "action": event.action,
                "created_at": event.created_at,
                "detail": event.detail,
            }
            for event in db.scalars(
                select(FlashAccessAudit)
                .order_by(FlashAccessAudit.created_at.desc())
                .limit(100)
            )
        ]
