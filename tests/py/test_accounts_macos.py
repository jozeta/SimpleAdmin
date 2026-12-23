import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

from tests.helpers import load_built_python
from tests.py.fake_procs import FakeProcs

sa = load_built_python()
FIX = Path(__file__).parent / "fixtures"


def fixture(name):
    return (FIX / name).read_text()


def find(name):
    return "/usr/sbin/" + name


class FakeRunner:
    """Records calls, answers by tool name (a tuple, a function or an exception)."""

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


class FakePrompt:
    def __init__(self, reply=(0, "")):
        self.calls = []
        self.reply = reply

    def __call__(self, argv, answer, timeout=30):
        self.calls.append((list(argv), answer))
        if isinstance(self.reply, BaseException):
            raise self.reply
        return self.reply


def dscl_reply(exists=True, auth=""):
    def reply(argv, _input):
        if argv[1:3] == [".", "-read"]:
            return (0, auth or "AuthenticationAuthority: ;ShadowHash;\n", "") if exists \
                else (56, "", "<dscl_cmd> DS Error: -14136 (eDSRecordNotFound)")
        return 0, "", ""
    return reply


READ_DAVE = ["/usr/sbin/dscl", ".", "-read", "/Users/dave"]


def appears():
    """A dscl reply where the account is missing on the first read and there afterwards."""
    reads = []

    def reply(argv, _input):
        if argv[1:3] == [".", "-read"]:
            reads.append(argv)
            return dscl_reply(len(reads) > 1)(argv, _input)
        return 0, "", ""
    return reply


def backend(runner=None, prompt=None, finder=find, homes=()):
    b = sa.MacBackend(runner=runner or FakeRunner(), prompt_runner=prompt or FakePrompt(),
                      find=finder)
    b.lexists = lambda path: path in homes  # never look at the real file system
    return b


def with_home(reply, home="/Users/dave"):
    """Wrap a dscl reply so that reading NFSHomeDirectory answers `home` (None: can't read)."""
    def wrapped(argv, _input):
        if argv[-1] == "NFSHomeDirectory":
            return (0, f"NFSHomeDirectory: {home}\n", "") if home else (56, "", "no")
        return reply(argv, _input)
    return wrapped


class ParserTests(unittest.TestCase):
    def test_list_numbers(self):
        rows = dict(sa.parse_dscl_list(fixture("dscl_users.txt")))
        self.assertEqual(rows["alice"], 501)
        self.assertEqual(rows["nobody"], -2)
        self.assertEqual(sa.parse_dscl_list("bad line x\n\n"), [])

    def test_a_real_name_with_a_line_separator_stays_one_row(self):
        names = sa.parse_dscl_names("alice    Al\u2028ice\nbob    Bob\n")
        self.assertEqual(names, {"alice": "Al\u2028ice", "bob": "Bob"})

    def test_groups(self):
        g = sa.parse_dscl_groups(fixture("dscl_groups.txt"))
        self.assertEqual(g["admin"], ["root", "alice"])
        self.assertEqual(g["everyone"], [])


