"""Enroll factory identity under operator control. Secret is written to a protected file."""

import argparse
import json
from pathlib import Path
from h2t.db import transaction
from h2t.models import FactoryIdentity
from h2t.security import token, digest

parser = argparse.ArgumentParser()
parser.add_argument("--hardware-id", required=True)
parser.add_argument("--output", required=True)
args = parser.parse_args()
path = Path(args.output)
if path.exists():
    raise SystemExit("Không ghi đè tệp identity đã có")
secret = token()
with transaction() as db:
    if db.get(FactoryIdentity, args.hardware_id):
        raise SystemExit("Hardware identity đã đăng ký")
    db.add(FactoryIdentity(hardware_id=args.hardware_id, secret_hash=digest(secret)))
    path.write_text(
        json.dumps({"hardware_id": args.hardware_id, "factory_secret": secret})
    )
    path.chmod(0o600)
print("Đã lưu factory identity trong tệp được chỉ định. Không đưa vào QR công khai.")
