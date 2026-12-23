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
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.parse
from pathlib import Path

from tests.contract import harness

KIND = os.environ.get("SA_SERVER", "py")
ROOT = harness.ROOT
def _elevated():
    """Whether these tests run with full rights: then a request the server should refuse could
    really restart this computer or make an account."""
    if hasattr(os, "geteuid"):
        return os.geteuid() == 0
    import ctypes
    return bool(ctypes.windll.shell32.IsUserAnAdmin())


ELEVATED = _elevated()
WHOLE_DISK = os.environ.get("SystemDrive", "C:") + "\\" if KIND == "ps" else "/"
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
       "font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self'; "
       "frame-ancestors 'none'; object-src 'none'; require-trusted-types-for 'script'")


def load_tests(loader, standard_tests, pattern):
    if "SA_SERVER" not in os.environ:
        print("contract tests skipped: set SA_SERVER=py or ps", file=sys.stderr)
        return unittest.TestSuite()
    return standard_tests


def raw_socket(running, timeout=5):
    """A connected socket (TLS when the server uses HTTPS), for requests http.client can't send."""
    raw = socket.create_connection((running.host, running.port), timeout=timeout)
    if running.scheme == "https":
        return harness._client_context().wrap_socket(raw, server_hostname=running.host)
    return raw


def read_response(sock):
    """(status, headers dict, body) of one response; None if the server closed first."""
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = sock.recv(4096)
        if not chunk:
            return None
        data += chunk
    head, _, body = data.partition(b"\r\n\r\n")
    lines = head.decode("latin-1").split("\r\n")
    headers = {k.strip().lower(): v.strip() for k, _, v in (h.partition(":") for h in lines[1:])}
    length = int(headers.get("content-length", "0"))
    while len(body) < length:
        chunk = sock.recv(4096)
        if not chunk:
            break
        body += chunk
    return int(lines[0].split()[1]), headers, body[:length]


def in_files(path):
    """A full path as Files names it with the whole disk (WHOLE_DISK) as FILE_ROOT."""
    return os.path.realpath(path)[len(WHOLE_DISK):].replace(os.sep, "/")


def link_folder(target, link):
    """A link to a folder: a symlink, or on Windows a junction, which any account may make."""
    if KIND == "ps":
        import _winapi
        _winapi.CreateJunction(target, link)
    else:
        os.symlink(target, link)


def counts(changed, skipped=0, hard_links=0):
    return {"changed": changed, "skipped": skipped, "hard_links": hard_links}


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


def _exits_while_polled(running, client, path, for_s=8):
    """True if the server idled out while path was asked for every 0.5 s (polling never
    stops before it exits or for_s is over, so an exit can't come after the polling)."""
    deadline = time.monotonic() + for_s
    while time.monotonic() < deadline:
        if running.wait_exit(0.5) is not None:
            return True
        try:
            client.get(path)
        except OSError:
            return running.wait_exit(2) is not None
    return False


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

    def test_empty_password_refuses_to_start(self):
        running = harness.start_server(KIND, {"PASSWORD": ""}, expect="exit")
        self.addCleanup(running.stop)
        self.assertEqual(running.proc.returncode, 1)
        self.assertIn("Error: PASSWORD is empty", running.output())
        self.assertIn("ALLOW_EMPTY_PASSWORD = True", running.output())
        self.assertNotIn("Traceback", running.output())

    def test_empty_password_allowed_warns(self):
        running = self.start(PASSWORD="", ALLOW_EMPTY_PASSWORD=True)
        self.assertIn("Warning: PASSWORD is empty. Anyone on the allowed networks can log in.",
                      running.output())
        self.assertEqual(running.client().login("").status, 200)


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

    def test_refused_post_is_not_activity(self):  # SLOW (about 6 s)
        running, client = self.logged_in(IDLE_TIMEOUT_MINUTES=0.1)
        deadline = time.monotonic() + 12
        while running.alive() and time.monotonic() < deadline:
            try:
                self.assertEqual(client.post("/api/keepalive", origin=None).status, 403)
            except (OSError, ConnectionError, harness.HarnessError):
                pass  # the server went away mid-request
            time.sleep(1)
        self.assertIsNotNone(running.wait_exit(1), "refused POSTs kept the server alive")

    def assert_next_request_clean(self, running, cookies, first):
        """Send `first` (a POST with a body the server won't read) and a GET /api/session on one
        kept-alive connection: the GET must get a real answer, or the server must close the
        connection after the first reply; never a 400 from parsing the body as a request."""
        sock = raw_socket(running)
        self.addCleanup(sock.close)
        host = f"{running.host}:{running.port}"
        cookie = f"Cookie: {cookies}\r\n" if cookies else ""
        first = first.replace("<HOST>", host).replace("<ORIGIN>", running.base_url)
        sock.sendall(first.replace("<COOKIE>", cookie).encode())
        status, headers, _ = read_response(sock)
        self.assertIn(status, (204, 401, 403, 404, 405))
        try:
            sock.sendall((f"GET /api/session HTTP/1.1\r\nHost: {host}\r\n\r\n").encode())
            second = read_response(sock)
        except (OSError, ConnectionError):
            second = None
        if second is None:
            self.assertEqual(headers.get("connection", "").lower(), "close")
        else:
            self.assertEqual(second[0], 200, second)

    def test_unread_body_does_not_leak_into_next_request(self):
        body = '{"password": "x"}'
        template = ("POST <PATH> HTTP/1.1\r\nHost: <HOST>\r\nOrigin: <ORIGIN>\r\n"
                    "X-SimpleAdmin: 1\r\n<COOKIE>Content-Type: application/json\r\n"
                    f"Content-Length: {len(body)}\r\n\r\n{body}")
        running, client = self.logged_in()
        cookies = "; ".join("{}={}".format(*kv) for kv in client.cookies.items())
        for path, with_cookie in (("/api/keepalive", True), ("/api/keepalive", False),
                                  ("/api/nope", True), ("/api/session", False),
                                  ("/api/logout", True)):
            with self.subTest(path=path, cookie=with_cookie):
                self.assert_next_request_clean(running, cookies if with_cookie else "",
                                               template.replace("<PATH>", path))
        bad_origin = template.replace("<PATH>", "/api/login").replace("X-SimpleAdmin: 1\r\n", "")
        self.assert_next_request_clean(running, "", bad_origin)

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
        reach = body["reach"]
        self.assertIsInstance(reach["lan"]["reachable"], bool)
        self.assertIsInstance(reach["lan"]["url"], (str, type(None)))
        self.assertIn(reach["internet"], ("blocked", "exposed", "port_forward_only"))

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
        # Present in every frame: the busiest GPU's busy %, or null when it can't be read.
        self.assertIn("gpu_pct", body)
        if body["gpu_pct"] is not None:
            self.assertIsInstance(body["gpu_pct"], (int, float))
            self.assertGreaterEqual(body["gpu_pct"], 0)
            self.assertLessEqual(body["gpu_pct"], 100)
        sensors = body["sensors"]
        if sensors is not None:
            self.assertEqual(set(sensors), {"temps", "fans"})
            for temp in sensors["temps"]:
                self.assertEqual(set(temp), {"label", "c", "high", "crit"})
            for fan in sensors["fans"]:
                self.assertEqual(set(fan), {"label", "rpm"})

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

    def test_stats_refused_when_dashboard_off(self):
        running, client = self.logged_in(FEATURES={"dashboard": False})
        self.assertIs(client.get("/api/system").json()["features"]["dashboard"], False)
        resp = client.get("/api/stats")
        self.assertEqual(resp.status, 403)
        self.assertEqual(resp.json()["error"], "feature_off")
        ws = running.ws("/ws/stats", client=client)
        self.addCleanup(ws.close)
        self.assertEqual(ws.status, 403)

    def test_ws_refused_without_session(self):
        running = self.start()
        ws = running.ws("/ws/stats")
        self.addCleanup(ws.close)
        self.assertEqual(ws.status, 401)


