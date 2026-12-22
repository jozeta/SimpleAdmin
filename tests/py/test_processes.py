"""The Processes section's backend (src/py/54-processes.py): listing, ending and starting."""
import sys
import unittest

if sys.platform == "win32":
    raise unittest.SkipTest("the macOS/Linux server needs pwd and grp, which Windows lacks")

import os
import pwd
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from tests.helpers import load_built_python

sa = load_built_python()
ME = pwd.getpwuid(os.geteuid()).pw_name


class ParseTests(unittest.TestCase):
    def test_linux_stat_line_with_a_name_holding_parens_and_spaces(self):
        fields = ["S", "1", "1", "1", "0", "-1", "4194560", "100", "0", "0", "0",
                  "250", "50", "0", "0", "20", "0", "1", "0", "98765", "12345678", "321"]
        line = "4321 (my (odd) prog) " + " ".join(fields) + " 0 0 0\n"
        self.assertEqual(sa.parse_linux_stat(line),
                         {"pid": 4321, "name": "my (odd) prog", "ppid": 1, "ticks": 300,
                          "start": "98765", "rss_pages": 321})

    def test_macos_ps_output(self):
        main = ("    1     0     0   0.7  31312 Fri Nov 20 08:10:17 2026     /sbin/launchd\n"
                "  788     1   501  12.5 103936 Fri Nov  6 08:15:49 2026     "
                "/Applications/My App.app/Contents/MacOS/My App\n")
        args = "    1 /sbin/launchd\n  788 /Applications/My App.app/Contents/MacOS/My App -x\n"
        users = {0: "root", 501: "zeta"}
        rows = sa.parse_macos_ps(main, args, users.get)
        self.assertEqual(rows[1], {"pid": 788, "ppid": 1, "name": "My App", "user": "zeta",
                                   "cpu_pct": 12.5, "mem": 103936 * 1024,
                                   "command": "/Applications/My App.app/Contents/MacOS/My App -x",
                                   "start": "Fri Nov  6 08:15:49 2026",
                                   "path": "/Applications/My App.app/Contents/MacOS/My App"})
        self.assertEqual(rows[0]["name"], "launchd")
        self.assertEqual(rows[0]["path"], "/sbin/launchd")

    def test_a_program_in_another_root_is_not_named(self):
        # a container's or chroot's /usr/bin/x is not the host's /usr/bin/x
        self.assertEqual(sa.linux_program_path("/usr/bin/x", (1, 2), (1, 2)), "/usr/bin/x")
        self.assertIsNone(sa.linux_program_path("/usr/bin/x", (9, 9), (1, 2)))
        self.assertIsNone(sa.linux_program_path("/usr/bin/x", None, (1, 2)))  # can't tell
        self.assertIsNone(sa.linux_program_path("/usr/bin/x (deleted)", (1, 2), (1, 2)))
        self.assertIsNone(sa.linux_program_path(None, (1, 2), (1, 2)))

    def test_files_path_of_a_program(self):
        rel = sa.files_path_of
        self.assertEqual(rel("/usr/bin/python3", "/"), "usr/bin/python3")
        self.assertEqual(rel("/home/me/bin/tool", "/home/me"), "bin/tool")
        self.assertIsNone(rel("/home/meme/tool", "/home/me"))  # not inside, only a similar name
        self.assertIsNone(rel("/usr/bin/x", "/home/me"))
        self.assertIsNone(rel(None, "/"))
        self.assertIsNone(rel("kernel_task", "/"))  # no full path

    def test_linux_status_gives_the_real_owner_and_the_process_id(self):
        text = ("Name:\tssh-agent\nUmask:\t0077\nState:\tS (sleeping)\nTgid:\t812\n"
                "Ngid:\t0\nPid:\t815\nPPid:\t1\nUid:\t1000\t1000\t1000\t1000\n")
        self.assertEqual(sa.parse_linux_status(text), {"tgid": 812, "uid": 1000})
        self.assertEqual(sa.parse_linux_status("Name:\tx\n"), {"tgid": None, "uid": None})

    def test_command_splitting(self):
        self.assertEqual(sa.split_command('sleep 5; touch "a b"'),
                         ["sleep", "5;", "touch", "a b"])
        for bad in ("", "   ", 'echo "open', "x" * (sa.MAX_COMMAND + 1), "a\x00b"):
            with self.subTest(bad=bad[:20]), self.assertRaises(sa.ProcessError) as cm:
                sa.split_command(bad)
            self.assertEqual(cm.exception.code, "bad_command")