class ReadTests(unittest.TestCase):
    def runner(self, auth_by_user=None):
        files = {
            "UniqueID": "dscl_users.txt", "RealName": "dscl_realnames.txt",
            "GroupMembership": "dscl_groups.txt",
        }

        def dscl(argv, _i):
            if argv[2] == "-list":
                if argv[3] == "/Users" and argv[4] == "PrimaryGroupID":
                    return 0, fixture("dscl_primary_gids.txt"), ""
                if argv[3] == "/Groups" and argv[4] == "PrimaryGroupID":
                    return 0, fixture("dscl_group_gids.txt"), ""
                return 0, fixture(files[argv[4]]), ""
            user = argv[3].rsplit("/", 1)[-1]
            if auth_by_user and user in auth_by_user:
                reply = auth_by_user[user]
                if isinstance(reply, BaseException):
                    raise reply
                return reply
            return 0, "AuthenticationAuthority: ;ShadowHash;\n", ""
        return FakeRunner({"dscl": dscl})

    def test_users(self):
        users = {u.name: u for u in backend(self.runner()).list_users()}
        self.assertEqual(users["alice"].full_name, "Alice Andersson")
        self.assertEqual(users["bob"].full_name, "Bob Berg")
        self.assertEqual(users["alice"].id, 501)
        self.assertFalse(users["alice"].system)
        self.assertTrue(users["_www"].system)
        self.assertTrue(users["root"].system)
        self.assertTrue(users["nobody"].system)

    def test_system_by_uid_below_500(self):
        text = "weird   400\nnormal  500\n"

        def dscl(argv, _i):
            return (0, text if argv[4] == "UniqueID" else "", "")
        users = {u.name: u for u in backend(FakeRunner({"dscl": dscl})).list_users()}
        self.assertTrue(users["weird"].system)
        self.assertFalse(users["normal"].system)

    def test_groups_split_primary_from_members(self):
        groups = {g.name: g for g in backend(self.runner()).list_groups()}
        self.assertEqual(groups["admin"].members, ["root", "alice"])
        self.assertEqual(groups["admin"].primary, ["carol"])
        self.assertEqual(groups["staff"].members, ["root"])
        self.assertEqual(groups["staff"].primary, ["alice", "bob"])
        self.assertTrue(groups["admin"].admin)
        self.assertFalse(groups["staff"].admin)
        self.assertTrue(groups["_analyticsusers"].system)
        self.assertTrue(groups["admin"].system)     # gid 80 < 500

    def test_primary_member_not_in_members(self):
        text = "staff  alice bob\n"

        def dscl(argv, _i):
            if argv[3] == "/Groups":
                return 0, text if argv[4] == "GroupMembership" else "staff 20\n", ""
            if argv[3] == "/Users":
                body = "alice 20\n" if argv[4] == "PrimaryGroupID" else "alice 501\nbob 502\n"
                return 0, body, ""
            return 0, "", ""
        g = backend(FakeRunner({"dscl": dscl})).list_groups()[0]
        self.assertEqual(g.members, ["bob"])
        self.assertEqual(g.primary, ["alice"])

    def test_groups_and_admin_use_members_and_primary(self):
        users = {u.name: u for u in backend(self.runner()).list_users()}
        self.assertEqual(users["alice"].groups, ["admin", "staff"])
        self.assertTrue(users["alice"].admin)
        self.assertTrue(users["carol"].admin)       # admin only through primary group 80
        self.assertEqual(users["carol"].groups, ["admin"])
        self.assertFalse(users["bob"].admin)

    def test_locked_state(self):
        auth = {"alice": (0, fixture("dscl_read_user.txt"), "")}
        users = {u.name: u for u in backend(self.runner(auth)).list_users()}
        self.assertIs(users["alice"].locked, True)
        self.assertIs(users["bob"].locked, False)

    def test_one_failed_lock_read_gives_none_and_continues(self):
        auth = {"alice": (56, "", "no such key"), "bob": subprocess.TimeoutExpired("dscl", 30),
                "carol": OSError("boom")}
        users = {u.name: u for u in backend(self.runner(auth)).list_users()}
        self.assertIsNone(users["alice"].locked)
        self.assertIsNone(users["bob"].locked)
        self.assertIsNone(users["carol"].locked)
        self.assertIs(users["root"].locked, False)

    def test_list_failure_is_system_refused(self):
        r = FakeRunner({"dscl": (1, "", "boom")})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r).list_users()
        self.assertEqual((cm.exception.status, cm.exception.code), (502, "system_refused"))


