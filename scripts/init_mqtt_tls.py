"""Initialize persistent MQTT TLS for Coolify. Does not publish or contact a CA."""

import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID


def write_atomic(path, data, mode):
    temp = path.with_suffix(path.suffix + ".next")
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    with os.fdopen(fd, "wb") as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())
    temp.chmod(mode)
    temp.replace(path)


def private_bytes(key):
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )


def initialize(root, domain, broker_uid=None, now=None):
    if len(domain) > 253 or not re.fullmatch(
        r"[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?", domain
    ):
        raise ValueError(
            "MQTT_PUBLIC_HOST phải là hostname DNS, không gồm URL hoặc port"
        )
    now = now or datetime.now(timezone.utc)
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    ca_key_path, ca_path = root / "ca.key", root / "ca.crt"
    if ca_path.exists() and not ca_key_path.exists():
        raise ValueError("CA đã có nhưng thiếu private key; không tự thay CA")
    if ca_key_path.exists():
        ca_key = serialization.load_pem_private_key(ca_key_path.read_bytes(), None)
    else:
        ca_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
        write_atomic(ca_key_path, private_bytes(ca_key), 0o600)
    if ca_path.exists():
        ca = x509.load_pem_x509_certificate(ca_path.read_bytes())
        if ca.public_key().public_numbers() != ca_key.public_key().public_numbers():
            raise ValueError("CA certificate không khớp private key")
        if ca.not_valid_after_utc < now + timedelta(days=100):
            raise ValueError(
                "CA gần hết hạn; cần kế hoạch đổi trust anchor cho thiết bị"
            )
    else:
        subject = x509.Name(
            [x509.NameAttribute(NameOID.COMMON_NAME, "H2T MQTT Private CA")]
        )
        ca = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(subject)
            .public_key(ca_key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5))
            .not_valid_after(now + timedelta(days=3650))
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), True)
            .sign(ca_key, hashes.SHA256())
        )
        write_atomic(ca_path, ca.public_bytes(serialization.Encoding.PEM), 0o644)
    key_path, cert_path = root / "server.key", root / "server.crt"
    if cert_path.exists() and not key_path.exists():
        raise ValueError("Broker certificate đã có nhưng thiếu private key")
    if key_path.exists():
        key = serialization.load_pem_private_key(key_path.read_bytes(), None)
    else:
        key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
        write_atomic(key_path, private_bytes(key), 0o640)
    names = sorted({"mosquitto", domain})
    renew = True
    if cert_path.exists():
        cert = x509.load_pem_x509_certificate(cert_path.read_bytes())
        cert.verify_directly_issued_by(ca)
        if cert.public_key().public_numbers() != key.public_key().public_numbers():
            raise ValueError("Broker certificate không khớp private key")
        sans = cert.extensions.get_extension_for_class(
            x509.SubjectAlternativeName
        ).value.get_values_for_type(x509.DNSName)
        renew = not set(names).issubset(
            sans
        ) or cert.not_valid_after_utc < now + timedelta(days=30)
    if renew:
        cert = (
            x509.CertificateBuilder()
            .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, domain)]))
            .issuer_name(ca.subject)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5))
            .not_valid_after(now + timedelta(days=90))
            .add_extension(
                x509.SubjectAlternativeName([x509.DNSName(n) for n in names]), False
            )
            .add_extension(
                x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), False
            )
            .sign(ca_key, hashes.SHA256())
        )
        write_atomic(cert_path, cert.public_bytes(serialization.Encoding.PEM), 0o644)
    ca_key_path.chmod(0o600)
    key_path.chmod(0o640)
    if broker_uid is not None:
        os.chown(key_path, broker_uid, broker_uid)
    return renew


if __name__ == "__main__":
    changed = initialize(
        os.getenv("MQTT_CERT_DIR", "/certs"),
        os.getenv("MQTT_PUBLIC_HOST", "sg.h2t.dev"),
        broker_uid=1883 if os.getuid() == 0 else None,
    )
    print(
        "MQTT TLS ready; certificate "
        + ("issued/renewed" if changed else "preserved")
        + ". No secrets logged."
    )
