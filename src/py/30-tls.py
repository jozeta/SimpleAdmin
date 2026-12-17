# TLS: a self-signed certificate made with the system openssl and reused while it is valid.
import hashlib
import ipaddress
import json
import os
import re
import shutil
import ssl
import subprocess
import tempfile
import time
from collections import namedtuple
from pathlib import Path

CertInfo = namedtuple("CertInfo", "cert_path key_path fingerprint_sha256")
CERT_DAYS = 825
_RENEW_MARGIN_S = 86400
# cert.json marker: the key uses a named curve. Older LibreSSL wrote explicit curve parameters,
# which no TLS client accepts, so certificates without this marker are made again.
_KEY_KIND = "ec-p256-named"


class TlsError(Exception):
    """No certificate could be made. The message says how to fall back to HTTP."""


def _fail(reason):
    return TlsError("Could not create a certificate: %s. Install openssl, or set HTTPS = False "
                    "in the settings at the top of this file." % reason)


_CERT_BLOCK = re.compile(r"-----BEGIN CERTIFICATE-----.+?-----END CERTIFICATE-----", re.S)


def _fingerprint(pem_path):
    """SHA-256 of the DER certificate found in a PEM file (which may also hold the key)."""
    block = _CERT_BLOCK.search(Path(pem_path).read_text())
    if not block:
        raise ValueError("no certificate in %s" % pem_path)
    der = ssl.PEM_cert_to_DER_cert(block.group(0))
    digest = hashlib.sha256(der).hexdigest().upper()
    return ":".join(digest[i:i + 2] for i in range(0, len(digest), 2))


_CONF_VALUE = re.compile(r"[A-Za-z0-9.:_-]+")
_HOST_RE = re.compile(r"[A-Za-z0-9._-]+")


def _names(hostnames, ips):
    """SAN entries ("DNS:x", "IP:y"); invalid hostnames and addresses are dropped."""
    out = set()
    for host in hostnames:
        if isinstance(host, str) and _HOST_RE.fullmatch(host):
            out.add("DNS:" + host)
    for ip in ips:
        try:
            out.add("IP:" + ipaddress.ip_address(str(ip).split("%", 1)[0]).compressed)
        except ValueError:
            pass
    return sorted(out)


def _still_valid(meta_path, pem_path, names):
    """The certificate's fingerprint while it is unexpired, matches cert.json and covers every
    wanted name; otherwise None."""
    try:
        meta = json.loads(meta_path.read_text())
        fresh = time.time() < meta["not_after"] - _RENEW_MARGIN_S
        fingerprint = _fingerprint(pem_path)
        if (fresh and meta.get("key") == _KEY_KIND and set(names) <= set(meta["names"])
                and fingerprint == meta["fingerprint"]):
            return fingerprint
    except (OSError, ValueError, KeyError, TypeError, ssl.SSLError):
        pass
    return None


def _config(names):
    # A config file works on both OpenSSL 3 and LibreSSL (macOS), which lacks some -addext uses.
    lines = ["[req]", "distinguished_name = dn", "prompt = no", "x509_extensions = v3_req",
             "[dn]", "CN = SimpleAdmin", "[v3_req]", "subjectAltName = @alt", "[alt]"]
    counts = {"DNS": 0, "IP": 0}
    for name in names:
        kind, value = name.split(":", 1)
        if not _CONF_VALUE.fullmatch(value):
            continue  # belt and braces: never write anything odd into the config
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
    pem_path = state_dir / "server.pem"  # private key first, then certificate; one atomic swap
    meta_path = state_dir / "cert.json"
    existing = _still_valid(meta_path, pem_path, names)
    if existing:
        return CertInfo(pem_path, pem_path, existing)
    openssl = shutil.which("openssl")
    if not openssl:
        raise _fail("openssl was not found")
    temps = []

    def temp(suffix):
        fd, path = tempfile.mkstemp(prefix="new-", suffix=suffix, dir=str(state_dir))
        os.close(fd)  # mkstemp creates the file with mode 0600
        temps.append(path)
        return path

    try:
        conf, new_key, new_cert = temp(".cnf"), temp(".key"), temp(".crt")
        new_pem, new_meta = temp(".pem"), temp(".json")
        with open(conf, "w") as handle:
            handle.write(_config(names))
        cmd = [
            openssl, "req", "-x509", "-newkey", "ec",
            "-pkeyopt", "ec_paramgen_curve:prime256v1",
            "-pkeyopt", "ec_param_enc:named_curve", "-nodes", "-days", str(CERT_DAYS),
            "-subj", "/CN=SimpleAdmin", "-config", conf,
            "-keyout", new_key, "-out", new_cert,
        ]
        try:
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        except (OSError, subprocess.SubprocessError) as exc:
            raise _fail("openssl could not run (%s)" % exc) from exc
        if proc.returncode != 0:
            detail = proc.stderr.decode("utf-8", "replace").strip().splitlines()
            raise _fail("openssl failed (%s)"
                        % (detail[-1] if detail else "exit %d" % proc.returncode))
        fingerprint = _fingerprint(new_cert)
        with open(new_pem, "w") as handle:
            handle.write(Path(new_key).read_text())
            handle.write(Path(new_cert).read_text())
        os.chmod(new_pem, 0o600)
        with open(new_meta, "w") as handle:
            json.dump({"names": names, "not_after": time.time() + CERT_DAYS * 86400,
                       "fingerprint": fingerprint, "key": _KEY_KIND}, handle)
        os.replace(new_pem, str(pem_path))
        os.replace(new_meta, str(meta_path))
        return CertInfo(pem_path, pem_path, fingerprint)
    except (OSError, ValueError, ssl.SSLError) as exc:
        raise _fail("the certificate files could not be written or read (%s)" % exc) from exc
    finally:
        for path in temps:
            try:
                os.unlink(path)
            except OSError:
                pass
