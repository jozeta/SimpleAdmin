import os
import ssl
import stat
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import load_built_python

sa = load_built_python()


class TlsTests(unittest.TestCase):
    def test_certificate_created_and_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "state"
            one = sa.ensure_certificate(state, ["myhost"], ["192.168.1.5", "fe80::1"])
            self.assertEqual(stat.S_IMODE(one.key_path.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(state.stat().st_mode), 0o700)
            two = sa.ensure_certificate(state, ["myhost"], ["192.168.1.5", "fe80::1"])
            self.assertEqual(one.fingerprint_sha256, two.fingerprint_sha256)
            der = ssl.PEM_cert_to_DER_cert(one.cert_path.read_text())
            import hashlib
            h = hashlib.sha256(der).hexdigest().upper()
            self.assertEqual(one.fingerprint_sha256, ":".join(h[i:i + 2] for i in range(0, 64, 2)))
            # the pair loads as a server certificate
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(str(one.cert_path), str(one.key_path))

    def test_certificate_regenerated_when_names_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            one = sa.ensure_certificate(state, ["a"], ["10.0.0.1"])
            same = sa.ensure_certificate(state, ["a"], ["10.0.0.1"])
            new = sa.ensure_certificate(state, ["a"], ["10.0.0.2"])
            self.assertEqual(one.fingerprint_sha256, same.fingerprint_sha256)
            self.assertNotEqual(one.fingerprint_sha256, new.fingerprint_sha256)

    def test_certificate_regenerated_when_expired(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            one = sa.ensure_certificate(state, ["a"], [])
            later = time.time() + 900 * 86400
            with mock.patch.object(sa.time, "time", return_value=later):
                two = sa.ensure_certificate(state, ["a"], [])
            self.assertNotEqual(one.fingerprint_sha256, two.fingerprint_sha256)

    def test_certificate_error_without_openssl(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"PATH": ""}):
            with self.assertRaises(sa.TlsError) as cm:
                sa.ensure_certificate(Path(tmp), ["a"], [])
        self.assertIn("HTTPS = False", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
