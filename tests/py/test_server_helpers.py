import ipaddress
import socket
import time
import unittest
from unittest import mock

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


class PrintableTests(unittest.TestCase):
    def test_line_breaks_and_direction_marks_are_replaced(self):
        # Line and paragraph separators would start a forged line in some log viewers, and
        # direction marks and overrides would change how the rest of the line reads.
        for ch in "\n\r\x1b\x85\u2028\u2029\u200e\u200f\u202a\u202b\u202c\u202d\u202e" \
                  "\u2066\u2067\u2068\u2069\ufeff":
            self.assertEqual(sa._printable("a" + ch + "b"), "a?b", repr(ch))
        text = "r\u00e4ksm\u00f6rg\u00e5s \U0001F600"
        self.assertEqual(sa._printable(text), text)
        self.assertEqual(sa._printable("x" * 300), "x" * 200)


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

    def test_other_wording_is_counted_on_its_own(self):
        clock = Clock()
        log = sa.RefusalLog(now=clock)
        failed = "Login failed: wrong password (from %s)"
        self.assertEqual(log.note("10.1.1.1", failed),
                         "Login failed: wrong password (from 10.1.1.1)")
        self.assertIsNone(log.note("10.1.1.1", failed))
        self.assertIsNotNone(log.note("10.1.1.1"))  # a different kind of line
        clock.t += 61
        self.assertEqual(log.note("10.1.1.1", failed),
                         "Login failed: wrong password (from 10.1.1.1) (1 more)")

    def test_a_new_address_after_a_cleanup_is_still_collapsed(self):
        clock = Clock()
        log = sa.RefusalLog(now=clock)
        for i in range(sa.RefusalLog.MAX_IPS):
            log.note(f"10.0.{i // 256}.{i % 256}")
        clock.t += 61  # every entry is stale: the next new address clears them out first
        self.assertIsNotNone(log.note("10.9.9.9"))
        self.assertIsNone(log.note("10.9.9.9"))

    def test_ipv6_devices_apart_then_per_network(self):
        clock = Clock()
        log = sa.RefusalLog(now=clock)
        for i in range(1, 5):  # a few devices on one network are each named
            self.assertIn(f"fd00:1:2:3::{i}", log.note(f"fd00:1:2:3::{i}"))
        line = log.note("fd00:1:2:3::99")  # one machine taking address after address
        self.assertIn("fd00:1:2:3::/64", line)
        self.assertIsNone(log.note("fd00:1:2:3::100"))  # the network is counted now
        self.assertIsNone(log.note("fd00:1:2:3::1"))  # known ones still collapse
        self.assertIsNotNone(log.note("fd00:1:2:4::1"))
        self.assertIn("fe80::2", log.note("fe80::2%en0"))

    def test_link_local_addresses_collapse_into_one_network(self):
        # a device on the link can take any fe80:: address, in any /64 of fe80::/10
        clock = Clock()
        log = sa.RefusalLog(now=clock)
        for i in range(1, 5):
            self.assertIn(f"fe80:0:0:{i:x}::1", log.note(f"fe80:0:0:{i:x}::1%en0"))
        self.assertIn("fe80::/10", log.note("fe80:0:0:99::1"))
        for i in range(100, 140):
            self.assertIsNone(log.note(f"fe80:0:0:{i:x}::1"))
        self.assertIsNone(log.note("fe80::1"))

    def test_each_wording_has_its_own_table(self):
        clock = Clock()
        log = sa.RefusalLog(now=clock)
        for i in range(sa.RefusalLog.MAX_IPS):
            log.note(f"10.0.{i // 256}.{i % 256}")  # refused connections fill theirs
        self.assertEqual(log.note("10.9.9.9", "Login failed (from %s)"),
                         "Login failed (from 10.9.9.9)")

    def test_a_full_table_keeps_counting_and_says_so_once_a_minute(self):
        clock = Clock()
        log = sa.RefusalLog(now=clock)
        for i in range(sa.RefusalLog.MAX_IPS):
            log.note(f"10.0.{i // 256}.{i % 256}")
        line = log.note("10.9.9.9")  # every entry is fresh: nothing to make room
        self.assertIn("10.9.9.9", line)
        self.assertIn("too many addresses at once", line)
        self.assertIsNone(log.note("10.9.9.10"))  # held back for the rest of the minute
        self.assertIsNone(log.note("10.9.9.11"))
        self.assertIsNone(log.note("10.0.0.0"))  # and the known ones are still collapsed

    def test_memory_is_bounded(self):
        clock = Clock()
        log = sa.RefusalLog(now=clock)
        for i in range(sa.RefusalLog.MAX_IPS * 2):
            log.note(f"10.0.{i // 256}.{i % 256}")
            log.note(f"fd00:{i:x}::1")  # a new network each time
        table = log._tables[sa.REFUSED_TEXT]
        self.assertLessEqual(len(table["seen"]), sa.RefusalLog.MAX_IPS)
        self.assertLessEqual(len(table["nets"]), sa.RefusalLog.MAX_IPS)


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