class ChangeTests(unittest.TestCase):
    def test_create_argv_and_verify(self):
        p = FakePrompt((0, ""))
        r = FakeRunner({"dscl": appears()})
        backend(r, p).create_user("dave", "Dave D", "pw1")
        self.assertEqual(p.calls, [(["/usr/sbin/sysadminctl", "-addUser", "dave", "-fullName",
                                     "Dave D", "-password", "-"], "pw1")])
        self.assertEqual(r.argvs()[:2], [READ_DAVE, READ_DAVE])  # before and after

    def test_create_exit_zero_but_not_created(self):
        p = FakePrompt((0, ""))
        r = FakeRunner({"dscl": dscl_reply(False)})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r, p).create_user("dave", "Dave D", "pw1")
        self.assertEqual((cm.exception.status, cm.exception.code), (502, "system_refused"))

    def test_create_nonzero_without_account_deletes_nothing(self):
        p = FakePrompt((1, "refused"))
        r = FakeRunner({"dscl": dscl_reply(False)})
        with self.assertRaises(sa.AccountError):
            backend(r, p).create_user("dave", "Dave D", "pw1")
        self.assertEqual(len(p.calls), 1)
        self.assertEqual(r.argvs(), [READ_DAVE, READ_DAVE])

    def test_create_nonzero_cleans_up_the_account_it_made(self):
        p = FakePrompt((1, "### Error: something went wrong"))
        r = FakeRunner({"dscl": appears()})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r, p).create_user("dave", "Dave D", "pw1")
        self.assertEqual((cm.exception.status, cm.exception.code), (502, "system_refused"))
        self.assertIn("something went wrong", cm.exception.message)
        # no home this create made (NFSHomeDirectory unreadable, no folder now): keep it
        self.assertEqual(r.argvs()[-1],
                         ["/usr/sbin/sysadminctl", "-deleteUser", "dave", "-keepHome"])

    def test_failed_create_removes_the_home_it_made(self):
        r = FakeRunner({"dscl": with_home(appears())})
        with self.assertRaises(sa.AccountError):
            backend(r, FakePrompt((1, "### Error: x"))).create_user("dave", "", "pw1")
        self.assertEqual(r.argvs()[-1], ["/usr/sbin/sysadminctl", "-deleteUser", "dave"])

    def test_failed_create_keeps_a_home_that_was_there(self):
        r = FakeRunner({"dscl": with_home(appears())})
        b = backend(r, FakePrompt((1, "### Error: x")), homes={"/Users/dave"})
        with self.assertRaises(sa.AccountError):
            b.create_user("dave", "", "pw1")
        self.assertEqual(r.argvs()[-1],
                         ["/usr/sbin/sysadminctl", "-deleteUser", "dave", "-keepHome"])

    def test_failed_create_keeps_the_home_when_it_is_elsewhere(self):
        r = FakeRunner({"dscl": with_home(appears(), home="/Volumes/Data/dave")})
        with self.assertRaises(sa.AccountError):
            backend(r, FakePrompt((1, "### Error: x"))).create_user("dave", "", "pw1")
        self.assertEqual(r.argvs()[-1],
                         ["/usr/sbin/sysadminctl", "-deleteUser", "dave", "-keepHome"])

    def test_unreadable_home_record_keeps_the_home(self):
        # NFSHomeDirectory can't be read: sysadminctl would delete whatever home the record
        # holds, which was never read, so keep it even though /Users/dave appeared
        made = set()

        class MakesHome(FakePrompt):
            def __call__(self, argv, answer, timeout=30):
                made.add("/Users/dave")
                return super().__call__(argv, answer, timeout)
        r = FakeRunner({"dscl": with_home(appears(), home=None)})
        with self.assertRaises(sa.AccountError):
            backend(r, MakesHome((1, "### Error: x")), homes=made).create_user("dave", "", "pw1")
        self.assertEqual(r.argvs()[-1],
                         ["/usr/sbin/sysadminctl", "-deleteUser", "dave", "-keepHome"])
        r = FakeRunner({"dscl": with_home(appears(), home=None)})  # a create that worked
        self.assertFalse(backend(r, MakesHome((0, "")), homes=made).create_user("dave", "", "pw1"))

    def test_create_reports_whether_it_made_the_home(self):
        r = FakeRunner({"dscl": with_home(appears())})
        self.assertTrue(backend(r, FakePrompt((0, ""))).create_user("dave", "", "pw1"))
        r = FakeRunner({"dscl": with_home(appears())})
        self.assertFalse(backend(r, FakePrompt((0, "")), homes={"/Users/dave"})
                         .create_user("dave", "", "pw1"))

    def test_create_cleanup_failure_keeps_the_original_error(self):
        p = FakePrompt((1, "### Error: first"))
        r = FakeRunner({"dscl": appears(), "sysadminctl": (1, "", "### Error: cleanup")})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r, p).create_user("dave", "Dave D", "pw1")
        self.assertIn("first", cm.exception.message)
        self.assertNotIn("cleanup", cm.exception.message)
        r = FakeRunner({"dscl": appears(), "sysadminctl": OSError("gone")})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r, FakePrompt((1, "### Error: first"))).create_user("dave", "", "pw1")
        self.assertIn("first", cm.exception.message)

    def test_create_nonzero_never_deletes_an_account_that_was_there(self):
        p = FakePrompt((1, "### Error: exists"))
        r = FakeRunner({"dscl": dscl_reply(True)})
        with self.assertRaises(sa.AccountError):
            backend(r, p).create_user("dave", "Dave D", "pw1")
        self.assertFalse(any("-deleteUser" in a for a in r.argvs()))

    def test_create_exit_zero_with_log_words_but_created_is_success(self):
        p = FakePrompt((0, "2026 sysadminctl[1:2] ### MKBDeviceSetGracePeriod error 1\n"
                           "Failed to update keychain password (-25300)\n"))
        r = FakeRunner({"dscl": appears()})
        backend(r, p).create_user("dave", "Dave D", "pw1")
        self.assertEqual(r.argvs()[:2], [READ_DAVE, READ_DAVE])

    def test_dash_full_name_never_reaches_sysadminctl(self):
        p = FakePrompt((0, ""))
        r = FakeRunner({"dscl": dscl_reply(False)})
        acc = sa.Accounts(backend(r, p), platform="darwin", current={"me"})
        acc.backend._load = lambda: ([], [])
        with self.assertRaises(sa.AccountError) as cm:
            acc.create("dave", "-addUser", "pw1", [])
        self.assertEqual((cm.exception.status, cm.exception.code), (400, "bad_request"))
        self.assertEqual(p.calls, [])

    def test_create_exit_zero_with_error_and_not_created_reports_the_tool(self):
        p = FakePrompt((0, "### Error:-14090 File:x Line:1"))
        r = FakeRunner({"dscl": dscl_reply(False)})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r, p).create_user("dave", "Dave D", "pw1")
        self.assertEqual((cm.exception.status, cm.exception.code), (502, "system_refused"))
        self.assertIn("Error:-14090", cm.exception.message)

    def test_set_password_exit_zero_with_benign_log_words_is_success(self):
        for out in ("2026 sysadminctl[1:2] resetting password for dave. "
                    "(Keychain will not be updated!)\n",
                    "Failed to update keychain password (-25300)\n",
                    "### MKBDeviceSetGracePeriod error 1\n"):
            backend(prompt=FakePrompt((0, out))).set_password("dave", "pw1")

    def test_set_password_exit_zero_with_a_password_failure_fails(self):
        for out in ("Failed. Your password is too short. Enter a longer password "
                    "(eDSAuthPasswordTooShort).",
                    "### Error:-14090 File:x Line:1",
                    "New account password error. x (5000)",
                    "Operation is not permitted without secure token unlock."):
            with self.assertRaises(sa.AccountError, msg=out) as cm:
                backend(prompt=FakePrompt((0, out))).set_password("dave", "pw1")
            self.assertEqual(cm.exception.code, "system_refused")

    def test_set_password_exit_zero_with_an_unknown_error_line_fails(self):
        for out in ("2026 sysadminctl[1:2] Some new error nobody has seen\n",
                    "Failed to update keychain password (-25300)\nsomething failed\n"):
            with self.assertRaises(sa.AccountError, msg=out) as cm:
                backend(prompt=FakePrompt((0, out))).set_password("dave", "pw1")
            self.assertEqual((cm.exception.status, cm.exception.code), (502, "system_refused"))

    def test_create_not_created_with_only_benign_lines_says_not_created(self):
        p = FakePrompt((0, "### MKBDeviceSetGracePeriod error 1\n"))
        with self.assertRaises(sa.AccountError) as cm:
            backend(FakeRunner({"dscl": dscl_reply(False)}), p).create_user("dave", "", "pw1")
        self.assertEqual(cm.exception.message, "sysadminctl did not create the user dave.")

    def test_set_password_nonzero_fails(self):
        with self.assertRaises(sa.AccountError):
            backend(prompt=FakePrompt((1, ""))).set_password("dave", "pw1")

    def test_set_password_argv(self):
        p = FakePrompt((0, "Done"))
        backend(prompt=p).set_password("dave", "pw1")
        self.assertEqual(p.calls, [(["/usr/sbin/sysadminctl", "-resetPasswordFor", "dave",
                                     "-newPassword", "-"], "pw1")])

    def test_set_password_exit_zero_with_error_output(self):
        p = FakePrompt((0, "2026 sysadminctl[1:2] Error: not authorized"))
        with self.assertRaises(sa.AccountError) as cm:
            backend(prompt=p).set_password("dave", "pw1")
        self.assertEqual(cm.exception.code, "system_refused")

    def test_groups(self):
        r = FakeRunner()
        b = backend(r)
        b.add_to_group("dave", "staff")
        b.remove_from_group("dave", "staff")
        self.assertEqual(r.argvs(), [
            ["/usr/sbin/dseditgroup", "-o", "edit", "-a", "dave", "-t", "user", "staff"],
            ["/usr/sbin/dseditgroup", "-o", "edit", "-d", "dave", "-t", "user", "staff"]])

    def test_lock_unlock(self):
        r = FakeRunner()
        b = backend(r)
        b.lock("dave")
        b.unlock("dave")
        self.assertEqual(r.argvs(), [["/usr/sbin/pwpolicy", "-u", "dave", "disableuser"],
                                     ["/usr/sbin/pwpolicy", "-u", "dave", "enableuser"]])

    def test_delete_argv_and_verify(self):
        r = FakeRunner({"dscl": dscl_reply(False)})
        b = backend(r)
        b.delete_user("dave", False)
        b.delete_user("dave", True)
        self.assertEqual(r.argvs()[0], ["/usr/sbin/sysadminctl", "-deleteUser", "dave"])
        self.assertEqual(r.argvs()[2],
                         ["/usr/sbin/sysadminctl", "-deleteUser", "dave", "-keepHome"])

    def test_delete_exit_zero_but_still_there(self):
        r = FakeRunner({"dscl": dscl_reply(True)})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r).delete_user("dave", False)
        self.assertEqual((cm.exception.status, cm.exception.code), (502, "system_refused"))

    def test_delete_exit_zero_with_error_words_but_gone_is_success(self):
        r = FakeRunner({"sysadminctl": (0, "", "Error: deleting the home folder"),
                        "dscl": dscl_reply(False)})
        backend(r).delete_user("dave", False)

    def test_delete_failure_message(self):
        r = FakeRunner({"sysadminctl": (1, "", "no admin rights")})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r).delete_user("dave", False)
        self.assertIn("no admin rights", cm.exception.message)

    def procs_backend(self, p):
        r = FakeRunner({"pgrep": p, "pkill": p, "launchctl": p})
        b = backend(r)
        b.sleep = lambda s: None
        b.getpwnam = lambda name: SimpleNamespace(pw_uid=501)
        return b, r

    def test_end_sessions_stops_then_kills_every_program(self):
        p = FakeProcs(["plain", "plain"])
        b, r = self.procs_backend(p)
        b.end_sessions("dave")
        self.assertEqual(p.kinds(), [])
        self.assertIn(["/usr/sbin/pgrep", "-u", "dave"], r.argvs())
        self.assertIn(["/usr/sbin/pkill", "-STOP", "-u", "dave"], r.argvs())
        self.assertIn(["/usr/sbin/pkill", "-KILL", "-u", "dave"], r.argvs())

    def test_end_sessions_boots_out_launchds_user_domains_first(self):
        p = FakeProcs(["plain"])
        b, r = self.procs_backend(p)
        b.end_sessions("dave")
        self.assertEqual(r.argvs()[:2], [["/usr/sbin/launchctl", "bootout", "gui/501"],
                                         ["/usr/sbin/launchctl", "bootout", "user/501"]])

    def test_end_sessions_nothing_to_boot_out_is_no_failure(self):
        p = FakeProcs(["plain"])
        b, r = self.procs_backend(p)
        r.replies["launchctl"] = (113, "", "Boot-out failed: 113: Could not find service")
        b.end_sessions("dave")
        self.assertEqual(p.kinds(), [])

    def test_end_sessions_with_none_is_ok(self):
        b = backend(FakeRunner({"pgrep": (1, "", ""), "pkill": (1, "", "")}))
        b.sleep = lambda s: None
        b.end_sessions("dave")

    def test_end_sessions_failure(self):
        r = FakeRunner({"pgrep": (0, "100\n", ""), "pkill": (2, "", "bad")})
        with self.assertRaises(sa.AccountError):
            backend(r).end_sessions("dave")

    def test_end_sessions_ends_a_respawning_chain(self):
        p = FakeProcs(["chain", "plain"])
        b, _r = self.procs_backend(p)
        b.end_sessions("dave")
        self.assertEqual(p.kinds(), [])

    def test_end_sessions_launchd_agents_end_once_booted_out(self):
        p = FakeProcs(["agent", "agent", "agent", "plain"])
        b, _r = self.procs_backend(p)
        b.end_sessions("dave")
        self.assertEqual(p.kinds(), [])

    def test_end_sessions_says_so_when_launchd_keeps_starting_them(self):
        # a KeepAlive agent of the user's own that bootout didn't stop must not count as ended
        p = FakeProcs(["agent", "plain"], supervisor_stops=False)
        b, _r = self.procs_backend(p)
        with self.assertRaises(sa.AccountError):
            b.end_sessions("dave")

    def test_end_sessions_says_so_when_launchd_starts_one_again_later(self):
        # launchd waits about 10 s before it starts a KeepAlive agent again, so the kill rounds
        # can see none; a look after that wait must still find it and say so
        p = FakeProcs(["plain"])
        b, _r = self.procs_backend(p)
        b.sleep = lambda s: p._add("agent") if s >= b.LAUNCHD_RESTART_S else None
        with self.assertRaises(sa.AccountError):
            b.end_sessions("dave")

    def test_end_sessions_looks_again_after_launchds_restart_wait(self):
        p = FakeProcs(["plain"])
        b, _r = self.procs_backend(p)
        waits = []
        b.sleep = waits.append
        b.end_sessions("dave")
        self.assertIn(b.LAUNCHD_RESTART_S, waits)
        self.assertEqual(p.kinds(), [])

    def test_end_sessions_says_so_when_one_survives_with_the_same_pid(self):
        p = FakeProcs(["stuck"])
        b, _r = self.procs_backend(p)
        with self.assertRaises(sa.AccountError):
            b.end_sessions("dave")


