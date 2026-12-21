# Terminal: the account's shell in a real pseudo-terminal, driven over a WebSocket by the server.
import errno
import fcntl
import json
import os
import pwd
import signal
import struct
import subprocess
import sys
import termios

TERMINAL_MAX = 8                  # terminals open at once
TERMINAL_MAX_PENDING = 1024 * 1024  # input waiting for a shell that isn't reading
# Runs in the child: the pty (stdin) becomes the controlling terminal of the new session, then
# the shell replaces this Python. Forking the threaded server itself (pty.fork) isn't safe.
_LAUNCH = ("import fcntl,os,sys,termios\n"
           "fcntl.ioctl(0, termios.TIOCSCTTY, 0)\n"
           "os.execv(sys.argv[1], [sys.argv[2]])\n")


class TerminalError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def _size_value(text, default):
    if text is None:
        return default
    if not (isinstance(text, str) and text.isdigit() and 1 <= int(text) <= 1000):
        raise TerminalError(400, "bad_request", "cols and rows are whole numbers from 1 to 1000.")
    return int(text)


def terminal_size(query):
    """(cols, rows) from the WebSocket URL's query, 80x24 when left out."""
    return _size_value(query.get("cols"), 80), _size_value(query.get("rows"), 24)


def _dimension(value):
    return type(value) is int and 1 <= value <= 1000


def parse_control(text):
    """A control message from the page: the resize dict, None for a type this version doesn't
    know (ignored), ValueError for anything malformed."""
    msg = json.loads(text)
    if not isinstance(msg, dict) or not isinstance(msg.get("type"), str):
        raise ValueError("a control message is an object with a type")
    if msg["type"] != "resize":
        return None
    if not (_dimension(msg.get("cols")) and _dimension(msg.get("rows"))):
        raise ValueError("resize needs cols and rows from 1 to 1000")
    return {"type": "resize", "cols": msg["cols"], "rows": msg["rows"]}


def terminal_shell(configured):
    """The shell to run: SHELL from the settings (an absolute path), or the account's own."""
    shell = configured
    if not shell:
        try:
            shell = pwd.getpwuid(os.getuid()).pw_shell
        except KeyError:
            shell = ""
        if not (shell and os.path.isabs(shell) and os.access(shell, os.X_OK)):
            shell = "/bin/sh"
    if not (os.path.isabs(shell) and os.path.isfile(shell) and os.access(shell, os.X_OK)):
        raise TerminalError(500, "no_shell", "The shell %s can't be started: set SHELL in the "
                            "settings to the full path of one that exists." % shell)
    return shell


def _utf8(value):
    return "utf-8" in value.lower() or "utf8" in value.lower()


def terminal_env(base, home):
    """The shell's environment: SimpleAdmin's own, with a colour terminal and a UTF-8 locale."""
    env = dict(base)
    env.update(TERM="xterm-256color", COLORTERM="truecolor", HOME=home)
    fallback = "en_US.UTF-8" if sys.platform == "darwin" else "C.UTF-8"
    if env.get("LC_ALL") and not _utf8(env["LC_ALL"]):
        env["LC_ALL"] = fallback
    if not any(_utf8(env.get(k, "")) for k in ("LC_ALL", "LC_CTYPE", "LANG")):
        env["LANG"] = fallback
    return env


class PtySession:
    """One shell in a pseudo-terminal. fd is the non-blocking master side."""

    def __init__(self, shell, cols, rows, cwd, env):
        master, slave = os.openpty()
        try:
            self._set_size(master, cols, rows)
            argv0 = "-" + os.path.basename(shell)  # a login shell, as a terminal app starts it
            self._proc = subprocess.Popen(
                [sys.executable or "python3", "-I", "-c", _LAUNCH, shell, argv0],
                stdin=slave, stdout=slave, stderr=slave, cwd=cwd, env=env,
                start_new_session=True, close_fds=True)
        except BaseException:
            os.close(master)
            raise
        finally:
            os.close(slave)
        os.set_blocking(master, False)
        self.fd = master
        self.pid = self._proc.pid
        self._pending = bytearray()
        self._code = None
        self._closed = False

    @staticmethod
    def _set_size(fd, cols, rows):
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

    def resize(self, cols, rows):
        if not self._closed:
            self._set_size(self.fd, cols, rows)  # the kernel tells the shell (SIGWINCH)

    @property
    def pending(self):
        return len(self._pending)

    def write(self, data):
        """Queue input and write what the pty takes now; returns what is still waiting."""
        if len(self._pending) + len(data) > TERMINAL_MAX_PENDING:
            raise OverflowError("too much input waiting")
        self._pending += data
        return self.flush()

    def flush(self):
        while self._pending and not self._closed:
            try:
                n = os.write(self.fd, self._pending)
            except (BlockingIOError, InterruptedError):
                break
            except OSError as exc:
                if exc.errno == errno.EIO:  # the shell has gone
                    self._pending.clear()
                    break
                raise
            del self._pending[:n]
        return len(self._pending)

    def read(self):
        """Output that is there now: bytes (b"" if none yet), or None once the shell has gone."""
        try:
            data = os.read(self.fd, 65536)
        except (BlockingIOError, InterruptedError):
            return b""
        except OSError as exc:
            if exc.errno == errno.EIO:  # Linux: every slave side is closed
                return None
            raise
        return data or None

    def poll(self):
        """The exit status once the shell has ended (minus the signal number if killed)."""
        if self._code is None:
            self._code = self._proc.poll()
        return self._code

    def close(self, grace=2.0):
        """End the shell (SIGHUP to its session's process group, SIGKILL after grace seconds),
        collect its exit status and close the pty. Safe to call twice."""
        if not self._closed:
            self._closed = True
            running = self.poll() is None
            if running:
                self._signal(signal.SIGHUP)
            # Closing the master hangs the terminal up: the kernel sends SIGHUP to the program in
            # the foreground (job control gives it its own process group), as when a window closes.
            try:
                os.close(self.fd)
            except OSError:
                pass
            if running:
                try:
                    self._code = self._proc.wait(grace)
                except subprocess.TimeoutExpired:
                    self._signal(signal.SIGKILL)
                    self._code = self._proc.wait()
        return self._code

    def _signal(self, sig):
        try:
            os.killpg(self.pid, sig)  # the shell leads its own session and process group
        except (ProcessLookupError, PermissionError):
            try:
                self._proc.send_signal(sig)
            except ProcessLookupError:
                pass
