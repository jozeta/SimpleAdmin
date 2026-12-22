import unittest

from tests.helpers import load_built_python

sa = load_built_python()


def base(**over):
    ns = {
        "PASSWORD": "pw", "PORT": 8080, "BIND": "127.0.0.1", "HTTPS": False,
        "FILE_ROOT": "~", "IDLE_TIMEOUT_MINUTES": 30, "ALLOWED_NETWORKS": ["private"],
        "SHELL": "", "FEATURES": {}, "STATE_DIR": "~/.simpleadmin",
    }
    ns.update(over)
    return ns


class SettingsTests(unittest.TestCase):
    def test_private_expands(self):
        s = sa.load_settings(base())
        texts = {str(n) for n in s.allowed_networks}
        for want in ("127.0.0.0/8", "::1/128", "10.0.0.0/8", "172.16.0.0/12",
                     "192.168.0.0/16", "169.254.0.0/16", "fe80::/10", "fc00::/7"):
            self.assertIn(want, texts)

    def test_bad_cidr_raises(self):
        with self.assertRaises(sa.SettingsError) as cm:
            sa.load_settings(base(ALLOWED_NETWORKS=["not-a-cidr"]))
        self.assertIn("ALLOWED_NETWORKS", str(cm.exception))

    def test_fractional_idle(self):
        self.assertEqual(sa.load_settings(base(IDLE_TIMEOUT_MINUTES=0.1)).idle_timeout_s, 6.0)

    def test_zero_idle_means_never(self):
        self.assertEqual(sa.load_settings(base(IDLE_TIMEOUT_MINUTES=0)).idle_timeout_s, 0)

    def test_bad_type_raises(self):
        with self.assertRaises(sa.SettingsError):
            sa.load_settings(base(PORT="80"))

    def test_features_default_and_unknown(self):
        s = sa.load_settings(base(FEATURES={"terminal": False}))
        self.assertFalse(s.features["terminal"])
        self.assertTrue(s.features["files"])
        with self.assertRaises(sa.SettingsError) as cm:
            sa.load_settings(base(FEATURES={"bogus": True}))
        self.assertIn("FEATURES", str(cm.exception))

    def test_host_bits_refused(self):
        with self.assertRaises(sa.SettingsError) as cm:
            sa.load_settings(base(ALLOWED_NETWORKS=["192.168.1.5/24"]))
        self.assertIn("ALLOWED_NETWORKS", str(cm.exception))
        self.assertIn("192.168.1.0/24", str(cm.exception))

    def test_empty_password_refused_unless_allowed(self):
        for ns in (base(PASSWORD=""), base(PASSWORD="", ALLOW_EMPTY_PASSWORD=False)):
            with self.assertRaises(sa.SettingsError) as cm:
                sa.load_settings(ns)
            self.assertIn("PASSWORD", str(cm.exception))
            self.assertIn("ALLOW_EMPTY_PASSWORD = True", str(cm.exception))
        self.assertEqual(sa.load_settings(base(PASSWORD="", ALLOW_EMPTY_PASSWORD=True)).password,
                         "")
        self.assertEqual(sa.load_settings(base(ALLOW_EMPTY_PASSWORD=True)).password, "pw")

    def test_allow_empty_password_must_be_true_or_false(self):
        with self.assertRaises(sa.SettingsError) as cm:
            sa.load_settings(base(ALLOW_EMPTY_PASSWORD="yes"))
        self.assertIn("ALLOW_EMPTY_PASSWORD", str(cm.exception))

    def test_empty_paths_default(self):
        s = sa.load_settings(base(FILE_ROOT="", STATE_DIR=""))
        self.assertEqual(s.file_root, sa.Path("~").expanduser())
        self.assertEqual(s.state_dir, sa.Path("~/.simpleadmin").expanduser())

    def test_shipped_file_root_is_the_filesystem_root(self):
        from pathlib import Path
        head = (Path(__file__).resolve().parents[2] / "src/templates/head.py").read_text()
        self.assertIn('\nFILE_ROOT = "/"\n', head)

    def test_port_range(self):
        for bad in (0, -1, 65536):
            with self.assertRaises(sa.SettingsError) as cm:
                sa.load_settings(base(PORT=bad))
            self.assertEqual(str(cm.exception), "PORT must be between 1 and 65535")
        for good in (1, 65535):
            self.assertEqual(sa.load_settings(base(PORT=good)).port, good)

    def test_paths_expanded(self):
        s = sa.load_settings(base())
        self.assertNotIn("~", str(s.file_root))
        self.assertNotIn("~", str(s.state_dir))


if __name__ == "__main__":
    unittest.main()


class UsersFeatureTests(unittest.TestCase):
    def test_settings_has_users_feature(self):
        self.assertTrue(sa.load_settings(base()).features["users"])
        self.assertFalse(sa.load_settings(base(FEATURES={"users": False})).features["users"])


