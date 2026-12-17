# ruff: noqa: F821
"""Generate compile-time wiring from the same catalog served to the flash guide."""

import json
from pathlib import Path

Import("env")
project = Path(env.subst("$PROJECT_DIR"))
profiles = json.loads((project.parents[1] / "firmware/boards.json").read_text())
profile = next(p for p in profiles if p["id"] == env.subst("$PIOENV"))
if env.subst("$BOARD") != profile["build_profile"]:
    raise ValueError("PlatformIO board differs from reviewed hardware profile")
generated = Path(env.subst("$BUILD_DIR")) / "generated"
generated.mkdir(parents=True, exist_ok=True)
pins = profile["pins"]
header = (
    "#pragma once\n"
    + "\n".join(
        [
            f'#define H2T_PROFILE_ID "{profile["id"]}"',
            f'#define H2T_CHIP_FAMILY "{profile["chip"]}"',
            f'#define H2T_HARDWARE_PREFIX "{profile["hardware_prefix"]}"',
            f"#define H2T_SOIL_ADC {pins['soil_adc']}",
            f"#define H2T_VALVE_PIN {pins['valve']}",
            f"#define H2T_SETUP_PIN {pins['setup_button']}",
        ]
    )
    + "\n"
)
path = generated / "h2t_board.h"
if not path.exists() or path.read_text() != header:
    path.write_text(header)
env.Append(CPPPATH=[str(generated)])
