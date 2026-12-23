"""Sessions with ids, browsers and times (GET /api/sessions, POST /api/sessions/end), and the
browser label taken from a User-Agent."""
import unittest

from tests.helpers import load_built_python

sa = load_built_python()

UA = {
    "iphone_safari": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 "
                     "(KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1",
    "ipad_chrome": "Mozilla/5.0 (iPad; CPU OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, "
                   "like Gecko) CriOS/120.0.6099.119 Mobile/15E148 Safari/604.1",
    "mac_safari": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, "
                  "like Gecko) Version/17.2 Safari/605.1.15",
    "win_edge": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36 Edg/120.0.2210.91",
    "linux_firefox": "Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "android_chrome": "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like "
                      "Gecko) Chrome/120.0.6099.144 Mobile Safari/537.36",
    "headless": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like "
                "Gecko) HeadlessChrome/131.0.0.0 Safari/537.36",
    "win_opera": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                 "Chrome/120.0.0.0 Safari/537.36 OPR/106.0.0.0",
    "cros": "Mozilla/5.0 (X11; CrOS x86_64 14541.0.0) AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36",
}


class BrowserLabelTests(unittest.TestCase):
    def test_common_browsers(self):
        want = {
            "iphone_safari": "Safari on iPhone", "ipad_chrome": "Chrome on iPad",
            "mac_safari": "Safari on macOS", "win_edge": "Edge on Windows",
            "linux_firefox": "Firefox on Linux", "android_chrome": "Chrome on Android",
            "headless": "Chrome on macOS", "win_opera": "Opera on Windows",
            "cros": "Chrome on ChromeOS",
        }
        for key, label in want.items():
            self.assertEqual(sa.browser_label(UA[key]), label, key)

    def test_unknown_and_missing(self):
        self.assertEqual(sa.browser_label("curl/8.4.0"), "Unknown browser")
        self.assertEqual(sa.browser_label(""), "Unknown browser")
        self.assertEqual(sa.browser_label(None), "Unknown browser")
        self.assertEqual(sa.browser_label("Mozilla/5.0 (Windows NT 10.0) Gecko"),
                         "Unknown browser on Windows")

    def test_nothing_from_the_header_is_echoed(self):
        label = sa.browser_label("<script>alert(1)</script> " + "x" * 5000)
        self.assertEqual(label, "Unknown browser")


class SessionListTests(unittest.TestCase):
    def make(self, timeout_s=0):
        self.mono = [1000.0]
        self.wall = [1_766_000_000.0]
        return sa.Sessions(now=lambda: self.mono[0], timeout_s=timeout_s,
                           wall=lambda: self.wall[0])

    def tick(self, s):
        self.mono[0] += s
        self.wall[0] += s

    def test_listing_shape_order_and_current(self):
        s = self.make()
        a = s.create("192.168.1.5", "Safari on iPhone")
        self.tick(10)
        b = s.create("192.168.1.6", "Firefox on Linux")
        self.tick(10)
        s.touch(a)
        rows = s.listing(current=b)
        self.assertEqual([r["ip"] for r in rows], ["192.168.1.5", "192.168.1.6"])
        self.assertEqual(set(rows[0]), {"id", "ip", "browser", "since", "last_active", "current"})
        self.assertEqual(rows[0]["browser"], "Safari on iPhone")
        self.assertEqual(rows[0]["since"], "2025-12-17T19:33:20Z")
        self.assertEqual(rows[0]["last_active"], "2025-12-17T19:33:40Z")
        self.assertEqual([r["current"] for r in rows], [False, True])

    def test_id_is_not_the_token(self):
        s = self.make()
        tok = s.create("127.0.0.1", "x")
        sid = s.listing()[0]["id"]
        self.assertNotEqual(sid, tok)
        self.assertNotIn(sid, tok)
        self.assertGreaterEqual(len(sid), 12)
        s.create("10.0.0.9", "y")
        self.assertEqual(len({r["id"] for r in s.listing()}), 2)

    def test_end_by_id(self):
        s = self.make()
        a = s.create("10.0.0.1", "x")
        b = s.create("10.0.0.2", "y")
        sid = next(r["id"] for r in s.listing() if r["ip"] == "10.0.0.1")
        self.assertEqual(s.end(sid), a)
        self.assertFalse(s.valid(a))
        self.assertTrue(s.valid(b))
        self.assertIsNone(s.end(sid))
        self.assertIsNone(s.end("nope"))
        self.assertIsNone(s.end("ünïcode \ud800"))
        self.assertEqual(s.describe(b)["ip"], "10.0.0.2")

    def test_end_others_and_all(self):
        s = self.make()
        a, b, c = (s.create(f"10.0.0.{i}", "x") for i in (1, 2, 3))
        self.assertEqual(sorted(s.end_others(b)), sorted([a, c]))
        self.assertEqual([s.valid(t) for t in (a, b, c)], [False, True, False])
        self.assertEqual(s.end_all(), [b])
        self.assertFalse(s.valid(b))

    def test_expired_sessions_are_not_listed(self):
        s = self.make(timeout_s=60)
        old = s.create("10.0.0.1", "x")
        self.tick(50)
        s.create("10.0.0.2", "y")
        self.tick(20)
        self.assertEqual([r["ip"] for r in s.listing()], ["10.0.0.2"])
        self.assertFalse(s.valid(old))

    def test_whether_an_address_has_a_live_session(self):
        s = self.make(timeout_s=60)
        s.create("::ffff:10.0.0.1", "x")
        self.assertTrue(s.has_live("10.0.0.1"))  # an IPv4-mapped address is the IPv4 one
        self.assertFalse(s.has_live("10.0.0.2"))
        self.assertFalse(s.has_live("not an address"))
        self.tick(61)
        self.assertFalse(s.has_live("10.0.0.1"))  # it ran out

    def test_defaults_without_client_details(self):
        s = self.make()
        s.create()
        row = s.listing()[0]
        self.assertEqual((row["ip"], row["browser"]), ("", "Unknown browser"))
