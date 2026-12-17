"""Black-box contract tests: every SimpleAdmin server must pass these (see docs/api.md).

Run against one server kind::

    SA_SERVER=py python3 -m unittest tests.contract.test_api -v
    SA_SERVER=ps python3 -m unittest tests.contract.test_api -v

Without SA_SERVER the module contributes no tests, so ``unittest discover`` over ``tests`` (the
unit suite) skips it; the server it targets does not need to exist for the unit suite to pass.
Each test starts its own server, so tests cannot affect one another. Slow tests (10 s or more)
are marked SLOW.
"""

from __future__ import annotations

import json
import os
import signal
import socket
import sys
import tempfile
import threading
import time
import unittest

from tests.contract import harness

KIND = os.environ.get("SA_SERVER", "py")
ROOT = harness.ROOT
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
       "font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self'; "
       "frame-ancestors 'none'; object-src 'none'; require-trusted-types-for 'script'")


def load_tests(loader, standard_tests, pattern):
    if "SA_SERVER" not in os.environ:
        print("contract tests skipped: set SA_SERVER=py or ps", file=sys.stderr)
        return unittest.TestSuite()
    return standard_tests


class ContractCase(unittest.TestCase):
    def start(self, **overrides):
        running = harness.start_server(KIND, overrides)
        self.addCleanup(running.stop)
        return running

    def logged_in(self, **overrides):
        running = self.start(**overrides)
        client = running.client()
        resp = client.login()
        self.assertEqual(resp.status, 200, running.output())
        return running, client


