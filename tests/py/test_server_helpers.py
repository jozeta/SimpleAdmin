import socket
import time
import unittest

from tests.helpers import load_built_python

sa = load_built_python()


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


class HostTests(unittest.TestCase):
    def test_split_host(self):
        cases = {
            "127.0.0.1:8443": ("127.0.0.1", 8443),
            "LocalHost.:8443": ("localhost", 8443),
            "[::1]:8443": ("[::1]", 8443),
            "[FE80::1%25en0]:9": ("[fe80::1]", 9),
            "box.local": ("box.local", None),
        }
        for value, want in cases.items():
            self.assertEqual(sa.split_host(value), want, value)
        for bad in ("", "::1:8443", "[::1", "[nonsense]:1", "a:b", "a:99999", "a:", " :1",
                    "[127.0.0.1]:1", "a b:1"):
            self.assertIsNone(sa.split_host(bad), bad)

    def test_allowed_hosts_from_names_and_ips(self):
        names = ["localhost", "Box", "box.local."]
        allowed = sa.allowed_hosts(names, ["127.0.0.1", "::1", "192.168.1.5", "fe80::1%en0"])
        for host in ("localhost", "box", "box.local", "127.0.0.1", "[::1]", "192.168.1.5",
                     "[fe80::1]"):
            self.assertIn(host, allowed)
        self.assertNotIn("evil.example", allowed)

    def test_ip_literal_hosts_need_only_the_port(self):
        allowed = sa.allowed_hosts(["localhost"], [])
        for value in ("10.255.255.1:8443", "[fe80::1%25en0]:8443", "[2001:db8::1]:8443",
                      "127.0.1.1:8443"):
            self.assertTrue(sa.host_ok(value, allowed, 8443, "https"), value)
        self.assertFalse(sa.host_ok("10.255.255.1:8444", allowed, 8443, "https"))
        self.assertFalse(sa.host_ok("10.0.0:8443", allowed, 8443, "https"))  # a name, not an IP

    def test_host_ok_checks_name_and_port(self):
        allowed = sa.allowed_hosts(["localhost"], ["127.0.0.1"])
        self.assertTrue(sa.host_ok("localhost:8443", allowed, 8443, "https"))
        self.assertTrue(sa.host_ok("LOCALHOST.:8443", allowed, 8443, "https"))
        self.assertFalse(sa.host_ok("localhost:8444", allowed, 8443, "https"))
        self.assertFalse(sa.host_ok("evil.example:8443", allowed, 8443, "https"))
        self.assertFalse(sa.host_ok(None, allowed, 8443, "https"))
        self.assertFalse(sa.host_ok("localhost", allowed, 8443, "https"))
        self.assertTrue(sa.host_ok("localhost", allowed, 443, "https"))
        self.assertTrue(sa.host_ok("localhost", allowed, 80, "http"))

    def test_origin_must_match_this_requests_host(self):
        allowed = sa.allowed_hosts(["localhost"], [])
        ok = sa.origin_ok
        self.assertTrue(ok("https://127.0.0.1:8443", "127.0.0.1:8443", allowed, 8443, "https"))
        self.assertTrue(ok("https://localhost:8443", "LocalHost:8443", allowed, 8443, "https"))
        self.assertTrue(ok("https://10.9.9.9:8443", "10.9.9.9:8443", allowed, 8443, "https"))
        # an attacker on another IP cannot pass an IP-literal Origin for a different Host
        self.assertFalse(ok("https://10.9.9.9:8443", "127.0.0.1:8443", allowed, 8443, "https"))
        self.assertFalse(ok("https://localhost:8443", "127.0.0.1:8443", allowed, 8443, "https"))
        # the Host itself must be allowed
        self.assertFalse(ok("https://evil.example:8443", "evil.example:8443", allowed, 8443,
                            "https"))
        for bad in ("http://127.0.0.1:8443", "https://127.0.0.1:1", "https://127.0.0.1:8443/x",
                    "null", "", None):
            self.assertFalse(ok(bad, "127.0.0.1:8443", allowed, 8443, "https"), bad)
        self.assertFalse(ok("https://127.0.0.1:8443", None, allowed, 8443, "https"))


class RefusalLogTests(unittest.TestCase):
    def test_one_line_per_ip_per_window_with_count(self):
        clock = Clock()
        log = sa.RefusalLog(now=clock)
        line = "Refused connection from 10.1.1.1 (not in ALLOWED_NETWORKS)"
        self.assertEqual(log.note("10.1.1.1"), line)
        clock.t += 10
        self.assertIsNone(log.note("10.1.1.1"))
        self.assertIsNone(log.note("10.1.1.1"))
        self.assertIsNotNone(log.note("10.1.1.2"))
        clock.t += 51
        self.assertEqual(log.note("10.1.1.1"), line + " (2 more)")
        clock.t += 61
        self.assertEqual(log.note("10.1.1.1"), line)

    def test_memory_is_bounded(self):
        clock = Clock()
        log = sa.RefusalLog(now=clock)
        for i in range(sa.RefusalLog.MAX_IPS * 2):
            log.note(f"10.0.{i // 256}.{i % 256}")
        self.assertLessEqual(len(log._seen), sa.RefusalLog.MAX_IPS)


class WatchdogTests(unittest.TestCase):
    def test_expired_deadline_shuts_socket(self):
        dog = sa.Watchdog(interval=0.05)
        self.addCleanup(dog.stop)
        a, b = socket.socketpair()
        self.addCleanup(a.close)
        self.addCleanup(b.close)
        dog.arm("k", a, 0.2)
        b.settimeout(3)
        start = time.monotonic()
        a.settimeout(3)
        self.assertEqual(a.recv(1), b"")  # unblocked by the watchdog's shutdown
        self.assertLess(time.monotonic() - start, 2)

    def test_disarmed_deadline_does_nothing(self):
        dog = sa.Watchdog(interval=0.05)
        self.addCleanup(dog.stop)
        a, b = socket.socketpair()
        self.addCleanup(a.close)
        self.addCleanup(b.close)
        dog.arm("k", a, 0.2)
        dog.disarm("k")
        time.sleep(0.4)
        b.sendall(b"x")
        a.settimeout(1)
        self.assertEqual(a.recv(1), b"x")

    def test_arm_keeps_existing_deadline(self):
        dog = sa.Watchdog(interval=0.05)
        self.addCleanup(dog.stop)
        a, b = socket.socketpair()
        self.addCleanup(a.close)
        self.addCleanup(b.close)
        dog.arm("k", a, 0.2)
        dog.arm("k", a, 30)  # a later arm does not extend the deadline
        a.settimeout(3)
        self.assertEqual(a.recv(1), b"")


class CachedSystemInfoTests(unittest.TestCase):
    def test_system_info_uses_given_ips_and_hostname(self):
        settings = sa.load_settings({
            "PASSWORD": "x", "PORT": 1, "BIND": "127.0.0.1", "HTTPS": False, "FILE_ROOT": "~",
            "IDLE_TIMEOUT_MINUTES": 1, "ALLOWED_NETWORKS": ["private"], "SHELL": "",
            "FEATURES": {}, "STATE_DIR": "~/.sa",
        })
        body = sa.system_info(settings, ips=["10.9.9.9"], hostname="cached-host")
        self.assertEqual(body["ips"], ["10.9.9.9"])
        self.assertEqual(body["hostname"], "cached-host")


if __name__ == "__main__":
    unittest.main()
