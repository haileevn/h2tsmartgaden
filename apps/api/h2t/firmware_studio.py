"""Platform-admin firmware templates. Wi-Fi credentials never enter this API."""

import time
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import Field
from sqlalchemy import select
from .main import Input
from .flashing import board_catalog, find_board, record, PRIVATE_HEADERS
from .saas import platform, admin_transaction
from .models import FirmwareStudioProfile

router = APIRouter(prefix="/api/v1")


class DisplayConfig(Input):
    title: str = Field(
        default="H2T SMART GARDEN",
        min_length=1,
        max_length=21,
        pattern=r"^[\x20-\x7e]+$",
    )
    footer: str = Field(default="sg.h2t.dev", max_length=21, pattern=r"^[\x20-\x7e]*$")
    show_ip: bool = True
    enabled: bool = True
    brightness: int = Field(default=127, ge=16, le=255)
    refresh_seconds: int = Field(default=1, ge=1, le=5)


class StudioConfig(Input):
    schema_version: int = Field(default=1, ge=1, le=1)
    label: str = Field(default="H2T Smart Pot", min_length=1, max_length=40)
    telemetry_seconds: int = Field(default=60, ge=10, le=3600)
    display: DisplayConfig = Field(default_factory=DisplayConfig)


class SaveProfile(Input):
    expected_revision: int = Field(ge=0)
    config: StudioConfig


class PrepareProfile(Input):
    board_id: str = Field(max_length=40)
    hardware_id: str = Field(pattern=r"^ESP32(?:C3|S2|S3)?-[0-9A-F]{12}$")
    config: StudioConfig


@router.post("/firmware/studio/prepare")
def prepare(data: PrepareProfile, actor=Depends(platform)):
    board = find_board(data.board_id)
    if not data.hardware_id.startswith(board["hardware_prefix"] + "-"):
        raise HTTPException(409, "Thiết bị không khớp dòng board")
    with admin_transaction() as db:
        # This records intent; only the USB device can acknowledge a successful write.
        record(
            db,
            actor,
            actor,
            "studio.prepare",
            board_id=data.board_id,
            hardware_id=data.hardware_id,
        )
    return JSONResponse({"config": data.config.model_dump()}, headers=PRIVATE_HEADERS)


@router.get("/firmware/studio/access")
def access(actor=Depends(platform)):
    return JSONResponse({"allowed": True}, headers=PRIVATE_HEADERS)


@router.get("/firmware/studio/profiles")
def profiles(actor=Depends(platform)):
    with admin_transaction() as db:
        saved = {p.board_id: p for p in db.scalars(select(FirmwareStudioProfile))}
        result = []
        for board in board_catalog():
            item = saved.get(board["id"])
            result.append(
                {
                    "board": board,
                    "revision": item.revision if item else 0,
                    "config": item.config if item else StudioConfig().model_dump(),
                    "updated_at": item.updated_at if item else None,
                }
            )
        return JSONResponse(result, headers=PRIVATE_HEADERS)


@router.put("/firmware/studio/profiles/{board_id}")
def save_profile(board_id: str, data: SaveProfile, actor=Depends(platform)):
    find_board(board_id)
    with admin_transaction() as db:
        item = db.scalar(
            select(FirmwareStudioProfile)
            .where(FirmwareStudioProfile.board_id == board_id)
            .with_for_update()
        )
        if data.expected_revision != (item.revision if item else 0):
            raise HTTPException(
                409, "Profile đã được sửa ở phiên khác. Tải lại trước khi lưu."
            )
        if not item:
            item = FirmwareStudioProfile(board_id=board_id, revision=0)
            db.add(item)
        item.config = data.config.model_dump()
        item.revision += 1
        item.updated_by = actor
        item.updated_at = time.time()
        record(
            db, actor, actor, "studio.save", board_id=board_id, revision=item.revision
        )
        return JSONResponse(
            {"revision": item.revision, "config": item.config}, headers=PRIVATE_HEADERS
        )
