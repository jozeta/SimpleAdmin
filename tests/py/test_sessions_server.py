"""Read-only mode (READ_ONLY) and the sessions routes against a running server."""
import http.client
import json
import socket
import threading
import unittest
from unittest import mock

from tests.helpers import load_built_python

sa = load_built_python()
PASSWORD = "pw-for-tests"
SAFARI_IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 "
                 "(KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1")
FIREFOX_LINUX = "Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def every_route():
    """The server's route table, with each users action path filled in."""
    handler = object.__new__(sa.Handler)
    routes = {}
    for path in ["", "/api/users"] + [f"/api/users/alice/{a}" for a in sa.USERS_ACTIONS]:
        routes.update(handler._routes(path))
    return routes


class Browser:
    def __init__(self, port, ua=FIREFOX_LINUX):
        self.port, self.ua, self.cookie = port, ua, None

    def call(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        hdrs = {"Origin": f"http://127.0.0.1:{self.port}", "X-SimpleAdmin": "1",
                "User-Agent": self.ua}
        if self.cookie:
            hdrs["Cookie"] = self.cookie
        hdrs.update(headers or {})
        try:
            conn.request(method, path, body=None if body is None else json.dumps(body),
                         headers=hdrs)
            resp = conn.getresponse()
            payload = resp.read()
            cookie = resp.getheader("Set-Cookie")
            if cookie:
                self.cookie = cookie.split(";", 1)[0]
        finally:
            conn.close()
        return resp.status, (json.loads(payload) if payload else None), cookie

    def login(self):
        status, _, _ = self.call("POST", "/api/login", {"password": PASSWORD})
        assert status == 200, status
        return self


class ServerCase(unittest.TestCase):
    def start(self, **over):
        port = free_port()
        ns = {"PASSWORD": PASSWORD, "PORT": port, "BIND": "127.0.0.1", "HTTPS": False,
              "FILE_ROOT": "~", "IDLE_TIMEOUT_MINUTES": 0, "ALLOWED_NETWORKS": ["private"],
              "SHELL": "", "FEATURES": {}, "STATE_DIR": "~/.sa"}
        ns.update(over)
        server = sa.Server(sa.load_settings(ns), None, sa.IdleTracker(0), ["localhost"],
                           ["127.0.0.1"], "host", ["127.0.0.1"],
                           accounts_factory=lambda: None, euid=lambda: 0)
        self.cut = []
        server.cut_terminals = lambda token=None, after=0: self.cut.append(token)
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05},
                         daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.server, self.port = server, port
        return server

    def browser(self, ua=FIREFOX_LINUX):
        return Browser(self.port, ua).login()