class Live(unittest.TestCase):
    """Against this machine's real processes."""

    def setUp(self):
        self.procs = sa.Processes(elevated=lambda: os.geteuid() == 0)

    def spawn(self, *args):
        child = subprocess.Popen(args or ("sleep", "30"))
        self.addCleanup(lambda: (child.poll() is None and child.kill(), child.wait()))
        return child

    def row(self, pid):
        for row in self.procs.listing()["processes"]:
            if row["pid"] == pid:
                return row
        return None

    def refused(self, code, fn, *args):
        with self.assertRaises(sa.ProcessError) as cm:
            fn(*args)
        self.assertEqual(cm.exception.code, code)

    def test_listing_shape(self):
        body = self.procs.listing()
        self.assertEqual(body["me"], ME)
        self.assertIsInstance(body["elevated"], bool)
        self.assertGreater(body["total_mem"], 0)
        mine = [r for r in body["processes"] if r["pid"] == os.getpid()]
        self.assertEqual(len(mine), 1)
        row = mine[0]
        self.assertEqual(row["user"], ME)
        self.assertIn("python", row["name"].lower())
        self.assertIn("unittest", row["command"])
        self.assertIsInstance(row["cpu_pct"], float)
        self.assertGreater(row["mem"], 0)
        self.assertTrue(row["start"])

    def test_end_a_process(self):
        child = self.spawn()
        row = self.row(child.pid)
        self.procs.end(child.pid, row["start"], False)
        self.assertEqual(child.wait(5), -15)

    def test_force_end(self):
        child = self.spawn(sys.executable, "-c",
                           "import signal,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
                           "time.sleep(30)")
        time.sleep(0.3)
        row = self.row(child.pid)
        self.procs.end(child.pid, row["start"], True)
        self.assertEqual(child.wait(5), -9)

    def test_end_refusals(self):
        child = self.spawn()
        self.refused("changed", self.procs.end, child.pid, "not its start", False)
        self.assertIsNone(child.poll())
        for pid in (1, 0, os.getpid(), os.getppid()):
            with self.subTest(pid=pid):
                self.refused("protected", self.procs.end, pid, "x", False)
        for pid in ("12", -5, True, 2.5, None):
            with self.subTest(pid=pid):
                self.refused("bad_request", self.procs.end, pid, "x", False)
        self.refused("bad_request", self.procs.end, child.pid, 5, False)
        gone = self.spawn("true")
        gone.wait()
        self.refused("not_found", self.procs.end, gone.pid, "x", False)

    @unittest.skipIf(os.geteuid() == 0, "root may end anything")
    def test_another_users_process_needs_admin(self):
        protected = {1, os.getpid(), os.getppid()}
        other = next((r for r in self.procs.listing()["processes"]
                      if r["user"] != ME and r["pid"] not in protected), None)
        if other is None:
            self.skipTest("no other user's process here")
        self.refused("not_elevated", self.procs.end, other["pid"], other["start"], False)

    def test_start_runs_an_argument_list_never_a_shell(self):
        with tempfile.TemporaryDirectory() as d:
            marker = os.path.join(d, "made")
            pid = self.procs.start(f"sleep 30; touch {marker}")
            self.addCleanup(lambda: _kill(pid))
            time.sleep(0.5)
            self.assertFalse(os.path.exists(marker))
        pid = self.procs.start("sleep 30")
        self.addCleanup(lambda: _kill(pid))
        row = self.row(pid)
        self.assertIsNotNone(row)
        self.assertEqual(row["command"], "sleep 30")

    def test_a_relative_program_is_the_one_in_the_home_folder(self):
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as here:
            for folder in (home, here):
                script = os.path.join(folder, "t.sh")
                with open(script, "w") as f:
                    f.write("#!/bin/sh\ntouch \"$(dirname \"$0\")/ran\"\n")
                os.chmod(script, 0o755)
            procs = sa.Processes(elevated=lambda: False, home=home)
            old = os.getcwd()
            os.chdir(here)
            self.addCleanup(os.chdir, old)
            procs.start("./t.sh")
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline and not os.path.exists(os.path.join(home, "ran")):
                time.sleep(0.05)
            self.assertTrue(os.path.exists(os.path.join(home, "ran")))
            self.assertFalse(os.path.exists(os.path.join(here, "ran")))
            os.remove(os.path.join(home, "t.sh"))
            self.refused("not_found", procs.start, "./t.sh")
            with mock.patch.dict(os.environ, {"PATH": ".:" + os.environ.get("PATH", "")}):
                self.refused("not_found", procs.start, "t.sh")  # "." on PATH is not looked in
            with open(os.path.join(home, "u.sh"), "w") as f:
                f.write("#!/bin/sh\ntouch \"$(dirname \"$0\")/ran2\"\n")
            os.chmod(os.path.join(home, "u.sh"), 0o755)
            with mock.patch.dict(os.environ, {"HOME": home}):
                procs.start("~/u.sh")
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline and not os.path.exists(os.path.join(home, "ran2")):
                time.sleep(0.05)
            self.assertTrue(os.path.exists(os.path.join(home, "ran2")))

    @unittest.skipUnless(sys.platform.startswith("linux"), "thread IDs in /proc are Linux")
    def test_a_thread_id_is_not_a_process(self):
        import threading
        ready, done = threading.Event(), threading.Event()
        box = {}

        def run():
            box["tid"] = threading.get_native_id()
            ready.set()
            done.wait(10)
        t = threading.Thread(target=run)
        t.start()
        self.addCleanup(lambda: (done.set(), t.join()))
        ready.wait(5)
        tid = box["tid"]
        with open(f"/proc/{tid}/stat") as f:
            start = sa.parse_linux_stat(f.read())["start"]
        self.refused("not_found", self.procs.end, tid, start, True)

    def test_start_refusals(self):
        self.refused("not_found", self.procs.start, "no-such-program-sa-test --x")
        self.refused("bad_command", self.procs.start, 'echo "open')


def _kill(pid):
    try:
        os.kill(pid, 9)
    except ProcessLookupError:
        pass


if __name__ == "__main__":
    unittest.main()
