"""Tests for the db fingerprint check in scripts/secure_boot_enroll_db.sh."""
import re
import shutil
import struct
import subprocess
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).parents[1] / "scripts" / "secure_boot_enroll_db.sh"
FUNCTIONS = ("efi_sig_list_cert_fingerprints", "db_certs_already_enrolled")
TOOLS = ("bash", "openssl", "cert-to-efi-sig-list", "sign-efi-sig-list", "sig-list-to-certs")
VARIABLE_ATTRIBUTES = struct.pack("<I", 0x27)
FIRMWARE_OWNER = "d719b2cb-3d3a-4596-a3bc-dad00e67656f"
ZERO_OWNER = "00000000-0000-0000-0000-000000000000"

pytestmark = pytest.mark.skipif(not all(shutil.which(tool) for tool in TOOLS),
                                reason="efitools/openssl not available")


def extract_functions():
    text = SCRIPT_PATH.read_text()
    bodies = []
    for name in FUNCTIONS:
        match = re.search(r"^{}\(\) \{{\n.*?^\}}\n".format(name), text, re.M | re.S)
        assert match, "{} not found in {}".format(name, SCRIPT_PATH)
        bodies.append(match.group(0))
    return "\n".join(bodies)


class KeyFactory:
    def __init__(self, tmp):
        self.tmp = tmp
        self.run("openssl", "req", "-new", "-x509", "-newkey", "rsa:2048", "-noenc",
                 "-subj", "/CN=test KEK/", "-days", "1", "-keyout", "KEK.key", "-out", "KEK.crt")

    def run(self, *args):
        subprocess.run(args, cwd=self.tmp, check=True, capture_output=True)

    def cert(self, name):
        self.run("openssl", "req", "-new", "-x509", "-newkey", "rsa:2048", "-noenc",
                 "-subj", "/CN={}/".format(name), "-days", "1",
                 "-keyout", name + ".key", "-out", name + ".crt")
        return name + ".crt"

    def esl(self, cert, owner):
        esl = "{}-{}.esl".format(cert, owner[:8])
        self.run("cert-to-efi-sig-list", "-g", owner, cert, esl)
        return (self.tmp / esl).read_bytes()

    def auth(self, *certs):
        (self.tmp / "DB.esl").write_bytes(b"".join(self.esl(cert, ZERO_OWNER) for cert in certs))
        self.run("sign-efi-sig-list", "-a", "-c", "KEK.crt", "-k", "KEK.key", "db", "DB.esl", "DB.auth")
        return self.tmp / "DB.auth"

    def efivar(self, *certs):
        path = self.tmp / "db-efivar"
        path.write_bytes(VARIABLE_ATTRIBUTES + b"".join(self.esl(cert, FIRMWARE_OWNER) for cert in certs))
        return path


@pytest.fixture
def keys(tmp_path):
    return KeyFactory(tmp_path)


def already_enrolled(tmp_path, db_auth, db_var):
    script = "set -euo pipefail\n{}\nif db_certs_already_enrolled; then exit 0; fi; exit 1\n".format(
        extract_functions())
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin"}
    result = subprocess.run(
        ["bash", "-c", 'DB_AUTH="$1" DB_VAR="$2" TMP_DIR="$3"; ' + script, "bash",
         str(db_auth), str(db_var), str(work)],
        capture_output=True, env=env)
    return result.returncode == 0


def test_cert_enrolled_with_different_owner_guid_is_detected(tmp_path, keys):
    """Skip enrollment when db already holds the cert under another owner GUID."""
    db = keys.cert("db")
    assert already_enrolled(tmp_path, keys.auth(db), keys.efivar(keys.cert("other"), db))


def test_cert_missing_from_db_is_enrolled(tmp_path, keys):
    """Enroll when the image's cert is absent from db."""
    assert not already_enrolled(tmp_path, keys.auth(keys.cert("db")), keys.efivar(keys.cert("other")))


def test_partially_enrolled_update_is_enrolled(tmp_path, keys):
    """Enroll when only some of the update's certs are already in db."""
    db, db2 = keys.cert("db"), keys.cert("db2")
    assert not already_enrolled(tmp_path, keys.auth(db, db2), keys.efivar(db))


def test_empty_db_variable_is_enrolled(tmp_path, keys):
    """Enroll into an empty db."""
    efivar = tmp_path / "db-efivar"
    efivar.write_bytes(VARIABLE_ATTRIBUTES)
    assert not already_enrolled(tmp_path, keys.auth(keys.cert("db")), efivar)


def test_missing_db_variable_or_malformed_auth_falls_back_to_enrolling(tmp_path, keys):
    """Treat unreadable or malformed input as not enrolled."""
    db = keys.cert("db")
    efivar = keys.efivar(db)
    assert not already_enrolled(tmp_path, keys.auth(db), tmp_path / "missing")
    malformed = tmp_path / "malformed.auth"
    malformed.write_bytes(b"\xff" * 64)
    assert not already_enrolled(tmp_path, malformed, efivar)
