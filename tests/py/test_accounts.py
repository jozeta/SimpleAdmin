import os
import unittest
from unittest import mock

from tests.helpers import load_built_python

sa = load_built_python()


class ValidationTests(unittest.TestCase):
    def test_validate_name(self):
        for ok in ("alice", "_svc", "a-b_1", "a" * 32):
            self.assertEqual(sa.validate_name(ok), ok)
        for bad in ("Alice", "1abc", "a b", "a" * 33, "", "root;rm", "alice\n", "a" * 32 + "\n"):
            with self.assertRaises(sa.AccountError) as cm:
                sa.validate_name(bad)
            self.assertEqual((cm.exception.status, cm.exception.code), (400, "bad_request"))

    def test_validate_full_name(self):
        self.assertEqual(sa.validate_full_name("Åsa Öberg"), "Åsa Öberg")
        self.assertEqual(sa.validate_full_name("a" * 64), "a" * 64)
        for bad in ("a" * 65, "a:b", "a,b", "a\nb", "a\u2028b", "a\u2029b", "a\x85b"):
            with self.assertRaises(sa.AccountError) as cm:
                sa.validate_full_name(bad)
            self.assertEqual(cm.exception.status, 400)

    def test_full_name_must_not_start_with_a_dash(self):
        for bad in ("-", "-addUser", "--help", "-password"):
            with self.assertRaises(sa.AccountError) as cm:
                sa.validate_full_name(bad)
            self.assertEqual((cm.exception.status, cm.exception.code), (400, "bad_request"))
            self.assertEqual(cm.exception.message,
                             "The full name must not start with -.")
        self.assertEqual(sa.validate_full_name("Anne-Marie"), "Anne-Marie")
        self.assertEqual(sa.validate_full_name(""), "")

    def test_validate_password(self):
        for ok in ("x", "x" * 256, "pa ss:wörd"):
            self.assertEqual(sa.validate_password(ok), ok)
        for bad in ("", "x" * 257, "a\nb", "a\x00b"):
            with self.assertRaises(sa.AccountError) as cm:
                sa.validate_password(bad)
            self.assertEqual((cm.exception.status, cm.exception.code), (400, "bad_request"))

    def test_control_characters_and_long_encodings(self):
        for bad in ("ab\x7fc", "ab\x15cd", "x\x03y", "a\tb", "\x16", "x" * 10 + "\x1b"):
            with self.assertRaises(sa.AccountError) as cm:
                sa.validate_password(bad)
            self.assertEqual((cm.exception.status, cm.exception.code), (400, "bad_request"))
            self.assertNotIn(bad, cm.exception.message)
        self.assertEqual(sa.validate_password("\u00e5" * 256), "\u00e5" * 256)  # 512 bytes
        with self.assertRaises(sa.AccountError) as cm:
            sa.validate_password("\U0001F600" * 129)                         # 516 bytes
        self.assertEqual(cm.exception.code, "bad_request")
        self.assertNotIn("\U0001F600", cm.exception.message)

    def test_error_messages_never_echo_password(self):
        for bad in ("secret\nvalue", "s3cret\x00pw", "Zq9" * 100):
            with self.assertRaises(sa.AccountError) as cm:
                sa.validate_password(bad)
            self.assertNotIn(bad, str(cm.exception))
            self.assertNotIn(bad, cm.exception.message)
            self.assertNotIn("s3cret", cm.exception.message)


class RecordTests(unittest.TestCase):
    def test_admin_groups(self):
        self.assertEqual(sa.ADMIN_GROUPS["linux"], ("sudo", "wheel", "admin"))
        self.assertEqual(sa.ADMIN_GROUPS["darwin"], ("admin",))

    def test_to_json(self):
        u = sa.User("a", "A", 501, ["staff"], None, False, False, True)
        self.assertEqual(u.to_json(), {
            "name": "a", "full_name": "A", "id": 501, "groups": ["staff"], "locked": None,
            "admin": False, "system": False, "current": True,
        })
        g = sa.Group("staff", 20, ["a"], False, False)
        self.assertEqual(g.to_json(), {
            "name": "staff", "id": 20, "members": ["a"], "admin": False, "system": False,
            "primary": [],
        })