class FilesTests(ContractCase):
    """Against a temp FILE_ROOT holding docs/a.txt, beside a folder it must never reach."""

    def setUp(self):
        base = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, base, True)
        self.root = os.path.join(base, "root")
        self.outside = os.path.join(base, "outside")
        os.makedirs(os.path.join(self.root, "docs"))
        os.makedirs(self.outside)
        with open(os.path.join(self.root, "docs", "a.txt"), "wb") as f:
            f.write(b"hello\n")
        with open(os.path.join(self.outside, "secret.txt"), "w") as f:
            f.write("secret")
        link_folder(self.outside, os.path.join(self.root, "out-link"))

    def client(self, **overrides):
        _, client = self.logged_in(FILE_ROOT=self.root, **overrides)
        return client

    @staticmethod
    def q(endpoint, **params):
        return endpoint + "?" + urllib.parse.urlencode(params)

    def test_list_and_download(self):
        client = self.client()
        resp = client.get(self.q("/api/files", path=""))
        self.assertEqual(resp.status, 200)
        names = [e["name"] for e in resp.json()["entries"]]
        self.assertEqual(names, ["docs", "out-link"])
        self.assertNotIn(self.root, resp.text())
        self.assertEqual(resp.json()["root_name"], os.path.basename(self.root))
        self.assertIs(resp.json()["truncated"], False)
        resp = client.get(self.q("/api/files/download", path="docs/a.txt"))
        self.assertEqual((resp.status, resp.body), (200, b"hello\n"))
        self.assertEqual(resp.header("Content-Type"), "application/octet-stream")
        self.assertTrue(resp.header("Content-Disposition").startswith("attachment;"))
        self.assertEqual(resp.header("Content-Length"), "6")

    def test_confined(self):
        client = self.client()
        for path in ("../outside", "out-link", "/etc"):
            resp = client.get(self.q("/api/files", path=path))
            self.assertIn(resp.status, (400, 403), path)
        resp = client.get(self.q("/api/files/download", path="out-link/secret.txt"))
        self.assertEqual(resp.status, 403)
        self.assertNotIn(b"secret", resp.body)
        resp = client.post(self.q("/api/files/upload", path="out-link", name="x.txt"), b"x")
        self.assertEqual(resp.status, 403)
        self.assertFalse(os.path.exists(os.path.join(self.outside, "x.txt")))

    def test_changes(self):
        client = self.client()
        self.assertEqual(client.post("/api/files/mkdir", {"path": "", "name": "new"}).status, 201)
        resp = client.post(self.q("/api/files/upload", path="new", name="up.bin"), b"\x00\x01")
        self.assertEqual(resp.status, 201)
        with open(os.path.join(self.root, "new", "up.bin"), "rb") as f:
            self.assertEqual(f.read(), b"\x00\x01")
        resp = client.post(self.q("/api/files/upload", path="new", name="up.bin"), b"zz")
        self.assertEqual((resp.status, resp.json()["error"]), (409, "exists"))
        resp = client.post(self.q("/api/files/upload", path="new", name="up.bin", overwrite="1"),
                           b"zz")
        self.assertEqual(resp.status, 201)
        resp = client.post("/api/files/rename", {"path": "new/up.bin", "name": "b.bin"})
        self.assertEqual(resp.status, 204)
        self.assertEqual(client.post("/api/files/delete", {"path": "new"}).status, 204)
        self.assertFalse(os.path.exists(os.path.join(self.root, "new")))
        self.assertEqual(client.post("/api/files/delete", {"path": "out-link"}).status, 204)
        self.assertTrue(os.path.exists(os.path.join(self.outside, "secret.txt")))
        resp = client.post("/api/files/delete", {"path": ""})
        self.assertEqual(resp.status, 400)

    def test_new_move_copy_and_info(self):
        client = self.client()
        resp = client.post("/api/files/new", {"path": "docs", "name": "n.txt"})
        self.assertEqual(resp.status, 201)
        self.assertEqual(os.path.getsize(os.path.join(self.root, "docs", "n.txt")), 0)
        resp = client.post("/api/files/new", {"path": "docs", "name": "n.txt"})
        self.assertEqual((resp.status, resp.json()["error"]), (409, "exists"))
        self.assertEqual(client.post("/api/files/mkdir", {"path": "", "name": "dest"}).status, 201)
        resp = client.post("/api/files/copy", {"from": "docs", "to": "dest"})
        self.assertEqual((resp.status, resp.json()), (201, {"hard_links": 0}))
        with open(os.path.join(self.root, "dest", "docs", "a.txt")) as f:
            self.assertEqual(f.read(), "hello\n")
        resp = client.post("/api/files/copy", {"from": "docs/a.txt", "to": "docs",
                                               "name": "a copy.txt"})
        self.assertEqual(resp.status, 201)
        resp = client.post("/api/files/move", {"from": "docs/a copy.txt", "to": ""})
        self.assertEqual(resp.status, 204)
        self.assertTrue(os.path.isfile(os.path.join(self.root, "a copy.txt")))
        resp = client.post("/api/files/move", {"from": "docs", "to": "docs"})
        self.assertEqual((resp.status, resp.json()["error"]), (400, "into_itself"))
        resp = client.post("/api/files/move", {"from": "a copy.txt", "to": "out-link"})
        self.assertEqual(resp.status, 403)
        resp = client.post("/api/files/copy", {"from": "docs/a.txt", "to": "out-link"})
        self.assertEqual(resp.status, 403)
        self.assertEqual(sorted(os.listdir(self.outside)), ["secret.txt"])
        resp = client.post("/api/files/move", {"from": "docs", "to": 5})
        self.assertEqual(resp.status, 400)
        resp = client.get(self.q("/api/files/info", path="docs/a.txt"))
        self.assertEqual(resp.status, 200)
        info = resp.json()
        self.assertEqual((info["name"], info["type"], info["size"]), ("a.txt", "file", 6))
        for key in ("mtime", "ctime", "created", "mode", "mode_octal", "owner", "group",
                    "attributes", "link_inside"):
            self.assertIn(key, info)
        if KIND == "ps":  # Windows has attributes and an owner, but no mode
            self.assertEqual((info["mode"], info["mode_octal"], info["group"]), (None,) * 3)
            self.assertIsInstance(info["attributes"], list)
            self.assertIn("\\", info["owner"])
        else:
            self.assertIsNone(info["attributes"])
        info = client.get(self.q("/api/files/info", path="out-link")).json()
        self.assertEqual((info["type"], info["link_inside"]), ("link", None))
        self.assertNotIn(self.outside, json.dumps(info))

    def test_links_are_listed_as_links_and_never_saved_through(self):
        client = self.client()
        try:
            os.symlink(os.path.join(self.root, "docs", "a.txt"), os.path.join(self.root, "a-link"))
        except OSError:
            self.skipTest("making a link to a file needs administrator rights on Windows")
        by = {e["name"]: e for e in client.get(self.q("/api/files", path="")).json()["entries"]}
        self.assertEqual((by["a-link"]["type"], by["a-link"]["link"], by["a-link"]["link_to"]),
                         ("file", True, "docs/a.txt"))
        self.assertEqual((by["out-link"]["link"], by["out-link"]["link_to"]), (True, None))
        self.assertEqual((by["docs"]["link"], by["docs"]["link_to"]), (False, None))
        resp = client.post("/api/files/text", {"path": "a-link", "text": "x", "expect": None})
        self.assertEqual((resp.status, resp.json()["error"]), (400, "is_link"))
        with open(os.path.join(self.root, "docs", "a.txt")) as f:
            self.assertEqual(f.read(), "hello\n")

    def test_a_folder_link_inside_the_root_opens(self):
        client = self.client()
        link_folder(os.path.join(self.root, "docs"), os.path.join(self.root, "docs-link"))
        by = {e["name"]: e for e in client.get(self.q("/api/files", path="")).json()["entries"]}
        self.assertEqual((by["docs-link"]["type"], by["docs-link"]["link"],
                          by["docs-link"]["link_to"]), ("dir", True, "docs"))
        self.assertEqual((by["out-link"]["type"], by["out-link"]["link_to"]), ("link", None))
        body = client.get(self.q("/api/files", path="docs-link")).json()
        self.assertEqual((body["path"], [e["name"] for e in body["entries"]]), ("docs", ["a.txt"]))

    def test_a_change_through_a_link_is_refused(self):
        client = self.client()
        link_folder(os.path.join(self.root, "docs"), os.path.join(self.root, "docs-link"))
        for endpoint, body in (("/api/files/delete", {"path": "docs-link/a.txt"}),
                               ("/api/files/mkdir", {"path": "docs-link", "name": "x"}),
                               ("/api/files/chmod", {"path": "docs-link/a.txt", "mode": "0600",
                                                     "recursive": False})):
            if KIND == "ps" and endpoint == "/api/files/chmod":
                continue  # Windows has no modes
            resp = client.post(endpoint, body)
            self.assertEqual((resp.status, resp.json()["error"]), (409, "through_link"), endpoint)
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, "docs"))), ["a.txt"])

    def test_text(self):
        client = self.client()
        resp = client.get(self.q("/api/files/text", path="docs/a.txt"))
        self.assertEqual(resp.status, 200)
        body = resp.json()
        self.assertEqual(body["text"], "hello\n")
        self.assertIsInstance(body["file_id"], str)
        expect = {"mtime_ns": body["mtime_ns"], "size": body["size"]}
        # another file at the name, with the same size and time, is refused
        other = dict(expect, file_id="x" + body["file_id"])
        resp = client.post("/api/files/text", {"path": "docs/a.txt", "text": "no\n",
                                               "expect": other})
        self.assertEqual((resp.status, resp.json()["error"]), (409, "changed"))
        resp = client.post("/api/files/text", {"path": "docs/a.txt", "text": "bye\n",
                                               "expect": dict(expect, file_id=body["file_id"])})
        self.assertEqual(resp.status, 200)
        self.assertIsInstance(resp.json()["file_id"], str)
        resp = client.post("/api/files/text", {"path": "docs/a.txt", "text": "again\n",
                                               "expect": expect})
        self.assertEqual((resp.status, resp.json()["error"]), (409, "changed"))
        with open(os.path.join(self.root, "docs", "a.txt")) as f:
            self.assertEqual(f.read(), "bye\n")

    def test_text_up_to_the_editor_limit(self):
        # 1 MiB of text needing escapes (a JSON body well over 1 MiB) saves; a byte more doesn't.
        client = self.client()
        text = "\t\"\n" * (1024 * 1024 // 3) + "x" * (1024 * 1024 % 3)
        resp = client.post("/api/files/text", {"path": "docs/big.txt", "text": text,
                                               "expect": None})
        self.assertEqual(resp.status, 200)
        self.assertEqual(os.path.getsize(os.path.join(self.root, "docs", "big.txt")), 1024 * 1024)
        resp = client.post("/api/files/text", {"path": "docs/big.txt", "text": text + "x",
                                               "expect": None})
        self.assertEqual((resp.status, resp.json()["error"]), (413, "too_large"))

    def test_feature_switches_and_session(self):
        running = self.start(FILE_ROOT=self.root)
        self.assertEqual(running.client().get(self.q("/api/files", path="")).status, 401)
        client = self.client(FEATURES={"files": False})
        for path in ("/api/files", "/api/files/text"):
            resp = client.get(self.q(path, path=""))
            self.assertEqual((resp.status, resp.json()["error"]), (403, "feature_off"), path)
        client = self.client(FEATURES={"editor": False})
        self.assertEqual(client.get(self.q("/api/files", path="")).status, 200)
        resp = client.get(self.q("/api/files/text", path="docs/a.txt"))
        self.assertEqual((resp.status, resp.json()["error"]), (403, "feature_off"))

    def test_broken_off_upload_leaves_nothing(self):
        running, client = self.logged_in(FILE_ROOT=self.root)
        cookie = "; ".join("{}={}".format(*kv) for kv in client.cookies.items())
        sock = raw_socket(running)
        sock.sendall((f"POST {self.q('/api/files/upload', path='docs', name='part.bin')} "
                      f"HTTP/1.1\r\nHost: {running.host}:{running.port}\r\n"
                      f"Origin: {running.base_url}\r\nX-SimpleAdmin: 1\r\nCookie: {cookie}\r\n"
                      "Content-Length: 1000000\r\n\r\n").encode() + b"x" * 1000)
        time.sleep(0.5)
        sock.close()
        docs = os.path.join(self.root, "docs")
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and sorted(os.listdir(docs)) != ["a.txt"]:
            time.sleep(0.1)
        self.assertEqual(sorted(os.listdir(docs)), ["a.txt"])
        self.assertEqual(client.get(self.q("/api/files", path="")).status, 200)

    @unittest.skipUnless(KIND == "ps", "the Python server finishes a transfer under way")
    def test_signing_out_stops_an_upload(self):
        running, client = self.logged_in(FILE_ROOT=self.root)
        cookie = "; ".join("{}={}".format(*kv) for kv in client.cookies.items())
        sock = raw_socket(running)
        self.addCleanup(sock.close)
        sock.sendall((f"POST {self.q('/api/files/upload', path='docs', name='out.bin')} "
                      f"HTTP/1.1\r\nHost: {running.host}:{running.port}\r\n"
                      f"Origin: {running.base_url}\r\nX-SimpleAdmin: 1\r\nCookie: {cookie}\r\n"
                      f"Content-Length: {2 * 65536}\r\n\r\n").encode() + b"y" * 65536)
        time.sleep(0.5)
        self.assertEqual(client.post("/api/logout").status, 204)
        try:
            sock.sendall(b"y" * 65536)
            sock.settimeout(5)
            self.assertEqual(sock.recv(4096), b"")
        except ConnectionError:
            pass  # cut off
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, "docs"))), ["a.txt"])

    def test_a_slow_upload_keeps_the_server_running(self):
        # Idle timeout 2.4 s; the upload's steady progress over ~4 s counts as activity.
        running, client = self.logged_in(FILE_ROOT=self.root, IDLE_TIMEOUT_MINUTES=0.04)
        cookie = "; ".join("{}={}".format(*kv) for kv in client.cookies.items())
        sock = raw_socket(running)
        chunks = 8
        sock.sendall((f"POST {self.q('/api/files/upload', path='docs', name='slow.bin')} "
                      f"HTTP/1.1\r\nHost: {running.host}:{running.port}\r\n"
                      f"Origin: {running.base_url}\r\nX-SimpleAdmin: 1\r\nCookie: {cookie}\r\n"
                      f"Content-Length: {chunks * 65536}\r\n\r\n").encode())
        for _ in range(chunks):
            sock.sendall(b"y" * 65536)
            time.sleep(0.5)
        sock.settimeout(5)
        self.assertIn(b" 201 ", sock.recv(4096))
        sock.close()
        self.assertEqual(os.path.getsize(os.path.join(self.root, "docs", "slow.bin")),
                         chunks * 65536)

    def test_search(self):
        client = self.client()
        resp = client.get(self.q("/api/files/search", path="", q="A.TXT", content="0"))
        self.assertEqual(resp.status, 200)
        body = resp.json()
        self.assertEqual(set(body), {"results", "truncated", "reason", "skipped"})
        self.assertEqual((body["truncated"], body["reason"]), (False, None))
        self.assertEqual([r["path"] for r in body["results"]], ["docs/a.txt"])
        self.assertEqual(set(body["results"][0]),
                         {"path", "kind", "size", "mtime", "line", "snippet", "link", "link_to",
                          "hidden"})
        resp = client.get(self.q("/api/files/search", path="", q="hel*", content="1"))
        self.assertEqual(resp.json()["results"], [])  # a wildcard is for names only
        hit = client.get(self.q("/api/files/search", path="docs", q="ELL",
                                content="1")).json()["results"]
        self.assertEqual([(r["path"], r["line"], r["snippet"]) for r in hit],
                         [("docs/a.txt", 1, "hello")])
        # the link out is never walked
        body = client.get(self.q("/api/files/search", path="", q="secret", content="1")).json()
        self.assertEqual(body["results"], [])
        for params, status in (({"path": "", "q": ""}, 400), ({"path": "", "q": "x",
                                                                "content": "2"}, 400),
                               ({"path": "out-link", "q": "x"}, 403)):
            resp = client.get(self.q("/api/files/search", **params))
            self.assertEqual(resp.status, status, params)

    def test_search_cancel(self):
        client = self.client()
        resp = client.get(self.q("/api/files/search", path="", q="a", id="page-1"))
        self.assertEqual(resp.status, 200)
        resp = client.post("/api/files/search/cancel", {"id": "page-1"})
        self.assertEqual(resp.status, 204)  # nothing running any more: still fine
        for bad in ({"id": "x" * 65}, {"id": 5}, {}):
            self.assertEqual(client.post("/api/files/search/cancel", bad).status, 400, bad)
        resp = client.get(self.q("/api/files/search", path="", q="a", id="bad id!"))
        self.assertEqual(resp.status, 400)

    def test_hidden_entries_say_so(self):
        client = self.client()
        os.mkdir(os.path.join(self.root, ".cfg"))
        with open(os.path.join(self.root, ".cfg", "a.txt"), "wb"):
            pass
        want = {".cfg"}
        if KIND == "ps":
            subprocess.run(["attrib", "+h", os.path.join(self.root, "docs")], check=True)
            want.add("docs")
        entries = client.get(self.q("/api/files", path="")).json()["entries"]
        self.assertEqual({e["name"] for e in entries if e["hidden"]}, want)
        found = client.get(self.q("/api/files/search", path="", q="a.txt")).json()["results"]
        self.assertEqual({r["path"]: r["hidden"] for r in found},
                         {".cfg/a.txt": True, "docs/a.txt": KIND == "ps"})

    @unittest.skipUnless(KIND == "ps", "Windows' own rules for names")
    def test_windows_names(self):
        client = self.client()
        for name in ("a:b", "a.txt:stream", "a\\b", "NUL", "com1.txt", "dot.", "space ", "a?",
                     "a<b"):
            resp = client.post("/api/files/new", {"path": "", "name": name})
            self.assertEqual((resp.status, resp.json()["error"]), (400, "bad_name"), name)
        for path in ("docs\\a.txt", "docs/a.txt:stream", "docs/a.txt::$DATA", "C:"):
            resp = client.get(self.q("/api/files/download", path=path))
            self.assertEqual((resp.status, resp.json()["error"]), (400, "bad_path"), path)
        self.assertIs(client.get(self.q("/api/files", path="")).json()["fold_case"], True)

    @unittest.skipUnless(KIND == "ps", "Windows has no modes")
    def test_permissions_are_read_only_on_windows(self):
        client = self.client()
        for endpoint, body in (("chmod", {"path": "docs/a.txt", "mode": "0600"}),
                               ("chown", {"path": "docs/a.txt", "owner": "x", "group": ""})):
            resp = client.post("/api/files/" + endpoint, body)
            self.assertEqual((resp.status, resp.json()["error"]), (501, "not_supported"))

    @unittest.skipIf(KIND == "ps", "Windows has no modes")
    def test_chmod(self):
        client = self.client()
        path = os.path.join(self.root, "docs", "a.txt")
        resp = client.post("/api/files/chmod", {"path": "docs/a.txt", "mode": "0600",
                                                "recursive": False})
        self.assertEqual((resp.status, resp.json()), (200, counts(1)))
        self.assertEqual(os.stat(path).st_mode & 0o7777, 0o600)
        info = client.get(self.q("/api/files/info", path="docs/a.txt")).json()
        self.assertEqual((info["mode_octal"], info["system"]), ("0600", False))
        resp = client.post("/api/files/chmod", {"path": "docs", "mode": "0755",
                                                "recursive": True})
        self.assertEqual((resp.status, resp.json()), (200, counts(2)))
        for body, status, code in (
                ({"path": "docs/a.txt", "mode": "4755", "recursive": False}, 400, "special_bits"),
                ({"path": "docs/a.txt", "mode": "999", "recursive": False}, 400, "bad_mode"),
                ({"path": "out-link", "mode": "0777", "recursive": False}, 400, "is_link"),
                ({"path": "out-link/secret.txt", "mode": "0777", "recursive": False}, 403,
                 "outside_root"),
                ({"path": "docs", "mode": "0755", "recursive": "yes"}, 400, "bad_request")):
            resp = client.post("/api/files/chmod", body)
            self.assertEqual((resp.status, resp.json()["error"]), (status, code), body)

    @unittest.skipIf(KIND == "ps" or ELEVATED, "needs a system with modes, not as root")
    def test_chown_needs_root(self):
        client = self.client()
        resp = client.post("/api/files/chown", {"path": "docs/a.txt", "owner": "root",
                                                "group": "", "recursive": False})
        self.assertEqual((resp.status, resp.json()["error"]), (403, "not_elevated"))

    def test_changes_need_origin_and_header(self):
        client = self.client()
        resp = client.post("/api/files/mkdir", {"path": "", "name": "x"}, xsa=False)
        self.assertEqual(resp.status, 403)
        resp = client.post(self.q("/api/files/upload", path="", name="x"), b"x", origin=None)
        self.assertEqual(resp.status, 403)
        self.assertFalse(os.path.exists(os.path.join(self.root, "x")))


