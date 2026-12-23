import datetime
import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.helpers import load_built_python
from tests.py.fake_procs import FakeProcs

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


def temp_state_dir():
    """A fresh state folder for one backend, removed when the test run ends."""
    d = tempfile.mkdtemp(prefix="sa-state-")
    unittest.addModuleCleanup(shutil.rmtree, d, True)
    return Path(d) / "state"  # not made yet: the backend makes it on first write


def backend(runner, finder=find, state_dir=None, homes=()):
    b = sa.LinuxBackend(runner=runner, find=finder,
                        state_dir=state_dir if state_dir is not None else temp_state_dir())
    b.lexists = lambda path: path in homes  # never look at the real file system
    return b


def create_runner(base="HOME=/home", passwd_home="/home/alice", chpasswd=(0, "", ""),
                  defaults_rc=0):
    """useradd -D answers `base`; getent passwd alice gives `passwd_home`."""
    def useradd(argv, _input):
        if argv[1:] == ["-D"]:
            return (defaults_rc, f"GROUP=100\n{base}\nINACTIVE=-1\nSHELL=/bin/sh\n", "")
        return (0, "", "")

    def getent(argv, _input):
        if argv[1:] == ["passwd", "alice"]:
            return (0, f"alice:x:1001:1001:Alice:{passwd_home}:/bin/bash\n", "")
        return (2, "", "")
    return FakeRunner({"useradd": useradd, "getent": getent, "chpasswd": chpasswd})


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

    def test_line_separators_in_a_field_do_not_hide_an_account(self):
        # chfn lets a user put U+2028 (or U+0085, U+2029) in their GECOS: only \n ends a row
        for sep in ("\u2028", "\u2029", "\x85", "\x1c", "\x0b", "\x0c"):
            text = ("root:x:0:0:root:/root:/bin/bash\n"
                    "mallory:x:1002:1002:a" + sep + "b,room:/home/mallory:/bin/bash\n")
            users = {u.name: u for u in sa.parse_getent_passwd(text, 1000)}
            self.assertIn("mallory", users, repr(sep))
            self.assertEqual(users["mallory"].full_name, "a" + sep + "b")
            self.assertEqual(sa.parse_passwd_gids(text)["mallory"], 1002)
            groups = {g.name: g for g in sa.parse_getent_group(
                "staff" + sep + "x:x:50:mallory\nusers:x:100:a" + sep + "b,mallory\n")}
            self.assertEqual(groups["users"].members, ["a" + sep + "b", "mallory"])
            shadow = sa.parse_shadow_locked("mallory" + sep + "x:*:1:0:99999:7::1:\n", 20000)
            self.assertEqual(list(shadow), ["mallory" + sep + "x"])

    def test_a_carriage_return_in_a_field_does_not_hide_an_account(self):
        # the real Runner: text-mode pipes would turn the \r into a line break before parsing
        code, out, _err = sa.Runner()(
            ["/usr/bin/printf", "mallory:x:1002:1002:a\\rb:/home/mallory:/bin/bash\\n"])
        self.assertEqual((code, out), (0, "mallory:x:1002:1002:a\rb:/home/mallory:/bin/bash\n"))
        users = {u.name: u for u in sa.parse_getent_passwd(out, 1000)}
        self.assertEqual(users["mallory"].full_name, "a\rb")

    def test_negative_expiry_means_never(self):
        locked = sa.parse_shadow_locked(fixture("getent_shadow.txt"), today=20000)
        self.assertIs(locked["dan"], False)       # expire -1: never, per glibc and pam_unix
        self.assertIs(sa.parse_shadow_locked("x:*:1:0:99999:7::-5:", today=20000)["x"], False)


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


def rooted(runner, state_dir=None):
    b = backend(runner, state_dir=state_dir)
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


def day(iso):
    return (datetime.date.fromisoformat(iso) - datetime.date(1970, 1, 1)).days


