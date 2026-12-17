"""Atomically render device credentials and topic ACLs from the trusted registry."""

import os
import subprocess
import signal
import shutil
import time
from pathlib import Path
from cryptography.fernet import Fernet
from sqlalchemy import select
from h2t.db import transaction
from h2t.models import Device

root = Path(os.getenv("MQTT_AUTH_DIR", "/auth"))
root.mkdir(parents=True, exist_ok=True)
if Path("/tls-source/server.key").exists():
    target = Path("/certs")
    target.mkdir(exist_ok=True)
    for name in ("ca.crt", "server.crt", "server.key"):
        shutil.copyfile("/tls-source/" + name, target / name)
        (target / name).chmod(0o640 if name.endswith(".key") else 0o644)
        os.chown(target / name, 1883, 1883)


def render(devices):
    password = root / "passwd.next"
    password.write_text("")
    worker = os.environ["MQTT_WORKER_USER"]
    subprocess.run(
        [
            "mosquitto_passwd",
            "-b",
            str(password),
            worker,
            os.environ["MQTT_WORKER_PASSWORD"],
        ],
        check=True,
        capture_output=True,
    )
    acl = [f"user {worker}", "topic readwrite h2t/smartgarden/v1/devices/#"]
    for device in devices:
        raw = (
            Fernet(os.environ["CREDENTIAL_KEY"].encode())
            .decrypt(device.credential_encrypted.encode())
            .decode()
        )
        subprocess.run(
            ["mosquitto_passwd", "-b", str(password), device.id, raw],
            check=True,
            capture_output=True,
        )
        prefix = f"h2t/smartgarden/v1/devices/{device.id}"
        acl += [
            f"user {device.id}",
            f"topic read {prefix}/commands",
            f"topic read {prefix}/config/desired",
            f"topic read {prefix}/sync/ack",
        ]
        for suffix in (
            "telemetry",
            "heartbeat",
            "state",
            "events",
            "alerts",
            "commands/ack",
            "config/reported",
            "availability",
            "sync/batch",
        ):
            acl.append(f"topic write {prefix}/{suffix}")
    acl_file = root / "acl.next"
    acl_file.write_text("\n".join(acl) + "\n")
    for file in (password, acl_file):
        file.chmod(0o640)
        if os.getuid() == 0:
            os.chown(file, 1883, 1883)
    password.replace(root / "passwd")
    acl_file.replace(root / "acl")


previous = None
while True:
    with transaction() as db:
        devices = list(db.scalars(select(Device).order_by(Device.id)))
        fingerprint = tuple((d.id, d.credential_hash) for d in devices)
        if fingerprint != previous:
            render(devices)
            previous = fingerprint
            if os.getenv("MQTT_AUTH_WATCH") == "true":
                os.kill(1, signal.SIGHUP)
    if os.getenv("MQTT_AUTH_WATCH") != "true":
        break
    time.sleep(2)
