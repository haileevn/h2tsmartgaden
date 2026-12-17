"""Build by default. --upload explicitly requests a flash to the specified serial port."""

import argparse
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description="H2T Smart Pot Firmware builder/flasher")
parser.add_argument("--upload", action="store_true")
parser.add_argument("--port")
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
command = ["pio", "run", "-d", str(root / "firmware/h2t-smart-pot-c3")]
if args.upload:
    if not args.port:
        raise SystemExit(
            "--upload requires --port. Verify disconnected water and safe output before flashing."
        )
    command += ["--target", "upload", "--upload-port", args.port]
subprocess.run(command, check=True)