class ProcessesTests(ContractCase):
    SLEEP = "ping -n 30 127.0.0.1" if KIND == "ps" else "sleep 30"  # a program that runs a while

    def rows(self, client):
        resp = client.get("/api/processes")
        self.assertEqual(resp.status, 200)
        return {r["pid"]: r for r in resp.json()["processes"]}

    def test_list_start_and_end(self):
        _, client = self.logged_in()
        body = client.get("/api/processes").json()
        self.assertEqual(set(body), {"me", "elevated", "total_mem", "processes"})
        row = next(iter(body["processes"]))
        self.assertEqual(set(row), {"pid", "ppid", "name", "user", "cpu_pct", "mem", "command",
                                    "start", "path", "files_path"})
        self.assertTrue(any("simpleadmin" in r["command"] for r in body["processes"]))
        resp = client.post("/api/processes/start", {"command": self.SLEEP})
        self.assertEqual(resp.status, 201)
        pid = resp.json()["pid"]
        started = self.rows(client)[pid]
        self.assertEqual(started["command"], self.SLEEP)
        if KIND == "ps":  # Windows can't ask a program without a window to stop
            resp = client.post("/api/processes/end", {"pid": pid, "start": started["start"],
                                                      "force": False})
            self.assertEqual((resp.status, resp.json()["error"]), (409, "needs_force"))
            self.assertIn(pid, self.rows(client))
        resp = client.post("/api/processes/end", {"pid": pid, "start": started["start"],
                                                  "force": KIND == "ps"})
        self.assertEqual(resp.status, 204)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and pid in self.rows(client):
            time.sleep(0.1)
        self.assertNotIn(pid, self.rows(client))

    def test_refusals(self):
        _, client = self.logged_in()
        for body, status, code in (
                ({"pid": "1", "start": "x", "force": False}, 400, "bad_request"),
                ({"pid": 4 if KIND == "ps" else 1, "start": "x", "force": False}, 400, "protected"),
                ({"pid": 999999, "start": "x", "force": False}, 404, "not_found")):
            resp = client.post("/api/processes/end", body)
            self.assertEqual((resp.status, resp.json()["error"]), (status, code), body)
        for body, status, code in (({"command": ""}, 400, "bad_command"),
                                   ({"command": 5}, 400, "bad_request"),
                                   ({"command": "no-such-program-sa"}, 404, "not_found")):
            resp = client.post("/api/processes/start", body)
            self.assertEqual((resp.status, resp.json()["error"]), (status, code), body)
        self.assertEqual(client.post("/api/processes/start", {"command": "sleep 1"},
                                     xsa=False).status, 403)

    def test_feature_off(self):
        _, client = self.logged_in(FEATURES={"processes": False})
        resp = client.get("/api/processes")
        self.assertEqual((resp.status, resp.json()["error"]), (403, "feature_off"))
        # With the terminal off, the list still works but no command can be started.
        _, client = self.logged_in(FEATURES={"terminal": False})
        self.assertEqual(client.get("/api/processes").status, 200)
        resp = client.post("/api/processes/start", {"command": "sleep 1"})
        self.assertEqual((resp.status, resp.json()["error"]), (403, "feature_off"))

    def test_the_automatic_refresh_is_not_activity(self):  # SLOW (about 4 s)
        running, client = self.logged_in(IDLE_TIMEOUT_MINUTES=0.04)  # 2.4 s
        self.assertTrue(_exits_while_polled(running, client, "/api/processes?auto=1"),
                        "an automatic refresh kept the server up")


