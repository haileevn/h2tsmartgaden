"""Package PlatformIO's actual upload images for the H2T Web Serial installer."""

import hashlib
import json
from pathlib import Path
import struct

CATALOG = Path(__file__).resolve().parents[1] / "firmware/boards.json"


def board_profile(board_id="esp32-c3-super-mini"):
    return next(p for p in json.loads(CATALOG.read_text()) if p["id"] == board_id)


def partition_entries(binary):
    entries = []
    for index in range(0, len(binary) - 31, 32):
        magic, kind, subtype, offset, size, label, flags = struct.unpack(
            "<HBBII16sI", binary[index : index + 32]
        )
        if magic != 0x50AA:
            break
        entries.append(
            {
                "name": label.split(b"\0", 1)[0].decode(),
                "type": kind,
                "subtype": subtype,
                "offset": offset,
                "size": size,
            }
        )
    return entries


def build_package(images, output, board_id="esp32-c3-super-mini"):
    """images are (address, local Path), read directly from FLASH_EXTRA_IMAGES."""
    profile = board_profile(board_id)
    flash_bytes = profile["flash_bytes"]
    expected_offsets = {
        "bootloader.bin": profile["bootloader_offset"],
        "partitions.bin": 0x8000,
        "boot_app0.bin": 0xE000,
        "firmware.bin": 0x10000,
    }
    images = sorted(
        (int(address, 0) if isinstance(address, str) else address, Path(path))
        for address, path in images
    )
    if {path.name: offset for offset, path in images} != expected_offsets:
        raise ValueError(
            "Unexpected PlatformIO image layout. Review selected board profile before packaging."
        )
    blobs = [(offset, path, path.read_bytes()) for offset, path in images]
    entries = partition_entries(
        next(data for _, path, data in blobs if path.name == "partitions.bin")
    )
    nvs = next((p for p in entries if p["type"] == 1 and p["subtype"] == 2), None)
    app = next((p for p in entries if p["name"] == "app0"), None)
    if (
        not nvs
        or not app
        or app["offset"] != 0x10000
        or app["size"] != profile["app_size"]
        or nvs["offset"] != 0x9000
        or nvs["size"] != 0x5000
    ):
        raise ValueError("Missing expected NVS or app0 partition")
    previous_end = 0
    for address, path, data in blobs:
        if not data or address < previous_end or address + len(data) > flash_bytes:
            raise ValueError("Empty, overlapping or out-of-bounds image")
        if (
            address < nvs["offset"] + nvs["size"]
            and address + len(data) > nvs["offset"]
        ):
            raise ValueError("Package must not write the NVS region")
        if path.name in ("bootloader.bin", "firmware.bin"):
            if (
                len(data) < 24
                or data[0] != 0xE9
                or int.from_bytes(data[12:14], "little") != profile["chip_id"]
            ):
                raise ValueError("Firmware image is not " + profile["chip"])
        if path.name == "firmware.bin" and len(data) > app["size"]:
            raise ValueError("Application exceeds app0 partition")
        previous_end = address + len(data)
    identity = hashlib.sha256(
        board_id.encode()
        + b"".join(
            struct.pack("<I", address) + hashlib.sha256(data).digest()
            for address, _, data in blobs
        )
    ).hexdigest()[:16]
    root = Path(output)
    release = root / identity
    release.mkdir(parents=True, exist_ok=True)
    files = []
    for address, path, data in blobs:
        (release / path.name).write_bytes(data)
        files.append(
            {
                "name": path.name,
                "address": address,
                "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "url": (
                    f"/api/v1/firmware/files/{identity}/{path.name}"
                    if board_id == "esp32-c3-super-mini"
                    else f"/api/v1/firmware/boards/{board_id}/files/{identity}/{path.name}"
                ),
            }
        )
    manifest = {
        "schema_version": 1,
        "name": "H2T Smart Pot Firmware",
        "architecture_version": "V5",
        "release_id": identity,
        "board_id": board_id,
        "chip": profile["chip"],
        "chip_id": profile["chip_id"],
        "flash_bytes": flash_bytes,
        "build_profile": profile["build_profile"],
        "pins": profile["pins"],
        "hardware_verified": False,
        "erase_all": False,
        "nvs": nvs,
        "partitions": entries,
        "files": files,
    }
    (root / "manifest.json.tmp").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )
    (root / "manifest.json.tmp").replace(root / "manifest.json")
    return manifest
