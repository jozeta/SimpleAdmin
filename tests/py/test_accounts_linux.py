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

    def test_shadow_locked_is_account_expired(self):
        locked = sa.parse_shadow_locked(fixture("getent_shadow.txt"), today=20000)
        self.assertTrue(locked["alice"])          # expire 1: what SimpleAdmin's lock sets
        self.assertFalse(locked["bob"])           # expires in the future
        self.assertFalse(locked["carol"])         # "!" hash, key-only login: not locked
        self.assertFalse(locked["root"])          # "*" hash, no expiry
        self.assertIsNone(locked["svc"])          # unparsable expiry: unknown for svc only
        self.assertNotIn("nobody", locked)
        self.assertTrue(sa.parse_shadow_locked("x:*:1:0:99999:7::20000:", today=20000)["x"])
        self.assertIsNone(sa.parse_shadow_locked("x:*:1", today=20000)["x"])
        self.assertEqual(sa.parse_shadow_locked("", today=20000), {})

    def test_password_lock_is_undoable_only_over_a_real_hash(self):
        self.assertTrue(sa.password_lock_undoable("!$6$salt$hash"))
        for h in ("!", "*", "!!", "!*", "", "$6$salt$hash", "!!$6$salt$hash", None):
            self.assertFalse(sa.password_lock_undoable(h), h)


def listing_runner(shadow=None, shadow_rc=0, passwd="getent_passwd.txt",
                   group="getent_group.txt"):
    def getent(argv, input):
        if argv[1] == "shadow":
            if shadow_rc:
                return (shadow_rc, "", "")
            return (0, shadow if shadow is not None else fixture("getent_shadow.txt"), "")
        return (0, passwd if "\n" in passwd else fixture(passwd), "") if argv[1] == "passwd" \
            else (0, group if "\n" in group else fixture(group), "")
    return FakeRunner({"getent": getent})


def rooted(runner):
    b = backend(runner)
    b.euid = lambda: 0
    b.today = lambda: 20000
    b.read_login_defs = lambda: fixture("login_defs.txt")
    return b


KEY_ONLY_PASSWD = ("root:x:0:0:root:/root:/bin/bash\n"
                   "ubuntu:x:1000:1000:Ubuntu:/home/ubuntu:/bin/bash\n"
                   "dev:x:1001:1001:Dev:/home/dev:/bin/bash\n")
KEY_ONLY_GROUP = "root:x:0:\nsudo:x:27:ubuntu\nubuntu:x:1000:\ndev:x:1001:\n"


class KeyOnlyAdminTests(unittest.TestCase):
    """An SSH-key-only admin (hash "!" or "*", no expiry) is an enabled administrator."""

    def service(self, hash_, expire=""):
        shadow = ("root:*:19800:0:99999:7:::\n"
                  f"ubuntu:{hash_}:19800:0:99999:7::{expire}:\n"
                  "dev:$6$fakesalt$fakehash:19800:0:99999:7:::\n")
        r = listing_runner(shadow=shadow, passwd=KEY_ONLY_PASSWD, group=KEY_ONLY_GROUP)
        return r, sa.Accounts(rooted(r), platform="linux", current={"someone"})

    def test_last_key_only_admin_is_protected(self):
        for hash_ in ("!", "*"):
            r, acc = self.service(hash_)
            ubuntu = next(u for u in acc.snapshot()["users"] if u["name"] == "ubuntu")
            self.assertIs(ubuntu["locked"], False)
            self.assertTrue(ubuntu["admin"])
            for method, args in ((acc.set_locked, ("ubuntu", True, False)),
                                 (acc.delete, ("ubuntu", True)),
                                 (acc.change_groups, ("ubuntu", [], ["sudo"]))):
                with self.assertRaises(sa.AccountError) as cm:
                    method(*args)
                self.assertEqual((cm.exception.status, cm.exception.code), (409, "last_admin"))
            tools = {a[0].rsplit("/", 1)[-1] for a in r.argvs()}
            self.assertEqual(tools, {"getent"}, hash_)

    def test_expired_admin_lists_locked_and_does_not_count(self):
        r, acc = self.service("!$6$fakesalt$fakehash", expire="1")
        ubuntu = next(u for u in acc.snapshot()["users"] if u["name"] == "ubuntu")
        self.assertIs(ubuntu["locked"], True)
        acc.delete("ubuntu", True)  # no enabled admin to protect
        self.assertIn(["/usr/sbin/userdel", "ubuntu"], r.argvs())