class ProcessDetailsTests(ContractCase):
    PORT_KEYS = {"proto", "family", "local", "local_port", "remote", "remote_port", "state",
                 "pid", "name", "user"}
    INFO_KEYS = {"pid", "ppid", "parent", "children", "command", "cwd", "cwd_files_path",
                 "started", "user", "threads", "files", "files_total", "files_note"}

    def start_of(self, client, pid):
        rows = client.get("/api/processes").json()["processes"]
        return next(r["start"] for r in rows if r["pid"] == pid)

    def test_ports_show_the_servers_own(self):
        running, client = self.logged_in()
        body = client.get("/api/processes/ports").json()
        self.assertEqual(set(body), {"ports", "complete"})
        self.assertIsInstance(body["complete"], bool)
        own = [r for r in body["ports"] if r["pid"] == running.proc.pid
               and r["state"] == "listen" and r["proto"] == "tcp"]
        self.assertTrue(own, body["ports"][:5])
        self.assertEqual(set(own[0]), self.PORT_KEYS)
        self.assertEqual(own[0]["local_port"], running.port)
        self.assertIn(own[0]["family"], (4, 6))

    def test_info_of_the_server(self):
        running, client = self.logged_in(FILE_ROOT=WHOLE_DISK)
        pid = running.proc.pid
        start = urllib.parse.quote(self.start_of(client, pid))
        resp = client.get(f"/api/processes/info?pid={pid}&start={start}")
        self.assertEqual(resp.status, 200)
        info = resp.json()
        self.assertEqual(set(info), self.INFO_KEYS)
        self.assertEqual(info["pid"], pid)
        self.assertIsNotNone(info["cwd"])
        # the same folder: Windows may name it by short (8.3) names, as C:\Users\RUNNER~1
        shown = info["cwd_files_path"] or ""
        self.assertEqual(in_files(WHOLE_DISK + shown), in_files(info["cwd"]))
        self.assertGreater(info["files_total"], 0)
        self.assertIsNone(info["files_note"])
        self.assertIn("simpleadmin", info["command"])

    def test_info_refusals(self):
        running, client = self.logged_in()
        pid = running.proc.pid
        for query, status, code in (("pid=x&start=1", 400, "bad_request"),
                                    (f"pid={pid}", 400, "bad_request"),
                                    ("pid=999999&start=1", 404, "not_found"),
                                    (f"pid={pid}&start=nope", 409, "changed")):
            resp = client.get("/api/processes/info?" + query)
            self.assertEqual((resp.status, resp.json()["error"]), (status, code), query)

    def test_feature_off(self):
        _, client = self.logged_in(FEATURES={"processes": False})
        for path in ("/api/processes/ports", "/api/processes/info?pid=1&start=1"):
            resp = client.get(path)
            self.assertEqual((resp.status, resp.json()["error"]), (403, "feature_off"), path)

    def test_the_automatic_refresh_of_ports_is_not_activity(self):  # SLOW (about 4 s)
        running, client = self.logged_in(IDLE_TIMEOUT_MINUTES=0.04)  # 2.4 s
        self.assertTrue(_exits_while_polled(running, client, "/api/processes/ports?auto=1"),
                        "an automatic refresh kept the server up")


class SecurityTests(ContractCase):
    STATES = {"ok", "attention", "unknown"}

    def test_security_shape(self):
        _, client = self.logged_in()
        resp = client.get("/api/security")
        self.assertEqual(resp.status, 200)
        body = resp.json()
        self.assertIsInstance(body["checked_at"], (int, float))
        ids = [c["id"] for c in body["checks"]]
        self.assertEqual(ids[:3], ["https", "password", "network"])
        self.assertEqual(len(ids), len(set(ids)))
        for check in body["checks"]:
            self.assertEqual(set(check), {"id", "title", "state", "detail", "how"}, check)
            self.assertIn(check["state"], self.STATES, check)
            self.assertIsInstance(check["how"], str)
        self.assertIs(client.get("/api/system").json()["features"]["security"], True)
        # never checked here (nothing starts a check but POST /api/updates/check)
        self.assertEqual(body["updates"], {"checking": False, "checked_at": None})
        item = next(c for c in body["checks"] if c["id"] == "updates")
        self.assertEqual(item["state"], "unknown")

    def test_security_reflects_the_settings(self):
        _, client = self.logged_in(PASSWORD="", ALLOW_EMPTY_PASSWORD=True)
        checks = {c["id"]: c for c in client.get("/api/security").json()["checks"]}
        self.assertEqual(checks["password"]["state"], "attention")

    def test_security_needs_session_and_feature(self):
        running = self.start()
        self.assertEqual(running.client().get("/api/security").status, 401)
        _, client = self.logged_in(FEATURES={"security": False})
        resp = client.get("/api/security")
        self.assertEqual(resp.status, 403)
        self.assertEqual(resp.json()["error"], "feature_off")
        self.assertEqual(client.post("/api/security", {}).status, 405)


@unittest.skipIf(ELEVATED, "never run account tests as root")
class UsersTests(ContractCase):
    """Run unprivileged: they never create or change a real account."""

    POSTS = (
        ("/api/users", {"name": "sa-test-user", "full_name": "", "password": "x", "groups": []}),
        ("/api/users/sa-test-user/groups", {"add": [], "remove": []}),
        ("/api/users/sa-test-user/password", {"password": "x"}),
        ("/api/users/sa-test-user/lock", {"locked": True}),
        ("/api/users/sa-test-user/delete", {"keep_home": True}),
    )

    def test_users_list_shape(self):
        _, client = self.logged_in()
        resp = client.get("/api/users")
        self.assertEqual(resp.status, 200)
        body = resp.json()
        self.assertIs(body["elevated"], ELEVATED)
        self.assertIsInstance(body["filevault"], bool)
        self.assertIsInstance(body["users"], list)
        self.assertIsInstance(body["groups"], list)
        for user in body["users"]:
            for key, kinds in (("name", str), ("full_name", str), ("id", int), ("groups", list),
                               ("locked", (bool, type(None))), ("admin", bool),
                               ("system", bool), ("current", bool)):
                self.assertIsInstance(user[key], kinds, key)
        for group in body["groups"]:
            for key, kinds in (("name", str), ("id", int), ("members", list), ("admin", bool),
                               ("system", bool), ("primary", list)):
                self.assertIsInstance(group[key], kinds, key)
        self.assertTrue(any(u["current"] for u in body["users"]), body["users"])

    def test_users_changes_need_elevation(self):
        _, client = self.logged_in()
        for path, body in self.POSTS:
            resp = client.post(path, body)
            self.assertEqual((path, resp.status), (path, 403))
            self.assertEqual(resp.json()["error"], "not_elevated", path)

    def test_users_elevation_is_checked_before_the_body(self):
        running, client = self.logged_in()
        for path in ("/api/users", "/api/users/sa-test-user/lock"):
            resp = client.post(path, {"name": 1, "locked": "true"})
            self.assertEqual((path, resp.status), (path, 403))
            self.assertEqual(resp.json()["error"], "not_elevated", path)
            junk = b"{not json"
            cookie = "; ".join(f"{k}={v}" for k, v in client.cookies.items())
            head = (f"POST {path} HTTP/1.1\r\nHost: {running.host}:{running.port}\r\n"
                    f"Origin: {running.base_url}\r\nX-SimpleAdmin: 1\r\nCookie: {cookie}\r\n"
                    f"Content-Length: {len(junk)}\r\nConnection: close\r\n\r\n")
            sock = raw_socket(running)
            self.addCleanup(sock.close)
            sock.sendall(head.encode("ascii") + junk)
            status, _, body = read_response(sock)
            self.assertEqual(status, 403, path)
            self.assertEqual(json.loads(body)["error"], "not_elevated", path)

    def test_users_unknown_paths_and_methods(self):
        _, client = self.logged_in()
        odd = ".alice" if KIND == "ps" else "Alice"  # Windows' own rule for names
        for path in (f"/api/users/{odd}/lock", "/api/users/alice/other", "/api/users/alice"):
            self.assertEqual(client.post(path, {}).status, 404, path)
        self.assertEqual(client.get("/api/users/alice/lock").status, 405)

    def test_users_feature_off(self):
        _, client = self.logged_in(FEATURES={"users": False})
        resp = client.get("/api/users")
        self.assertEqual(resp.status, 403)
        self.assertEqual(resp.json()["error"], "feature_off")
        for path, body in self.POSTS:
            resp = client.post(path, body)
            self.assertEqual((path, resp.status), (path, 403))
            self.assertEqual(resp.json()["error"], "feature_off", path)

    def test_users_need_session(self):
        client = self.start().client()
        self.assertEqual(client.get("/api/users").status, 401)

    def test_users_need_origin_and_header(self):
        _, client = self.logged_in()
        for path, body in self.POSTS:
            for kw in ({"xsa": False}, {"origin": None}):
                resp = client.post(path, body, **kw)
                self.assertEqual((path, resp.status), (path, 403))
                self.assertEqual(resp.json()["error"], "bad_origin", path)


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

    def test_extra_hosts_are_answered(self):
        running = self.start(EXTRA_HOSTS=["Nas.Home.ARPA"])
        client = running.client()
        for name, status in (("nas.home.arpa", 200), ("other.home.arpa", 403)):
            host = f"{name}:{running.port}"
            resp = client.get("/", headers={"Host": host}, origin=f"{running.scheme}://{host}")
            self.assertEqual((name, resp.status), (name, status))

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


