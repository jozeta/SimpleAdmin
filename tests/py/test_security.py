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


def empty_bucket(lim):
    """Use up the shared tries (LoginLimiter.BUCKET_SIZE), as an attacker would have."""
    lim._bucket = [0.0, lim._now()]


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
        # more than GLOBAL_MAX failures: an address past its allowance draws from the bucket
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        for i in range(31):
            self.assertEqual(lim.attempt(f"10.0.{i // 200}.{i % 200 + 1}"), 0)
        empty_bucket(lim)
        self.assertEqual(lim.attempt("10.0.0.1"), 0)  # its second failure: the allowance
        self.assertEqual(lim.attempt("10.0.0.1"), lim.BUCKET_EVERY)
        # a new address gets GLOBAL_ALLOWANCE (2) tries, then waits for the bucket too
        self.assertEqual([lim.attempt("10.9.9.9") for _ in range(2)], [0, 0])
        self.assertEqual(lim.attempt("10.9.9.9"), lim.BUCKET_EVERY)
        clock.t += lim.BUCKET_EVERY
        self.assertEqual(lim.attempt("10.9.9.9"), 0)  # a token
        clock.t += 901
        self.assertEqual(lim.attempt("10.9.9.9"), 0)

    def test_known_good_key_exempt_from_global(self):
        lim = sa.LoginLimiter()
        lim.attempt("10.1.1.1")
        lim.succeeded("10.1.1.1")
        for i in range(3 * lim.GLOBAL_MAX):
            lim.attempt(f"10.2.{i // 200}.{i % 200 + 1}")
        empty_bucket(lim)
        self.assertGreater(lim.attempt("10.3.3.3"), 0)
        self.assertEqual(lim.attempt("10.1.1.1"), 0)
        self.assertGreater(lim.attempt("10.1.1.1"), 0)  # its first failure ended the exemption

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
        for i in range(3 * lim.GLOBAL_MAX):
            lim.attempt(f"10.2.{i // 200}.{i % 200 + 1}")
        empty_bucket(lim)
        self.assertGreater(lim.attempt("10.1.1.1"), 0)

    def test_a_few_addresses_cannot_lock_everyone_out(self):
        # 8 addresses with 4 free failures each trip the global back-off; an address with no
        # failures of its own still gets its own small allowance under it
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        for i in range(8):
            for _ in range(4):
                lim.attempt(f"192.168.1.{100 + i}")
        self.assertGreater(len(lim._recent), lim.GLOBAL_MAX)
        empty_bucket(lim)
        self.assertGreater(lim.attempt("192.168.1.100"), 0)  # the attackers wait
        self.assertEqual(lim.attempt("192.168.1.20"), 0)  # the owner mistypes once
        self.assertEqual(lim.attempt("192.168.1.20"), 0)  # and may try again
        lim.succeeded("192.168.1.20")

    def test_rotating_addresses_is_bounded(self):
        lim = sa.LoginLimiter()
        allowed = 0
        for i in range(2000):
            for _ in range(4):
                if lim.attempt(f"10.4.{i // 200}.{i % 200 + 1}") == 0:
                    allowed += 1
        # past the ceiling only the shared bucket's tries are left
        self.assertLessEqual(allowed, 2 * lim.GLOBAL_MAX + 1 + lim.BUCKET_SIZE)
        self.assertGreater(lim.attempt("10.9.9.9"), 0)  # a fresh address waits too

    def test_rotating_addresses_for_a_whole_window_is_bounded(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        allowed = 0
        for i in range(int(lim.GLOBAL_WINDOW)):  # a new address every second
            allowed += lim.attempt(f"10.4.{i // 200}.{i % 200 + 1}") == 0
            clock.t += 1
        bucket = lim.BUCKET_SIZE + lim.GLOBAL_WINDOW / lim.BUCKET_EVERY
        self.assertLessEqual(allowed, 2 * lim.GLOBAL_MAX + 1 + bucket)

    def test_failed_addresses_retrying_are_bounded_too(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        attackers = [f"10.8.0.{i + 1}" for i in range(23)]
        allowed = 0
        for _ in range(int(lim.GLOBAL_WINDOW)):
            for ip in attackers:
                allowed += lim.attempt(ip) == 0
            clock.t += 1
        bucket = lim.BUCKET_SIZE + lim.GLOBAL_WINDOW / lim.BUCKET_EVERY
        self.assertLessEqual(allowed, 2 * lim.GLOBAL_MAX + 1 + bucket)

    def test_eviction_gives_no_fresh_allowance_over_the_ceiling(self):
        lim = sa.LoginLimiter()
        lim.MAX_KEYS = 3
        allowed = sum(lim.attempt(f"10.5.0.{i % 250 + 1}") == 0 for i in range(500))
        self.assertLessEqual(allowed, 2 * lim.GLOBAL_MAX + 1 + lim.BUCKET_SIZE)

    def test_owner_gets_in_between_the_two_limits(self):
        lim = sa.LoginLimiter()
        for i in range(lim.GLOBAL_MAX + 5):
            lim.attempt(f"10.6.0.{i + 1}")
        empty_bucket(lim)
        self.assertEqual(lim.attempt("192.168.1.20"), 0)

    def test_owner_with_a_typo_is_never_stuck_under_a_sustained_attack(self):
        # 23 addresses keep failing (4 free each, then whatever the bucket gives them); the
        # owner mistypes once and is told a real time, never a wait that renews for ever
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        attackers = [f"10.8.0.{i + 1}" for i in range(23)]
        for ip in attackers:
            for _ in range(4):
                lim.attempt(ip)
        self.assertGreater(len(lim._recent), lim.GLOBAL_CEILING)
        empty_bucket(lim)
        owner = "192.168.1.20"
        typo = None
        for second in range(1200):
            if second == 60:
                clock.t += lim.BUCKET_EVERY  # the owner's first try takes a token
                self.assertEqual(lim.attempt(owner), 0)  # the typo
                typo = clock.t
            if typo is not None and clock.t - typo >= lim.BUCKET_EVERY:
                wait = lim.attempt(owner)
                self.assertLessEqual(wait, lim.BUCKET_EVERY)
                if wait == 0:
                    break
            for ip in attackers:
                lim.attempt(ip)
            clock.t += 1
        else:
            self.fail("the owner never got another try")
        self.assertLess(clock.t - typo, 5 * 60)

    def test_inside_its_own_backoff_a_key_waits_its_own_time(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        for _ in range(5):
            lim.attempt("10.3.3.3")  # the fifth starts its own 30 s
        for i in range(3 * lim.GLOBAL_MAX):
            lim.attempt(f"10.2.{i // 200}.{i % 200 + 1}")
        self.assertGreater(len(lim._recent), lim.GLOBAL_CEILING)
        tokens = lim._bucket[0]
        self.assertEqual(lim.attempt("10.3.3.3"), lim.check("10.3.3.3"))
        self.assertEqual(lim._bucket[0], tokens)  # no token taken while it waits its own time

    def test_owner_waits_at_most_a_bucket_step(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        for i in range(2000):  # fresh addresses empty the bucket
            lim.attempt(f"10.4.{i // 200}.{i % 200 + 1}")
        wait = lim.attempt("192.168.1.20")
        self.assertGreater(wait, 0)
        self.assertLessEqual(wait, lim.BUCKET_EVERY)
        clock.t += wait
        self.assertEqual(lim.attempt("192.168.1.20"), 0)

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