class CurrentUserTests(unittest.TestCase):
    def test_current_user_names_includes_sudo_user(self):
        with mock.patch.dict(os.environ, {"SUDO_USER": "alice"}), \
                mock.patch("pwd.getpwuid") as pw:
            pw.return_value.pw_name = "root"
            self.assertEqual(sa.current_user_names(), {"root", "alice"})

    def test_current_user_names_without_sudo_user(self):
        env = {k: v for k, v in os.environ.items() if k != "SUDO_USER"}
        with mock.patch.dict(os.environ, env, clear=True), mock.patch("pwd.getpwuid") as pw:
            pw.return_value.pw_name = "bob"
            self.assertEqual(sa.current_user_names(), {"bob"})
        with mock.patch.dict(os.environ, {"SUDO_USER": ""}), mock.patch("pwd.getpwuid") as pw:
            pw.return_value.pw_name = "bob"
            self.assertEqual(sa.current_user_names(), {"bob"})

    def test_uid_without_passwd_entry_is_skipped(self):
        # containers often run as a UID that has no passwd entry
        gone = mock.patch("pwd.getpwuid", side_effect=KeyError("getpwuid(): uid not found"))
        with mock.patch.dict(os.environ, {"SUDO_USER": "alice"}), gone:
            self.assertEqual(sa.current_user_names(), {"alice"})
        env = {k: v for k, v in os.environ.items() if k != "SUDO_USER"}
        with mock.patch.dict(os.environ, env, clear=True), gone:
            self.assertEqual(sa.current_user_names(), set())

    def test_service_builds_for_uid_without_passwd_entry(self):
        with mock.patch("pwd.getpwuid", side_effect=KeyError("uid not found")):
            acc = sa.Accounts(FakeBackend([mkuser("bob")], ["staff"]), platform="linux")
            self.assertEqual(acc.current, set())
            self.assertEqual([u["name"] for u in acc.snapshot()["users"]], ["bob"])


def mkuser(name, groups=(), locked=False, uid=1000):
    admin = any(g in ("sudo", "admin", "wheel") for g in groups)
    return sa.User(name, "", uid, list(groups), locked, admin, False, False)


class FakeBackend:
    def __init__(self, users=(), groups=(), secure=(), fail=None):
        self.users = list(users)
        self.groups = [sa.Group(g, 100 + i, [], g in ("sudo", "wheel", "admin"), False)
                       for i, g in enumerate(groups)]
        for u in self.users:
            for g in u.groups:
                for grp in self.groups:
                    if grp.name == g:
                        grp.members.append(u.name)
        self.secure = set(secure)
        self.fail = fail
        self.calls = []

    def _rec(self, *call):
        self.calls.append(call)
        if self.fail == call[0]:
            raise sa.AccountError(502, "system_refused", "tool failed")

    def list_users(self):
        self.calls.append(("list_users",))
        return list(self.users)

    def list_groups(self):
        self.calls.append(("list_groups",))
        return list(self.groups)

    made_home = False  # what create_user reports: did this create make the home folder?

    def create_user(self, name, full_name, password):
        self._rec("create_user", name, full_name)
        return self.made_home

    def delete_user(self, name, keep_home):
        self._rec("delete_user", name, keep_home)

    def add_to_group(self, name, group):
        self._rec("add_to_group", name, group)

    def remove_from_group(self, name, group):
        self._rec("remove_from_group", name, group)

    def set_password(self, name, password):
        self._rec("set_password", name)

    def lock(self, name):
        self._rec("lock", name)

    def unlock(self, name):
        self._rec("unlock", name)

    def end_sessions(self, name):
        self._rec("end_sessions", name)

    def has_secure_token(self, name):
        return name in self.secure

    def filevault_on(self):
        return False


def accounts(backend, platform="linux", current=("me",)):
    return sa.Accounts(backend, platform=platform, current=set(current))


def refused(case, status, code, fn, *a, **kw):
    with case.assertRaises(sa.AccountError) as cm:
        fn(*a, **kw)
    case.assertEqual((cm.exception.status, cm.exception.code), (status, code))
    return cm.exception