class ReadOnlyTests(ServerCase):
    def test_the_allow_list_names_real_post_routes(self):
        posts = {p for m, p in every_route() if m == "POST"}
        self.assertLessEqual(set(sa.READ_ONLY_POSTS), posts)
        self.assertEqual(set(sa.READ_ONLY_POSTS), {
            "/api/login", "/api/logout", "/api/keepalive", "/api/stop", "/api/sessions/end",
            "/api/updates/check", "/api/files/search/cancel"})

    def test_every_other_post_route_is_refused(self):
        self.start(READ_ONLY=True)
        b = self.browser()
        posts = sorted(p for m, p in every_route()
                       if m == "POST" and p not in sa.READ_ONLY_POSTS)
        self.assertGreater(len(posts), 15)
        for path in posts:
            status, out, _ = b.call("POST", path, {})
            self.assertEqual((path, status, out["error"]), (path, 403, "read_only_mode"))
            self.assertIn("READ_ONLY", out["message"])

    def test_session_and_origin_come_first(self):
        self.start(READ_ONLY=True)
        status, out, _ = Browser(self.port).call("POST", "/api/files/mkdir", {})
        self.assertEqual((status, out["error"]), (401, "not_logged_in"))
        b = self.browser()
        status, out, _ = b.call("POST", "/api/files/mkdir", {}, headers={"X-SimpleAdmin": "0"})
        self.assertEqual((status, out["error"]), (403, "bad_origin"))

    def test_allowed_posts_still_work(self):
        self.start(READ_ONLY=True)
        b = self.browser()
        self.assertEqual(b.call("POST", "/api/keepalive", {})[0], 204)
        self.assertEqual(b.call("POST", "/api/sessions/end", {"others": True})[0], 200)
        self.assertEqual(b.call("POST", "/api/logout", {})[0], 204)

    def test_reading_works_and_system_says_so(self):
        self.start(READ_ONLY=True)
        b = self.browser()
        status, out, _ = b.call("GET", "/api/system")
        self.assertEqual((status, out["read_only"]), (200, True))
        self.assertEqual(b.call("GET", "/api/files?path=")[0], 200)

    def test_off_by_default(self):
        self.start()
        b = self.browser()
        self.assertIs(b.call("GET", "/api/system")[1]["read_only"], False)
        status, out, _ = b.call("POST", "/api/files/mkdir", {})
        self.assertNotEqual(out.get("error"), "read_only_mode")

    def test_terminal_refused_before_the_upgrade(self):
        self.start(READ_ONLY=True)
        b = self.browser()
        ws = {"Upgrade": "websocket", "Connection": "Upgrade", "Sec-WebSocket-Version": "13",
              "Sec-WebSocket-Key": "dGhlIHNhbXBsZSBub25jZQ=="}  # secret-scan:allow (RFC 6455)
        status, out, _ = b.call("GET", "/ws/terminal", headers=ws)
        self.assertEqual((status, out["error"]), (403, "read_only_mode"))
        self.assertEqual(set(sa.READ_ONLY_WS), {"/ws/stats", "/ws/logs"})


