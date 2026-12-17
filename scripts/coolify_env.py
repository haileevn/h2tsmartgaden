"""Write deployment secrets to a new protected file, never to stdout."""

import argparse
import os
import secrets
from pathlib import Path
from cryptography.fernet import Fernet


def create(path):
    value = Path(".env.coolify.example").read_text()
    while "GENERATE_HEX_64_CHARS" in value:
        value = value.replace("GENERATE_HEX_64_CHARS", secrets.token_hex(32), 1)
    value = value.replace("GENERATE_FERNET_KEY", Fernet.generate_key().decode())
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as output:
        output.write(value)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=".env.coolify")
    args = parser.parse_args()
    create(args.output)
    print(
        "Đã ghi secrets vào tệp được chỉ định (0600). Dán nội dung vào Coolify; không commit."
    )
