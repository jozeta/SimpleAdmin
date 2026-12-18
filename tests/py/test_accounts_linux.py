import subprocess
import unittest
from pathlib import Path

from tests.helpers import load_built_python

sa = load_built_python()
FIX = Path(__file__).parent / "fixtures"


def fixture(name):
    return (FIX / name).read_text()


class FakeRunner:
    """Records every call and answers from a queue or a function; never runs anything."""

    def __init__(self, replies=None):
        self.calls = []
        self.replies = replies or {}

    def __call__(self, argv, input=None, timeout=30):
        self.calls.append((list(argv), input))
        reply = self.replies.get(argv[0].rsplit("/", 1)[-1], (0, "", ""))
        if isinstance(reply, BaseException):
            raise reply
        if callable(reply):
            return reply(argv, input)
        return reply

    def argvs(self):
        return [c[0] for c in self.calls]


def find(name):
    return "/usr/sbin/" + name


def backend(runner, finder=find):
    return sa.LinuxBackend(runner=runner, find=finder)


class ParserTests(unittest.TestCase):
    def test_uid_min(self):
        self.assertEqual(sa.read_uid_min(fixture("login_defs.txt")), 1000)
        self.assertEqual(sa.read_uid_min("UID_MIN 500\n"), 500)
        self.assertEqual(sa.read_uid_min(""), 1000)
        self.assertEqual(sa.read_uid_min("UID_MIN junk\n"), 1000)

    def test_passwd(self):
        users = {u.name: u for u in sa.parse_getent_passwd(fixture("getent_passwd.txt"), 1000)}
        self.assertEqual(users["alice"].full_name, "Alice Andersson")
        self.assertEqual(users["alice"].id, 1000)
        self.assertFalse(users["alice"].system)
        self.assertTrue(users["root"].system)
        self.assertTrue(users["daemon"].system)
        self.assertTrue(users["svc"].system)       # nologin shell
        self.assertTrue(users["nobody"].system)
        self.assertFalse(users["bob"].system)
        self.assertIsNone(users["alice"].locked)

    def test_group(self):
        groups = {g.name: g for g in sa.parse_getent_group(fixture("getent_group.txt"))}
        self.assertEqual(groups["users"].members, ["alice", "bob"])
        self.assertTrue(groups["sudo"].admin)
        self.assertFalse(groups["users"].admin)
        self.assertTrue(groups["root"].system)
        self.assertFalse(groups["alice"].system)
        self.assertEqual(groups["alice"].members, [])

    def test_passwd_status(self):
        self.assertTrue(sa.parse_passwd_status(fixture("passwd_S.txt")))
        self.assertTrue(sa.parse_passwd_status("bob LK 2026-01-01"))
        self.assertFalse(sa.parse_passwd_status("bob P 2026-01-01 0 99999 7 -1"))
        self.assertFalse(sa.parse_passwd_status("bob NP 2026-01-01"))
        self.assertIsNone(sa.parse_passwd_status(""))
        self.assertIsNone(sa.parse_passwd_status("passwd: Permission denied"))


def listing_runner(status_rc=0):
    def passwd(argv, input):
        if status_rc:
            return (status_rc, "", "passwd: Permission denied")
        state = "L" if argv[-1] == "alice" else "P"
        return (0, f"{argv[-1]} {state} 2026-12-01 0 99999 7 -1\n", "")

    def getent(argv, input):
        return (0, fixture("getent_passwd.txt" if argv[1] == "passwd" else "getent_group.txt"), "")
    return FakeRunner({"passwd": passwd, "getent": getent})


