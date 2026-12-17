"""Operator CLI for authenticated pairing/claim. Writes one-time credentials to mode 0600."""

import argparse
import getpass
import json
from pathlib import Path
from urllib.parse import urlparse
import httpx

parser = argparse.ArgumentParser(description="H2T device claim provisioner")
parser.add_argument("--api", default="http://localhost:8000")
parser.add_argument("--email", required=True)
parser.add_argument("--tenant", required=True)
parser.add_argument("--factory-identity", required=True)
parser.add_argument("--output", required=True)
args = parser.parse_args()
url = urlparse(args.api)
if url.scheme != "https" and url.hostname not in ("localhost", "127.0.0.1", "::1"):
    raise SystemExit("Remote provisioning requires HTTPS.")
output = Path(args.output)
if output.exists():
    raise SystemExit("Credentials output already exists. Choose a new file.")
factory = json.loads(Path(args.factory_identity).read_text())
with httpx.Client(
    base_url=args.api + "/api/v1", timeout=15, follow_redirects=False
) as client:
    password = getpass.getpass("Mật khẩu H2T: ")
    response = client.post(
        "/auth/login", json={"email": args.email, "password": password}
    )
    if response.status_code != 200:
        raise SystemExit("Đăng nhập không thành công")
    client.headers["X-Tenant-ID"] = args.tenant
    pairing = client.post("/devices/claim-sessions", json={})
    pairing.raise_for_status()
    claimed = client.post(
        "/devices/claim",
        json={"pairing_token": pairing.json()["pairing_token"], **factory},
    )
    if claimed.status_code != 201:
        raise SystemExit("Claim không thành công: " + str(claimed.status_code))
    device = claimed.json()
    output.write_text(
        json.dumps(
            {
                "device_id": device["id"],
                "device_code": device["code"],
                "mqtt_password": device["mqtt_password"],
            },
            indent=2,
        )
    )
    output.chmod(0o600)
    print("Đã claim và lưu credentials. UUID: " + device["id"])
    client.post("/auth/logout", json={})