class LockUnlockTests(unittest.TestCase):
    """Lock = account expiry only; the previous expiry is kept in the state folder."""

    def setUp(self):
        self.state = temp_state_dir()
        self.locks = self.state / "account-locks.json"

    def make(self, hash_="$6$fakesalt$fakehash", expire="", usermod=(0, "", "")):
        shadow = (f"alice:{hash_}:19800:0:99999:7::{expire}:\n"
                  "bob:$6$fakesalt$fakehash:19800:0:99999:7:::\n")
        r = listing_runner(shadow=shadow)
        r.replies["usermod"] = usermod
        return r, rooted(r, state_dir=self.state)

    @staticmethod
    def usermods(r):
        return [a for a in r.argvs() if a[0].endswith("/usermod")]

    def records(self):
        return json.loads(self.locks.read_text())

    def test_lock_records_previous_expiry_and_only_sets_expiry(self):
        r, b = self.make(expire=str(day("2027-06-01")))
        b.lock("alice")
        self.assertEqual(self.usermods(r), [["/usr/sbin/usermod", "-e", "1", "alice"]])
        self.assertEqual(self.records(), {"alice": str(day("2027-06-01"))})

    def test_lock_without_expiry_records_empty(self):
        r, b = self.make()
        b.lock("alice")
        self.assertEqual(self.records(), {"alice": ""})

    def test_unlock_restores_recorded_expiry(self):
        r, b = self.make(expire=str(day("2027-06-01")))
        b.lock("alice")
        b.unlock("alice")
        self.assertEqual(self.usermods(r)[-1],
                         ["/usr/sbin/usermod", "-e", "2027-06-01", "alice"])
        self.assertEqual(self.records(), {})

    def test_unlock_restores_no_expiry(self):
        r, b = self.make()
        b.lock("alice")
        b.unlock("alice")
        self.assertEqual(self.usermods(r)[-1], ["/usr/sbin/usermod", "-e", "", "alice"])

    def test_unlock_without_record_clears_expiry(self):
        r, b = self.make(expire="1")
        b.unlock("alice")
        self.assertEqual(self.usermods(r), [["/usr/sbin/usermod", "-e", "", "alice"]])

    def test_negative_previous_expiry_unlocks_to_none(self):
        r, b = self.make(expire="-1")
        b.lock("alice")
        b.unlock("alice")
        self.assertEqual(self.usermods(r)[-1], ["/usr/sbin/usermod", "-e", "", "alice"])

    def test_locking_twice_keeps_the_first_record(self):
        r, b = self.make(expire=str(day("2027-06-01")))
        b.lock("alice")
        r.replies["getent"] = listing_runner(
            shadow="alice:$6$fakesalt$fakehash:19800:0:99999:7::1:\n").replies["getent"]
        b.lock("alice")
        self.assertEqual(self.records(), {"alice": str(day("2027-06-01"))})
        self.assertEqual(len(self.usermods(r)), 1)  # the second lock changed nothing

    def test_lock_of_an_already_expired_account_is_a_no_op(self):
        # a contractor whose end date has passed: already locked, nothing to record
        r, b = self.make(expire="19000")
        b.lock("alice")
        self.assertEqual(self.usermods(r), [])
        self.assertFalse(self.locks.exists())

    def test_lock_records_an_exact_future_expiry(self):
        for expire in ("20001", "-1", "30000"):
            if self.locks.exists():
                self.locks.unlink()
            r, b = self.make(expire=expire)
            b.lock("alice")
            self.assertEqual(self.records(), {"alice": expire}, expire)
            self.assertEqual(self.usermods(r), [["/usr/sbin/usermod", "-e", "1", "alice"]])

    def test_lock_refuses_when_the_expiry_cant_be_read(self):
        msg = "Couldn't read alice's current account settings, so it wasn't locked."
        cases = [listing_runner(shadow_rc=2),                                   # unreadable
                 listing_runner(shadow="bob:$6$x$y:19800:0:99999:7:::\n")]     # no row
        for r in cases:
            b = rooted(r, state_dir=self.state)
            with self.assertRaises(sa.AccountError) as cm:
                b.lock("alice")
            self.assertEqual((cm.exception.status, cm.exception.code, cm.exception.message),
                             (502, "system_refused", msg))
            self.assertEqual(self.usermods(r), [])
            self.assertFalse(self.locks.exists())
        r = listing_runner()
        b = backend(r, state_dir=self.state)  # not root: shadow can't be read
        b.euid = lambda: 1000
        with self.assertRaises(sa.AccountError):
            b.lock("alice")
        self.assertEqual(self.usermods(r), [])

    def test_unlock_with_a_passed_end_date_clears_it_and_warns(self):
        r, b = self.make(expire="20005")
        b.lock("alice")
        b.today = lambda: 20010  # the end date passed while the account was locked
        warning = b.unlock("alice")
        self.assertEqual(self.usermods(r)[-1], ["/usr/sbin/usermod", "-e", "", "alice"])
        when = (datetime.date(1970, 1, 1) + datetime.timedelta(days=20005)).isoformat()
        self.assertEqual(warning, f"alice's earlier end date ({when}) has passed, so the "
                                  "account now has no end date.")
        self.assertEqual(self.records(), {})

    def test_unlock_with_a_future_end_date_restores_it_without_warning(self):
        r, b = self.make(expire="20005")
        b.lock("alice")
        self.assertIsNone(b.unlock("alice"))
        self.assertEqual(self.usermods(r)[-1], ["/usr/sbin/usermod", "-e", "2024-10-09", "alice"])

    def lingering(self, linger=True, **kw):
        r, b = self.make(**kw)
        r.replies["pgrep"] = (1, "", "")  # no programs left to end
        b.sleep = lambda s: None
        b.lexists = lambda path: linger and path == "/var/lib/systemd/linger/alice"
        return r, b

    @staticmethod
    def loginctls(r):
        return [a[1:] for a in r.argvs() if a[0].endswith("/loginctl")]

    def test_ending_sessions_records_lingering_and_unlock_turns_it_back_on(self):
        r, b = self.lingering()
        b.lock("alice")
        b.end_sessions("alice")
        self.assertIn(["disable-linger", "alice"], self.loginctls(r))
        self.assertEqual(self.records()["linger:alice"], "yes")
        self.assertIsNone(b.unlock("alice"))
        self.assertEqual(self.loginctls(r)[-1], ["enable-linger", "alice"])
        self.assertEqual(self.records(), {})

    def test_deleting_a_user_forgets_their_lock_records(self):
        # a new account with the same name must not get the old one's lingering or end date
        r, b = self.lingering(expire="20005")
        b.lock("alice")
        b.end_sessions("alice")
        self.assertEqual(set(self.records()), {"alice", "linger:alice"})
        b.delete_user("alice", keep_home=False)
        self.assertEqual(self.records(), {})
        b.lexists = lambda path: False
        b.lock("alice")
        b.unlock("alice")
        self.assertNotIn(["enable-linger", "alice"], self.loginctls(r))

    def test_a_delete_that_removed_the_account_but_failed_later_forgets_the_records(self):
        r, b = self.lingering(expire="20005")
        b.lock("alice")
        b.end_sessions("alice")
        r.replies["userdel"] = (12, "", "userdel: error removing directory /home/alice")
        r.replies["getent"] = (2, "", "")  # the account is gone
        with self.assertRaises(sa.AccountError):
            b.delete_user("alice", keep_home=False)
        self.assertEqual(self.records(), {})

    def test_a_delete_that_failed_keeps_the_records_of_an_account_still_there(self):
        r, b = self.lingering(expire="20005")
        b.lock("alice")
        r.replies["userdel"] = (8, "", "userdel: user alice is currently used by process 1")
        r.replies["getent"] = (0, "alice:x:1001:1001::/home/alice:/bin/bash\n", "")
        with self.assertRaises(sa.AccountError):
            b.delete_user("alice", keep_home=False)
        self.assertIn("alice", self.records())

    def test_a_user_who_didnt_linger_isnt_made_to(self):
        r, b = self.lingering(linger=False)
        b.lock("alice")
        b.end_sessions("alice")
        self.assertNotIn("linger:alice", self.records())
        b.unlock("alice")
        self.assertNotIn(["enable-linger", "alice"], self.loginctls(r))

    def test_lingering_that_cant_be_turned_back_on_is_a_warning(self):
        r, b = self.lingering()
        b.lock("alice")
        b.end_sessions("alice")
        r.replies["loginctl"] = (1, "", "Could not enable linger: access denied")
        warning = b.unlock("alice")
        self.assertIn("linger", warning)
        self.assertIn("unlocked", warning)
        self.assertEqual(self.usermods(r)[-1], ["/usr/sbin/usermod", "-e", "", "alice"])
        self.assertEqual(self.records(), {"linger:alice": "yes"})  # tried again next unlock

    def test_lingering_warning_joins_the_end_date_warning(self):
        r, b = self.lingering(expire="20005")
        b.lock("alice")
        b.end_sessions("alice")
        b.today = lambda: 20010
        r.replies["loginctl"] = (1, "", "no")
        warning = b.unlock("alice")
        self.assertIn("end date", warning)
        self.assertIn("linger", warning)

    def test_unlock_without_a_record_has_no_warning(self):
        r, b = self.make(expire="1")
        self.assertIsNone(b.unlock("alice"))

    def test_password_lock_hashes_are_never_touched(self):
        for hash_ in ("!$6$fakesalt$fakehash", "!", "*", "!!", "$6$fakesalt$fakehash"):
            r, b = self.make(hash_=hash_)
            b.lock("alice")
            b.unlock("alice")
            for argv in self.usermods(r):
                self.assertNotIn("-L", argv, hash_)
                self.assertNotIn("-U", argv, hash_)
                self.assertNotIn("-p", argv, hash_)

    def test_state_file_is_private_and_has_no_hash(self):
        r, b = self.make(hash_="!$6$fakesalt$fakehash", expire="30000")
        b.lock("alice")
        self.assertEqual(stat.S_IMODE(os.stat(self.locks).st_mode), 0o600)
        self.assertNotIn("fakehash", self.locks.read_text())
        self.assertEqual(stat.S_IMODE(os.stat(self.state).st_mode), 0o700)
        self.assertEqual(sorted(os.listdir(self.state)), ["account-locks.json"])  # no temp left

    def test_corrupt_or_odd_state_is_no_record(self):
        for text in ("{not json", "[1, 2]", '{"alice": 5}', '{"alice": "--help"}',
                     '{"alice": "2027-06-01"}'):
            self.state.mkdir(parents=True, exist_ok=True)
            self.locks.write_text(text)
            r, b = self.make(expire="1")
            b.unlock("alice")
            self.assertEqual(self.usermods(r), [["/usr/sbin/usermod", "-e", "", "alice"]], text)

    def test_corrupt_state_does_not_stop_a_lock(self):
        self.state.mkdir(parents=True)
        self.locks.write_text("{not json")
        r, b = self.make(expire="30000")
        b.lock("alice")
        self.assertEqual(self.records(), {"alice": "30000"})

    def test_failed_lock_keeps_no_record(self):
        r, b = self.make(expire="30000", usermod=(1, "", "usermod: no"))
        with self.assertRaises(sa.AccountError):
            b.lock("alice")
        self.assertFalse(self.locks.exists() and self.records())

    def test_failed_unlock_keeps_the_record(self):
        r, b = self.make(expire="30000")
        b.lock("alice")
        r.replies["usermod"] = (1, "", "usermod: no")
        with self.assertRaises(sa.AccountError):
            b.unlock("alice")
        self.assertEqual(self.records(), {"alice": "30000"})

    def test_unwritable_state_refuses_the_lock(self):
        blocker = self.state.parent / "file"
        blocker.write_text("x")
        r = listing_runner(shadow="alice:$6$x$y:19800:0:99999:7:::\n")
        b = rooted(r, state_dir=blocker / "state")  # a folder inside a file can't be made
        with self.assertRaises(sa.AccountError) as cm:
            b.lock("alice")
        self.assertEqual(cm.exception.code, "system_refused")
        self.assertEqual(self.usermods(r), [])

    def test_unlock_failure_message_has_no_hash(self):
        r, b = self.make(hash_="!$6$fakesalt$fakehash", expire="1",
                         usermod=(1, "", "usermod: no"))
        with self.assertRaises(sa.AccountError) as cm:
            b.unlock("alice")
        self.assertNotIn("fakehash", cm.exception.message)

    def test_default_state_dir_is_the_setting_default(self):
        b = sa.LinuxBackend(runner=FakeRunner(), find=find)
        self.assertEqual(b.state_dir, Path(sa.DEFAULT_STATE_DIR).expanduser())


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
        r = create_runner()
        self.assertTrue(backend(r).create_user("alice", "Alice A", "pw1"))  # made the home
        self.assertEqual(r.calls, [
            (["/usr/sbin/useradd", "-D"], None),
            (["/usr/sbin/useradd", "-m", "-c", "Alice A", "alice"], None),
            (["/usr/sbin/getent", "passwd", "alice"], None),
            (["/usr/sbin/chpasswd"], "alice:pw1\n"),
        ])

    def test_failed_create_removes_the_home_it_made(self):
        r = create_runner(chpasswd=(1, "", "chpasswd: bad"))
        with self.assertRaises(sa.AccountError):
            backend(r).create_user("alice", "Alice", "pw")
        self.assertEqual(r.argvs()[-1], ["/usr/sbin/userdel", "-r", "alice"])

    def test_failed_create_keeps_a_home_that_was_there(self):
        r = create_runner(chpasswd=(1, "", "chpasswd: bad"))
        b = backend(r, homes={"/home/alice"})
        with self.assertRaises(sa.AccountError):
            b.create_user("alice", "Alice", "pw")
        self.assertEqual(r.argvs()[-1], ["/usr/sbin/userdel", "alice"])

    def test_failed_create_keeps_the_home_when_unsure(self):
        unsure = [dict(defaults_rc=1),                       # useradd -D failed
                  dict(base="SHELL=/bin/sh"),                # no HOME= line
                  dict(base="HOME=relative"),                # not an absolute path
                  dict(passwd_home="/srv/alice")]            # the account's home is elsewhere
        for kw in unsure:
            r = create_runner(chpasswd=(1, "", "chpasswd: bad"), **kw)
            with self.assertRaises(sa.AccountError):
                backend(r).create_user("alice", "Alice", "pw")
            self.assertEqual(r.argvs()[-1], ["/usr/sbin/userdel", "alice"], kw)
        r = create_runner()
        self.assertFalse(backend(r, homes={"/home/alice"}).create_user("alice", "A", "pw"))

    def test_group_delete_argv(self):
        r = FakeRunner()
        b = backend(r)
        b.add_to_group("alice", "docker")
        b.remove_from_group("alice", "docker")
        b.delete_user("alice", keep_home=False)
        b.delete_user("alice", keep_home=True)
        b.set_password("alice", "pw2")
        self.assertEqual(r.calls, [
            (["/usr/sbin/gpasswd", "-a", "alice", "docker"], None),
            (["/usr/sbin/gpasswd", "-d", "alice", "docker"], None),
            (["/usr/sbin/userdel", "-r", "alice"], None),
            (["/usr/sbin/userdel", "alice"], None),
            (["/usr/sbin/chpasswd"], "alice:pw2\n"),
        ])

    def test_flags(self):
        b = backend(FakeRunner())
        self.assertFalse(b.filevault_on())
        self.assertFalse(b.has_secure_token("alice"))

    def test_password_never_in_argv(self):
        r = listing_runner(shadow="alice:$6$x$y:19800:0:99999:7:::\n")
        b = rooted(r)
        pw = "Zx9-secret-pw"
        b.create_user("alice", "Alice", pw)
        b.set_password("alice", pw)
        b.lock("alice")
        b.unlock("alice")
        r.replies["pgrep"] = (1, "", "")  # nothing left to end
        b.end_sessions("alice")
        for argv in r.argvs():
            self.assertFalse(any(pw in a for a in argv), argv)

    def test_create_cleans_up_when_chpasswd_fails(self):
        r = FakeRunner({"chpasswd": (1, "", "chpasswd: bad")})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r).create_user("alice", "Alice", "pw")
        self.assertEqual((cm.exception.status, cm.exception.code), (502, "system_refused"))
        self.assertIn("chpasswd", cm.exception.message)
        # no home this create made (useradd -D said nothing): keep it
        self.assertEqual(r.argvs()[-1], ["/usr/sbin/userdel", "alice"])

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
        self.assertFalse(any(a[0].endswith("/userdel") for a in r.argvs()))

    def test_missing_tool_is_system_refused(self):
        r = FakeRunner()
        with self.assertRaises(sa.AccountError) as cm:
            backend(r, finder=lambda n: None).unlock("alice")
        self.assertEqual((cm.exception.status, cm.exception.code), (502, "system_refused"))
        self.assertIn("usermod", cm.exception.message)
        self.assertEqual(r.calls, [])

    def test_timeout_and_oserror_are_system_refused(self):
        for exc in (subprocess.TimeoutExpired("usermod", 30), OSError("gone")):
            with self.assertRaises(sa.AccountError) as cm:
                backend(FakeRunner({"usermod": exc})).unlock("alice")
            self.assertEqual((cm.exception.status, cm.exception.code), (502, "system_refused"))

    def test_tool_failure_message_has_no_password(self):
        pw = "Zx9-secret-pw"
        r = FakeRunner({"chpasswd": (1, "", f"chpasswd: line alice:{pw} bad")})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r).set_password("alice", pw)
        self.assertNotIn(pw, cm.exception.message)
        self.assertNotIn(pw, str(cm.exception))