class ListTests(unittest.TestCase):
    def setUp(self):
        self.read_defs = lambda: fixture("login_defs.txt")

    def make(self, runner):
        b = backend(runner)
        b.euid = lambda: 0
        b.read_login_defs = self.read_defs
        return b

    def test_list_users(self):
        users = {u.name: u for u in self.make(listing_runner()).list_users()}
        self.assertTrue(users["alice"].locked)
        self.assertFalse(users["bob"].locked)
        self.assertEqual(sorted(users["alice"].groups), ["alice", "sudo", "users"])
        self.assertTrue(users["alice"].admin)
        self.assertFalse(users["bob"].admin)

    def test_primary_group_admin_counts(self):
        # carol's passwd GID is 27 (sudo) but she is not listed in /etc/group.
        b = self.make(listing_runner())
        users = {u.name: u for u in b.list_users()}
        groups = {g.name: g for g in b.list_groups()}
        self.assertTrue(users["carol"].admin)
        self.assertIn("sudo", users["carol"].groups)
        self.assertEqual(groups["sudo"].members, ["alice"])
        self.assertEqual(groups["sudo"].primary, ["carol"])
        # a user's private group lists them as primary, not as a member
        self.assertEqual(groups["bob"].members, ["bob"])
        self.assertEqual(groups["bob"].primary, ["bob"])

    def test_locked_unknown_when_not_root(self):
        r = listing_runner()
        b = self.make(r)
        b.euid = lambda: 1000
        users = b.list_users()
        self.assertTrue(all(u.locked is None for u in users))
        self.assertFalse(any(a.endswith("/passwd") for a in (c[0][0] for c in r.calls)))

    def test_one_failing_status_does_not_hide_later_locked_user(self):
        def passwd(argv, input):
            if argv[-1] == "root":
                return (1, "", "passwd: user unknown")
            state = "L" if argv[-1] == "alice" else "P"
            return (0, f"{argv[-1]} {state} 2026-12-01 0 99999 7 -1\n", "")
        r = listing_runner()
        r.replies["passwd"] = passwd
        users = {u.name: u for u in self.make(r).list_users()}
        self.assertIsNone(users["root"].locked)
        self.assertTrue(users["alice"].locked)
        self.assertFalse(users["bob"].locked)

    def test_getent_failure_is_system_refused(self):
        r = FakeRunner({"getent": (2, "", "boom")})
        with self.assertRaises(sa.AccountError) as cm:
            self.make(r).list_users()
        self.assertEqual((cm.exception.status, cm.exception.code), (502, "system_refused"))


class ActionTests(unittest.TestCase):
    def test_create_user_argv(self):
        r = FakeRunner()
        backend(r).create_user("alice", "Alice A", "pw1")
        self.assertEqual(r.calls, [
            (["/usr/sbin/useradd", "-m", "-c", "Alice A", "alice"], None),
            (["/usr/sbin/chpasswd"], "alice:pw1\n"),
        ])

    def test_group_lock_delete_argv(self):
        r = FakeRunner()
        b = backend(r)
        b.add_to_group("alice", "docker")
        b.remove_from_group("alice", "docker")
        b.lock("alice")
        b.unlock("alice")
        b.delete_user("alice", keep_home=False)
        b.delete_user("alice", keep_home=True)
        b.set_password("alice", "pw2")
        self.assertEqual(r.calls, [
            (["/usr/sbin/gpasswd", "-a", "alice", "docker"], None),
            (["/usr/sbin/gpasswd", "-d", "alice", "docker"], None),
            (["/usr/sbin/usermod", "-L", "-e", "1", "alice"], None),
            (["/usr/sbin/usermod", "-U", "-e", "", "alice"], None),
            (["/usr/sbin/userdel", "-r", "alice"], None),
            (["/usr/sbin/userdel", "alice"], None),
            (["/usr/sbin/chpasswd"], "alice:pw2\n"),
        ])

    def test_flags(self):
        b = backend(FakeRunner())
        self.assertFalse(b.filevault_on())
        self.assertFalse(b.has_secure_token("alice"))

    def test_password_never_in_argv(self):
        r = FakeRunner()
        b = backend(r)
        pw = "Zx9-secret-pw"
        b.create_user("alice", "Alice", pw)
        b.set_password("alice", pw)
        b.lock("alice")
        b.unlock("alice")
        b.end_sessions("alice")
        for argv in r.argvs():
            self.assertFalse(any(pw in a for a in argv), argv)

    def test_create_cleans_up_when_chpasswd_fails(self):
        r = FakeRunner({"chpasswd": (1, "", "chpasswd: bad")})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r).create_user("alice", "Alice", "pw")
        self.assertEqual((cm.exception.status, cm.exception.code), (502, "system_refused"))
        self.assertIn("chpasswd", cm.exception.message)
        self.assertEqual(r.argvs()[-1], ["/usr/sbin/userdel", "-r", "alice"])

    def test_cleanup_failure_does_not_mask_original(self):
        r = FakeRunner({"chpasswd": (1, "", "chpasswd: bad"), "userdel": (1, "", "userdel: nope")})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r).create_user("alice", "Alice", "pw")
        self.assertIn("chpasswd", cm.exception.message)
        self.assertNotIn("userdel", cm.exception.message)

    def test_failed_useradd_never_calls_userdel(self):
        r = FakeRunner({"useradd": (9, "", "useradd: user 'alice' already exists")})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r).create_user("alice", "Alice", "pw")
        self.assertEqual(cm.exception.code, "system_refused")
        self.assertEqual(len(r.calls), 1)

    def test_missing_tool_is_system_refused(self):
        r = FakeRunner()
        with self.assertRaises(sa.AccountError) as cm:
            backend(r, finder=lambda n: None).lock("alice")
        self.assertEqual((cm.exception.status, cm.exception.code), (502, "system_refused"))
        self.assertIn("usermod", cm.exception.message)
        self.assertEqual(r.calls, [])

    def test_timeout_and_oserror_are_system_refused(self):
        for exc in (subprocess.TimeoutExpired("usermod", 30), OSError("gone")):
            with self.assertRaises(sa.AccountError) as cm:
                backend(FakeRunner({"usermod": exc})).lock("alice")
            self.assertEqual((cm.exception.status, cm.exception.code), (502, "system_refused"))

    def test_tool_failure_message_has_no_password(self):
        pw = "Zx9-secret-pw"
        r = FakeRunner({"chpasswd": (1, "", f"chpasswd: line alice:{pw} bad")})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r).set_password("alice", pw)
        self.assertNotIn(pw, cm.exception.message)
        self.assertNotIn(pw, str(cm.exception))