class AccountsTests(unittest.TestCase):
    def setUp(self):
        self.be = FakeBackend(
            [mkuser("me", ["sudo"]), mkuser("bob", ["staff"]), mkuser("carl", ["sudo"])],
            ["sudo", "staff", "wheel"])
        self.acc = accounts(self.be)

    def calls(self, name):
        return [c for c in self.writes() if c[0] == name]

    def writes(self):
        return [c for c in self.be.calls if c[0] not in ("list_users", "list_groups")]

    def test_snapshot(self):
        snap = self.acc.snapshot()
        self.assertEqual([u["name"] for u in snap["users"]], ["me", "bob", "carl"])
        self.assertTrue(snap["users"][0]["current"])
        self.assertFalse(snap["users"][1]["current"])
        self.assertEqual([g["name"] for g in snap["groups"]], ["sudo", "staff", "wheel"])

    def test_filevault_passthrough(self):
        self.assertFalse(self.acc.filevault_on())

    def test_unknown_user_is_404(self):
        refused(self, 404, "no_such_user", self.acc.reset_password, "ghost", "pw")
        refused(self, 404, "no_such_user", self.acc.set_locked, "ghost", True, False)
        refused(self, 404, "no_such_user", self.acc.delete, "ghost", False)
        refused(self, 404, "no_such_user", self.acc.change_groups, "ghost", [], [])

    def test_unknown_group_is_400(self):
        refused(self, 400, "bad_request", self.acc.change_groups, "bob", ["nope"], [])
        refused(self, 400, "bad_request", self.acc.change_groups, "bob", [], ["nope"])
        refused(self, 400, "bad_request", self.acc.create, "dan", "", "pw", ["nope"])
        self.assertEqual(self.calls("create_user"), [])

    def test_inputs_validated_before_backend(self):
        refused(self, 400, "bad_request", self.acc.create, "Bad", "", "pw", [])
        refused(self, 400, "bad_request", self.acc.create, "dan", "a:b", "pw", [])
        refused(self, 400, "bad_request", self.acc.create, "dan", "-password", "pw", [])
        refused(self, 400, "bad_request", self.acc.create, "dan", "", "", [])
        refused(self, 400, "bad_request", self.acc.reset_password, "bob", "a\nb")
        refused(self, 400, "bad_request", self.acc.change_groups, "bob", "sudo", [])
        refused(self, 400, "bad_request", self.acc.change_groups, "bob", [], None)
        refused(self, 400, "bad_request", self.acc.change_groups, "Bad", [], [])
        refused(self, 400, "bad_request", self.acc.set_locked, "Bad", True, False)
        refused(self, 400, "bad_request", self.acc.delete, "Bad", False)
        self.assertEqual(self.be.calls, [])

    def test_create_refuses_existing_user(self):
        refused(self, 409, "exists", self.acc.create, "bob", "", "pw", [])
        self.assertEqual(self.writes(), [])

    def test_create_refuses_name_of_existing_group(self):
        refused(self, 409, "exists", self.acc.create, "staff", "", "pw", [])
        self.assertEqual(self.writes(), [])

    def test_create_calls_in_order(self):
        self.acc.create("dan", "Dan", "pw", ["staff", "sudo"])
        self.assertEqual(self.writes(), [
            ("create_user", "dan", "Dan"), ("add_to_group", "dan", "staff"),
            ("add_to_group", "dan", "sudo")])

    def test_create_failure_never_deletes(self):
        self.be.fail = "create_user"
        e = refused(self, 502, "system_refused", self.acc.create, "dan", "", "pw", ["staff"])
        self.assertEqual(e.message, "tool failed")
        self.assertEqual(self.calls("delete_user"), [])

    def test_create_rolls_back_on_group_failure(self):
        self.be.fail = "add_to_group"
        refused(self, 502, "system_refused", self.acc.create, "dan", "", "pw", ["staff"])
        # the home folder may predate this create (kept from an earlier delete): keep it
        self.assertEqual(self.writes()[-1], ("delete_user", "dan", True))

    def test_create_roll_back_removes_a_home_this_create_made(self):
        self.be.fail = "add_to_group"
        self.be.made_home = True
        refused(self, 502, "system_refused", self.acc.create, "dan", "", "pw", ["staff"])
        self.assertEqual(self.writes()[-1], ("delete_user", "dan", False))

    def test_rollback_failure_does_not_mask_original(self):
        class B(FakeBackend):
            def delete_user(self, name, keep_home):
                raise sa.AccountError(502, "system_refused", "rollback broke")
            def add_to_group(self, name, group):
                raise sa.AccountError(502, "system_refused", "group broke")
        acc = accounts(B([mkuser("me")], ["staff"]))
        e = refused(self, 502, "system_refused", acc.create, "dan", "", "pw", ["staff"])
        self.assertEqual(e.message, "group broke")

    def test_current_user_cannot_be_locked_or_deleted(self):
        refused(self, 409, "is_current_user", self.acc.set_locked, "me", True, False)
        refused(self, 409, "is_current_user", self.acc.delete, "me", False)
        acc = accounts(self.be, current=("someone", "bob"))
        refused(self, 409, "is_current_user", acc.delete, "bob", False)
        self.assertEqual(self.calls("lock"), [])
        self.assertEqual(self.calls("delete_user"), [])

    def test_current_user_message_names_the_account_simpleadmin_runs_as(self):
        e = refused(self, 409, "is_current_user", self.acc.delete, "me", False)
        self.assertIn("SimpleAdmin runs as", e.message)
        self.assertNotIn("signed in", e.message)

    def test_unlocking_current_user_is_allowed(self):
        self.acc.set_locked("me", False, False)
        self.assertEqual(self.calls("unlock"), [("unlock", "me")])

    def test_two_admins_allow_lock_delete_remove(self):
        acc = accounts(self.be, current=("nobody",))
        acc.set_locked("carl", True, False)
        acc.delete("carl", True)
        acc.change_groups("carl", [], ["sudo"])
        self.assertEqual(len(self.writes()), 3)

    def test_last_admin_cannot_be_locked_deleted_or_removed(self):
        be = FakeBackend([mkuser("me", ["sudo"]), mkuser("carl", ["sudo"], locked=True),
                          mkuser("bob")], ["sudo"])
        acc = accounts(be, current=("bob",))
        refused(self, 409, "last_admin", acc.set_locked, "me", True, False)
        refused(self, 409, "last_admin", acc.delete, "me", False)
        refused(self, 409, "last_admin", acc.change_groups, "me", [], ["sudo"])
        self.assertEqual([c for c in be.calls if c[0][:4]!='list'], [])

    def test_root_does_not_count_as_admin(self):
        be = FakeBackend([mkuser("root", ["sudo"], uid=0), mkuser("me", ["sudo"])], ["sudo"])
        acc = accounts(be, current=("bob",))
        refused(self, 409, "last_admin", acc.delete, "me", False)

    def test_unknown_lock_state_counts_as_enabled(self):
        be = FakeBackend([mkuser("a", ["sudo"], locked=None), mkuser("b", ["sudo"])], ["sudo"])
        accounts(be, current=("x",)).delete("a", False)

    def test_member_without_account_is_not_an_admin(self):
        be = FakeBackend([mkuser("me", ["sudo"])], ["sudo"])
        be.groups[0].members.append("olduser")
        refused(self, 409, "last_admin", accounts(be, current=("x",)).delete, "me", False)

    def test_no_admins_at_all_is_not_blocked(self):
        be = FakeBackend([mkuser("bob", ["staff"])], ["staff"])
        accounts(be, current=("x",)).delete("bob", False)

    def test_macos_uses_admin_group_only(self):
        be = FakeBackend([mkuser("a", ["sudo"]), mkuser("me2", ["admin"])], ["sudo", "admin"])
        acc = accounts(be, platform="darwin", current=("x",))
        refused(self, 409, "last_admin", acc.delete, "me2", False)
        acc.delete("a", False)

    def test_change_groups_calls_backend(self):
        self.acc.change_groups("bob", ["sudo"], ["staff"])
        self.assertEqual(self.writes(), [("add_to_group", "bob", "sudo"),
                                         ("remove_from_group", "bob", "staff")])

    def test_reset_password(self):
        self.acc.reset_password("bob", "pw")
        self.assertEqual(self.writes(), [("set_password", "bob")])

    def test_reset_refused_for_secure_token_holder(self):
        self.be.secure.add("bob")
        refused(self, 409, "has_secure_token", self.acc.reset_password, "bob", "pw")
        self.assertEqual(self.writes(), [])

    def test_lock_ends_sessions_only_when_asked(self):
        self.acc.set_locked("bob", True, False)
        self.assertEqual(self.writes(), [("lock", "bob")])
        self.acc.set_locked("bob", True, True)
        self.assertEqual(self.writes()[-2:], [("lock", "bob"), ("end_sessions", "bob")])

    def test_lock_result_says_whether_sessions_ended(self):
        self.assertEqual(self.acc.set_locked("bob", True, True), {"sessions_ended": True})
        self.assertEqual(self.acc.set_locked("bob", True, False), {"sessions_ended": False})
        self.assertEqual(self.acc.set_locked("bob", False, False), {"sessions_ended": False})

    def test_lock_that_worked_is_not_failed_by_ending_sessions(self):
        self.be.fail = "end_sessions"
        result = self.acc.set_locked("bob", True, True)
        self.assertEqual(result, {"sessions_ended": False})
        self.assertEqual(self.writes(), [("lock", "bob"), ("end_sessions", "bob")])

    def test_failed_lock_still_raises(self):
        self.be.fail = "lock"
        refused(self, 502, "system_refused", self.acc.set_locked, "bob", True, True)
        self.assertEqual(self.writes(), [("lock", "bob")])

    def test_unlock_passes_on_a_backend_warning(self):
        self.be.unlock = lambda name: "bob's earlier end date (2020-01-01) has passed, so the " \
            "account now has no end date."
        result = self.acc.set_locked("bob", False, False)
        self.assertEqual(result["warning"], "bob's earlier end date (2020-01-01) has passed, so "
                                            "the account now has no end date.")
        self.be.unlock = lambda name: None
        self.assertNotIn("warning", self.acc.set_locked("bob", False, False))

    def test_unlock_never_ends_sessions(self):
        self.acc.set_locked("bob", False, True)
        self.assertEqual(self.writes(), [("unlock", "bob")])


