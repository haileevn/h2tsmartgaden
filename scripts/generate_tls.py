"""Development CA and broker certificate. Production must install a trusted CA chain."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import rsa

root = Path("infrastructure/mosquitto/certs")
root.mkdir(parents=True, exist_ok=True)
if (root / "server.key").exists():
    raise SystemExit("TLS files already exist. No overwrite.")
now = datetime.now(timezone.utc)
ca_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "H2T Development CA")])
ca = (
    x509.CertificateBuilder()
    .subject_name(name)
    .issuer_name(name)
    .public_key(ca_key.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(now - timedelta(minutes=5))
    .not_valid_after(now + timedelta(days=365))
    .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
    .sign(ca_key, hashes.SHA256())
)
key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
server = (
    x509.CertificateBuilder()
    .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "mosquitto")]))
    .issuer_name(name)
    .public_key(key.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(now - timedelta(minutes=5))
    .not_valid_after(now + timedelta(days=90))
    .add_extension(
        x509.SubjectAlternativeName(
            [x509.DNSName("mosquitto"), x509.DNSName("localhost")]
        ),
        critical=False,
    )
    .add_extension(
        x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]),
        critical=False,
    )
    .sign(ca_key, hashes.SHA256())
)
for file, value in [
    ("ca.crt", ca.public_bytes(serialization.Encoding.PEM)),
    ("server.crt", server.public_bytes(serialization.Encoding.PEM)),
    (
        "ca.key",
        ca_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ),
    ),
    (
        "server.key",
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ),
    ),
]:
    path = root / file
    path.write_bytes(value)
    path.chmod(0o600 if file.endswith(".key") else 0o644)
print("Local development TLS certificates generated. Never commit private keys.")