def procs_runner(procs, loginctl=None):
    """A runner whose loginctl, pgrep and pkill act on the pretend process table; `loginctl`
    instead answers terminate-user (disable-linger still reaches the table)."""
    def login(argv, _input):
        if loginctl is not None and argv[1] == "terminate-user":
            return loginctl
        return procs(argv, _input)
    return FakeRunner({"loginctl": login, "pgrep": procs, "pkill": procs})


def quiet(b):
    b.slept = []
    b.sleep = b.slept.append
    return b


class EndSessionsTests(unittest.TestCase):
    def test_loginctl_then_whatever_is_left(self):
        p = FakeProcs(["plain"])
        r = procs_runner(p, loginctl=(0, "", ""))
        quiet(backend(r)).end_sessions("alice")
        self.assertEqual(r.argvs()[1], ["/usr/sbin/loginctl", "terminate-user", "alice"])
        self.assertIn(["/usr/sbin/pkill", "-KILL", "-u", "alice"], r.argvs())
        self.assertEqual(p.kinds(), [])

    def test_lists_and_signals_as_argument_lists(self):
        p = FakeProcs(["plain"])
        r = procs_runner(p, loginctl=(1, "", "no"))
        quiet(backend(r)).end_sessions("alice")
        self.assertIn(["/usr/sbin/pgrep", "-u", "alice"], r.argvs())
        self.assertIn(["/usr/sbin/pkill", "-STOP", "-u", "alice"], r.argvs())

    def test_waits_for_loginctl_to_end_them_before_any_kill(self):
        # logind sends SIGTERM first, so programs can save their work: none is killed meanwhile
        p = FakeProcs(["term", "term"], term_calls=3)
        b = quiet(backend(procs_runner(p)))
        b.end_sessions("alice")
        self.assertEqual(p.kinds(), [])
        self.assertEqual(p.killed, [])
        self.assertNotIn("-KILL", p.signals())
        self.assertNotIn("-STOP", p.signals())
        self.assertTrue(b.slept)

    def test_the_wait_for_loginctl_is_bounded_then_the_rest_is_killed(self):
        p = FakeProcs(["term", "plain"], term_calls=10 ** 6)  # one ignores SIGTERM
        b = quiet(backend(procs_runner(p)))
        b.end_sessions("alice")
        self.assertEqual(p.kinds(), [])
        self.assertIn("plain", p.killed)
        self.assertLessEqual(sum(b.slept), b.END_GRACE_S + b.END_ROUNDS * b.END_PAUSE_S)

    def test_no_wait_when_loginctl_fails(self):
        p = FakeProcs(["term"], term_calls=10 ** 6)
        b = quiet(backend(procs_runner(p, loginctl=(1, "", "no"))))
        b.end_sessions("alice")
        self.assertEqual(p.killed, ["term"])
        self.assertEqual(p.calls[0][:2], ["loginctl", "disable-linger"])
        self.assertEqual(r_tools(p)[1], "pgrep")  # straight to the kill rounds

    def test_falls_back_to_pkill_when_loginctl_missing(self):
        p = FakeProcs(["plain"])
        b = quiet(backend(procs_runner(p),
                          finder=lambda n: None if n == "loginctl" else find(n)))
        b.end_sessions("alice")
        self.assertNotIn("loginctl", r_tools(p))
        self.assertEqual(p.kinds(), [])

    def test_end_sessions_with_none_is_ok(self):
        r = FakeRunner({"loginctl": (1, "", ""), "pgrep": (1, "", ""), "pkill": (1, "", "")})
        quiet(backend(r)).end_sessions("alice")
        self.assertNotIn("/usr/sbin/pkill", [a[0] for a in r.argvs()])

    def test_pgrep_real_failure(self):
        r = FakeRunner({"loginctl": (1, "", ""), "pgrep": (2, "", "bad")})
        with self.assertRaises(sa.AccountError) as cm:
            quiet(backend(r)).end_sessions("alice")
        self.assertEqual(cm.exception.code, "system_refused")

    def test_pkill_real_failure(self):
        r = FakeRunner({"loginctl": (1, "", ""), "pgrep": (0, "100\n", ""),
                        "pkill": (2, "", "bad")})
        with self.assertRaises(sa.AccountError) as cm:
            quiet(backend(r)).end_sessions("alice")
        self.assertEqual(cm.exception.code, "system_refused")

    def test_a_respawning_chain_of_the_users_own_cannot_outrun_it(self):
        p = FakeProcs(["chain", "chain", "plain"])
        quiet(backend(procs_runner(p, loginctl=(1, "", "")))).end_sessions("alice")
        self.assertEqual(p.kinds(), [])
        self.assertEqual(sorted(p.killed), ["chain", "chain", "plain"])

    def test_turns_lingering_off_before_ending_the_sessions(self):
        p = FakeProcs(["plain"])
        r = procs_runner(p)
        quiet(backend(r)).end_sessions("alice")
        self.assertEqual(r.argvs()[:2], [["/usr/sbin/loginctl", "disable-linger", "alice"],
                                         ["/usr/sbin/loginctl", "terminate-user", "alice"]])

    def test_not_lingering_is_no_failure(self):
        p = FakeProcs(["plain"])

        def login(argv, _input):
            if argv[1] == "disable-linger":
                return (1, "", "Could not disable linger: not lingering")
            return p(argv, _input)
        quiet(backend(FakeRunner({"loginctl": login, "pgrep": p, "pkill": p}))) \
            .end_sessions("alice")
        self.assertEqual(p.kinds(), [])

    def test_programs_of_a_lingering_user_manager_end_once_linger_is_off(self):
        p = FakeProcs(["agent", "agent", "plain"])
        b = quiet(backend(procs_runner(p, loginctl=(1, "", ""))))
        b.end_sessions("alice")
        self.assertEqual(p.kinds(), [])

    def test_says_so_when_a_supervisor_keeps_starting_them_again(self):
        # the user's own program kept alive by a supervisor that couldn't be stopped: new PIDs
        # every round, and still the sessions were not ended
        p = FakeProcs(["agent", "plain"], supervisor_stops=False)
        b = quiet(backend(procs_runner(p, loginctl=(1, "", ""))))
        with self.assertRaises(sa.AccountError) as cm:
            b.end_sessions("alice")
        self.assertEqual(cm.exception.code, "system_refused")
        self.assertLessEqual(len(b.slept), b.END_ROUNDS)

    def test_says_so_when_one_survives_with_the_same_pid(self):
        p = FakeProcs(["stuck", "agent"])
        b = quiet(backend(procs_runner(p, loginctl=(1, "", ""))))
        with self.assertRaises(sa.AccountError) as cm:
            b.end_sessions("alice")
        self.assertEqual(cm.exception.code, "system_refused")
        self.assertIn("still running", cm.exception.message)
        self.assertLessEqual(len(b.slept), b.END_ROUNDS)  # a bounded number of rounds


def r_tools(p):
    return [c[0] for c in p.calls]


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
            run.return_value.stdout = b"\xc3\xa5\xff\r\n"
            run.return_value.stderr = b"err"
            self.assertEqual(sa.Runner()(["/bin/true"]), (0, "\u00e5\ufffd\r\n", "err"))
        kw = run.call_args.kwargs
        for text_mode in ("encoding", "errors", "text", "universal_newlines"):
            self.assertNotIn(text_mode, kw)  # bytes: a \r stays a \r
        self.assertFalse(kw["shell"])


class FindToolTests(unittest.TestCase):
    def test_absolute_or_none(self):
        self.assertIsNone(sa.find_tool("definitely-not-a-tool-xyz"))
        p = sa.find_tool("sh")
        self.assertTrue(p is None or p.startswith("/"))


if __name__ == "__main__":
    unittest.main()