class PrimaryGroupServiceTests(unittest.TestCase):
    def make(self):
        b = FakeBackend(
            users=[mkuser("alice", ["staff"]), mkuser("carol", [])],
            groups=["sudo", "staff", "dev"])
        for g in b.groups:
            if g.name == "sudo":
                g.primary = ["carol"]
            if g.name == "staff":
                g.primary = ["alice"]
        return b

    def writes(self, b):
        return [c for c in b.calls if c[0] in ("add_to_group", "remove_from_group")]

    def test_primary_admin_counts_for_last_admin(self):
        b = self.make()
        svc = sa.Accounts(b, platform="linux", current=set())
        with self.assertRaises(sa.AccountError) as cm:
            svc.delete("carol", False)
        self.assertEqual(cm.exception.code, "last_admin")

    def test_primary_group_removal_refused_without_writes(self):
        b = self.make()
        svc = sa.Accounts(b, platform="linux", current=set())
        with self.assertRaises(sa.AccountError) as cm:
            svc.change_groups("alice", ["dev"], ["staff"])
        self.assertEqual((cm.exception.status, cm.exception.code), (400, "bad_request"))
        self.assertIn("primary group", cm.exception.message)
        self.assertEqual(self.writes(b), [])

    def test_guard_failure_on_remove_means_no_add(self):
        b = self.make()
        svc = sa.Accounts(b, platform="linux", current=set())
        # carol is the only admin (primary sudo); removing is refused as primary first,
        # so use alice as a listed sole admin instead.
        for g in b.groups:
            if g.name == "sudo":
                g.primary = []
                g.members = ["alice"]
        with self.assertRaises(sa.AccountError) as cm:
            svc.change_groups("alice", ["dev"], ["sudo"])
        self.assertEqual(cm.exception.code, "last_admin")
        self.assertEqual(self.writes(b), [])
