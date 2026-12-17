# ruff: noqa: F821
"""PlatformIO extra script. Never opens a serial port."""

import importlib.util
import json
from pathlib import Path

Import("env")  # noqa: F821

project = Path(env.subst("$PROJECT_DIR"))  # noqa: F821
root = project.parents[1]
spec = importlib.util.spec_from_file_location(
    "h2t_firmware_package", root / "scripts/firmware_package.py"
)
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)


def export_web(source, target, env):
    images = [
        (offset, env.subst(path)) for offset, path in env.get("FLASH_EXTRA_IMAGES", [])
    ]
    images.append(
        (env.subst("$ESP32_APP_OFFSET"), env.subst("$BUILD_DIR/${PROGNAME}.bin"))
    )
    board_id = env.subst("$PIOENV")
    profile = next(
        p
        for p in json.loads((root / "firmware/boards.json").read_text())
        if p["id"] == board_id
    )
    manifest = package.build_package(
        images, root / "firmware/releases" / profile["release_directory"], board_id
    )
    print(
        "H2T Web Serial package "
        + manifest["release_id"]
        + " exported with "
        + str(len(manifest["files"]))
        + " verified images."
    )


env.AddPostAction("$BUILD_DIR/${PROGNAME}.bin", export_web)  # noqa: F821
env.AddCustomTarget(
    "web-package",
    "$BUILD_DIR/${PROGNAME}.bin",
    export_web,
    title="H2T web firmware package",
    description="Export firmware and real upload offsets to the Web Serial installer",
)  # noqa: F821