class EndSessionsTests(unittest.TestCase):
    def test_loginctl(self):
        r = FakeRunner()
        backend(r).end_sessions("alice")
        self.assertEqual(r.argvs(), [["/usr/sbin/loginctl", "terminate-user", "alice"]])

    def test_falls_back_to_pkill_when_loginctl_fails(self):
        r = FakeRunner({"loginctl": (1, "", "no")})
        backend(r).end_sessions("alice")
        self.assertEqual(r.argvs()[-1], ["/usr/sbin/pkill", "-KILL", "-u", "alice"])

    def test_falls_back_to_pkill_when_loginctl_missing(self):
        r = FakeRunner()
        backend(r, finder=lambda n: None if n == "loginctl" else find(n)).end_sessions("alice")
        self.assertEqual(r.argvs(), [["/usr/sbin/pkill", "-KILL", "-u", "alice"]])

    def test_end_sessions_with_none_is_ok(self):
        r = FakeRunner({"loginctl": (1, "", ""), "pkill": (1, "", "")})
        backend(r).end_sessions("alice")

    def test_pkill_real_failure(self):
        r = FakeRunner({"loginctl": (1, "", ""), "pkill": (2, "", "bad")})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r).end_sessions("alice")
        self.assertEqual(cm.exception.code, "system_refused")


class CleanTests(unittest.TestCase):
    def test_secret_ending_in_space_is_fully_removed(self):
        pw = "pass word "
        r = FakeRunner({"chpasswd": (1, "", f"bad entry alice:{pw}")})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r).set_password("alice", pw)
        self.assertNotIn("pass word", cm.exception.message)
        self.assertNotIn("word", cm.exception.message)
        self.assertTrue(cm.exception.message.endswith("alice:***"))


class RunnerTests(unittest.TestCase):
    def test_utf8_with_replace(self):
        from unittest import mock
        with mock.patch.object(sa.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = ""
            run.return_value.stderr = ""
            sa.Runner()(["/bin/true"])
        kw = run.call_args.kwargs
        self.assertEqual(kw["encoding"], "utf-8")
        self.assertEqual(kw["errors"], "replace")
        self.assertNotIn("text", kw)
        self.assertFalse(kw["shell"])


class FindToolTests(unittest.TestCase):
    def test_absolute_or_none(self):
        self.assertIsNone(sa.find_tool("definitely-not-a-tool-xyz"))
        p = sa.find_tool("sh")
        self.assertTrue(p is None or p.startswith("/"))


if __name__ == "__main__":
    unittest.main()
