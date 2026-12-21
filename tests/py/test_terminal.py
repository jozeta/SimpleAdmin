"""The Terminal backend's parts: sizes, control messages, the shell and a real pseudo-terminal."""
import os
import select
import sys
import tempfile
import time
import unittest

from tests.helpers import load_built_python

sa = load_built_python()


def read_until(session, marker, timeout=10.0):
    """Output from the pty until marker appears (bytes), or fail."""
    out = b""
    deadline = time.monotonic() + timeout
    while marker not in out:
        left = deadline - time.monotonic()
        if left <= 0:
            raise AssertionError(f"no {marker!r} in {out[-400:]!r}")
        r, _, _ = select.select([session.fd], [], [], left)
        if r:
            chunk = session.read()
            if chunk is None:
                break
            out += chunk
    return out


class PartsTests(unittest.TestCase):
    def test_size_from_the_query(self):
        self.assertEqual(sa.terminal_size({"cols": "100", "rows": "30"}), (100, 30))
        self.assertEqual(sa.terminal_size({}), (80, 24))
        self.assertEqual(sa.terminal_size({"cols": "1000", "rows": "1"}), (1000, 1))
        for bad in ({"cols": "0"}, {"rows": "1001"}, {"cols": "abc"}, {"cols": "-5"},
                    {"cols": "12.5"}, {"rows": ""}):
            with self.assertRaises(sa.TerminalError, msg=bad) as cm:
                sa.terminal_size(bad)
            self.assertEqual((cm.exception.status, cm.exception.code), (400, "bad_request"))

    def test_control_messages(self):
        self.assertEqual(sa.parse_control('{"type": "resize", "cols": 120, "rows": 40}'),
                         {"type": "resize", "cols": 120, "rows": 40})
        self.assertIsNone(sa.parse_control('{"type": "something-new"}'))  # ignored
        for bad in ("not json", "[]", '{"type": "resize", "cols": 0, "rows": 5}',
                    '{"type": "resize", "cols": "80", "rows": 24}',
                    '{"type": "resize", "cols": true, "rows": 24}', '{"cols": 80}'):
            with self.assertRaises(ValueError, msg=bad):
                sa.parse_control(bad)

    def test_the_shell(self):
        self.assertEqual(sa.terminal_shell("/bin/sh"), "/bin/sh")
        # Empty: the account's login shell, which must exist.
        shell = sa.terminal_shell("")
        self.assertTrue(os.path.isabs(shell) and os.access(shell, os.X_OK), shell)
        with self.assertRaises(sa.TerminalError) as cm:
            sa.terminal_shell("/no/such/shell")
        self.assertEqual(cm.exception.code, "no_shell")
        with self.assertRaises(sa.TerminalError):
            sa.terminal_shell("zsh")  # a path, not a name to look up

    def test_environment(self):
        env = sa.terminal_env({"PATH": "/bin", "LANG": "sv_SE.UTF-8"}, "/home/x")
        self.assertEqual(env["TERM"], "xterm-256color")
        self.assertEqual(env["COLORTERM"], "truecolor")
        self.assertEqual(env["LANG"], "sv_SE.UTF-8")
        self.assertEqual(env["HOME"], "/home/x")
        bare = sa.terminal_env({"PATH": "/bin"}, "/home/x")
        self.assertIn("UTF-8", bare["LANG"])
        c = sa.terminal_env({"PATH": "/bin", "LC_ALL": "C"}, "/home/x")
        self.assertIn("UTF-8", c["LC_ALL"])  # a non-UTF-8 LC_ALL would override any LANG


class PtyTests(unittest.TestCase):
    def start(self, cols=100, rows=30):
        home = tempfile.mkdtemp()
        self.addCleanup(lambda: os.path.isdir(home) and __import__("shutil").rmtree(home))
        env = sa.terminal_env({"PATH": "/usr/bin:/bin", "PS1": "$ "}, home)
        session = sa.PtySession("/bin/sh", cols, rows, home, env)
        self.addCleanup(session.close)
        return session, home

    def test_a_real_terminal_of_the_right_size_in_home(self):
        session, home = self.start()
        session.write(b"stty size; pwd; ( : </dev/tty ) && echo CTTY_OK; echo X$((40+2))\n")
        out = read_until(session, b"X42")
        self.assertIn(b"30 100", out)
        self.assertIn(home.encode(), out)
        self.assertIn(b"CTTY_OK", out)  # the pty is the shell's controlling terminal
        session.resize(120, 40)
        session.write(b"stty size; echo Y$((1+1))\n")
        self.assertIn(b"40 120", read_until(session, b"Y2"))

    def test_exit_code_and_end(self):
        session, _ = self.start()
        session.write(b"exit 3\n")
        deadline = time.monotonic() + 10
        # Output is read meanwhile, as the server does: macOS holds a closing terminal until
        # what it printed has been read.
        while session.poll() is None and time.monotonic() < deadline:
            if select.select([session.fd], [], [], 0.05)[0] and session.read() is None:
                time.sleep(0.05)
        self.assertEqual(session.poll(), 3)

    def test_close_ends_a_running_shell(self):
        session, _ = self.start()
        session.write(b"echo READY\n")
        read_until(session, b"READY")
        pid = session.pid
        code = session.close()
        self.assertIsNotNone(code)
        with self.assertRaises(ProcessLookupError):
            os.kill(pid, 0)  # gone and reaped
        self.assertEqual(session.close(), code)  # a second close changes nothing

    def test_close_ends_the_program_in_the_foreground(self):
        session, _ = self.start()
        marker = str(7700000 + os.getpid() % 100000)
        session.write(("echo GO; exec 2>&1; sleep " + marker + "\n").encode())
        read_until(session, b"GO")
        time.sleep(0.5)
        session.close()
        time.sleep(0.5)
        left = os.popen(f"pgrep -f 'sleep {marker}'").read().split()
        for pid in left:
            os.kill(int(pid), 9)
        self.assertEqual(left, [])

    def test_ignoring_sighup_still_ends(self):
        session, _ = self.start()
        session.write(b"trap '' HUP; echo TRAPPED\n")
        read_until(session, b"TRAPPED")
        start = time.monotonic()
        session.close(grace=0.5)
        self.assertLess(time.monotonic() - start, 5)
        with self.assertRaises(ProcessLookupError):
            os.kill(session.pid, 0)

    @unittest.skipUnless(sys.platform.startswith(("linux", "darwin")), "POSIX pty")
    def test_input_waits_instead_of_blocking(self):
        session, _ = self.start()
        session.write(b"sleep 30\n")  # the shell isn't reading now
        big = b"x" * 300000
        start = time.monotonic()
        left = session.write(big)
        self.assertLess(time.monotonic() - start, 2)  # never blocks
        self.assertGreater(left, 0)  # what didn't fit waits in the buffer
        self.assertEqual(session.pending, left)
