import hashlib
import importlib.util
import json
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "firmware_package", ROOT / "scripts/firmware_package.py"
)
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)


@pytest.fixture
def images():
    root = ROOT / "firmware/releases/h2t-smart-pot-c3"
    manifest = json.loads((root / "manifest.json").read_text())
    return [
        (file["address"], root / manifest["release_id"] / file["name"])
        for file in manifest["files"]
    ]


def test_package_uses_real_offsets_and_hashes(images, tmp_path):
    manifest = package.build_package(images, tmp_path)
    assert [(f["address"], f["name"]) for f in manifest["files"]] == [
        (0, "bootloader.bin"),
        (0x8000, "partitions.bin"),
        (0xE000, "boot_app0.bin"),
        (0x10000, "firmware.bin"),
    ]
    assert manifest["erase_all"] is False and manifest["chip"] == "ESP32-C3"
    assert manifest["nvs"]["offset"] == 0x9000
    for file in manifest["files"]:
        data = (tmp_path / manifest["release_id"] / file["name"]).read_bytes()
        assert file["sha256"] == hashlib.sha256(data).hexdigest()
        assert not (file["address"] < 0xE000 and file["address"] + len(data) > 0x9000)


def test_incorrect_upload_offset_is_not_packaged(images, tmp_path):
    changed = [
        (0x1000 if p.name == "bootloader.bin" else address, p) for address, p in images
    ]
    with pytest.raises(ValueError, match="layout"):
        package.build_package(changed, tmp_path / "web")


def test_wrong_chip_image_is_rejected(images, tmp_path):
    boot = tmp_path / "bootloader.bin"
    data = bytearray(images[0][1].read_bytes())
    data[12] = 9
    boot.write_bytes(data)
    with pytest.raises(ValueError, match="not ESP32-C3"):
        package.build_package([(0, boot), *images[1:]], tmp_path / "web")


def test_empty_image_is_rejected(images, tmp_path):
    firmware = tmp_path / "firmware.bin"
    firmware.write_bytes(b"")
    with pytest.raises(ValueError, match="Empty"):
        package.build_package([*images[:-1], (0x10000, firmware)], tmp_path / "web")


@pytest.mark.parametrize(
    "board_id",
    ["esp32-c3-super-mini", "esp32-devkit-v1", "esp32-s2-saola", "esp32-s3-devkitc-n8"],
)
def test_every_real_board_package_matches_chip_flash_and_wiring(board_id, tmp_path):
    profile = package.board_profile(board_id)
    root = ROOT / "firmware/releases" / profile["release_directory"]
    built = json.loads((root / "manifest.json").read_text())
    source = [
        (f["address"], root / built["release_id"] / f["name"]) for f in built["files"]
    ]
    manifest = package.build_package(source, tmp_path, board_id)
    assert manifest["chip_id"] == profile["chip_id"]
    assert manifest["flash_bytes"] == profile["flash_bytes"]
    assert manifest["pins"] == profile["pins"]
    gpio_values = list(profile["pins"].values())
    assert len(set(gpio_values)) == len(gpio_values), "OLED must not reuse safety/boot pins"
    assert manifest["board_id"] == board_id
    assert manifest["files"][0]["address"] == profile["bootloader_offset"]
    app = next(p for p in manifest["partitions"] if p["name"] == "app0")
    assert app["size"] == profile["app_size"]
    assert not manifest["hardware_verified"]


def test_c3_images_cannot_be_packaged_as_s3(images, tmp_path):
    with pytest.raises(ValueError):
        package.build_package(images, tmp_path, "esp32-s3-devkitc-n8")