def _has_ipv6():
    if not socket.has_ipv6:
        return False
    try:
        with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as sock:
            sock.bind(("::1", 0))
        return True
    except OSError:
        return False


class ServerListenerTests(unittest.TestCase):
    def serve(self, bind):
        family = socket.AF_INET6 if ":" in bind else socket.AF_INET
        with socket.socket(family, socket.SOCK_STREAM) as probe:
            probe.bind((bind, 0))
            port = probe.getsockname()[1]
        settings = sa.load_settings({
            "PASSWORD": "x", "PORT": port, "BIND": bind, "HTTPS": False, "FILE_ROOT": "~",
            "IDLE_TIMEOUT_MINUTES": 1, "ALLOWED_NETWORKS": ["private"], "SHELL": "",
            "FEATURES": {}, "STATE_DIR": "~/.sa",
        })
        server = sa.Server(settings, None, sa.IdleTracker(0), ["localhost"], ["127.0.0.1"],
                           "host", ["127.0.0.1"])
        self.addCleanup(server.server_close)
        return server

    def test_connection_cap_per_address(self):
        server = self.serve("127.0.0.1")
        per = sa.ConnectionSlots.PRE_LOGIN_PER_ADDRESS
        one = ("192.168.1.9", 50000)
        self.assertEqual([server.verify_request(None, one) for _ in range(per + 1)],
                         [True] * per + [False])
        self.assertTrue(server.verify_request(None, ("::ffff:192.168.1.10", 1, 0, 0)))
        server.release_slot(one)
        self.assertTrue(server.verify_request(None, one))
        self.assertFalse(server.verify_request(None, one))

    def test_a_connection_that_proves_a_session_frees_its_pre_login_place(self):
        server = self.serve("127.0.0.1")
        per = sa.ConnectionSlots.PRE_LOGIN_PER_ADDRESS
        one = ("192.168.1.9", 50000)
        for _ in range(per):
            self.assertTrue(server.verify_request(None, one))
        self.assertFalse(server.verify_request(None, one))
        server.signed_in_slot(one)
        self.assertTrue(server.verify_request(None, one))
        server.release_slot(one)  # this thread's connection signed in: its place is given back
        self.assertFalse(server.verify_request(None, one))

    @unittest.skipUnless(_has_ipv6(), "no IPv6 loopback")
    def test_ipv4_loopback_bind_holds_the_ipv6_loopback_port(self):
        # otherwise another user could serve https://localhost:PORT over ::1
        server = self.serve("127.0.0.1")
        port = server.server_address[1]
        with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as other:
            with self.assertRaises(OSError):
                other.bind(("::1", port))

    @unittest.skipUnless(_has_ipv6(), "no IPv6")
    def test_ipv4_wildcard_bind_holds_the_ipv6_wildcard_port(self):
        server = self.serve("0.0.0.0")
        port = server.server_address[1]
        with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as other:
            other.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
            with self.assertRaises(OSError):
                other.bind(("::", port))
        # the IPv6 side is held, not served: IPv4 still answers
        self.assertEqual(server.listener.family, 4)

    @unittest.skipUnless(_has_ipv6(), "no IPv6")
    def test_an_empty_bind_holds_the_ipv6_wildcard_port(self):
        server = self.serve("")
        with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as other:
            other.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
            with self.assertRaises(OSError):
                other.bind(("::", server.server_address[1]))

    @unittest.skipUnless(_has_ipv6(), "no IPv6 loopback")
    def test_a_host_name_bind_holds_the_ipv6_side_of_the_address_it_bound(self):
        server = self.serve("localhost")
        self.assertEqual(server.server_address[0], "127.0.0.1")
        with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as other:
            with self.assertRaises(OSError):
                other.bind(("::1", server.server_address[1]))

    def test_a_signed_in_address_gets_a_place_when_the_pre_login_ones_are_full(self):
        server = self.serve("127.0.0.1")
        server.sessions.create("::ffff:192.168.1.50")
        for i in range(sa.ConnectionSlots.PRE_LOGIN):
            self.assertTrue(server.verify_request(None, (f"10.0.{i // 12}.{i % 12 + 1}", 1)))
        self.assertFalse(server.verify_request(None, ("192.168.1.51", 1)))
        self.assertTrue(server.verify_request(None, ("192.168.1.50", 1)))

    @unittest.skipUnless(_has_ipv6(), "no IPv6 loopback")
    def test_refuses_to_start_when_the_ipv6_side_is_taken(self):
        with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as other:
            other.bind(("::1", 0))
            other.listen(1)
            port = other.getsockname()[1]
            settings = sa.load_settings({
                "PASSWORD": "x", "PORT": port, "BIND": "127.0.0.1", "HTTPS": False,
                "FILE_ROOT": "~", "IDLE_TIMEOUT_MINUTES": 1, "ALLOWED_NETWORKS": ["private"],
                "SHELL": "", "FEATURES": {}, "STATE_DIR": "~/.sa",
            })
            with self.assertRaises(sa.SettingsError) as caught:
                sa._bind(settings, None, sa.IdleTracker(0), ["localhost"], ["127.0.0.1"],
                         "host", ["127.0.0.1"])
            self.assertIn("IPv6", str(caught.exception))
            self.assertIn(str(port), str(caught.exception))

    def test_binding_never_looks_up_the_computers_name(self):
        # http.server's server_bind asks getfqdn, which for 0.0.0.0 resolves this computer's own
        # name with no time limit: a start-up could hang there
        with mock.patch.object(sa.socket, "getfqdn", side_effect=AssertionError("looked up")):
            server = self.serve("0.0.0.0")
        self.assertEqual(server.server_name, "host")
        self.assertEqual(server.server_port, server.server_address[1])

    def test_listener_reflects_ipv4_loopback_socket(self):
        server = self.serve("127.0.0.1")
        self.assertEqual(server.listener,
                         sa.Listener(4, ipaddress.ip_address("127.0.0.1"), False))

    @unittest.skipUnless(_has_ipv6(), "no IPv6 on this host")
    def test_every_ipv6_unspecified_spelling_is_dual_stack(self):
        for bind in ("::", "::0", "0::0"):
            server = self.serve(bind)
            self.assertEqual(server.listener,
                             sa.Listener(6, ipaddress.ip_address("::"), True), bind)
            self.assertEqual(server.socket.getsockopt(socket.IPPROTO_IPV6,
                                                      socket.IPV6_V6ONLY), 0, bind)
            server.server_close()


