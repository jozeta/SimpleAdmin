# TLS: a self-signed certificate made with the system openssl and reused while it is valid.
import hashlib
import json
import os
import shutil
import ssl
import subprocess
import tempfile
import time
from collections import namedtuple

CertInfo = namedtuple("CertInfo", "cert_path key_path fingerprint_sha256")
CERT_DAYS = 825
_RENEW_MARGIN_S = 86400


class TlsError(Exception):
    """No certificate could be made. The message says how to fall back to HTTP."""


def _fail(reason):
    return TlsError("Could not create a certificate: %s. Install openssl, or set HTTPS = False "
                    "in the settings at the top of this file." % reason)


def _fingerprint(cert_path):
    der = ssl.PEM_cert_to_DER_cert(cert_path.read_text())
    digest = hashlib.sha256(der).hexdigest().upper()
    return ":".join(digest[i:i + 2] for i in range(0, len(digest), 2))


def _names(hostnames, ips):
    return sorted(set(["DNS:" + h for h in hostnames if h] + ["IP:" + i for i in ips if i]))


def _still_valid(meta_path, cert_path, key_path, names):
    try:
        meta = json.loads(meta_path.read_text())
        if not (cert_path.is_file() and key_path.is_file()):
            return False
        return meta["names"] == names and time.time() < meta["not_after"] - _RENEW_MARGIN_S
    except (OSError, ValueError, KeyError, TypeError):
        return False


def _config(names):
    # A config file works on both OpenSSL 3 and LibreSSL (macOS), which lacks some -addext uses.
    lines = ["[req]", "distinguished_name = dn", "prompt = no", "x509_extensions = v3_req",
             "[dn]", "CN = SimpleAdmin", "[v3_req]", "subjectAltName = @alt", "[alt]"]
    counts = {"DNS": 0, "IP": 0}
    for name in names:
        kind, value = name.split(":", 1)
        counts[kind] += 1
        lines.append("%s.%d = %s" % (kind, counts[kind], value))
    return "\n".join(lines) + "\n"


def ensure_certificate(state_dir, hostnames, ips):
    """Return CertInfo for a certificate covering the names, creating it when needed."""
    names = _names(hostnames, ips)
    if not names:
        names = ["DNS:localhost"]
    try:
        state_dir.mkdir(parents=True, exist_ok=True)
        os.chmod(str(state_dir), 0o700)
    except OSError as exc:
        raise _fail("the state folder %s is not usable (%s)" % (state_dir, exc)) from exc
    cert_path = state_dir / "cert.pem"
    key_path = state_dir / "key.pem"
    meta_path = state_dir / "cert.json"
    if _still_valid(meta_path, cert_path, key_path, names):
        try:
            return CertInfo(cert_path, key_path, _fingerprint(cert_path))
        except (OSError, ValueError, ssl.SSLError):
            pass
    openssl = shutil.which("openssl")
    if not openssl:
        raise _fail("openssl was not found")
    fd, conf = tempfile.mkstemp(prefix="san-", suffix=".cnf", dir=str(state_dir))
    try:
        with os.fdopen(fd, "w") as handle:
            handle.write(_config(names))
        old = os.umask(0o077)
        try:
            cmd = [
                openssl, "req", "-x509", "-newkey", "ec",
                "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-days", str(CERT_DAYS),
                "-subj", "/CN=SimpleAdmin", "-config", conf,
                "-keyout", str(key_path), "-out", str(cert_path),
            ]
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        finally:
            os.umask(old)
    except (OSError, subprocess.SubprocessError) as exc:
        raise _fail("openssl could not run (%s)" % exc) from exc
    finally:
        try:
            os.unlink(conf)
        except OSError:
            pass
    if proc.returncode != 0:
        detail = proc.stderr.decode("utf-8", "replace").strip().splitlines()
        raise _fail("openssl failed (%s)" % (detail[-1] if detail else "exit %d" % proc.returncode))
    try:
        os.chmod(str(key_path), 0o600)
        os.chmod(str(cert_path), 0o644)
        not_after = time.time() + CERT_DAYS * 86400
        meta_path.write_text(json.dumps({"names": names, "not_after": not_after}))
        return CertInfo(cert_path, key_path, _fingerprint(cert_path))
    except (OSError, ValueError, ssl.SSLError) as exc:
        raise _fail("the certificate files could not be written or read (%s)" % exc) from exc