class LoginTests(ContractCase):
    def test_login_ok_sets_cookie_flags(self):
        running = self.start()
        resp = running.client().login()
        self.assertEqual(resp.status, 200)
        self.assertEqual(resp.json(), {"ok": True})
        cookies = [c for c in resp.set_cookies() if c.startswith("sa_session=")]
        self.assertEqual(len(cookies), 1, resp.headers)
        attrs = [a.strip().lower() for a in cookies[0].split(";")[1:]]
        for wanted in ("httponly", "samesite=strict", "path=/", "secure"):
            self.assertIn(wanted, attrs)

    def test_wrong_password_401(self):
        running = self.start()
        resp = running.client().login("not the password")
        self.assertEqual(resp.status, 401)
        self.assertEqual(resp.json()["error"], "wrong_password")

    def test_backoff_429_after_five(self):
        running = self.start()
        client = running.client()
        for _ in range(5):
            self.assertEqual(client.login("wrong").status, 401)
        resp = client.login("wrong")
        self.assertEqual(resp.status, 429)
        body = resp.json()
        self.assertEqual(body["error"], "too_many_attempts")
        self.assertEqual(body["retry_after"], 30)

    # The global fallback (more than 30 failures across all addresses in 15 minutes makes every
    # attempt wait at least 60 s) is not covered here: it is too slow for a contract run. The unit
    # tests of LoginLimiter cover it.

    def test_right_password_429_during_wait(self):
        running = self.start()
        client = running.client()
        for _ in range(5):
            self.assertEqual(client.login("wrong").status, 401)
        self.assertEqual(client.login("wrong").status, 429)
        resp = client.login()
        self.assertEqual(resp.status, 429)
        self.assertEqual(resp.json()["error"], "too_many_attempts")

    def test_success_resets_count(self):
        running = self.start()
        client = running.client()
        for _ in range(4):
            self.assertEqual(client.login("wrong").status, 401)
        self.assertEqual(client.login().status, 200)
        for _ in range(5):
            self.assertEqual(client.login("wrong").status, 401)

    def test_login_requires_origin_and_header(self):
        running = self.start()
        client = running.client()
        for kwargs in ({"xsa": False}, {"origin": "https://evil.example"}, {"origin": None}):
            resp = client.post("/api/login", {"password": running.password}, **kwargs)
            self.assertEqual((kwargs, resp.status), (kwargs, 403))
            self.assertEqual(resp.json()["error"], "bad_origin")

    def test_parallel_wrong_logins_hold_backoff(self):
        running = self.start()
        statuses = []
        lock = threading.Lock()

        def attempt():
            status = running.client().login("wrong").status
            with lock:
                statuses.append(status)

        threads = [threading.Thread(target=attempt) for _ in range(12)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(20)
        self.assertEqual(sorted(statuses), [401] * 5 + [429] * 7)

    def test_special_password(self):
        password = "p\u00e4$$ 'w\"d"
        running = self.start(PASSWORD=password)
        self.assertEqual(running.client().login(password).status, 200)

    def test_empty_password_warns(self):
        running = self.start(PASSWORD="")
        self.assertIn("Warning: PASSWORD is empty. Anyone on the allowed networks can log in.",
                      running.output())


class SessionAndOriginTests(ContractCase):
    def test_post_without_origin_403(self):
        _, client = self.logged_in()
        resp = client.post("/api/keepalive", origin=None)
        self.assertEqual(resp.status, 403)
        self.assertEqual(resp.json()["error"], "bad_origin")

    def test_post_with_foreign_origin_403(self):
        _, client = self.logged_in()
        resp = client.post("/api/keepalive", origin="https://evil.example")
        self.assertEqual(resp.status, 403)
        self.assertEqual(resp.json()["error"], "bad_origin")

    def test_post_without_header_403(self):
        _, client = self.logged_in()
        resp = client.post("/api/keepalive", xsa=False)
        self.assertEqual(resp.status, 403)
        self.assertEqual(resp.json()["error"], "bad_origin")

    def test_api_requires_session(self):
        client = self.start().client()
        for path in ("/api/system", "/api/stats"):
            resp = client.get(path)
            self.assertEqual((path, resp.status), (path, 401))
            self.assertEqual(resp.json()["error"], "not_logged_in")
        resp = client.post("/api/keepalive")
        self.assertEqual(resp.status, 401)
        self.assertEqual(resp.json()["error"], "not_logged_in")

    def test_session_reports_login_state(self):
        running = self.start()
        client = running.client()
        self.assertFalse(client.get("/api/session").json()["authenticated"])
        client.login()
        body = client.get("/api/session").json()
        self.assertTrue(body["authenticated"])
        self.assertEqual(body["version"], (ROOT / "VERSION").read_text().strip())

    def test_logout_204_ends_session(self):
        _, client = self.logged_in()
        self.assertEqual(client.post("/api/logout").status, 204)
        self.assertEqual(client.get("/api/system").status, 401)


class HeaderTests(ContractCase):
    def test_security_headers_on_index_and_api(self):
        client = self.start().client()
        for path in ("/", "/api/session"):
            resp = client.get(path)
            self.assertEqual(resp.status, 200, path)
            self.assertEqual(resp.header("Content-Security-Policy"), CSP, path)
            self.assertEqual(resp.header("X-Content-Type-Options"), "nosniff", path)
            self.assertEqual(resp.header("Referrer-Policy"), "no-referrer", path)
        self.assertEqual(client.get("/api/session").header("Cache-Control"), "no-store")


class DataTests(ContractCase):
    def test_system_fields(self):
        _, client = self.logged_in()
        body = client.get("/api/system").json()
        number = (int, float)
        for key, kinds in (("hostname", str), ("os", str), ("os_version", str),
                           ("uptime_s", number), ("ips", list), ("elevated", bool),
                           ("version", str), ("idle_timeout_s", number), ("features", dict)):
            self.assertIsInstance(body.get(key), kinds, key)
        self.assertEqual(body["version"], (ROOT / "VERSION").read_text().strip())
        self.assertEqual(body["idle_timeout_s"], 30 * 60)
        self.assertIs(body["features"].get("dashboard"), True)

    def assert_stats(self, body):
        self.assertIsInstance(body["ts"], (int, float))
        self.assertGreaterEqual(body["cpu_pct"], 0)
        self.assertLessEqual(body["cpu_pct"], 100)
        self.assertGreater(body["mem"]["total"], 0)
        self.assertLessEqual(body["mem"]["used"], body["mem"]["total"])
        self.assertTrue(body["disks"])
        for disk in body["disks"]:
            self.assertIsInstance(disk["mount"], str)
            self.assertGreater(disk["total"], 0)
            self.assertLessEqual(disk["used"], disk["total"])
        self.assertIsInstance(body["idle_remaining_s"], (int, float))

    def test_stats_schema(self):
        _, client = self.logged_in()
        self.assert_stats(client.get("/api/stats").json())

    def test_ws_stats_pushes_within_3s(self):
        running, client = self.logged_in()
        ws = running.ws("/ws/stats", client=client)
        self.addCleanup(ws.close)
        self.assertEqual(ws.status, 101)
        self.assert_stats(json.loads(ws.recv_text(3.0)))

    def test_ws_closed_after_logout(self):
        running, client = self.logged_in()
        ws = running.ws("/ws/stats", client=client)
        self.addCleanup(ws.close)
        self.assertEqual(ws.status, 101)
        ws.recv_text(3.0)
        self.assertEqual(client.post("/api/logout").status, 204)
        with self.assertRaises(ConnectionError):
            ws.recv_text(3.0)  # a stats frame here would mean the socket outlived the session
        self.assertEqual(ws.close_code, 1008)

    def test_ws_refused_with_foreign_origin(self):
        running, client = self.logged_in()
        ws = running.ws("/ws/stats", client=client, origin="https://evil.example")
        self.addCleanup(ws.close)
        self.assertEqual(ws.status, 403)

    def test_ws_refused_without_session(self):
        running = self.start()
        ws = running.ws("/ws/stats")
        self.addCleanup(ws.close)
        self.assertEqual(ws.status, 401)


class HostTests(ContractCase):
    def test_foreign_host_403(self):
        running = self.start()
        client = running.client()
        host = f"evil.example:{running.port}"
        origin = f"{running.scheme}://{host}"
        resp = client.get("/", headers={"Host": host}, origin=origin)
        self.assertEqual(resp.status, 403)
        self.assertNotIn(b"<html", resp.body.lower())
        resp = client.post("/api/login", {"password": running.password},
                           headers={"Host": host}, origin=origin)
        self.assertEqual(resp.status, 403)
        self.assertEqual(resp.json()["error"], "bad_host")
        self.assertFalse(client.cookies)

    def test_unlisted_ip_literal_host_ok(self):
        running = self.start()
        client = running.client()
        host = f"10.255.255.1:{running.port}"
        origin = f"{running.scheme}://{host}"
        resp = client.get("/api/system", headers={"Host": host}, origin=origin)
        self.assertEqual(resp.status, 401)
        self.assertEqual(resp.json()["error"], "not_logged_in")
        resp = client.post("/api/login", {"password": running.password},
                           headers={"Host": host}, origin=origin)
        self.assertEqual(resp.status, 200)

    def test_origin_must_match_request_host(self):
        running = self.start()
        client = running.client()
        resp = client.post("/api/login", {"password": running.password},
                           headers={"Host": f"127.0.0.1:{running.port}"},
                           origin=f"{running.scheme}://localhost:{running.port}")
        self.assertEqual(resp.status, 403)
        self.assertEqual(resp.json()["error"], "bad_origin")
        self.assertFalse(client.cookies)

    def test_duplicate_host_400(self):
        running = self.start()
        conn = running.client()._connect()
        try:
            conn.putrequest("GET", "/api/session", skip_host=True)
            conn.putheader("Host", f"127.0.0.1:{running.port}")
            conn.putheader("Host", f"localhost:{running.port}")
            conn.endheaders()
            resp = conn.getresponse()
            status, body = resp.status, resp.read()
        finally:
            conn.close()
        self.assertEqual(status, 400)
        self.assertEqual(json.loads(body)["error"], "bad_request")

    def test_localhost_host_ok(self):
        running = self.start()
        client = running.client()
        host = f"localhost:{running.port}"
        origin = f"{running.scheme}://{host}"
        resp = client.post("/api/login", {"password": running.password},
                           headers={"Host": host}, origin=origin)
        self.assertEqual(resp.status, 200)
        resp = client.get("/api/session", headers={"Host": host}, origin=origin)
        self.assertEqual(resp.status, 200)
        self.assertTrue(resp.json()["authenticated"])


class ConnectionLimitTests(ContractCase):
    def test_slow_headers_closed(self):  # SLOW (about 15 s)
        running = self.start()
        raw = socket.create_connection((running.host, running.port), timeout=5)
        sock = raw
        if running.scheme == "https":
            sock = harness._client_context().wrap_socket(raw, server_hostname=running.host)
        self.addCleanup(sock.close)
        pad = "a" * 40
        request = (f"GET / HTTP/1.1\r\nHost: {running.host}:{running.port}\r\n"
                   f"X-Pad: {pad}\r\n\r\n").encode()
        start = time.monotonic()
        closed_after = None
        for byte in request:
            if time.monotonic() - start > 22:
                break
            try:
                sock.sendall(bytes([byte]))
                sock.settimeout(2.0)
                data = sock.recv(4096)
            except socket.timeout:
                continue
            except (OSError, ConnectionError):
                data = b""
            if data == b"":
                closed_after = time.monotonic() - start
                break
            self.fail(f"server answered a request that never finished: {data[:80]!r}")
        self.assertIsNotNone(closed_after, "slow client was never disconnected")
        self.assertLess(closed_after, 20)

    def test_connection_burst_not_reset(self):
        # A browser opens several connections at once; a short listen backlog (socketserver's
        # default of 5) resets them. Each burst stays well under the 128 backlog, and the pause
        # lets the accept loop drain, so the test checks the backlog, not flood throughput
        # (back-to-back bursts of 300 overflow any backlog on a loaded machine).
        running = self.start()
        resets = 0
        for _ in range(5):
            held = []
            for _ in range(60):
                try:
                    held.append(socket.create_connection((running.host, running.port), timeout=5))
                except ConnectionResetError:
                    resets += 1
            for sock in held:
                sock.close()
            time.sleep(0.3)
        self.assertEqual(resets, 0, "connections were reset while connecting")

    def test_connection_cap(self):
        running = self.start()
        held = []
        try:
            for _ in range(64):
                held.append(socket.create_connection((running.host, running.port), timeout=5))
            time.sleep(0.5)
            extra = socket.create_connection((running.host, running.port), timeout=5)
            extra.settimeout(3)
            try:
                data = extra.recv(1)
            except socket.timeout:
                data = None  # still open: the cap did not apply
            except (ConnectionError, OSError):
                data = b""
            extra.close()
            self.assertEqual(data, b"", "65th connection was not closed")
        finally:
            for sock in held:
                sock.close()
        deadline = time.monotonic() + 5
        while True:  # slots free up once the held connections are gone
            try:
                self.assertEqual(running.client().get("/api/session").status, 200)
                break
            except (OSError, ConnectionError, harness.HarnessError):
                if time.monotonic() > deadline:
                    raise
                time.sleep(0.2)


class StopTests(ContractCase):
    def test_idle_timeout_stops_server(self):  # SLOW (about 6 s)
        running, _ = self.logged_in(IDLE_TIMEOUT_MINUTES=0.1)
        self.assertIsNotNone(running.wait_exit(10), "server still running after idle timeout")
        self.assertIn("SimpleAdmin stopped.", running.output())

    def test_http_request_counts_as_activity(self):  # SLOW (about 16 s)
        running, client = self.logged_in(IDLE_TIMEOUT_MINUTES=0.1)
        for _ in range(3):
            time.sleep(3)
            self.assertEqual(client.get("/api/stats").status, 200)
            self.assertTrue(running.alive(), "server stopped while requests kept arriving")
        self.assertIsNotNone(running.wait_exit(10), "server did not stop after the requests ended")

    def test_ws_does_not_count_as_activity(self):  # SLOW (about 6 s)
        running, client = self.logged_in(IDLE_TIMEOUT_MINUTES=0.1)
        ws = running.ws("/ws/stats", client=client)
        self.addCleanup(ws.close)
        self.assertEqual(ws.status, 101)
        ws.recv_text(3.0)
        self.assertIsNotNone(running.wait_exit(10), "open WebSocket kept the server alive")

    def test_session_polling_is_not_activity(self):  # SLOW (about 7 s)
        running, client = self.logged_in(IDLE_TIMEOUT_MINUTES=0.1)
        deadline = time.monotonic() + 12
        while running.alive() and time.monotonic() < deadline:
            try:
                client.get("/api/session")
                client.get("/")
            except (OSError, ConnectionError, harness.HarnessError):
                pass  # the server went away mid-request
            time.sleep(1)
        self.assertIsNotNone(running.wait_exit(1), "polling /api/session kept the server alive")
        self.assertIn("SimpleAdmin stopped.", running.output())

    @unittest.skipIf(KIND != "py" or os.name == "nt", "SIGINT is POSIX-only")
    def test_sigint_with_open_ws_exits_within_3s(self):
        running, client = self.logged_in()
        ws = running.ws("/ws/stats", client=client)
        self.addCleanup(ws.close)
        self.assertEqual(ws.status, 101)
        ws.recv_text(3.0)
        running.proc.send_signal(signal.SIGINT)
        self.assertEqual(running.wait_exit(3), 0, "not stopped with exit 0 within 3 s of SIGINT")
        self.assertIn("SimpleAdmin stopped.", running.output())

    def test_stop_endpoint_exits(self):
        running, client = self.logged_in()
        self.assertEqual(client.post("/api/stop").status, 202)
        self.assertIsNotNone(running.wait_exit(3), "server still running 3 s after /api/stop")
        self.assertIn("SimpleAdmin stopped.", running.output())

    def test_stop_with_open_ws_exits_within_3s(self):
        running, client = self.logged_in()
        ws = running.ws("/ws/stats", client=client)
        self.addCleanup(ws.close)
        self.assertEqual(ws.status, 101)
        self.assertEqual(client.post("/api/stop").status, 202)
        self.assertIsNotNone(running.wait_exit(3), "open WebSocket delayed the stop")


class StartupTests(ContractCase):
    def test_refused_network_closes_connection(self):
        running = self.start(ALLOWED_NETWORKS=["10.0.0.0/8"])
        with socket.create_connection((running.host, running.port), timeout=5) as sock:
            sock.settimeout(5)
            try:
                sock.sendall(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
                data = sock.recv(4096)
            except (ConnectionResetError, BrokenPipeError):
                data = b""
        self.assertEqual(data, b"", "server answered a refused connection")
        match = running.wait_for(
            r"Refused connection from 127\.0\.0\.1 \(not in ALLOWED_NETWORKS\)", 3
        )
        self.assertTrue(match, running.output())

    def test_port_in_use_message(self):
        with socket.socket() as blocker:
            blocker.bind(("127.0.0.1", 0))
            blocker.listen(1)
            port = blocker.getsockname()[1]
            running = harness.start_server(KIND, {"PORT": port}, expect="exit")
            self.addCleanup(running.stop)
        self.assertEqual(running.proc.returncode, 1)
        self.assertIn(
            f"Error: Port {port} is already in use. "
            "Change PORT in the settings at the top of this file.",
            running.output(),
        )
        self.assertNotIn("Traceback", running.output())

    @unittest.skipIf(KIND != "py", "the PATH trick only applies to the Python server")
    def test_https_refuses_without_openssl(self):
        with tempfile.TemporaryDirectory() as empty:
            running = harness.start_server(
                KIND, {"HTTPS": True}, env={"PATH": empty}, expect="exit"
            )
            self.addCleanup(running.stop)
        self.assertEqual(running.proc.returncode, 1)
        self.assertIn("HTTPS = False", running.output())
        self.assertNotIn("Traceback", running.output())


if __name__ == "__main__":
    unittest.main()
