"""Encrypted PostgreSQL logical backup. Requires BACKUP_KEY separate from .env."""

import hashlib
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from cryptography.fernet import Fernet
from sqlalchemy.engine import make_url

key = os.environ.get("BACKUP_KEY")
if not key:
    raise SystemExit("BACKUP_KEY is required. Keep it outside the backup storage.")
url = make_url(os.environ["MIGRATION_DATABASE_URL"])
env = {**os.environ, "PGPASSWORD": url.password}
raw = subprocess.run(
    [
        "docker",
        "compose",
        "exec",
        "-T",
        "postgres",
        "pg_dump",
        "-U",
        url.username,
        "-d",
        url.database,
        "--format=custom",
        "--no-owner",
    ],
    check=True,
    capture_output=True,
    env=env,
).stdout
root = Path(os.getenv("BACKUP_DIR", "backups"))
root.mkdir(exist_ok=True)
root.chmod(0o700)
path = root / (datetime.now(timezone.utc).strftime("h2t-%Y%m%dT%H%M%SZ") + ".dump.enc")
path.write_bytes(Fernet(key.encode()).encrypt(raw))
path.chmod(0o600)
path.with_suffix(".sha256").write_text(
    hashlib.sha256(path.read_bytes()).hexdigest() + "\n"
)
print(str(path))
