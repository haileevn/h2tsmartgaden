from datetime import datetime, timedelta, timezone
import importlib.util
from pathlib import Path
import pytest
from cryptography import x509

spec = importlib.util.spec_from_file_location(
    "mqtt_tls_init", Path(__file__).resolve().parents[1] / "scripts/init_mqtt_tls.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_persistent_ca_and_broker_hostname_match_and_no_reissue(tmp_path):
    assert module.initialize(tmp_path, "sg.h2t.dev")
    ca = x509.load_pem_x509_certificate((tmp_path / "ca.crt").read_bytes())
    cert = x509.load_pem_x509_certificate((tmp_path / "server.crt").read_bytes())
    cert.verify_directly_issued_by(ca)
    assert set(
        cert.extensions.get_extension_for_class(
            x509.SubjectAlternativeName
        ).value.get_values_for_type(x509.DNSName)
    ) == {"mosquitto", "sg.h2t.dev"}
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    assert not module.initialize(tmp_path, "sg.h2t.dev")
    assert before == {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    assert (tmp_path / "ca.key").stat().st_mode & 0o777 == 0o600
    assert (tmp_path / "server.key").stat().st_mode & 0o777 == 0o640


def test_renew_leaf_preserves_device_trust_anchor(tmp_path):
    now = datetime.now(timezone.utc)
    module.initialize(tmp_path, "sg.h2t.dev", now=now)
    ca = (tmp_path / "ca.crt").read_bytes()
    leaf = (tmp_path / "server.crt").read_bytes()
    assert module.initialize(tmp_path, "sg.h2t.dev", now=now + timedelta(days=65))
    assert (tmp_path / "ca.crt").read_bytes() == ca
    assert (tmp_path / "server.crt").read_bytes() != leaf


def test_missing_ca_key_does_not_silently_replace_trust(tmp_path):
    module.initialize(tmp_path, "sg.h2t.dev")
    ca = (tmp_path / "ca.crt").read_bytes()
    (tmp_path / "ca.key").unlink()
    with pytest.raises(ValueError, match="thiếu private key"):
        module.initialize(tmp_path, "sg.h2t.dev")
    assert (tmp_path / "ca.crt").read_bytes() == ca


@pytest.mark.parametrize(
    "host", ["https://sg.h2t.dev", "sg.h2t.dev:8883", "../etc/passwd"]
)
def test_reject_non_hostname(tmp_path, host):
    with pytest.raises(ValueError):
        module.initialize(tmp_path, host)
    assert not list(tmp_path.iterdir())
