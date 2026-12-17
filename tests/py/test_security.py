import threading
import unittest

from tests.helpers import load_built_python

sa = load_built_python()


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def private():
    return sa.load_settings({
        "PASSWORD": "x", "PORT": 1, "BIND": "127.0.0.1", "HTTPS": False, "FILE_ROOT": "~",
        "IDLE_TIMEOUT_MINUTES": 1, "ALLOWED_NETWORKS": ["private"], "SHELL": "",
        "FEATURES": {}, "STATE_DIR": "~/.sa",
    }).allowed_networks


class SecurityTests(unittest.TestCase):
    def test_mapped_ipv6_allowed(self):
        self.assertTrue(sa.is_allowed("::ffff:192.168.1.5", private()))

    def test_zoned_link_local_allowed(self):
        self.assertTrue(sa.is_allowed("fe80::1%en0", private()))

    def test_public_refused(self):
        self.assertFalse(sa.is_allowed("8.8.8.8", private()))

    def test_garbage_refused(self):
        self.assertFalse(sa.is_allowed("nonsense", private()))

    def test_unicode_password(self):
        self.assertTrue(sa.passwords_match("pä$$ 'w\"d", "pä$$ 'w\"d"))
        self.assertFalse(sa.passwords_match("a", "b"))

    def test_backoff_schedule(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        for _ in range(4):
            lim.failed("1.2.3.4")
            self.assertEqual(lim.check("1.2.3.4"), 0)
        lim.failed("1.2.3.4")
        self.assertEqual(lim.check("1.2.3.4"), 30)
        lim.failed("1.2.3.4")
        self.assertEqual(lim.check("1.2.3.4"), 60)
        for _ in range(10):
            lim.failed("1.2.3.4")
        self.assertEqual(lim.check("1.2.3.4"), 900)
        clock.t += 100
        self.assertEqual(lim.check("1.2.3.4"), 800)
        lim.succeeded("1.2.3.4")
        self.assertEqual(lim.check("1.2.3.4"), 0)

    def test_backoff_threadsafe(self):
        lim = sa.LoginLimiter()
        ts = [threading.Thread(target=lim.failed, args=("9.9.9.9",)) for _ in range(20)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual(lim.count("9.9.9.9"), 20)

    def test_session_roundtrip(self):
        s = sa.Sessions()
        tok = s.create()
        self.assertTrue(s.valid(tok))
        s.drop(tok)
        self.assertFalse(s.valid(tok))
        tok2 = s.create()
        s.clear()
        self.assertFalse(s.valid(tok2))
