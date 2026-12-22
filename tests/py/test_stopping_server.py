"""Requests that reach the server while it stops (a browser's kept-alive connection outlives
serve_forever): they get 503 stopping, never 401, so the page shows "stopped" and not
"your session ended"."""
import unittest

from tests.py.test_sessions_server import Browser, ServerCase


class StoppingTests(ServerCase):
    def test_api_requests_while_stopping_are_503_not_401(self):
        server = self.start()
        b = self.browser()
        server.stopping.set()
        server.sessions.clear()
        for method, path in (("GET", "/api/system"), ("GET", "/api/session"),
                             ("GET", "/api/hardware"), ("POST", "/api/keepalive")):
            status, out, _ = b.call(method, path, {} if method == "POST" else None)
            self.assertEqual((path, status, out["error"]), (path, 503, "stopping"))
        status, out, _ = Browser(self.port).call("POST", "/api/login", {"password": "x"})
        self.assertEqual((status, out["error"]), (503, "stopping"))

    def test_not_stopping_is_unchanged(self):
        self.start()
        status, out, _ = Browser(self.port).call("GET", "/api/system")
        self.assertEqual((status, out["error"]), (401, "not_logged_in"))


if __name__ == "__main__":
    unittest.main()