class FakeAccounts:
    def __init__(self):
        self.calls = []

    def create(self, *a):
        self.calls.append(("create",) + a)

    def change_groups(self, *a):
        self.calls.append(("groups",) + a)

    def reset_password(self, *a):
        self.calls.append(("password",) + a)

    def set_locked(self, *a):
        self.calls.append(("lock",) + a)
        return self.lock_result

    lock_result = None

    def delete(self, *a):
        self.calls.append(("delete",) + a)


class UsersRouteTests(unittest.TestCase):
    def test_users_route_matches_actions(self):
        for action in ("groups", "password", "lock", "delete"):
            self.assertEqual(sa.users_action("/api/users/alice/" + action), ("alice", action))
        self.assertEqual(sa.users_action("/api/users/_svc-1/lock"), ("_svc-1", "lock"))
        for bad in ("/api/users/Alice/lock", "/api/users/alice/other", "/api/users/alice/",
                    "/api/users//lock", "/api/users/alice", "/api/users/alice/lock/x",
                    "/api/users/1abc/lock", "/api/users/" + "a" * 33 + "/lock",
                    "/api/users/alice/lock\n"):
            self.assertIsNone(sa.users_action(bad), bad)

    def test_users_paths_belong_to_the_users_feature(self):
        for path in ("/api/users", "/api/users/alice/lock", "/api/users/x"):
            self.assertEqual(sa.feature_for(path), "users")
        self.assertEqual(sa.feature_for("/api/stats"), "dashboard")
        self.assertIsNone(sa.feature_for("/api/system"))
        self.assertIsNone(sa.feature_for("/api/usersx"))

    def test_files_paths_and_the_editor(self):
        for path in ("/api/files", "/api/files/download", "/api/files/upload"):
            self.assertEqual(sa.features_for(path), ("files",), path)
        self.assertEqual(sa.features_for("/api/files/text"), ("files", "editor"))
        self.assertEqual(sa.features_for("/api/filesx"), ())
        self.assertEqual(sa.features_for("/api/processes"), ("processes",))
        # Starting a command is as strong as the terminal: off when either is off.
        self.assertEqual(sa.features_for("/api/processes/start"), ("processes", "terminal"))
        self.assertEqual(sa.features_for("/api/system"), ())

    def test_password_needs_https_unless_loopback(self):
        self.assertTrue(sa.needs_https(https=False, client="192.168.1.5"))
        self.assertFalse(sa.needs_https(https=False, client="127.0.0.1"))
        self.assertFalse(sa.needs_https(https=False, client="::1"))
        self.assertFalse(sa.needs_https(https=False, client="::ffff:127.0.0.1"))
        self.assertFalse(sa.needs_https(https=True, client="192.168.1.5"))
        self.assertTrue(sa.needs_https(https=False, client="not an address"))

    def test_make_accounts_picks_backend_by_platform(self):
        self.assertIsInstance(sa.make_accounts("darwin").backend, sa.MacBackend)
        self.assertIsInstance(sa.make_accounts("linux").backend, sa.LinuxBackend)
        self.assertNotIsInstance(sa.make_accounts("linux").backend, sa.MacBackend)
        self.assertIsNone(sa.make_accounts("win32"))

    def test_make_accounts_passes_the_state_dir_to_linux(self):
        from pathlib import Path
        acc = sa.make_accounts("linux", state_dir=Path("/tmp/sa-state-x"))
        self.assertEqual(acc.backend.state_dir, Path("/tmp/sa-state-x"))

    def test_lock_with_open_sessions_left_warns_and_logs_the_lock(self):
        lines, acc = [], FakeAccounts()
        acc.lock_result = {"sessions_ended": False}
        warning = sa.apply_users_change(acc, "bob", "lock",
                                        {"locked": True, "end_sessions": True},
                                        lines.append, "192.168.1.20")
        self.assertEqual(warning, "bob is locked, but their open sessions couldn't be ended.")
        self.assertEqual(lines, ["User bob locked (from 192.168.1.20)"])
        acc.lock_result = {"sessions_ended": True}
        self.assertIsNone(sa.apply_users_change(
            acc, "bob", "lock", {"locked": True, "end_sessions": True}, lines.append))
        acc.lock_result = {"sessions_ended": False}
        self.assertIsNone(sa.apply_users_change(acc, "bob", "lock", {"locked": True},
                                                lines.append))
        self.assertIsNone(sa.apply_users_change(acc, "bob", "delete", {}, lines.append))

    def test_unlock_warning_is_passed_on_and_logs_the_unlock(self):
        lines, acc = [], FakeAccounts()
        w = "bob's earlier end date (2024-01-01) has passed, so the account now has no end date."
        acc.lock_result = {"sessions_ended": False, "warning": w}
        self.assertEqual(sa.apply_users_change(acc, "bob", "lock", {"locked": False},
                                               lines.append, "192.168.1.20"), w)
        self.assertEqual(lines, ["User bob unlocked (from 192.168.1.20)"])

    def test_change_logs_one_console_line_without_password(self):
        lines, acc = [], FakeAccounts()
        secret = "hunter2-Secret"
        ip = "192.168.1.20"

        def run(name, action, body):
            sa.apply_users_change(acc, name, action, body, lines.append, ip)
        run(None, "create", {"name": "alice", "full_name": "Alice A",
                             "password": secret, "groups": ["sudo"]})
        run("alice", "password", {"password": secret})
        run("alice", "lock", {"locked": True})
        run("alice", "lock", {"locked": False})
        run("alice", "groups", {"add": ["a"], "remove": []})
        run("alice", "delete", {"keep_home": True})
        self.assertEqual(lines, [
            "User alice created (from 192.168.1.20)",
            "User alice password reset (from 192.168.1.20)",
            "User alice locked (from 192.168.1.20)",
            "User alice unlocked (from 192.168.1.20)",
            "User alice groups changed (from 192.168.1.20)",
            "User alice deleted (from 192.168.1.20)"])
        self.assertNotIn(secret, " ".join(lines))
        self.assertEqual(acc.calls[0], ("create", "alice", "Alice A", secret, ["sudo"]))
        self.assertEqual(acc.calls[2], ("lock", "alice", True, False))
        self.assertEqual(acc.calls[5], ("delete", "alice", True))

    def test_delete_without_keep_home_keeps_the_home_folder(self):
        acc = FakeAccounts()
        sa.apply_users_change(acc, "alice", "delete", {}, [].append)
        self.assertEqual(acc.calls, [("delete", "alice", True)])

    def test_failed_change_logs_nothing(self):
        class Refuse(FakeAccounts):
            def delete(self, *a):
                raise sa.AccountError(409, "last_admin", "no")
        lines = []
        with self.assertRaises(sa.AccountError):
            sa.apply_users_change(Refuse(), "alice", "delete", {}, lines.append)
        self.assertEqual(lines, [])

    def test_body_types_are_checked(self):
        acc, lines = FakeAccounts(), []
        bad = [
            ("create", None, "x"), ("create", None, []),
            ("create", None, {"name": 1, "password": "p"}),
            ("create", None, {"name": "a", "password": 5}),
            ("create", None, {"name": "a", "password": "p", "full_name": 3}),
            ("create", None, {"name": "a", "password": "p", "groups": "sudo"}),
            ("create", None, {"name": "a", "password": "p", "groups": [1]}),
            ("create", None, {"name": "a", "password": "\ud800"}),
            ("create", None, {"name": "a", "password": "p", "groups": ["\ud800"]}),
            ("password", "a", {}), ("password", "a", {"password": None}),
            ("groups", "a", {"add": "x"}), ("groups", "a", {"remove": [None]}),
            ("lock", "a", {}), ("lock", "a", {"locked": 1}),
            ("lock", "a", {"locked": True, "end_sessions": "yes"}),
            ("delete", "a", {"keep_home": 1}), ("delete", "a", {"keep_home": "true"}),
        ]
        for kind, name, body in bad:
            with self.assertRaises(sa.AccountError) as cm:
                sa.apply_users_change(acc, name, kind, body, lines.append)
            self.assertEqual((cm.exception.status, cm.exception.code), (400, "bad_request"),
                             (kind, body))
        self.assertEqual((acc.calls, lines), ([], []))


