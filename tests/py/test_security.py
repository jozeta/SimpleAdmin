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
        for _ in range(5):
            self.assertEqual(lim.attempt("1.2.3.4"), 0)
        wait = lim.attempt("1.2.3.4")
        self.assertEqual(wait, 30)
        self.assertEqual(lim.check("1.2.3.4"), 30)
        expected = [60, 120, 240, 480, 900]
        clock.t += 30
        for want in expected:
            self.assertEqual(lim.attempt("1.2.3.4"), 0)
            self.assertEqual(lim.attempt("1.2.3.4"), want)
            clock.t += want
        lim.attempt("1.2.3.4")
        lim.succeeded("1.2.3.4")
        self.assertEqual(lim.check("1.2.3.4"), 0)
        self.assertEqual(lim.attempt("1.2.3.4"), 0)

    def test_backoff_holds_under_race(self):
        lim = sa.LoginLimiter()
        barrier = threading.Barrier(50)
        results = []

        def go():
            barrier.wait()
            results.append(lim.attempt("9.9.9.9"))

        ts = [threading.Thread(target=go) for _ in range(50)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual(sum(1 for r in results if r == 0), 5)

    def test_limiter_key_normalized(self):
        lim = sa.LoginLimiter()
        for _ in range(5):
            lim.attempt("::ffff:1.2.3.4")
        self.assertGreater(lim.attempt("1.2.3.4"), 0)

    def test_ipv6_same_64_shares_bucket(self):
        lim = sa.LoginLimiter()
        for i in range(5):
            self.assertEqual(lim.attempt("2001:db8:1:2::%x" % (i + 1)), 0)
        self.assertGreater(lim.attempt("2001:db8:1:2:aaaa::9"), 0)
        self.assertEqual(lim.attempt("2001:db8:1:3::1"), 0)

    def test_global_backoff(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        for i in range(31):
            self.assertEqual(lim.attempt(f"10.0.{i // 200}.{i % 200 + 1}"), 0)
        self.assertGreaterEqual(lim.attempt("10.9.9.9"), 60)
        clock.t += 901
        self.assertEqual(lim.attempt("10.9.9.9"), 0)

    def test_known_good_key_exempt_from_global(self):
        lim = sa.LoginLimiter()
        lim.attempt("10.1.1.1")
        lim.succeeded("10.1.1.1")
        for i in range(31):
            lim.attempt(f"10.2.{i // 200}.{i % 200 + 1}")
        self.assertGreaterEqual(lim.attempt("10.3.3.3"), 60)
        self.assertEqual(lim.attempt("10.1.1.1"), 0)

    def test_success_not_counted_globally(self):
        lim = sa.LoginLimiter()
        for _ in range(31):
            lim.attempt("10.1.1.1")
            lim.succeeded("10.1.1.1")
        self.assertEqual(lim.attempt("10.3.3.3"), 0)

    def test_failures_decay_after_window(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        for _ in range(5):
            lim.attempt("1.2.3.4")
        self.assertGreater(lim.check("1.2.3.4"), 0)
        clock.t += 30 + 899
        self.assertEqual(lim.attempt("1.2.3.4"), 0)
        self.assertGreater(lim.count("1.2.3.4"), 5)
        clock.t += 60 + 901
        self.assertEqual(lim.attempt("1.2.3.4"), 0)
        self.assertEqual(lim.count("1.2.3.4"), 1)

    def test_no_reset_right_after_cap_block(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        for _ in range(5):
            lim.attempt("1.2.3.4")
        while True:
            clock.t += lim.check("1.2.3.4")
            lim.attempt("1.2.3.4")
            if lim.check("1.2.3.4") == 900:
                break
        clock.t += 900
        self.assertEqual(lim.attempt("1.2.3.4"), 0)
        self.assertGreater(lim.count("1.2.3.4"), 5)
        self.assertGreater(lim.attempt("1.2.3.4"), 0)

    def test_good_key_expires_after_hour(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        lim.attempt("10.1.1.1")
        lim.succeeded("10.1.1.1")
        clock.t += 3601
        for i in range(31):
            lim.attempt(f"10.2.{i // 200}.{i % 200 + 1}")
        self.assertGreaterEqual(lim.attempt("10.1.1.1"), 60)

    def test_good_key_loses_trust_on_failure(self):
        lim = sa.LoginLimiter()
        lim.succeeded("10.1.1.1")
        self.assertEqual(lim.attempt("10.1.1.1"), 0)
        for i in range(31):
            lim.attempt(f"10.2.{i // 200}.{i % 200 + 1}")
        self.assertGreaterEqual(lim.attempt("10.1.1.1"), 60)

    def test_state_cap(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        lim.MAX_KEYS = 3
        for i in range(6):
            clock.t += 1
            lim.attempt(f"3.3.3.{i + 1}")
        self.assertEqual(len(lim._state), 3)
        self.assertEqual(lim.count("3.3.3.1"), 0)
        self.assertEqual(lim.count("3.3.3.6"), 1)

    def test_lone_surrogate_password(self):
        self.assertFalse(sa.passwords_match("\ud800", "x"))
        self.assertTrue(sa.passwords_match("\ud800", "\ud800"))

    def test_session_roundtrip(self):
        s = sa.Sessions()
        tok = s.create()
        self.assertTrue(s.valid(tok))
        s.drop(tok)
        self.assertFalse(s.valid(tok))
        tok2 = s.create()
        s.clear()
        self.assertFalse(s.valid(tok2))