class RunnerStdinTests(unittest.TestCase):
    def test_stdin_is_devnull_without_input(self):
        import unittest.mock as mock
        done = subprocess.CompletedProcess([], 0, b"", b"")
        with mock.patch.object(subprocess, "run", return_value=done) as run:
            sa.Runner()(["/bin/true"])
            self.assertIs(run.call_args.kwargs.get("stdin"), subprocess.DEVNULL)
            self.assertNotIn("input", run.call_args.kwargs)
            sa.Runner()(["/bin/cat"], input="x")
            self.assertEqual(run.call_args.kwargs.get("input"), b"x")
            self.assertNotIn("stdin", run.call_args.kwargs)


class ToolFailureTests(unittest.TestCase):
    def test_missing_tool(self):
        with self.assertRaises(sa.AccountError) as cm:
            backend(finder=lambda n: None).lock("dave")
        self.assertEqual((cm.exception.status, cm.exception.code), (502, "system_refused"))
        with self.assertRaises(sa.AccountError):
            backend(finder=lambda n: None).create_user("dave", "", "pw1")

    def test_timeout_oserror_and_pty_failures(self):
        for exc in (subprocess.TimeoutExpired("x", 30), OSError("no pty")):
            with self.assertRaises(sa.AccountError) as cm:
                backend(FakeRunner({"pwpolicy": exc})).lock("dave")
            self.assertEqual(cm.exception.code, "system_refused")
            with self.assertRaises(sa.AccountError) as cm:
                backend(prompt=FakePrompt(exc)).set_password("dave", "pw1")
            self.assertEqual(cm.exception.code, "system_refused")

    def test_password_never_in_argv_or_message(self):
        p = FakePrompt((1, "failed for pw-secret-1"))
        r = FakeRunner({"dscl": dscl_reply(False)})
        with self.assertRaises(sa.AccountError) as cm:
            backend(r, p).create_user("dave", "Dave", "pw-secret-1")
        self.assertNotIn("pw-secret-1", cm.exception.message)
        for argv in [c[0] for c in p.calls] + r.argvs():
            self.assertFalse(any("pw-secret-1" in a for a in argv))
        p = FakePrompt(OSError("pty failed pw-secret-1"))
        with self.assertRaises(sa.AccountError) as cm:
            backend(prompt=p).set_password("dave", "pw-secret-1")
        self.assertNotIn("pw-secret-1", cm.exception.message)