if __name__ == "__main__":
    unittest.main()


def _settings(bind):
    return sa.load_settings({
        "PASSWORD": "x", "PORT": 8443, "BIND": bind, "HTTPS": True, "FILE_ROOT": "~",
        "IDLE_TIMEOUT_MINUTES": 1, "ALLOWED_NETWORKS": ["private"], "SHELL": "",
        "FEATURES": {}, "STATE_DIR": "~/.sa",
    })


class WildcardSpellingTests(unittest.TestCase):
    IPS = ["192.168.0.5", "fd00::5", "fe80::1"]

    def listener(self, address, dual=False, family=None):
        addr = sa.normalize_ip(address)
        return sa.Listener(family or addr.version, addr, dual)

    def test_console_lists_real_addresses_for_every_ipv6_wildcard_spelling(self):
        for bind in ("::", "::0", "0::0"):
            self.assertEqual(sa._listen_addresses(self.listener(bind, dual=True), self.IPS),
                             ["192.168.0.5", "fd00::5"], bind)

    def test_console_ipv4_wildcard_lists_ipv4_only(self):
        self.assertEqual(sa._listen_addresses(self.listener("0.0.0.0"), self.IPS),
                         ["192.168.0.5"])
        self.assertEqual(sa._listen_addresses(self.listener("0.0.0.0"), []), ["127.0.0.1"])

    def test_console_ipv6_only_wildcard_lists_ipv6_only(self):
        self.assertEqual(sa._listen_addresses(self.listener("::"), self.IPS), ["fd00::5"])
        self.assertEqual(sa._listen_addresses(self.listener("::"), []), ["::1"])

    def test_console_specific_address_is_the_bound_one(self):
        self.assertEqual(sa._listen_addresses(self.listener("::ffff:10.0.0.5", family=6),
                                              self.IPS), ["10.0.0.5"])

    def test_names_skip_every_wildcard_spelling(self):
        for bind in ("::", "::0", "0::0", "0.0.0.0", ""):
            _, addresses = sa._server_names(_settings(bind), "host", ["192.168.0.5"])
            self.assertEqual(addresses, ["127.0.0.1", "::1", "192.168.0.5"], bind)
        _, addresses = sa._server_names(_settings("10.0.0.5"), "host", ["192.168.0.5"])
        self.assertEqual(addresses[-1], "10.0.0.5")