class KeepAliveTests(ContractCase):
    """A browser sends many requests on one connection; each must be answered at once, whatever
    its length compared with the one before (the Windows reader once searched past the end of a
    shorter second request and waited out its 10 s read timeout)."""

    def test_requests_on_one_connection_are_answered_at_once(self):
        running, client = self.logged_in()  # without a session a connection gets one answer
        sock = raw_socket(running, timeout=3)
        self.addCleanup(sock.close)
        cookie = "; ".join(f"{k}={v}" for k, v in client.cookies.items())
        host = f"Host: {running.host}:{running.port}\r\nCookie: {cookie}\r\n"
        requests = [f"GET /api/session HTTP/1.1\r\n{host}X-Pad: {pad}\r\n\r\n"
                    for pad in ("a" * 20, "a" * 20, "a" * 10, "a" * 13, "a" * 20)]
        for i, request in enumerate(requests):
            sock.sendall(request.encode())
            start = time.monotonic()
            try:
                answer = read_response(sock)
            except socket.timeout:
                self.fail(f"request {i + 1} on one connection got no answer within 3 s")
            self.assertIsNotNone(answer, f"connection closed before answering request {i + 1}")
            status, headers, _ = answer
            self.assertEqual(status, 200, f"request {i + 1}")
            self.assertLess(time.monotonic() - start, 2, f"request {i + 1} was slow")
            if headers.get("connection", "").lower() == "close":
                break  # a server may close after any answer; what it answers must be prompt


    def test_without_a_session_a_connection_gets_one_answer(self):
        # so that devices that never sign in can't hold connections open (and their places)
        running = self.start()
        for path in ("/api/session", "/", "/api/system"):
            sock = raw_socket(running, timeout=5)
            self.addCleanup(sock.close)
            sock.sendall(f"GET {path} HTTP/1.1\r\nHost: {running.host}:{running.port}\r\n"
                         "Cookie: sa_session=not-a-session\r\n\r\n".encode())
            answer = read_response(sock)
            self.assertIsNotNone(answer, path)
            _, headers, _ = answer
            self.assertEqual(headers.get("connection", "").lower(), "close", path)
            try:
                rest = sock.recv(1)
            except (ConnectionError, OSError):
                rest = b""
            self.assertEqual(rest, b"", f"{path}: the connection stayed open")

    def test_with_a_session_a_connection_stays_open(self):
        running, client = self.logged_in()
        resp = client.get("/api/session")
        self.assertEqual(resp.status, 200)
        self.assertNotEqual((resp.header("Connection") or "").lower(), "close")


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

    def test_slow_body_closed(self):  # SLOW (about 15 s)
        running = self.start()
        sock = raw_socket(running)
        self.addCleanup(sock.close)
        sock.sendall((f"POST /api/login HTTP/1.1\r\nHost: {running.host}:{running.port}\r\n"
                      f"Origin: {running.base_url}\r\nX-SimpleAdmin: 1\r\n"
                      "Content-Type: application/json\r\nContent-Length: 1000\r\n\r\n").encode())
        start = time.monotonic()
        closed_after = None
        while time.monotonic() - start < 25:
            try:
                sock.sendall(b" ")
                sock.settimeout(1.0)
                sock.recv(4096)
            except socket.timeout:
                continue
            except (OSError, ConnectionError):
                pass
            # Any answer (a 400 for the cut-short body) or a close ends the slow request.
            closed_after = time.monotonic() - start
            break
        self.assertIsNotNone(closed_after, "slow body was never cut off")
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
        # 12 not signed in from one address (the other caps need sessions or several addresses:
        # tests/py and tests/ps)
        running = self.start()
        held = []
        try:
            for _ in range(12):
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
            self.assertEqual(data, b"", "13th connection from one address was not closed")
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
            except ConnectionError:  # reset, broken pipe, or aborted (WinError 10053 on Windows)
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


def typed(posix, windows):
    """What to type, with its Enter: for a POSIX shell, or for Windows PowerShell."""
    return (windows + "\r" if KIND == "ps" else posix + "\n").encode()


SIZE = '"$([Console]::WindowHeight) $([Console]::WindowWidth)"; '
SHELL_START_S = 30.0 if KIND == "ps" else 10.0  # PowerShell takes its time on a busy computer


class TerminalTests(ContractCase):
    def open(self, running, client, query="?cols=90&rows=20"):
        ws = running.ws("/ws/terminal" + query, client=client)
        self.addCleanup(ws.close)
        return ws

    def output_until(self, ws, marker, timeout=SHELL_START_S):
        out = b""
        deadline = time.monotonic() + timeout
        while marker not in out:
            kind, data = ws.recv_message(max(0.1, deadline - time.monotonic()))
            if kind == "binary":
                out += data
        return out

    def test_a_shell_that_resizes_and_exits(self):
        running, client = self.logged_in()
        ws = self.open(running, client)
        self.assertEqual(ws.status, 101)
        ws.send_binary(typed("stty size; echo T$((2+3))", SIZE + '"T$(2+3)"'))
        self.assertIn(b"20 90", self.output_until(ws, b"T5"))
        ws.send_text(json.dumps({"type": "resize", "cols": 77, "rows": 33}))
        ws.send_text(json.dumps({"type": "a-later-message"}))  # unknown types are ignored
        ws.send_binary(typed("stty size; echo U$((2+4))", SIZE + '"U$(2+4)"'))
        self.assertIn(b"33 77", self.output_until(ws, b"U6"))
        ws.send_binary(typed("exit 4", "exit 4"))
        deadline = time.monotonic() + 10
        while True:
            kind, data = ws.recv_message(max(0.1, deadline - time.monotonic()))
            if kind == "text":
                break
        self.assertEqual(json.loads(data), {"type": "exit", "code": 4})
        with self.assertRaises(ConnectionError):
            ws.recv_message(5)
        self.assertEqual(ws.close_code, 1000)

    def test_a_burst_of_many_frames_is_all_read(self):
        running, client = self.logged_in()
        ws = self.open(running, client)
        line = typed("echo " + "x" * 80 + " M$((6*7))M", "echo " + "x" * 80 + ' "M$(6*7)M"')
        frames = b""
        for ch in line:  # one key per frame, more than the server reads in one turn
            mask = os.urandom(4)
            frames += bytes([0x82, 0x81]) + mask + bytes([ch ^ mask[0]])
        ws.sock.sendall(frames)  # all at once, then nothing more
        self.assertIn(b"M42M", self.output_until(ws, b"M42M", timeout=SHELL_START_S / 2))

    def test_closed_after_logout(self):
        running, client = self.logged_in()
        ws = self.open(running, client)
        ws.send_binary(typed("echo READY", "echo READY"))
        self.output_until(ws, b"READY")
        self.assertEqual(client.post("/api/logout").status, 204)
        with self.assertRaises(ConnectionError):
            while True:
                ws.recv_message(3.0)
        self.assertEqual(ws.close_code, 1008)

    def test_a_malformed_control_message_closes(self):
        running, client = self.logged_in()
        ws = self.open(running, client)
        ws.send_text("{not json")
        with self.assertRaises(ConnectionError):
            while True:
                ws.recv_message(5.0)
        self.assertEqual(ws.close_code, 1003)

    def test_refusals(self):
        running, client = self.logged_in()
        self.assertEqual(self.open(running, client, "?cols=0&rows=20").status, 400)
        self.assertEqual(self.open(running, client, "?cols=80&rows=abc").status, 400)
        ws = running.ws("/ws/terminal", client=client, origin="https://evil.example")
        self.addCleanup(ws.close)
        self.assertEqual(ws.status, 403)
        ws = running.ws("/ws/terminal")
        self.addCleanup(ws.close)
        self.assertEqual(ws.status, 401)
        running, client = self.logged_in(FEATURES={"terminal": False})
        self.assertEqual(self.open(running, client).status, 403)

    def test_at_most_eight_at_once(self):
        running, client = self.logged_in()
        socks = [self.open(running, client) for _ in range(8)]
        self.assertEqual([w.status for w in socks], [101] * 8)
        self.assertEqual(self.open(running, client).status, 503)
        socks[0].close()
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            ws = self.open(running, client)
            if ws.status == 101:
                break
            time.sleep(0.2)
        self.assertEqual(ws.status, 101)  # a closed terminal frees its place

    def test_typing_is_activity_and_output_is_not(self):
        running, client = self.logged_in(IDLE_TIMEOUT_MINUTES=1)
        stats = running.ws("/ws/stats", client=client)
        self.addCleanup(stats.close)
        ws = self.open(running, client)
        ws.send_binary(typed("while :; do echo tick$((1+1)); sleep 0.2; done",
                             'while (1) { "tick$(1+1)"; sleep -m 200 }'))
        self.output_until(ws, b"tick2")

        def fresh():
            """The idle time left in the next stats push, not one queued earlier."""
            try:
                while True:
                    stats.recv_text(0.05)
            except TimeoutError:
                pass
            return json.loads(stats.recv_text(3.0))["idle_remaining_s"]

        first = fresh()
        time.sleep(4.5)  # output keeps coming meanwhile
        later = fresh()
        self.assertLess(later, first - 2)
        # The page terminal's own answers to queries in the output aren't typing.
        ws.send_binary(b"\x1b[12;40R")
        ws.send_binary(b"\x1b]11;rgb:0d0d/1111/1717\x1b\\")
        self.assertLess(fresh(), later)
        ws.send_binary(b"x")
        after = fresh()
        self.assertGreater(after, later + 2)

    def pids(self, pattern):
        # pgrep directly, not through a shell: the shell's own command line holds the pattern
        # too, and dash (Ubuntu's sh) doesn't replace itself with pgrep
        if KIND == "ps":
            script = ("Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID -and "
                      "$_.CommandLine -like '*" + pattern + "*' } | "
                      "ForEach-Object { $_.ProcessId }")
            return subprocess.run(["powershell", "-NoProfile", "-Command", script],
                                  capture_output=True, text=True).stdout.split()
        return subprocess.run(["pgrep", "-f", pattern], capture_output=True,
                              text=True).stdout.split()

    def gone_within(self, pattern, seconds):
        deadline = time.monotonic() + seconds
        while self.pids(pattern) and time.monotonic() < deadline:
            time.sleep(0.1)
        left = self.pids(pattern)
        for pid in left:
            os.kill(int(pid), getattr(signal, "SIGKILL", signal.SIGTERM))
        return left == []

    def test_logout_ends_a_terminal_that_floods_output(self):
        running, client = self.logged_in()
        ws = running.ws("/ws/terminal?cols=90&rows=20", client=client, rcvbuf=4096)
        self.addCleanup(ws.close)
        marker = f"SAFLOOD{os.getpid()}"
        flood = f"yes {marker}"
        if KIND == "ps":
            flood = f"for /l %i in (0,0,1) do @echo {marker}"
        ws.send_binary(typed(f"echo G$((1+1))O; {flood}", f'"G$(1+1)O"; cmd /c "{flood}"'))
        self.output_until(ws, b"G2O")  # only in the output once the line runs, not in its echo
        time.sleep(4)  # stop reading: the server's sends block once the buffers are full
        self.assertTrue(self.pids(flood))
        self.assertEqual(client.post("/api/logout").status, 204)
        self.assertTrue(self.gone_within(flood, 6), "the shell outlived the logout")

    def test_stopping_kills_a_shell_that_ignores_the_hang_up(self):
        running, client = self.logged_in()
        ws = self.open(running, client)
        marker = str(7500000 + os.getpid() % 100000)
        wait = f"ping -t -w {marker} 127.0.0.1" if KIND == "ps" else f"sleep {marker}"
        ws.send_binary(typed(f"trap '' HUP; echo G$((1+1))O; {wait}", f'"G$(1+1)O"; {wait}'))
        self.output_until(ws, b"G2O")
        time.sleep(1 if KIND == "ps" else 0.3)
        wait = marker if KIND == "ps" else wait  # Windows writes the program as PING.EXE
        self.assertTrue(self.pids(wait))
        self.assertEqual(client.post("/api/stop").status, 202)
        self.assertIsNotNone(running.wait_exit(8), "server still running after /api/stop")
        self.assertTrue(self.gone_within(wait, 1), "the shell outlived SimpleAdmin")


