"""Verify encrypted backup by restoring into a NEW database only. Does not replace h2t."""

import hashlib
import os
import subprocess
import sys
from pathlib import Path
from cryptography.fernet import Fernet

path = Path(sys.argv[1])
database = sys.argv[2]
if not database.startswith("h2t_restore_") or not database.replace("_", "").isalnum():
    raise SystemExit("Target must be a new database named h2t_restore_<unique>.")
expected = path.with_suffix(".sha256").read_text().strip()
if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
    raise SystemExit("Checksum mismatch")
raw = Fernet(os.environ["BACKUP_KEY"].encode()).decrypt(path.read_bytes())
subprocess.run(
    ["docker", "compose", "exec", "-T", "postgres", "createdb", "-U", "h2t", database],
    check=True,
)
subprocess.run(
    [
        "docker",
        "compose",
        "exec",
        "-T",
        "postgres",
        "pg_restore",
        "-U",
        "h2t",
        "-d",
        database,
        "--no-owner",
        "--exit-on-error",
    ],
    input=raw,
    check=True,
)
result = subprocess.run(
    [
        "docker",
        "compose",
        "exec",
        "-T",
        "postgres",
        "psql",
        "-U",
        "h2t",
        "-d",
        database,
        "-Atc",
        "SELECT count(*) FROM users",
    ],
    check=True,
    capture_output=True,
    text=True,
)
print("Restore verified in " + database + ". User rows: " + result.stdout.strip())