class ExtraHostsServerTests(unittest.TestCase):
    def settings(self, extra):
        return sa.load_settings({
            "PASSWORD": "x", "PORT": 8443, "BIND": "0.0.0.0", "HTTPS": True, "FILE_ROOT": "~",
            "IDLE_TIMEOUT_MINUTES": 1, "ALLOWED_NETWORKS": ["private"], "SHELL": "",
            "FEATURES": {}, "STATE_DIR": "~/.sa", "EXTRA_HOSTS": extra,
        })

    def test_names_and_addresses_join_the_server_names(self):
        names, addresses = sa._server_names(
            self.settings(["server.home.arpa", "10.8.0.1", "fd00::5"]), "host", ["192.168.0.5"])
        self.assertIn("server.home.arpa", names)
        self.assertIn("10.8.0.1", addresses)
        self.assertIn("fd00::5", addresses)
        self.assertNotIn("10.8.0.1", names)

    def test_allow_list_admits_them(self):
        names, addresses = sa._server_names(
            self.settings(["server.home.arpa", "fd00::5"]), "host", [])
        allowed = sa.allowed_hosts(names, addresses)
        self.assertIn("server.home.arpa", allowed)
        self.assertIn("[fd00::5]", allowed)

    def test_certificate_inputs_include_them(self):
        names, addresses = sa._certificate_inputs(self.settings(["server.home.arpa"]), "host")
        self.assertIn("server.home.arpa", names)

    def test_console_lists_extra_names(self):
        self.assertEqual(sa._extra_urls(self.settings(["server.home.arpa", "fd00::5"]), "https"),
                         ["https://server.home.arpa:8443", "https://[fd00::5]:8443"])