class TerminalCommandsTests(ContractCase):
    def test_save_read_and_refuse_a_stale_list(self):
        running, client = self.logged_in()
        self.assertEqual(client.get("/api/terminal/commands").json(),
                         {"version": 0, "commands": []})
        one = [{"name": "Disk use", "command": "df -h\t/"}]
        resp = client.post("/api/terminal/commands", {"version": 0, "commands": one})
        self.assertEqual((resp.status, resp.json()), (200, {"version": 1, "commands": one}))
        self.assertEqual(client.get("/api/terminal/commands").json(),
                         {"version": 1, "commands": one})
        resp = client.post("/api/terminal/commands", {"version": 0, "commands": []})
        self.assertEqual((resp.status, resp.json()["error"]), (409, "stale"))
        state = running.tmp / "state" / "terminal-commands.json"
        if KIND == "ps":  # this account alone, nothing inherited
            acl = subprocess.run(["powershell", "-NoProfile", "-Command",
                                  f"[IO.File]::GetAccessControl('{state}').Sddl"],
                                 capture_output=True, text=True).stdout
            self.assertRegex(acl, r"D:PA?I?\(A;;FA;;;[^)]*\)\s*$")
        else:
            self.assertEqual(stat.S_IMODE(state.stat().st_mode), 0o600)

    def test_refusals(self):
        _, client = self.logged_in()
        for body in ({"version": 0}, {"commands": []}, {"version": "0", "commands": []},
                     {"version": True, "commands": []}, {"version": 0, "commands": {}},
                     {"version": 0, "commands": [{"name": "x", "command": "ls\n"}]},
                     {"version": 0, "commands": [{"name": "x", "command": "ls"}] * 51}, []):
            resp = client.post("/api/terminal/commands", body)
            self.assertEqual((resp.status, resp.json()["error"]), (400, "bad_request"), body)
        self.assertEqual(client.post("/api/terminal/commands", {"version": 0, "commands": []},
                                     xsa=False).status, 403)
        _, client = self.logged_in(FEATURES={"terminal": False})
        for resp in (client.get("/api/terminal/commands"),
                     client.post("/api/terminal/commands", {"version": 0, "commands": []})):
            self.assertEqual((resp.status, resp.json()["error"]), (403, "feature_off"))


class UpdatesTests(ContractCase):
    """Never starts a check: that would run the real package tools."""

    def test_status_before_any_check(self):
        _, client = self.logged_in()
        resp = client.get("/api/updates")
        self.assertEqual(resp.status, 200)
        body = resp.json()
        self.assertEqual(set(body), {"checking", "checked_at", "elevated", "sources",
                                     "restart_needed", "job"})
        self.assertEqual((body["checking"], body["checked_at"], body["sources"], body["job"]),
                         (False, None, [], None))
        self.assertIs(body["elevated"], ELEVATED)

    def test_no_install_yet(self):
        _, client = self.logged_in()
        resp = client.get("/api/updates/job?since=0")
        self.assertEqual(resp.status, 200)
        self.assertEqual(resp.json(), {"job": None, "lines": [], "next": 0, "dropped": 0})
        self.assertEqual(client.get("/api/updates/job?since=x").status, 400)

    def test_install_refusals(self):
        # nothing here can install: without a check there is nothing to install from
        _, client = self.logged_in()
        resp = client.post("/api/updates/install", {"source": "apt", "ids": []})
        self.assertEqual((resp.status, resp.json()["error"]), (409, "not_checked"))
        for body in ({}, {"source": 1}, {"source": "apt", "ids": "all"}, []):
            resp = client.post("/api/updates/install", body)
            self.assertEqual(resp.status, 400, body)
        self.assertEqual(client.get("/api/updates/install").status, 405)
        self.assertEqual(client.post("/api/stop", {}).status, 202)  # nothing installing

    @unittest.skipUnless(KIND == "ps", "a view of Windows' own history")
    def test_history(self):
        _, client = self.logged_in()
        resp = client.get("/api/updates/history")
        if resp.status == 502:  # the Windows Update service is disabled, as on GitHub's machines
            self.assertEqual(resp.json()["error"], "failed")
            self.skipTest("Windows Update doesn't answer on this computer")
        entries = resp.json()["entries"]
        self.assertLessEqual(len(entries), 100)
        for e in entries:
            self.assertEqual(set(e), {"time", "name", "action", "result", "code"})
        self.assertEqual(client.post("/api/updates/history", {}).status, 405)

    @unittest.skipUnless(KIND == "ps", "Windows' own list of apps")
    def test_apps(self):
        _, client = self.logged_in()
        apps = client.get("/api/updates/apps").json()["apps"]
        for app in apps:
            self.assertEqual(set(app), {"name", "version", "publisher", "installed", "size",
                                        "scope"})
        self.assertEqual(client.post("/api/updates/apps", {}).status, 405)

    def test_the_pages_polling_is_not_activity(self):  # SLOW (about 4 s)
        for path in ("/api/updates?auto=1", "/api/updates/job?auto=1&since=0",
                     "/api/security?auto=1"):
            running, client = self.logged_in(IDLE_TIMEOUT_MINUTES=0.04)  # 2.4 s
            self.assertTrue(_exits_while_polled(running, client, path), f"{path} kept it up")

    def test_refusals(self):
        self.assertEqual(self.start().client().get("/api/updates").status, 401)
        _, client = self.logged_in(FEATURES={"updates": False})
        self.assertEqual(client.get("/api/updates").json()["error"], "feature_off")
        self.assertEqual(client.post("/api/updates/check", {}).status, 403)
        self.assertEqual(client.post("/api/updates/install", {"source": "apt"}).status, 403)
        self.assertEqual(client.get("/api/updates/job").status, 403)
        checks = client.get("/api/security").json()
        self.assertNotIn("updates", checks)
        self.assertNotIn("updates", [c["id"] for c in checks["checks"]])
        _, client = self.logged_in()
        self.assertEqual(client.post("/api/updates", {}).status, 405)
        self.assertEqual(client.get("/api/updates/check").status, 405)


@unittest.skipIf(ELEVATED, "running as root: a power test could restart this computer")
class PowerTests(ContractCase):
    def test_status(self):
        _, client = self.logged_in()
        resp = client.get("/api/power")
        self.assertEqual(resp.status, 200)
        body = resp.json()
        self.assertEqual(set(body), {"elevated", "actions", "how", "busy"})
        self.assertEqual(body["actions"], ["restart", "shutdown"])
        self.assertEqual(set(body["how"]), {"restart", "shutdown"})
        self.assertIs(body["elevated"], ELEVATED)
        self.assertIsNone(body["busy"])

    def test_refusals(self):
        _, client = self.logged_in()
        self.assertEqual(client.post("/api/power", {"action": "reboot"}).status, 400)
        resp = client.post("/api/power", {"action": "restart"})
        self.assertEqual((resp.status, resp.json()["error"]), (403, "not_elevated"))
        self.assertIn("root", resp.json()["message"])
        self.assertEqual(self.start().client().get("/api/power").status, 401)

    def test_off_with_features(self):
        _, client = self.logged_in(FEATURES={"power": False})
        self.assertEqual(client.get("/api/power").json()["error"], "feature_off")
        self.assertEqual(client.post("/api/power", {"action": "restart"}).status, 403)


class ServicesTests(ContractCase):
    def test_list_and_details(self):
        _, client = self.logged_in()
        resp = client.get("/api/services")
        self.assertEqual(resp.status, 200)
        body = resp.json()
        self.assertEqual(set(body), {"supported", "manager", "elevated", "services"})
        if not body["supported"]:
            self.skipTest("no service manager here")
        self.assertIn(body["manager"], ("systemd", "launchd", "windows"))
        self.assertGreater(len(body["services"]), 0)
        first = body["services"][0]
        self.assertEqual(set(first), {"id", "name", "description", "state", "detail", "pid",
                                      "boot", "scope", "needs_admin"})
        info = client.get("/api/services/info?id=" + urllib.parse.quote(first["id"]))
        self.assertEqual(info.status, 200)
        self.assertTrue({"id", "name", "path", "program", "pid", "last_exit", "boot",
                         "keepalive"} <= set(info.json()))
        self.assertEqual(client.get("/api/services/info?id=no-such-thing").status, 404)

    def test_action_refusals(self):
        _, client = self.logged_in()
        body = client.get("/api/services").json()
        if not body["supported"]:
            self.skipTest("no service manager here")
        some = body["services"][0]["id"]
        resp = client.post("/api/services/action", {"id": some, "action": "enable"})
        self.assertEqual((resp.status, resp.json()["error"]), (400, "bad_request"))
        resp = client.post("/api/services/action", {"id": "no/such/service", "action": "stop"})
        self.assertEqual((resp.status, resp.json()["error"]), (404, "not_found"))
        resp = client.post("/api/services/action", {"id": 7, "action": "stop"})
        self.assertEqual(resp.status, 400)
        if not body["elevated"]:
            locked = next(s for s in body["services"] if s["needs_admin"])
            resp = client.post("/api/services/action", {"id": locked["id"], "action": "stop"})
            self.assertEqual((resp.status, resp.json()["error"]), (403, "not_elevated"))

    def test_scheduled_tasks(self):
        _, client = self.logged_in()
        resp = client.get("/api/services/scheduled")
        self.assertEqual(resp.status, 200)
        body = resp.json()
        self.assertEqual(set(body), {"tasks", "notes"})
        self.assertTrue(all(isinstance(n, str) for n in body["notes"]))
        for task in body["tasks"]:
            self.assertEqual(set(task), {"id", "source", "name", "schedule", "schedule_text",
                                         "next", "last", "last_result", "command", "user",
                                         "file", "files_path", "enabled", "off_reason"})
            self.assertIn(task["source"], ("systemd-timer", "cron", "launchd",
                                           "task-scheduler"))
            if task["last_result"] is not None:
                self.assertEqual(set(task["last_result"]), {"ok", "text"})
        self.assertEqual(len({t["id"] for t in body["tasks"]}), len(body["tasks"]))
        _, off = self.logged_in(FEATURES={"services": False})
        self.assertEqual(off.get("/api/services/scheduled").status, 403)

    def test_feature_off(self):
        _, client = self.logged_in(FEATURES={"services": False})
        self.assertEqual(client.get("/api/services").status, 403)
        resp = client.post("/api/services/action", {"id": "x", "action": "stop"})
        self.assertEqual((resp.status, resp.json()["error"]), (403, "feature_off"))