class SessionsRouteTests(ServerCase):
    def test_needs_a_session(self):
        self.start()
        self.assertEqual(Browser(self.port).call("GET", "/api/sessions")[0], 401)
        self.assertEqual(Browser(self.port).call("POST", "/api/sessions/end", {"all": True})[0],
                         401)

    def test_listing(self):
        self.start()
        a = self.browser(SAFARI_IPHONE)
        self.server.client_ip_override = "192.168.1.7"
        self.browser(FIREFOX_LINUX)
        status, out, _ = a.call("GET", "/api/sessions")
        self.assertEqual(status, 200)
        rows = out["sessions"]
        self.assertEqual(len(rows), 2)
        mine = next(r for r in rows if r["current"])
        other = next(r for r in rows if not r["current"])
        self.assertEqual((mine["browser"], mine["ip"]), ("Safari on iPhone", "127.0.0.1"))
        self.assertEqual((other["browser"], other["ip"]), ("Firefox on Linux", "192.168.1.7"))
        for row in rows:
            self.assertNotIn(row["id"], a.cookie)
            self.assertRegex(row["since"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")

    def test_end_one_by_id(self):
        self.start()
        a, b = self.browser(), self.browser()
        rows = a.call("GET", "/api/sessions")[1]["sessions"]
        other = next(r["id"] for r in rows if not r["current"])
        status, out, _ = a.call("POST", "/api/sessions/end", {"id": other})
        self.assertEqual((status, out), (200, {"ended": 1}))
        self.assertEqual(b.call("GET", "/api/system")[0], 401)
        self.assertEqual(a.call("GET", "/api/system")[0], 200)
        self.assertEqual(len(self.cut), 1)
        self.assertIsNotNone(self.cut[0])
        status, out, _ = a.call("POST", "/api/sessions/end", {"id": other})
        self.assertEqual((status, out["error"]), (404, "not_found"))

    def test_end_own_by_id_signs_out(self):
        self.start()
        a = self.browser()
        mine = a.call("GET", "/api/sessions")[1]["sessions"][0]["id"]
        status, _, cookie = a.call("POST", "/api/sessions/end", {"id": mine})
        self.assertEqual(status, 204)
        self.assertIn("Max-Age=0", cookie)
        self.assertEqual(a.call("GET", "/api/system")[0], 401)

    def test_end_others(self):
        self.start()
        a, b, c = self.browser(), self.browser(), self.browser()
        status, out, _ = a.call("POST", "/api/sessions/end", {"others": True})
        self.assertEqual((status, out), (200, {"ended": 2}))
        self.assertEqual([x.call("GET", "/api/system")[0] for x in (a, b, c)], [200, 401, 401])
        self.assertEqual(len(self.cut), 2)

    def test_end_all(self):
        self.start()
        a, b = self.browser(), self.browser()
        status, _, cookie = a.call("POST", "/api/sessions/end", {"all": True})
        self.assertEqual(status, 204)
        self.assertIn("Max-Age=0", cookie)
        self.assertEqual([x.call("GET", "/api/system")[0] for x in (a, b)], [401, 401])
        self.assertEqual(len(self.cut), 2)

    def test_bad_bodies(self):
        self.start()
        a = self.browser()
        for body in ({}, {"id": 5}, {"id": ""}, {"others": False}, {"all": "yes"},
                     {"id": "x", "all": True}, {"others": True, "all": True}, []):
            status, out, _ = a.call("POST", "/api/sessions/end", body)
            self.assertEqual((repr(body), status, out["error"]), (repr(body), 400, "bad_request"))
        self.assertEqual(a.call("GET", "/api/system")[0], 200)
        self.assertEqual(self.cut, [])


class OutsideErrorTests(ServerCase):
    """Requests from people who aren't logged in can't flood the console and the record."""

    def say_lines(self):
        lines = []
        patcher = mock.patch.object(sa, "say", side_effect=lines.append)
        patcher.start()
        self.addCleanup(patcher.stop)
        return lines

    def raw_login(self, body):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            conn.request("POST", "/api/login", body=body, headers={
                "Origin": f"http://127.0.0.1:{self.port}", "X-SimpleAdmin": "1",
                "Content-Type": "application/json"})
            resp = conn.getresponse()
            return resp.status, json.loads(resp.read())
        finally:
            conn.close()

    def test_deeply_nested_json_is_a_bad_request(self):
        self.start()
        lines = self.say_lines()
        for _ in range(3):
            status, out = self.raw_login(b"[" * 60000)
            self.assertEqual((status, out["error"]), (400, "bad_request"))
        self.assertEqual([x for x in lines if "internal error" in x], [])

    def test_internal_errors_without_a_session_are_throttled(self):
        self.start()
        b = self.browser()
        lines = self.say_lines()
        with mock.patch.object(sa.Handler, "_api_session", side_effect=RuntimeError("boom")):
            for _ in range(3):
                self.assertEqual(Browser(self.port).call("GET", "/api/session")[0], 500)
            self.assertEqual(b.call("GET", "/api/session")[0], 500)
        outside = [x for x in lines if x.startswith("Warning: internal error on a request")]
        self.assertEqual(outside, ["Warning: internal error on a request from someone not "
                                   "logged in (from 127.0.0.1)"])
        self.assertEqual(len([x for x in lines if "RuntimeError: boom" in x]), 1)  # logged in
        rec = sa.ActivityRecord(keep=1, keep_outside=1)
        rec.add("Logged in (from 10.0.0.1)")
        rec.add(outside[0])
        self.assertEqual([e["message"] for e in rec.after(0)],
                         ["Logged in (from 10.0.0.1)", outside[0]])


class LoginLimiterUseTests(ServerCase):
    def test_login_hands_its_ticket_back(self):
        server = self.start()
        calls = []
        real = server.limiter.succeeded
        server.limiter.succeeded = lambda ip, ticket=None: (calls.append(ticket), real(ip, ticket))
        self.browser()
        self.assertEqual(len(calls), 1)
        self.assertIsNotNone(calls[0])
        self.assertEqual(server.limiter._recent, [])