class ExtraHostsTests(unittest.TestCase):
    def test_missing_line_means_none(self):
        self.assertEqual(sa.load_settings(base()).extra_hosts, ())

    def test_names_and_addresses_are_normalised(self):
        s = sa.load_settings(base(EXTRA_HOSTS=[
            "Server.Home.ARPA.", "studio.tail1234.ts.net", "nas", "10.8.0.1", "FD00::0:5"]))
        self.assertEqual(s.extra_hosts, (
            "server.home.arpa", "studio.tail1234.ts.net", "nas", "10.8.0.1", "fd00::5"))

    def test_duplicates_kept_once(self):
        s = sa.load_settings(base(EXTRA_HOSTS=["nas", "NAS", "nas."]))
        self.assertEqual(s.extra_hosts, ("nas",))

    def test_invalid_entries_refused(self):
        for bad in ("nas\n", "10.0.0.1\n", " nas", "*.example.com", "host:8443", "https://host",
                    "a,b", "bad name", "-x.com",
                    "x-.com", "", "a..b", "fe80::1%en0", "[fd00::5]", "a" * 64 + ".com",
                    ("a." * 127) + "com", "host/path", "é.com", 5, None):
            with self.assertRaises(sa.SettingsError, msg=repr(bad)) as cm:
                sa.load_settings(base(EXTRA_HOSTS=[bad]))
            self.assertIn("EXTRA_HOSTS", str(cm.exception))

    def test_not_a_list_refused(self):
        with self.assertRaises(sa.SettingsError):
            sa.load_settings(base(EXTRA_HOSTS="nas"))


