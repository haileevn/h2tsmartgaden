import secrets
from pathlib import Path
from cryptography.fernet import Fernet

path = Path(".env")
if path.exists():
    raise SystemExit(".env đã tồn tại; không ghi đè")
value = Path(".env.example").read_text()
for placeholder in (
    "MIGRATION_PASSWORD",
    "APP_PASSWORD",
    "WORKER_PASSWORD",
    "FACTORY_SECRET",
    "MQTT_PASSWORD",
):
    value = value.replace("GENERATE_" + placeholder, secrets.token_urlsafe(32))
value = value.replace("GENERATE_ENCRYPTION_KEY", Fernet.generate_key().decode())
path.write_text(value)
path.chmod(0o600)
print("Đã tạo .env cục bộ; không commit tệp này.")
