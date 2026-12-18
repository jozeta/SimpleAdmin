import http.client
import json
import socket
import threading
import time
import unittest

from tests.helpers import load_built_python

sa = load_built_python()
PASSWORD = "pw-for-tests"


class FakeAccounts:
    """Records calls; `error` makes every change raise, `snapshot_error` makes listing raise."""

    def __init__(self):
        self.calls = []
        self.error = None
        self.snapshot_error = None
        self.users = [{"name": "alice", "full_name": "", "id": 1000, "groups": [],
                       "locked": False, "admin": False, "system": False, "current": False}]
        self.active = 0
        self.overlap = False
        self.delay = 0.0
        self.lock_result = None

    def _change(self, *call):
        self.active += 1
        if self.active > 1:
            self.overlap = True
        try:
            time.sleep(self.delay)
            if self.error:
                raise self.error
            self.calls.append(call)
        finally:
            self.active -= 1

    def create(self, *a):
        self._change("create", *a)

    def change_groups(self, *a):
        self._change("groups", *a)

    def reset_password(self, *a):
        self._change("password", *a)

    def set_locked(self, *a):
        self._change("lock", *a)
        return self.lock_result

    def delete(self, *a):
        self._change("delete", *a)

    def snapshot(self):
        if self.snapshot_error:
            raise self.snapshot_error
        return {"users": self.users, "groups": []}

    def filevault_on(self):
        return False


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class UsersHandlerTests(unittest.TestCase):
    def start(self, accounts, euid=lambda: 0):
        port = free_port()
        settings = sa.load_settings({
            "PASSWORD": PASSWORD, "PORT": port, "BIND": "127.0.0.1", "HTTPS": False,
            "FILE_ROOT": "~", "IDLE_TIMEOUT_MINUTES": 0, "ALLOWED_NETWORKS": ["private"],
            "SHELL": "", "FEATURES": {}, "STATE_DIR": "~/.sa",
        })
        server = sa.Server(settings, None, sa.IdleTracker(0), ["localhost"], ["127.0.0.1"],
                           "host", ["127.0.0.1"], accounts_factory=lambda: accounts, euid=euid)
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05},
                         daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.server, self.port, self.cookie = server, port, None
        status, _, _ = self.call("POST", "/api/login", {"password": PASSWORD})
        self.assertEqual(status, 200)

    def call(self, method, path, body=None, raw=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Origin": f"http://127.0.0.1:{self.port}", "X-SimpleAdmin": "1"}
        if self.cookie:
            headers["Cookie"] = self.cookie
        data = raw if raw is not None else (None if body is None else json.dumps(body))
        try:
            conn.request(method, path, body=data, headers=headers)
            resp = conn.getresponse()
            payload = resp.read()
            cookie = resp.getheader("Set-Cookie")
            if cookie:
                self.cookie = cookie.split(";", 1)[0]
        finally:
            conn.close()
        return resp.status, (json.loads(payload) if payload else None), payload

    def test_password_routes_need_https_from_another_machine(self):
        acc = FakeAccounts()
        self.start(acc)
        self.server.client_ip_override = "192.168.1.5"
        for path, body in (("/api/users", {"name": "bob", "password": "x"}),
                           ("/api/users/alice/password", {"password": "x"})):
            status, out, _ = self.call("POST", path, body)
            self.assertEqual((path, status, out["error"]), (path, 403, "needs_https"))
        self.assertEqual(self.call("POST", "/api/users/alice/lock", {"locked": True})[0], 204)
        self.assertEqual(self.call("POST", "/api/users/alice/delete", {})[0], 204)
        self.assertEqual([c[0] for c in acc.calls], ["lock", "delete"])

    def test_no_backend_is_501(self):
        self.start(None)
        for method, path in (("GET", "/api/users"), ("POST", "/api/users/alice/lock")):
            status, out, _ = self.call(method, path, {} if method == "POST" else None)
            self.assertEqual((status, out["error"]), (501, "not_supported"))

    def test_success_statuses_and_bodies(self):
        acc = FakeAccounts()
        self.start(acc)
        status, out, _ = self.call("GET", "/api/users")
        self.assertEqual((status, out["elevated"], out["filevault"]), (200, True, False))
        status, out, _ = self.call("POST", "/api/users", {
            "name": "alice", "full_name": "A", "password": "x", "groups": []})
        self.assertEqual((status, out["user"]["name"]), (201, "alice"))
        status, out, _ = self.call("POST", "/api/users/alice/groups", {"add": [], "remove": []})
        self.assertEqual((status, out["user"]["name"]), (200, "alice"))
        for path, body in (("password", {"password": "x"}), ("lock", {"locked": True}),
                           ("delete", {"keep_home": False})):
            status, _, payload = self.call("POST", "/api/users/alice/" + path, body)
            self.assertEqual((path, status, payload), (path, 204, b""))

    def test_account_error_is_mapped(self):
        acc = FakeAccounts()
        acc.error = sa.AccountError(409, "last_admin", "No admin left.")
        self.start(acc)
        status, out, _ = self.call("POST", "/api/users/alice/delete", {})
        self.assertEqual((status, out), (409, {"error": "last_admin", "message": "No admin left."}))

    def test_listing_account_error_is_mapped(self):
        acc = FakeAccounts()
        acc.snapshot_error = sa.AccountError(502, "system_refused", "getent failed: boom")
        self.start(acc)
        status, out, _ = self.call("GET", "/api/users")
        self.assertEqual((status, out),
                         (502, {"error": "system_refused", "message": "getent failed: boom"}))

    def test_delete_keeps_home_by_default(self):
        acc = FakeAccounts()
        self.start(acc)
        self.assertEqual(self.call("POST", "/api/users/alice/delete", {})[0], 204)
        self.assertEqual(acc.calls, [("delete", "alice", True)])

    def test_bad_body_when_elevated_is_400(self):
        acc = FakeAccounts()
        self.start(acc)
        for path, body in (("/api/users", {"name": 1}),
                           ("/api/users/alice/lock", {"locked": "true"}),
                           ("/api/users/alice/delete", [])):
            status, out, _ = self.call("POST", path, body)
            self.assertEqual((path, status, out["error"]), (path, 400, "bad_request"))
        status, out, _ = self.call("POST", "/api/users/alice/lock", raw="{nope")
        self.assertEqual((status, out["error"]), (400, "bad_request"))
        self.assertEqual(acc.calls, [])

    def test_snapshot_failure_after_a_change_still_reports_success(self):
        acc = FakeAccounts()
        acc.snapshot_error = RuntimeError("listing broke")
        self.start(acc)
        status, out, _ = self.call("POST", "/api/users", {"name": "bob", "password": "x"})
        self.assertEqual((status, out), (201, {"user": {"name": "bob"}}))
        status, out, _ = self.call("POST", "/api/users/alice/groups", {})
        self.assertEqual((status, out), (200, {"user": {"name": "alice"}}))
        acc.snapshot_error = None  # user missing from the listing
        status, out, _ = self.call("POST", "/api/users", {"name": "carol", "password": "x"})
        self.assertEqual((status, out), (201, {"user": {"name": "carol"}}))
        self.assertEqual(len(acc.calls), 3)

    def test_lock_with_sessions_left_open_is_200_with_a_warning(self):
        acc = FakeAccounts()
        acc.lock_result = {"sessions_ended": False}
        self.start(acc)
        status, out, _ = self.call("POST", "/api/users/alice/lock",
                                   {"locked": True, "end_sessions": True})
        self.assertEqual((status, out), (200, {
            "warning": "alice is locked, but their open sessions couldn't be ended."}))
        acc.lock_result = {"sessions_ended": True}
        status, _, payload = self.call("POST", "/api/users/alice/lock",
                                       {"locked": True, "end_sessions": True})
        self.assertEqual((status, payload), (204, b""))
        acc.lock_result = {"sessions_ended": False}  # not asked to end them: no warning
        status, _, payload = self.call("POST", "/api/users/alice/lock", {"locked": True})
        self.assertEqual((status, payload), (204, b""))

    def test_unlock_with_a_warning_is_200(self):
        acc = FakeAccounts()
        w = "alice's earlier end date (2024-01-01) has passed, so the account now has no end date."
        acc.lock_result = {"sessions_ended": False, "warning": w}
        self.start(acc)
        status, out, _ = self.call("POST", "/api/users/alice/lock", {"locked": False})
        self.assertEqual((status, out), (200, {"warning": w}))

    def test_default_accounts_get_the_state_dir(self):
        settings = sa.load_settings({
            "PASSWORD": PASSWORD, "PORT": free_port(), "BIND": "127.0.0.1", "HTTPS": False,
            "FILE_ROOT": "~", "IDLE_TIMEOUT_MINUTES": 0, "ALLOWED_NETWORKS": ["private"],
            "SHELL": "", "FEATURES": {}, "STATE_DIR": "/tmp/sa-state-for-tests",
        })
        server = sa.Server(settings, None, sa.IdleTracker(0), ["localhost"], ["127.0.0.1"],
                           "host", ["127.0.0.1"])
        self.addCleanup(server.server_close)
        from unittest import mock
        with mock.patch.object(sa.sys, "platform", "linux"):
            acc = server.get_accounts()
        self.assertNotIsInstance(acc.backend, sa.MacBackend)
        self.assertEqual(str(acc.backend.state_dir), "/tmp/sa-state-for-tests")

    def test_changes_never_overlap(self):
        acc = FakeAccounts()
        acc.delay = 0.15
        self.start(acc)
        threads = [threading.Thread(target=self.call, args=("POST", "/api/users/alice/lock",
                                                           {"locked": True})) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(acc.calls), 3)
        self.assertFalse(acc.overlap)


if __name__ == "__main__":
    unittest.main()