class MoreSettingsTests(unittest.TestCase):
    """SESSION_TIMEOUT_MINUTES, DASHBOARD_REFRESH_SECONDS, PROCESSES_REFRESH_SECONDS, MAX_TERMINALS
    and LOG_FILE: optional (older config files don't have them), with defaults, and checked."""

    def test_defaults_when_missing(self):
        s = sa.load_settings(base())
        self.assertEqual((s.session_timeout_s, s.dashboard_refresh_s, s.processes_refresh_s,
                          s.max_terminals, s.log_file), (1800.0, 2.0, 3.0, 8, None))

    def test_values(self):
        s = sa.load_settings(base(SESSION_TIMEOUT_MINUTES=0.5, DASHBOARD_REFRESH_SECONDS=1,
                                  PROCESSES_REFRESH_SECONDS=10.5, MAX_TERMINALS=2,
                                  LOG_FILE="~/sa.log"))
        self.assertEqual((s.session_timeout_s, s.dashboard_refresh_s, s.processes_refresh_s,
                          s.max_terminals), (30.0, 1.0, 10.5, 2))
        self.assertEqual(s.log_file, sa.Path("~/sa.log").expanduser())
        self.assertEqual(sa.load_settings(base(SESSION_TIMEOUT_MINUTES=0)).session_timeout_s, 0)

    def test_refused(self):
        for bad in (dict(SESSION_TIMEOUT_MINUTES=-1), dict(SESSION_TIMEOUT_MINUTES="5"),
                    dict(DASHBOARD_REFRESH_SECONDS=0.5), dict(DASHBOARD_REFRESH_SECONDS=61),
                    dict(PROCESSES_REFRESH_SECONDS=0), dict(PROCESSES_REFRESH_SECONDS=True),
                    dict(MAX_TERMINALS=0), dict(MAX_TERMINALS=65), dict(MAX_TERMINALS=2.5),
                    dict(LOG_FILE=5)):
            with self.assertRaises(sa.SettingsError, msg=bad) as cm:
                sa.load_settings(base(**bad))
            self.assertIn(next(iter(bad)), str(cm.exception))

    def test_shipped_block_has_every_setting(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[2] / "src/templates"
        py, ps = (root / "head.py").read_text(), (root / "head.ps1").read_text()
        for name in ("SESSION_TIMEOUT_MINUTES = 30", "DASHBOARD_REFRESH_SECONDS = 2",
                     "PROCESSES_REFRESH_SECONDS = 3", "MAX_TERMINALS = 8", 'LOG_FILE = ""'):
            self.assertIn("\n" + name + "\n", py)
            self.assertIn("\n$" + name.replace('""', "''") + "\n", ps)


class SessionTimeoutTests(unittest.TestCase):
    def test_a_session_ends_after_the_timeout_without_activity(self):
        clock = [100.0]
        s = sa.Sessions(now=lambda: clock[0], timeout_s=60)
        tok = s.create()
        clock[0] += 50
        self.assertTrue(s.valid(tok))
        s.touch(tok)  # activity
        clock[0] += 50
        self.assertTrue(s.valid(tok))
        clock[0] += 61
        self.assertFalse(s.valid(tok))
        s.touch(tok)  # too late: it doesn't come back
        self.assertFalse(s.valid(tok))

    def test_zero_means_never(self):
        clock = [0.0]
        s = sa.Sessions(now=lambda: clock[0], timeout_s=0)
        tok = s.create()
        clock[0] += 10 ** 7
        self.assertTrue(s.valid(tok))


class LogFileTests(unittest.TestCase):
    def test_console_lines_also_go_to_the_file(self):
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = sa.Path(d) / "sa.log"
            sa.set_log_file(path)
            try:
                sa.say("Service x stopped (from 192.168.0.2)")
            finally:
                sa.set_log_file(None)
            sa.say("not in the file")
            text = path.read_text()
            self.assertRegex(text, r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d Service x stopped")
            self.assertNotIn("not in the file", text)
            self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)


class SessionRemainingTests(unittest.TestCase):
    def test_remaining(self):
        clock = [0.0]
        s = sa.Sessions(now=lambda: clock[0], timeout_s=60)
        tok = s.create()
        clock[0] += 15
        self.assertEqual(s.remaining(tok), 45)
        self.assertIsNone(sa.Sessions(timeout_s=0).remaining(tok))
        clock[0] += 100
        self.assertEqual(s.remaining(tok), 0)

    def test_nan_and_infinity_refused(self):
        for name in ("SESSION_TIMEOUT_MINUTES", "IDLE_TIMEOUT_MINUTES", "DASHBOARD_REFRESH_SECONDS",
                     "PROCESSES_REFRESH_SECONDS"):
            for bad in (float("nan"), float("inf")):
                with self.assertRaises(sa.SettingsError, msg=(name, bad)):
                    sa.load_settings(base(**{name: bad}))
        with self.assertRaises(sa.SettingsError):
            sa.load_settings(base(SESSION_TIMEOUT_MINUTES=10081))  # over a week


class LogFileSafetyTests(unittest.TestCase):
    def test_never_through_a_link_and_owner_only(self):
        import contextlib
        import io
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            target = sa.Path(d) / "target"
            target.write_text("keep\n")
            link = sa.Path(d) / "sa.log"
            link.symlink_to(target)
            sa.set_log_file(link)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                sa.say("one")
                sa.say("two")  # writing has stopped after the first refusal
            self.assertEqual(target.read_text(), "keep\n")
            self.assertEqual(out.getvalue().count("can't be written"), 1)
            plain = sa.Path(d) / "plain.log"
            plain.write_text("")
            os.chmod(plain, 0o644)
            sa.set_log_file(plain)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    sa.say("three")
            finally:
                sa.set_log_file(None)
            self.assertEqual(os.stat(plain).st_mode & 0o777, 0o600)
            self.assertIn("three", plain.read_text())


class LogFileHardlinkTests(unittest.TestCase):
    def test_a_hard_link_to_another_file_is_refused(self):
        import contextlib
        import io
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            precious = sa.Path(d) / "precious"
            precious.write_text("keep\n")
            os.chmod(precious, 0o644)
            planted = sa.Path(d) / "sa.log"
            os.link(precious, planted)
            sa.set_log_file(planted)
            try:
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    sa.say("x")
            finally:
                sa.set_log_file(None)
            self.assertEqual(precious.read_text(), "keep\n")
            self.assertEqual(os.stat(precious).st_mode & 0o777, 0o644)  # mode untouched
            self.assertIn("can't be written", out.getvalue())


class LogFileFifoTests(unittest.TestCase):
    def test_a_named_pipe_is_refused_without_waiting_for_a_reader(self):
        import contextlib
        import io
        import os
        import tempfile
        import threading
        with tempfile.TemporaryDirectory() as d:
            fifo = sa.Path(d) / "sa.log"
            os.mkfifo(fifo)
            sa.set_log_file(fifo)
            out = io.StringIO()
            done = threading.Event()

            def write():
                with contextlib.redirect_stdout(out):
                    sa.say("x")
                done.set()

            threading.Thread(target=write, daemon=True).start()
            finished = done.wait(3)
            if not finished:  # unblock the stuck open (it holds the log lock) so the run can end
                reader = os.open(fifo, os.O_RDONLY | os.O_NONBLOCK)
                done.wait(3)
                os.close(reader)
            sa.set_log_file(None)
            self.assertTrue(finished, "say() blocked on a FIFO")
            self.assertIn("can't be written", out.getvalue())


class ReadOnlySettingTests(unittest.TestCase):
    def test_default_is_off(self):
        self.assertIs(sa.load_settings(base()).read_only, False)

    def test_true(self):
        self.assertIs(sa.load_settings(base(READ_ONLY=True)).read_only, True)

    def test_only_true_or_false(self):
        for bad in (1, "yes", None):
            with self.assertRaises(sa.SettingsError, msg=bad) as cm:
                sa.load_settings(base(READ_ONLY=bad))
            self.assertIn("READ_ONLY", str(cm.exception))

    def test_in_the_python_block_under_signing_in(self):
        from pathlib import Path
        py = (Path(__file__).resolve().parents[2] / "src/templates/head.py").read_text()
        self.assertIn("\nREAD_ONLY = False\n", py)
        signing = py.index("# ---- Signing in ----")
        network = py.index("# ---- Network ----")
        self.assertTrue(signing < py.index("\nREAD_ONLY = False\n") < network)
