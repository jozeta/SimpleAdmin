import bisect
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


def flood(lim):
    """More than GLOBAL_CEILING failures from addresses of their own (4 each, no waits yet)."""
    for i in range(lim.GLOBAL_CEILING // 4 + 1):
        for _ in range(4):
            lim.attempt(f"10.2.0.{i + 1}")
    assert len(lim._recent) > lim.GLOBAL_CEILING


def hard_flood(lim):
    """More than GLOBAL_HARD failures: 30 addresses, five each (past the allowance after two)."""
    for _ in range(5):
        for i in range(30):
            lim.attempt(f"10.2.1.{i + 1}")
    assert len(lim._recent) > lim.GLOBAL_HARD


def most_in_a_window(times, window):
    """The most of these (sorted) times that fall inside any one window."""
    return max(bisect.bisect_left(times, start + window) - i for i, start in enumerate(times))


def empty_bucket(lim):
    """Use up the shared tries (LoginLimiter.BUCKET_SIZE), as an attacker would have."""
    for name in lim._buckets:
        lim._buckets[name] = [0.0, lim._now()]


def tokens(lim):
    return {name: b[0] for name, b in lim._buckets.items()}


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

    def test_link_local_ipv6_is_one_key(self):
        # every device on the link can use addresses in all of fe80::/10
        self.assertEqual(sa._limiter_key("fe80::1"), sa._limiter_key("fe80:0:0:1::2"))
        self.assertEqual(sa._limiter_key("fe80::1%en0"), sa._limiter_key("febf::9"))
        self.assertNotEqual(sa._limiter_key("fe80::1"), sa._limiter_key("fd00::1"))

    def test_ipv6_same_64_shares_bucket(self):
        lim = sa.LoginLimiter()
        for i in range(5):
            self.assertEqual(lim.attempt("2001:db8:1:2::%x" % (i + 1)), 0)
        self.assertGreater(lim.attempt("2001:db8:1:2:aaaa::9"), 0)
        self.assertEqual(lim.attempt("2001:db8:1:3::1"), 0)

    def test_global_backoff(self):
        # past GLOBAL_CEILING failures an address with fewer than GLOBAL_ALLOWANCE failures of its
        # own needs a shared try; one past the allowance only waits its own back-off
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        flood(lim)
        empty_bucket(lim)
        self.assertEqual(lim.attempt("10.9.9.9"), lim.BUCKET_EVERY)  # a fresh address
        clock.t += lim.BUCKET_EVERY
        self.assertEqual(lim.attempt("10.9.9.9"), 0)  # a token
        self.assertEqual(lim.attempt("10.9.9.9"), lim.BUCKET_EVERY)  # one failure: still needs one
        clock.t += lim.BUCKET_EVERY
        self.assertEqual(lim.attempt("10.9.9.9"), 0)
        # two failures: past the allowance, no tokens; free until its own back-off starts
        before = tokens(lim)
        self.assertEqual([lim.attempt("10.9.9.9") for _ in range(3)], [0, 0, 0])
        self.assertEqual(lim.attempt("10.9.9.9"), lim.BASE)
        self.assertEqual(tokens(lim), before)
        clock.t += 901
        self.assertEqual(lim.attempt("10.9.9.9"), 0)

    def test_nothing_global_below_the_ceiling(self):
        lim = sa.LoginLimiter()
        for i in range(lim.GLOBAL_CEILING - 4):
            lim.attempt(f"10.0.0.{i + 1}")
        empty_bucket(lim)
        self.assertEqual([lim.attempt("10.9.9.9") for _ in range(4)], [0, 0, 0, 0])

    def test_known_good_key_exempt_from_global(self):
        lim = sa.LoginLimiter()
        lim.attempt("10.1.1.1")
        lim.succeeded("10.1.1.1")
        flood(lim)
        empty_bucket(lim)
        self.assertGreater(lim.attempt("10.3.3.3"), 0)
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
        flood(lim)
        empty_bucket(lim)
        self.assertGreater(lim.attempt("10.1.1.1"), 0)

    def test_a_recent_sign_in_forgives_one_typo_not_two(self):
        lim = sa.LoginLimiter()
        lim.attempt("10.1.1.1")
        lim.succeeded("10.1.1.1")
        flood(lim)
        empty_bucket(lim)
        key = sa._limiter_key("10.1.1.1")
        self.assertEqual(lim.attempt("10.1.1.1"), 0)  # a typo
        self.assertIn(key, lim._good)  # still exempt
        self.assertEqual(lim.attempt("10.1.1.1"), 0)
        self.assertNotIn(key, lim._good)  # the second failure ends the exemption
        self.assertEqual(lim.attempt("10.1.1.1"), 0)  # past the allowance: its own back-off
        lim.succeeded("10.1.1.1")
        self.assertIn(key, lim._good)

    def test_rotating_addresses_is_bounded(self):
        lim = sa.LoginLimiter()
        allowed = 0
        for i in range(2000):
            for _ in range(4):
                if lim.attempt(f"10.4.{i // 200}.{i % 200 + 1}") == 0:
                    allowed += 1
        # past the ceiling a new address gets in only with shared tries
        self.assertLessEqual(allowed, lim.GLOBAL_CEILING + 1 + lim.BUCKET_SIZE * lim.FREE)
        self.assertGreater(lim.attempt("10.9.9.9"), 0)  # a fresh address waits too

    def test_rotating_addresses_for_a_whole_window_is_bounded(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        allowed = 0
        for i in range(int(lim.GLOBAL_WINDOW)):  # a new address every second
            allowed += lim.attempt(f"10.4.{i // 200}.{i % 200 + 1}") == 0
            clock.t += 1
        bucket = lim.BUCKET_SIZE + lim.GLOBAL_WINDOW / lim.BUCKET_EVERY
        self.assertLessEqual(allowed, lim.GLOBAL_CEILING + 1 + bucket)

    def test_addresses_that_failed_get_only_their_own_back_off(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        attackers = [f"10.8.0.{i + 1}" for i in range(lim.GLOBAL_CEILING // 4)]
        for ip in attackers:
            for _ in range(4):
                lim.attempt(ip)
        lim.attempt("10.9.0.1")  # past the ceiling now
        self.assertGreater(len(lim._recent), lim.GLOBAL_CEILING)
        attackers = attackers[:10]  # 61 + 10 * 5 stays under GLOBAL_HARD
        allowed = dict.fromkeys(attackers, 0)
        for _ in range(int(lim.GLOBAL_WINDOW)):
            for ip in attackers:
                allowed[ip] += lim.attempt(ip) == 0
            clock.t += 1
        self.assertLessEqual(len(lim._recent), lim.GLOBAL_HARD)
        # 30, 60, 120, 240, 480 s: five more each in the window, never a shared try
        self.assertEqual(set(allowed.values()), {5})
        self.assertEqual(lim._token(clock.t, "fresh"), 0)  # the bucket filled up meanwhile

    def test_eviction_gives_no_fresh_allowance_over_the_ceiling(self):
        lim = sa.LoginLimiter()
        lim.MAX_KEYS = 3
        allowed = sum(lim.attempt(f"10.5.0.{i % 250 + 1}") == 0 for i in range(500))
        self.assertLessEqual(allowed, lim.GLOBAL_CEILING + 1 + lim.BUCKET_SIZE * lim.FREE)

    def test_owner_with_a_typo_between_the_limits(self):
        # between the limits, addresses that have failed keep trying every second: they can't
        # take shared tries, so the owner, after a typo, always gets the next one
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        flood(lim)
        attackers = [f"10.2.0.{i + 1}" for i in range(10)]
        owner = "192.168.1.20"
        for second in range(600):
            for ip in attackers:
                lim.attempt(ip)
            if second == 300:
                self.assertEqual(lim.attempt(owner), 0)  # a typo
                self.assertEqual(lim.attempt(owner), 0)  # and the right one
                lim.succeeded(owner)
            clock.t += 1
        self.assertLessEqual(len(lim._recent), lim.GLOBAL_HARD)
        self.assertEqual(lim.attempt(owner), 0)  # and stays trusted

    def test_owner_competes_only_with_fresh_addresses_past_the_hard_limit(self):
        # 30 addresses that have failed (2 each, before the ceiling) keep retrying every second,
        # far past GLOBAL_HARD: they draw from their own bucket, so with no new addresses the
        # owner, a typo included, always gets a try within BUCKET_EVERY
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        attackers = [f"10.8.0.{i + 1}" for i in range(lim.GLOBAL_CEILING // 2)]
        for ip in attackers:
            for _ in range(2):
                lim.attempt(ip)
        owner = "192.168.1.20"
        typo_at = None
        for second in range(1200):
            for ip in attackers:
                lim.attempt(ip)
            if second == 600:
                self.assertGreater(len(lim._recent), lim.GLOBAL_HARD)
                typo_at = clock.t
            if typo_at is not None:
                wait = lim.attempt(owner)
                self.assertLessEqual(wait, lim.BUCKET_EVERY)
                if wait == 0 and lim.count(owner) == 2:  # the typo, then the right one
                    lim.succeeded(owner)
                    break
            clock.t += 1
        else:
            self.fail("the owner never got two tries")
        self.assertLessEqual(clock.t - typo_at, 2 * lim.BUCKET_EVERY)

    def test_a_sign_in_frees_no_room_under_the_limits(self):
        lim = sa.LoginLimiter()
        for _ in range(3):
            lim.attempt("10.1.1.1")  # three failures
        before = len(lim._recent)
        lim.attempt("10.1.1.1")  # the right password: counted up front, as the server does
        lim.succeeded("10.1.1.1")
        self.assertEqual(len(lim._recent), before)  # the failures stay, the sign-in doesn't
        self.assertEqual(lim.count("10.1.1.1"), 0)  # its own count starts again

    def test_a_neighbours_failure_between_attempt_and_sign_in_stays_counted(self):
        lim = sa.LoginLimiter()
        wait, ticket = lim.attempt_ticket("192.168.1.20")  # the owner's right password
        self.assertEqual(wait, 0)
        lim.attempt("192.168.1.20")  # meanwhile a neighbour behind the same address fails
        lim.succeeded("192.168.1.20", ticket)
        self.assertEqual(len(lim._recent), 1)
        self.assertIsNot(lim._recent[0], ticket[0])  # the neighbour's entry is the one left

    def test_a_sign_in_during_a_flood_gives_its_shared_try_back(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        hard_flood(lim)
        before = tokens(lim)
        wait, ticket = lim.attempt_ticket("192.168.1.20")
        self.assertEqual(wait, 0)
        self.assertEqual(ticket[1], "fresh")
        self.assertEqual(tokens(lim)["fresh"], before["fresh"] - 1)
        lim.succeeded("192.168.1.20", ticket)
        self.assertEqual(tokens(lim), before)
        # never above the cap
        lim.attempt_ticket("192.168.1.21")
        lim._buckets["fresh"][0] = float(lim.BUCKET_SIZE)
        _, ticket = lim.attempt_ticket("192.168.1.22")
        lim._buckets["fresh"][0] = float(lim.BUCKET_SIZE)
        lim.succeeded("192.168.1.22", ticket)
        self.assertEqual(tokens(lim)["fresh"], lim.BUCKET_SIZE)

    def test_a_refused_attempt_has_no_ticket(self):
        lim = sa.LoginLimiter()
        for _ in range(5):
            lim.attempt("1.2.3.4")
        wait, ticket = lim.attempt_ticket("1.2.3.4")
        self.assertGreater(wait, 0)
        self.assertIsNone(ticket)

    def test_correct_sign_ins_leave_the_limits_untouched(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        for i in range(200):  # 200 sign-ins in 15 minutes, from a few browsers
            ip = f"192.168.1.{i % 5 + 1}"
            wait, ticket = lim.attempt_ticket(ip)
            self.assertEqual(wait, 0)
            lim.succeeded(ip, ticket)
            clock.t += 4
        self.assertEqual(lim._recent, [])
        self.assertEqual([lim.attempt("10.9.9.9") for _ in range(4)], [0, 0, 0, 0])
        self.assertEqual(tokens(lim), {"fresh": lim.BUCKET_SIZE, "failed": lim.BUCKET_SIZE})

    def test_the_bound_holds_across_sign_ins_on_a_shared_address(self):
        # a neighbour behind the owner's NAT address keeps guessing while the owner signs in
        # every minute: each sign-in lets up to GOOD_MISSES failures skip the global rules
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        attackers = [f"10.8.0.{i + 1}" for i in range(100)] + ["192.168.1.20"]
        times, signins = [], []
        due = clock.t
        for _ in range(2400):
            # the owner goes first; while the shared address waits, they try again each second
            if clock.t >= due:
                wait, ticket = lim.attempt_ticket("192.168.1.20")
                if wait == 0:
                    lim.succeeded("192.168.1.20", ticket)  # the right password
                    signins.append(clock.t)
                    due = clock.t + 60
            for ip in attackers:
                if lim.attempt(ip) == 0:
                    times.append(clock.t)
            clock.t += 1
        self.assertGreater(len(signins), 10)
        extra = lim.GOOD_MISSES * most_in_a_window(signins, lim.GLOBAL_WINDOW)
        self.assertLessEqual(most_in_a_window(times, lim.GLOBAL_WINDOW), lim.HARD_BOUND + extra)

    def test_failed_addresses_retrying_are_bounded_too(self):
        # 200 addresses keep retrying every second for an hour: past GLOBAL_HARD every try
        # needs a shared one, so each 15 minutes holds at most HARD_BOUND failures
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        attackers = [f"10.8.0.{i + 1}" for i in range(100)]
        times = []
        for _ in range(2400):
            for ip in attackers:
                if lim.attempt(ip) == 0:
                    times.append(clock.t)
            clock.t += 1
        self.assertEqual(lim.HARD_BOUND, lim.GLOBAL_HARD + 1 + 2 * (
            lim.BUCKET_SIZE + int(lim.GLOBAL_WINDOW / lim.BUCKET_EVERY)))
        self.assertEqual(lim.HARD_BOUND, 217)
        self.assertLessEqual(most_in_a_window(times, lim.GLOBAL_WINDOW), lim.HARD_BOUND)

    def test_rotating_addresses_are_bounded_past_the_hard_limit(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        times = []
        n = 0
        for _ in range(3600):
            for _ in range(5):  # five new addresses a second, four tries each
                n += 1
                for _ in range(4):
                    if lim.attempt(f"10.{n // 60000}.{n // 250 % 240}.{n % 250 + 1}") == 0:
                        times.append(clock.t)
            clock.t += 1
        self.assertLessEqual(most_in_a_window(times, lim.GLOBAL_WINDOW), lim.HARD_BOUND)

    def test_inside_its_own_backoff_a_key_waits_its_own_time(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        for _ in range(5):
            lim.attempt("10.3.3.3")  # the fifth starts its own 30 s
        hard_flood(lim)
        before = tokens(lim)
        self.assertEqual(lim.attempt("10.3.3.3"), lim.check("10.3.3.3"))
        self.assertEqual(tokens(lim), before)  # no token taken while it waits its own time

    def test_past_the_hard_limit_everyone_draws_from_the_bucket(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        lim.attempt("10.1.1.1")
        lim.succeeded("10.1.1.1")
        hard_flood(lim)
        clock.t += lim.BASE  # the flood's own waits are over
        empty_bucket(lim)
        self.assertEqual(lim.attempt("10.2.1.1"), lim.BUCKET_EVERY)  # past the allowance too
        self.assertEqual(lim.attempt("10.9.9.9"), lim.BUCKET_EVERY)  # a new address
        # a recent sign-in survives one typo, not two
        self.assertEqual(lim.attempt("10.1.1.1"), 0)
        self.assertEqual(lim.attempt("10.1.1.1"), 0)
        self.assertEqual(lim.attempt("10.1.1.1"), lim.BUCKET_EVERY)

    def test_owner_waits_at_most_a_bucket_step_for_fresh_attackers(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        for i in range(2000):  # fresh addresses empty the bucket
            lim.attempt(f"10.4.{i // 200}.{i % 200 + 1}")
        wait = lim.attempt("192.168.1.20")
        self.assertGreater(wait, 0)
        self.assertLessEqual(wait, lim.BUCKET_EVERY)
        clock.t += wait
        self.assertEqual(lim.attempt("192.168.1.20"), 0)

    def test_owner_past_the_allowance_waits_its_own_back_off(self):
        clock = Clock()
        lim = sa.LoginLimiter(now=clock)
        flood(lim)
        empty_bucket(lim)
        owner = "192.168.1.20"
        for _ in range(2):
            clock.t += lim.check(owner) or lim.BUCKET_EVERY
            self.assertEqual(lim.attempt(owner), 0)
        for _ in range(3):
            self.assertEqual(lim.attempt(owner), 0)  # free up to FREE, and the one after
        self.assertEqual(lim.attempt(owner), lim.BASE)  # then its own wait, which ends
        clock.t += lim.BASE
        self.assertEqual(lim.attempt(owner), 0)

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


class ConnectionSlotsTests(unittest.TestCase):
    def test_before_sign_in_one_address_gets_a_few(self):
        slots = sa.ConnectionSlots()
        per = slots.PRE_LOGIN_PER_ADDRESS
        self.assertEqual([slots.take("192.168.1.9") for _ in range(per + 1)],
                         [True] * per + [False])
        self.assertTrue(slots.take("192.168.1.10"))
        slots.release("192.168.1.9", signed_in=False)
        self.assertTrue(slots.take("192.168.1.9"))

    def test_signed_in_connections_free_the_pre_login_places(self):
        slots = sa.ConnectionSlots()
        for _ in range(slots.PER_ADDRESS):
            self.assertTrue(slots.take("192.168.1.9"))
            slots.signed_in("192.168.1.9")
        self.assertFalse(slots.take("192.168.1.9"))  # the per-address total still holds
        slots.release("192.168.1.9", signed_in=True)
        self.assertTrue(slots.take("192.168.1.9"))

    def test_pre_login_connections_leave_room_for_signed_in_ones(self):
        slots = sa.ConnectionSlots()
        self.assertLess(slots.PRE_LOGIN, slots.MAX)
        taken = 0
        for i in range(slots.MAX):
            taken += slots.take(f"10.0.0.{i + 1}")
        self.assertEqual(taken, slots.PRE_LOGIN)
        # a browser whose connections proved a session keeps the rest
        self.assertFalse(slots.take("10.0.0.1"))
        for i in range(slots.PRE_LOGIN):
            slots.signed_in(f"10.0.0.{i + 1}")
        for i in range(slots.MAX - slots.PRE_LOGIN):
            self.assertTrue(slots.take(f"10.0.1.{i + 1}"))
        self.assertFalse(slots.take("10.0.2.1"))  # all MAX in use
        slots.release("10.0.0.1", signed_in=True)
        self.assertTrue(slots.take("10.0.2.1"))

    def test_ipv6_counts_by_64_and_link_local_as_one(self):
        slots = sa.ConnectionSlots()
        per = slots.PRE_LOGIN_PER_ADDRESS
        self.assertEqual([slots.take(f"fd00::{i + 1:x}") for i in range(per + 1)],
                         [True] * per + [False])
        self.assertTrue(slots.take("fd00:0:0:1::1"))
        self.assertEqual([slots.take(f"fe80:0:0:{i + 1:x}::1") for i in range(per + 1)],
                         [True] * per + [False])
        self.assertTrue(slots.take("::ffff:192.168.1.10"))
        # an IPv4-mapped address counts as the IPv4 address
        self.assertEqual([slots.take("192.168.1.10") for _ in range(per)],
                         [True] * (per - 1) + [False])

    def test_an_address_with_a_session_may_use_the_signed_in_places(self):
        slots = sa.ConnectionSlots()
        for i in range(slots.PRE_LOGIN):
            self.assertTrue(slots.take(f"10.0.{i // 12}.{i % 12 + 1}"))
        self.assertFalse(slots.take("192.168.1.50"))
        # the owner's browser: not yet known on this connection, but its address has a session
        for _ in range(slots.MAX - slots.PRE_LOGIN):
            self.assertTrue(slots.take("192.168.1.50", has_session=True))
        self.assertFalse(slots.take("192.168.1.50", has_session=True))  # all MAX in use
        slots.release("10.0.0.1", signed_in=False)
        self.assertFalse(slots.take("192.168.1.51"))  # the pool is still over its share

    def test_an_address_with_a_session_is_not_held_to_the_pre_login_share(self):
        # a signed-in browser reloading eight terminals, the stats and its files opens more
        # than PRE_LOGIN_PER_ADDRESS new connections at once, before any of them proves a session
        slots = sa.ConnectionSlots()
        for _ in range(20):
            self.assertTrue(slots.take("192.168.1.50", has_session=True))
        for _ in range(slots.PER_ADDRESS - 20):
            self.assertTrue(slots.take("192.168.1.50", has_session=True))
        self.assertFalse(slots.take("192.168.1.50", has_session=True))  # its total still holds
        per = slots.PRE_LOGIN_PER_ADDRESS
        self.assertEqual([slots.take("192.168.1.9") for _ in range(per + 1)],
                         [True] * per + [False])
