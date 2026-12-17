import json
import os
import socket
import ssl
import stat
import tempfile
import threading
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
            self.assertEqual(one.cert_path, one.key_path)
            self.assertEqual(stat.S_IMODE(one.key_path.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(state.stat().st_mode), 0o700)
            two = sa.ensure_certificate(state, ["myhost"], ["192.168.1.5", "fe80::1"])
            self.assertEqual(one.fingerprint_sha256, two.fingerprint_sha256)
            text = one.cert_path.read_text()
            self.assertTrue(text.index("PRIVATE KEY") < text.index("BEGIN CERTIFICATE"))
            der = ssl.PEM_cert_to_DER_cert(text[text.index("-----BEGIN CERTIFICATE"):])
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

    def test_certificate_reused_when_names_are_a_subset(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            one = sa.ensure_certificate(state, ["a", "b"], ["10.0.0.1", "10.0.0.2"])
            two = sa.ensure_certificate(state, ["a"], ["10.0.0.1"])
            self.assertEqual(one.fingerprint_sha256, two.fingerprint_sha256)

    def test_bad_hostname_not_in_config(self):
        hosts = ["bad\nhost", "trail\n", "$x", "ok.local", "a b"]
        names = sa._names(hosts, ["10.0.0.1", "10.0.0.9\n", "nope\n[x]"])
        self.assertEqual(names, ["DNS:ok.local", "IP:10.0.0.1"])
        conf = sa._config(names)
        for bad in ("bad", "trail", "$x", "nope", "[x]"):
            self.assertNotIn(bad, conf)

    def test_scoped_ipv6_with_newline_not_in_config(self):
        names = sa._names([], ["fe80::1%x\n[evil]", "fe80::2%en0"])
        self.assertEqual(names, ["IP:fe80::1", "IP:fe80::2"])
        conf = sa._config(names)
        self.assertNotIn("evil", conf)
        self.assertNotIn("%", conf)
        self.assertNotIn("[evil", conf)
        # the config itself drops any odd value, whatever reaches it
        self.assertNotIn("oops", sa._config(["DNS:ok", "DNS:a\n[oops]"]))

    def test_failed_openssl_leaves_old_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            one = sa.ensure_certificate(state, ["a"], [])
            before = one.cert_path.read_bytes()
            failed = mock.Mock(returncode=1, stderr=b"boom")
            with mock.patch.object(sa.subprocess, "run", return_value=failed):
                with self.assertRaises(sa.TlsError):
                    sa.ensure_certificate(state, ["other"], [])
            self.assertEqual(one.cert_path.read_bytes(), before)
            self.assertEqual(sorted(p.name for p in state.iterdir()), ["cert.json", "server.pem"])
            again = sa.ensure_certificate(state, ["a"], [])
            self.assertEqual(again.fingerprint_sha256, one.fingerprint_sha256)

    def test_meta_fingerprint_mismatch_regenerates(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            one = sa.ensure_certificate(state, ["a"], [])
            meta = state / "cert.json"
            data = json.loads(meta.read_text())
            data["fingerprint"] = "00:" * 31 + "00"
            meta.write_text(json.dumps(data))
            two = sa.ensure_certificate(state, ["a"], [])
            self.assertNotEqual(one.fingerprint_sha256, two.fingerprint_sha256)
            self.assertEqual(json.loads(meta.read_text())["fingerprint"], two.fingerprint_sha256)

    def test_certificate_regenerated_when_expired(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            one = sa.ensure_certificate(state, ["a"], [])
            later = time.time() + 900 * 86400
            with mock.patch.object(sa.time, "time", return_value=later):
                two = sa.ensure_certificate(state, ["a"], [])
            self.assertNotEqual(one.fingerprint_sha256, two.fingerprint_sha256)

    def test_certificate_completes_tls_handshake(self):
        # A key with explicit curve parameters loads but shares no cipher with any client.
        with tempfile.TemporaryDirectory() as tmp:
            info = sa.ensure_certificate(Path(tmp), ["localhost"], ["127.0.0.1"])
            server_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            server_ctx.minimum_version = ssl.TLSVersion.TLSv1_2
            server_ctx.load_cert_chain(str(info.cert_path))
            client_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            client_ctx.check_hostname = False
            client_ctx.verify_mode = ssl.CERT_NONE
            result = {}
            with socket.socket() as listener:
                listener.bind(("127.0.0.1", 0))
                listener.listen(1)

                def serve():
                    conn, _ = listener.accept()
                    try:
                        with server_ctx.wrap_socket(conn, server_side=True) as tls:
                            result["server"] = tls.version()
                    except (OSError, ssl.SSLError) as exc:
                        result["server"] = repr(exc)

                thread = threading.Thread(target=serve)
                thread.start()
                try:
                    raw = socket.create_connection(listener.getsockname(), timeout=5)
                    with client_ctx.wrap_socket(raw, server_hostname="localhost") as tls:
                        result["client"] = tls.version()
                except (OSError, ssl.SSLError) as exc:
                    result["client"] = repr(exc)
                thread.join(5)
            self.assertIn(result.get("client"), ("TLSv1.2", "TLSv1.3"), result)

    def test_certificate_without_named_curve_marker_regenerates(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            one = sa.ensure_certificate(state, ["a"], [])
            meta = state / "cert.json"
            data = json.loads(meta.read_text())
            data.pop("key", None)  # written before keys used a named curve
            meta.write_text(json.dumps(data))
            two = sa.ensure_certificate(state, ["a"], [])
            self.assertNotEqual(one.fingerprint_sha256, two.fingerprint_sha256)

    def test_certificate_error_without_openssl(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"PATH": ""}):
            with self.assertRaises(sa.TlsError) as cm:
                sa.ensure_certificate(Path(tmp), ["a"], [])
        self.assertIn("HTTPS = False", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