class SecureTokenTests(unittest.TestCase):
    def test_enabled_on_stderr(self):
        r = FakeRunner({"sysadminctl": (0, "", fixture("securetoken_status.txt"))})
        b = backend(r)
        self.assertTrue(b.has_secure_token("alice"))
        self.assertEqual(r.argvs(), [["/usr/sbin/sysadminctl", "-secureTokenStatus", "alice"]])

    def test_disabled_on_stdout(self):
        r = FakeRunner({"sysadminctl": (0, "Secure token is DISABLED for user x", "")})
        self.assertFalse(backend(r).has_secure_token("x"))

    def test_unreadable_raises(self):
        with self.assertRaises(sa.AccountError):
            backend(FakeRunner({"sysadminctl": (0, "", "huh")})).has_secure_token("x")


class FileVaultTests(unittest.TestCase):
    def test_codes(self):
        for code, expect in ((0, True), (1, False), (2, False), (-9, False)):
            r = FakeRunner({"fdesetup": (code, "", "")})
            self.assertIs(backend(r).filevault_on(), expect)
            self.assertEqual(r.argvs(), [["/usr/sbin/fdesetup", "isactive"]])

    def test_failure_is_off(self):
        self.assertFalse(backend(FakeRunner({"fdesetup": OSError("x")})).filevault_on())
        self.assertFalse(backend(finder=lambda n: None).filevault_on())