class UnlockTests(unittest.TestCase):
    def unlock(self, hash_, shadow_rc=0):
        r = listing_runner(shadow=f"alice:{hash_}:19800:0:99999:7::1:\n", shadow_rc=shadow_rc)
        rooted(r).unlock("alice")
        return [a for a in r.argvs() if a[0].endswith("/usermod")]

    def test_unlock_key_only_only_clears_expiry(self):
        for hash_ in ("!", "*", "!!", "!*"):
            self.assertEqual(self.unlock(hash_), [["/usr/sbin/usermod", "-e", "", "alice"]],
                             hash_)

    def test_unlock_undoes_password_lock_over_real_hash(self):
        self.assertEqual(self.unlock("!$6$fakesalt$fakehash"),
                         [["/usr/sbin/usermod", "-U", "-e", "", "alice"]])

    def test_unlock_unlocked_hash_only_clears_expiry(self):
        self.assertEqual(self.unlock("$6$fakesalt$fakehash"),
                         [["/usr/sbin/usermod", "-e", "", "alice"]])

    def test_unlock_without_readable_shadow_only_clears_expiry(self):
        self.assertEqual(self.unlock("!$6$x$y", shadow_rc=2),
                         [["/usr/sbin/usermod", "-e", "", "alice"]])

    def test_unlock_failure_message_has_no_hash(self):
        r = listing_runner(shadow="alice:!$6$fakesalt$fakehash:19800:0:99999:7::1:\n")
        r.replies["usermod"] = (1, "", "usermod: no")
        with self.assertRaises(sa.AccountError) as cm:
            rooted(r).unlock("alice")
        self.assertNotIn("fakehash", cm.exception.message)


class ListTests(unittest.TestCase):
    def make(self, runner):
        return rooted(runner)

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
        self.assertNotIn(["/usr/sbin/getent", "shadow"], r.argvs())

    def test_one_shadow_read_and_no_passwd_s(self):
        r = listing_runner()
        self.make(r).list_users()
        self.assertEqual(r.argvs().count(["/usr/sbin/getent", "shadow"]), 1)
        self.assertFalse(any(a[0].endswith("/passwd") for a in r.argvs()))

    def test_shadow_read_failure_gives_none_for_everyone(self):
        def oserror_on_shadow(argv, i):
            if argv[1] == "shadow":
                raise OSError("gone")
            return listing_runner().replies["getent"](argv, i)
        for r in (listing_runner(shadow_rc=2), FakeRunner({"getent": oserror_on_shadow})):
            users = self.make(r).list_users()
            self.assertTrue(all(u.locked is None for u in users))

    def test_key_only_and_unparsable_users(self):
        users = {u.name: u for u in self.make(listing_runner()).list_users()}
        self.assertIs(users["carol"].locked, False)   # "!" hash, keys only: offers Lock
        self.assertIs(users["root"].locked, False)
        self.assertIsNone(users["svc"].locked)
        self.assertIsNone(users["nobody"].locked)      # missing from shadow

    def test_no_hash_in_any_user_field(self):
        users = self.make(listing_runner()).list_users()
        text = repr([u.to_json() for u in users])
        self.assertNotIn("fakehash", text)
        self.assertNotIn("$6$", text)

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
        b.delete_user("alice", keep_home=False)
        b.delete_user("alice", keep_home=True)
        b.set_password("alice", "pw2")
        self.assertEqual(r.calls, [
            (["/usr/sbin/gpasswd", "-a", "alice", "docker"], None),
            (["/usr/sbin/gpasswd", "-d", "alice", "docker"], None),
            (["/usr/sbin/usermod", "-L", "-e", "1", "alice"], None),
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