class MoreSettingsContractTests(ContractCase):
    """SESSION_TIMEOUT_MINUTES, DASHBOARD_REFRESH_SECONDS, PROCESSES_REFRESH_SECONDS, MAX_TERMINALS
    and LOG_FILE, from the config block."""

    def test_system_says_how_often_to_refresh(self):
        _, client = self.logged_in(DASHBOARD_REFRESH_SECONDS=5, PROCESSES_REFRESH_SECONDS=1.5)
        self.assertEqual(client.get("/api/system").json()["refresh"],
                         {"dashboard_s": 5, "processes_s": 1.5})
        self.assertIs(client.get("/api/system").json()["read_only"], False)

    def test_a_session_without_activity_ends(self):
        _, client = self.logged_in(SESSION_TIMEOUT_MINUTES=0.05)  # 3 s
        for _ in range(3):  # activity keeps it
            time.sleep(1.5)
            self.assertEqual(client.get("/api/system").status, 200)
        time.sleep(4)
        resp = client.get("/api/system")
        self.assertEqual((resp.status, resp.json()["error"]), (401, "not_logged_in"))
        self.assertFalse(client.get("/api/session").json()["authenticated"])

    def test_the_log_file_gets_the_console_lines_and_who_signed_in(self):
        log = Path(tempfile.mkdtemp()) / "sa.log"
        self.addCleanup(shutil.rmtree, log.parent, True)
        running = self.start(LOG_FILE=str(log))
        client = running.client()
        self.assertEqual(client.login("wrong").status, 401)
        self.assertEqual(client.login("wrong").status, 401)  # collapsed: one line a minute
        self.assertEqual(client.login().status, 200)
        self.assertEqual(client.post("/api/logout").status, 204)
        want = ["Ctrl+C to stop", "Login failed: wrong password (from 127.0.0.1)",
                "Logged in (from 127.0.0.1)", "Logged out (from 127.0.0.1)"]
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and "Logged out" not in log.read_text(encoding="utf-8"):
            time.sleep(0.1)
        lines = log.read_text(encoding="utf-8").splitlines()
        for line in lines:
            self.assertRegex(line, r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d \S")
        self.assertEqual([line[20:] for line in lines][-4:], want)
        self.assertIn(want[2], running.output())

    def test_the_dashboard_stream_ends_with_the_session(self):
        running, client = self.logged_in(SESSION_TIMEOUT_MINUTES=0.05, DASHBOARD_REFRESH_SECONDS=1)
        ws = running.ws("/ws/stats", client=client)
        self.addCleanup(ws.close)
        start = time.monotonic()
        frames = 0
        with self.assertRaises((ConnectionError, OSError, TimeoutError, AssertionError)):
            # closed with 1008 once the session has ended
            while time.monotonic() - start < 15:
                ws.recv_text(3.0)
                frames += 1
        self.assertGreaterEqual(frames, 2)  # a frame a second meanwhile
        self.assertLess(time.monotonic() - start, 10)


class TerminalSettingsTests(ContractCase):
    def test_max_terminals_and_the_log_file(self):
        log = Path(tempfile.mkdtemp()) / "sa.log"
        self.addCleanup(shutil.rmtree, log.parent, True)
        running, client = self.logged_in(MAX_TERMINALS=1, LOG_FILE=str(log))
        first = running.ws("/ws/terminal?cols=80&rows=24", client=client)
        self.addCleanup(first.close)
        self.assertEqual(first.status, 101)
        second = running.ws("/ws/terminal?cols=80&rows=24", client=client)
        self.addCleanup(second.close)
        self.assertEqual(second.status, 503)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and "Terminal opened" not in (
                log.read_text() if log.exists() else ""):
            time.sleep(0.1)
        self.assertRegex(log.read_text(), r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d Terminal opened")


@unittest.skipUnless(KIND == "ps", "the Windows server's own")
class WindowsFeaturesTests(ContractCase):
    def test_every_section_is_on(self):
        _, client = self.logged_in()  # every feature on in the settings
        features = client.get("/api/system").json()["features"]
        self.assertEqual([name for name, on in features.items() if on],
                         ["dashboard", "files", "editor", "processes", "terminal", "services",
                          "logs", "updates", "power", "users", "security"])
        self.assertTrue(all(features.values()))

    def test_starting_a_command_needs_both_switches(self):
        _, client = self.logged_in()
        self.assertIs(client.get("/api/system").json()["start_commands"], True)
        for off in ("terminal", "processes"):
            _, client = self.logged_in(FEATURES={off: False})
            self.assertIs(client.get("/api/system").json()["start_commands"], False)


class SessionRemainingContractTests(ContractCase):
    def test_system_and_stats_say_how_long_the_session_has(self):
        running, client = self.logged_in(SESSION_TIMEOUT_MINUTES=10, DASHBOARD_REFRESH_SECONDS=1)
        self.assertEqual(client.get("/api/system").json()["session_timeout_s"], 600)
        ws = running.ws("/ws/stats", client=client)
        self.addCleanup(ws.close)
        left = json.loads(ws.recv_text(5.0))["session_remaining_s"]
        self.assertTrue(590 <= left <= 600, left)
        _, other = self.logged_in()  # the default, 30 minutes
        self.assertEqual(other.get("/api/system").json()["session_timeout_s"], 30 * 60)


class ProcessPathTests(ContractCase):
    def server_row(self, running, client):
        rows = client.get("/api/processes").json()["processes"]
        return next(r for r in rows if r["pid"] == running.proc.pid)

    def test_the_program_and_where_files_finds_it(self):
        running, client = self.logged_in(FILE_ROOT=WHOLE_DISK)
        row = self.server_row(running, client)
        if KIND == "ps":
            self.assertRegex(row["path"], r"(?i)^[a-z]:\\.*\\(powershell|pwsh)\.exe$")
            self.assertEqual(row["files_path"], in_files(row["path"]))
            return
        self.assertTrue(row["path"].startswith("/"), row)
        self.assertIn("python", os.path.basename(row["path"]).lower())
        self.assertEqual(row["files_path"], in_files(row["path"]))

    @unittest.skipUnless(sys.platform == "darwin", "macOS disks ignore case by default")
    def test_a_file_root_typed_in_another_case(self):
        running, client = self.logged_in(FILE_ROOT="/")
        program = self.server_row(running, client)["path"]
        folder = os.path.dirname(program)
        running, client = self.logged_in(FILE_ROOT=folder.swapcase())
        self.assertEqual(self.server_row(running, client)["files_path"],
                         os.path.basename(program))

    def test_outside_file_root_or_files_off(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, True)
        running, client = self.logged_in(FILE_ROOT=root)
        self.assertIsNone(self.server_row(running, client)["files_path"])
        running, client = self.logged_in(FEATURES={"files": False})
        self.assertIsNone(self.server_row(running, client)["files_path"])


LOG_KINDS = ("eventlog",) if KIND == "ps" else ("journald", "unified", "file")


class LogsTests(ContractCase):
    KEYS = {"source", "kind", "entries", "more", "next", "partial", "partial_reason", "elevated",
            "notes", "since", "until", "reached"}

    def test_system_log(self):
        _, client = self.logged_in()
        resp = client.get("/api/logs?limit=5")
        self.assertEqual(resp.status, 200)
        body = resp.json()
        self.assertEqual(set(body), self.KEYS)
        self.assertEqual(body["source"], "system")
        self.assertIn(body["kind"], LOG_KINDS + (None,))
        self.assertLessEqual(len(body["entries"]), 5)
        for e in body["entries"]:
            self.assertEqual(set(e), {"id", "time", "level", "source", "pid", "user", "uid",
                                      "unit", "message", "fields"})
            self.assertIn(e["level"], ("critical", "error", "warning"))
        times = [e["time"] for e in body["entries"]]
        self.assertEqual(times, sorted(times, reverse=True))

    def test_refusals(self):
        _, client = self.logged_in()
        for q in ("source=kernel", "levels=loud", "mode=regex&q=(", "since=10&until=5",
                  "limit=0", "pid=x", "q=a&q=b", "q=a%0Ab", "q=a%00", "mode=regex&q=(a%2B)%2B",
                  "last=900&since=5", "last=0"):
            resp = client.get("/api/logs?" + q)
            self.assertEqual((resp.status, resp.json()["error"]), (400, "bad_request"), q)

    def test_last_seconds_on_the_servers_clock(self):
        _, client = self.logged_in()
        before = time.time()
        body = client.get("/api/logs?source=simpleadmin&last=60").json()
        self.assertAlmostEqual(body["until"] - body["since"], 60, places=3)
        self.assertGreaterEqual(body["until"], before - 1)

    def follow(self, running, client, query):
        ws = running.ws("/ws/logs?" + query, client=client)
        self.addCleanup(ws.close)
        return ws

    def test_follow_sends_new_entries(self):
        running, client = self.logged_in()
        ws = self.follow(running, client, "source=simpleadmin&levels=error,warning,info")
        self.assertEqual(ws.status, 101)
        start = json.loads(ws.recv_text(3.0))
        self.assertEqual(start, {"type": "start", "source": "simpleadmin", "kind": "simpleadmin",
                                 "elevated": True, "notes": []})
        self.assertIn(running.client().login(password="not it").status, (401, 429))
        msg = json.loads(ws.recv_text(5.0))
        self.assertEqual(set(msg), {"type", "entries", "dropped"})
        self.assertEqual((msg["type"], msg["dropped"]), ("entries", 0))
        self.assertTrue(any(e["message"].startswith("Login failed") for e in msg["entries"]))
        for e in msg["entries"]:
            self.assertEqual(set(e), {"id", "time", "level", "source", "pid", "user", "uid",
                                      "unit", "message", "fields"})

    def test_follow_the_system_log_starts(self):
        running, client = self.logged_in()
        ws = self.follow(running, client, "levels=critical")
        self.assertEqual(ws.status, 101)
        start = json.loads(ws.recv_text(5.0))
        if start["type"] == "error":
            self.assertEqual(start["error"], "no_log")  # no system log here
            return
        self.assertEqual(start["type"], "start")
        self.assertIn(start["kind"], LOG_KINDS)

    def test_follow_refusals(self):
        running, client = self.logged_in()
        # The search's own problems come in the stream, so the page can say what they are.
        for q in ("levels=loud", "mode=regex&q=(", "source=file&file=../x", "q=a&q=b", "q=%FF"):
            ws = self.follow(running, client, q)
            self.assertEqual(ws.status, 101, q)
            msg = json.loads(ws.recv_text(3.0))
            self.assertEqual((msg["type"], msg["error"]), ("error", "bad_request"), q)
            self.assertTrue(msg["message"])
            with self.assertRaises(ConnectionError):
                ws.recv_text(3.0)
            self.assertEqual(ws.close_code, 4400, q)
        self.assertEqual(self.follow(running, running.client(), "source=simpleadmin").status,
                         401)
        foreign = running.ws("/ws/logs?source=simpleadmin", client=client,
                             origin="https://evil.example")
        self.addCleanup(foreign.close)
        self.assertEqual(foreign.status, 403)

    def test_follow_at_most_four_at_once(self):
        running, client = self.logged_in()
        open_ = [self.follow(running, client, "source=simpleadmin") for _ in range(4)]
        for ws in open_:
            self.assertEqual(json.loads(ws.recv_text(3.0))["type"], "start")
        extra = self.follow(running, client, "source=simpleadmin")
        self.assertEqual(json.loads(extra.recv_text(3.0))["error"], "busy")
        open_[0].close()
        deadline = time.time() + 5
        while time.time() < deadline:
            ws = self.follow(running, client, "source=simpleadmin")
            if json.loads(ws.recv_text(3.0))["type"] == "start":
                break
            time.sleep(0.3)
        else:
            self.fail("a place didn't come free")

    def test_follow_ends_at_logout_and_when_logs_is_off(self):
        running, client = self.logged_in()
        ws = self.follow(running, client, "source=simpleadmin")
        ws.recv_text(3.0)
        self.assertEqual(client.post("/api/logout").status, 204)
        with self.assertRaises(ConnectionError):
            ws.recv_text(3.0)
        self.assertEqual(ws.close_code, 1008)
        running, client = self.logged_in(FEATURES={"logs": False})
        self.assertEqual(self.follow(running, client, "source=simpleadmin").status, 403)

    def test_simpleadmin_record_has_logins_and_file_changes(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        running, client = self.logged_in(FILE_ROOT=str(root))
        stranger = running.client()
        for _ in range(3):  # a burst from one address is one line (then counted), not three
            self.assertIn(stranger.login(password="not it").status, (401, 429))
        self.assertEqual(client.post("/api/files/new", {"path": "", "name": "a.txt"}).status,
                         201)
        resp = client.get("/api/logs?source=simpleadmin&levels=critical,error,warning,info,debug"
                          "&since=0")
        self.assertEqual(resp.status, 200)
        body = resp.json()
        self.assertEqual(body["kind"], "simpleadmin")
        lines = [e["message"] for e in body["entries"]]
        self.assertTrue(any(m.startswith("Logged in (from ") for m in lines), lines)
        self.assertTrue(any(m.startswith("Login failed: wrong password (from ") for m in lines))
        self.assertTrue(any(m.startswith("Created file ") and "a.txt" in m for m in lines), lines)
        self.assertEqual(sum(1 for m in lines if m.startswith("Login")), 1, lines)  # one burst
        failed = next(e for e in body["entries"] if e["message"].startswith("Login failed"))
        self.assertEqual(failed["level"], "warning")
        # newest first
        self.assertLess(lines.index(next(m for m in lines if m.startswith("Created file"))),
                        lines.index(next(m for m in lines if m.startswith("Logged in"))))

    def test_feature_off(self):
        _, client = self.logged_in(FEATURES={"logs": False})
        resp = client.get("/api/logs")
        self.assertEqual((resp.status, resp.json()["error"]), (403, "feature_off"))
        resp = client.get("/api/logs/summary")
        self.assertEqual((resp.status, resp.json()["error"]), (403, "feature_off"))

    def test_files_in_var_log(self):
        _, client = self.logged_in()
        body = client.get("/api/logs/files").json()
        self.assertEqual(set(body), {"root", "files"})
        self.assertLessEqual(len(body["files"]), 500)
        for f in body["files"]:
            self.assertEqual(set(f), {"path", "size", "mtime", "gz"})
            self.assertFalse(f["path"].startswith("/") or ".." in f["path"].split("/"))
        for bad, status in (("../etc/passwd", 400), ("no-such-file-here.log", 404)):
            resp = client.get("/api/logs?source=file&file=" + bad)
            self.assertEqual(resp.status, status, bad)
        plain = [f for f in body["files"] if not f["gz"] and f["size"] < 50_000_000]
        if plain:
            resp = client.get("/api/logs?source=file&limit=5&last=31536000&file="
                              + urllib.parse.quote(plain[0]["path"]))
            self.assertIn(resp.status, (200, 403, 415), resp.body)  # 415: a binary file
            if resp.status == 200:
                page = resp.json()
                self.assertEqual((page["source"], page["kind"], page["file"]),
                                 ("file", "eventlog" if KIND == "ps" else "logfile",
                                  plain[0]["path"]))

    def test_summary(self):
        _, client = self.logged_in()
        body = client.get("/api/logs/summary?source=simpleadmin&last=600"
                          "&levels=critical,error,warning,info,debug").json()
        self.assertEqual(set(body), {"source", "kind", "since", "until", "bucket_s", "buckets",
                                     "levels", "sources", "total", "untimed", "partial",
                                     "partial_reason",
                                     "reached", "elevated", "notes"})
        self.assertEqual(body["bucket_s"], 15)
        self.assertGreaterEqual(body["total"], 1)  # at least the login
        self.assertEqual(sum(sum(b["counts"].values()) for b in body["buckets"]), body["total"])
        self.assertEqual(body["sources"][0]["name"], "simpleadmin")
        resp = client.get("/api/logs/summary?mode=regex&q=(a%2B)%2B")
        self.assertEqual(resp.status, 400)
        body = client.get("/api/logs/summary?last=60&view=abc123").json()
        self.assertEqual(body["source"], "system")
        self.assertIn("buckets", body)

    def test_far_off_times_are_held_to_1970_and_a_day_from_now(self):
        _, client = self.logged_in()
        for path in ("/api/logs/summary", "/api/logs"):
            started = time.time()
            resp = client.get(path + "?source=simpleadmin&since=0&until=1.1068e21")
            self.assertEqual(resp.status, 200, resp.body)
            self.assertLess(time.time() - started, 10)
            body = resp.json()
            self.assertEqual(body["since"], 0)
            self.assertLessEqual(body["until"], time.time() + 86400 + 60)
            self.assertGreater(body["until"], started)
            if path == "/api/logs/summary":
                self.assertLessEqual(len(body["buckets"]), 61)


WS_UPGRADE = {"Upgrade": "websocket", "Connection": "Upgrade", "Sec-WebSocket-Version": "13",
              "Sec-WebSocket-Key": "dGhlIHNhbXBsZSBub25jZQ=="}  # secret-scan:allow (RFC 6455)


class ReadOnlyContractTests(ContractCase):
    CHANGES = (("/api/files/mkdir", {"path": "", "name": "x"}),
               ("/api/files/text", {"path": "x", "text": ""}),
               ("/api/files/chmod", {"path": "x", "mode": "0644", "recursive": False}),
               ("/api/files/chown", {"path": "x", "owner": "root", "group": "",
                                     "recursive": False}),
               ("/api/processes/end", {"pid": 1}),
               ("/api/services/action", {"id": "x", "action": "stop"}),
               ("/api/power", {"action": "restart"}),
               ("/api/updates/install", {"source": "brew", "ids": []}),
               ("/api/users/sa-test-user/lock", {"locked": True}),
               ("/api/terminal/commands", {"version": 0, "commands": []}))

    def test_changes_are_refused_and_reading_works(self):
        _, client = self.logged_in(READ_ONLY=True)
        self.assertIs(client.get("/api/system").json()["read_only"], True)
        self.assertEqual(client.get("/api/files?path=").status, 200)
        self.assertEqual(client.get("/api/files/search?path=&q=x").status, 200)
        # stopping a search only stops work: allowed
        self.assertEqual(client.post("/api/files/search/cancel", {"id": "x"}).status, 204)
        for path, body in self.CHANGES:
            resp = client.post(path, body)
            self.assertEqual((path, resp.status, resp.json()["error"]),
                             (path, 403, "read_only_mode"))
        self.assertEqual(client.post("/api/keepalive", {}).status, 204)
        resp = client.get("/ws/terminal", headers=WS_UPGRADE)
        self.assertEqual((resp.status, resp.json()["error"]), (403, "read_only_mode"))

    def test_off_by_default(self):
        _, client = self.logged_in()
        self.assertIs(client.get("/api/system").json()["read_only"], False)


class SessionsContractTests(ContractCase):
    def test_list_and_end(self):
        running, me = self.logged_in()
        other = running.client()
        self.assertEqual(other.login().status, 200)
        resp = me.get("/api/sessions")
        self.assertEqual(resp.status, 200)
        rows = resp.json()["sessions"]
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(set(row), {"id", "ip", "browser", "since", "last_active", "current"})
            self.assertNotIn(row["id"], me.cookies["sa_session"])
        self.assertEqual(sum(r["current"] for r in rows), 1)
        theirs = next(r["id"] for r in rows if not r["current"])
        resp = me.post("/api/sessions/end", {"id": theirs})
        self.assertEqual((resp.status, resp.json()), (200, {"ended": 1}))
        self.assertEqual(other.get("/api/system").status, 401)
        self.assertEqual(me.post("/api/sessions/end", {"id": theirs}).status, 404)
        self.assertEqual(me.post("/api/sessions/end", {"nope": 1}).status, 400)
        resp = me.post("/api/sessions/end", {"all": True})
        self.assertEqual(resp.status, 204)
        self.assertEqual(me.get("/api/system").status, 401)

    def test_ending_a_session_closes_its_terminal(self):
        running, me = self.logged_in()
        other = running.client()
        self.assertEqual(other.login().status, 200)
        ws = running.ws("/ws/terminal?cols=80&rows=24", client=other)
        self.addCleanup(ws.close)
        resp = me.post("/api/sessions/end", {"others": True})
        self.assertEqual((resp.status, resp.json()), (200, {"ended": 1}))
        with self.assertRaises(ConnectionError):
            while True:
                ws.recv_message(3.0)
        self.assertEqual(ws.close_code, 1008)


class HardwareContractTests(ContractCase):
    DISK_KEYS = {"name", "model", "size", "type", "removable", "mounts", "smart", "smart_note"}

    def test_schema(self):
        _, client = self.logged_in()
        resp = client.get("/api/hardware")
        self.assertEqual(resp.status, 200)
        body = resp.json()
        self.assertEqual(set(body), {"cpu", "memory_total", "machine", "disks", "read_at"})
        self.assertEqual(set(body["cpu"]), {"model", "cores", "threads"})
        self.assertGreater(body["cpu"]["threads"], 0)
        self.assertGreater(body["memory_total"], 0)
        if body["machine"] is not None:
            self.assertEqual(set(body["machine"]), {"vendor", "model"})
        for disk in body["disks"]:
            self.assertEqual(set(disk), self.DISK_KEYS)
            self.assertIn(disk["type"], ("ssd", "hdd", "nvme", "unknown"))
            self.assertIsInstance(disk["mounts"], list)
            if disk["smart"] is None:
                self.assertIsInstance(disk["smart_note"], (str, type(None)))
            else:
                self.assertIn(disk["smart"]["health"], ("passed", "failed"))

    def test_cached_and_a_refresh_soon_after_is_not_a_new_collection(self):
        _, client = self.logged_in()
        first = client.get("/api/hardware").json()["read_at"]
        self.assertEqual(client.get("/api/hardware").json()["read_at"], first)
        # refresh=1 collects again only 10 s after the last collection
        self.assertEqual(client.get("/api/hardware?refresh=1").json()["read_at"], first)

    def test_refused_when_dashboard_off(self):
        _, client = self.logged_in(FEATURES={"dashboard": False})
        resp = client.get("/api/hardware")
        self.assertEqual((resp.status, resp.json()["error"]), (403, "feature_off"))

    def test_needs_a_session(self):
        running = self.start()
        self.assertEqual(running.client().get("/api/hardware").status, 401)