class RunWithPromptTests(unittest.TestCase):
    def test_run_with_prompt_answers_a_real_prompt(self):
        code, out = sa.run_with_prompt(
            [sys.executable, "-c",
             "import getpass; print('got', getpass.getpass('Password:') == 'pw1')"], "pw1")
        self.assertEqual(code, 0)
        self.assertIn("got True", out)
        self.assertNotIn("pw1", out)

    def test_answers_each_prompt(self):
        code, out = sa.run_with_prompt(
            [sys.executable, "-c",
             "import getpass\n"
             "a=getpass.getpass('Password:'); b=getpass.getpass('Verify password:')\n"
             "print('same', a == b == 'pw1')"], "pw1")
        self.assertEqual(code, 0)
        self.assertIn("same True", out)

    def test_answers_at_most_twice(self):
        import unittest.mock as mock
        real_write = sa.os.write
        with mock.patch.object(sa.os, "write", wraps=real_write) as write:
            with self.assertRaises(subprocess.TimeoutExpired):
                sa.run_with_prompt(
                    [sys.executable, "-c",
                     "import getpass\n"
                     "for i in range(3):\n"
                     "    getpass.getpass('Password:')"], "pw1", timeout=2)
        answers = [c for c in write.call_args_list if c.args[1] == b"pw1\n"]
        self.assertEqual(len(answers), 2)

    def test_exit_code_and_timeout(self):
        code, _out = sa.run_with_prompt([sys.executable, "-c", "raise SystemExit(3)"], "x")
        self.assertEqual(code, 3)
        with self.assertRaises(subprocess.TimeoutExpired):
            sa.run_with_prompt([sys.executable, "-c", "import time; time.sleep(30)"], "x",
                               timeout=1)


if __name__ == "__main__":
    unittest.main()
