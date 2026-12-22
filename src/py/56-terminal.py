# Terminal: the account's shell in a real pseudo-terminal, driven over a WebSocket by the server.
import errno
import fcntl
import json
import os
import pwd
import re
import signal
import stat
import struct
import subprocess
import sys
import tempfile
import termios
import threading
import time
import unicodedata
from pathlib import Path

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
    if not (isinstance(text, str) and text.isascii() and text.isdigit()
            and 1 <= int(text) <= 1000):
        raise TerminalError(400, "bad_request", "cols and rows are whole numbers from 1 to 1000.")
    return int(text)


def terminal_size(query):
    """(cols, rows) from the WebSocket URL's query, 80x24 when left out."""
    return _size_value(query.get("cols"), 80), _size_value(query.get("rows"), 24)


# What a terminal answers by itself to queries in its output (cursor position, status, device
# attributes, modes, window size, focus, colours, settings): sent like keystrokes but typed by no
# one, so not activity. The same rule as REPORT in src/ui/js/terminal.js (bytes here: C1
# characters arrive as UTF-8).
_REPORT = re.compile(
    # cursor position, status, device attributes, window size (CSI 18 t), modes (DECRQM)
    rb"(?:\x1b\[[?>]?[0-9;]*(?:[Rnct]|\$y)"
    rb"|\x1b\[[IO]"                           # focus in / out
    rb"|\x1b\][^\x00-\x1f\x7f]*(?:\x07|\x1b\\)"   # OSC answers (colours), no control inside
    rb"|\x1bP[^\x00-\x1f\x7f]*\x1b\\)+")          # DCS answers (settings), no control inside


def is_terminal_report(data):
    """True if data is nothing but the terminal's own answers to queries."""
    return bool(data) and _REPORT.fullmatch(data) is not None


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
        """End the shell and the program in its foreground: SIGHUP to both process groups,
        SIGKILL after grace seconds to whichever is still there. Collects the shell's exit
        status and closes the pty. Safe to call twice. Programs the user detached (nohup,
        disown, a background job the shell doesn't hang up) keep running, as after closing an
        SSH session."""
        if not self._closed:
            self._closed = True
            groups = {self.pid}  # the shell leads its own session and process group
            try:
                foreground = os.tcgetpgrp(self.fd)  # job control: the foreground job's own group
            except OSError:
                foreground = 0
            # 0 (no foreground group yet) would mean "my own group" to killpg: only a real,
            # foreign group is ever signalled, never SimpleAdmin's.
            if foreground > 1 and foreground != os.getpgrp():
                groups.add(foreground)
            if self.poll() is None or len(groups) > 1:
                for group in groups:
                    self._signal(group, signal.SIGHUP)
            # Closing the master hangs the terminal up as well, as when a window closes.
            try:
                os.close(self.fd)
            except OSError:
                pass
            deadline = time.monotonic() + grace
            if self.poll() is None:
                try:
                    self._code = self._proc.wait(grace)
                except subprocess.TimeoutExpired:
                    pass
            while any(self._alive(g) for g in groups) and time.monotonic() < deadline:
                time.sleep(0.05)
            for group in groups:
                if self._alive(group):
                    self._signal(group, signal.SIGKILL)
            if self._code is None:
                self._code = self._proc.wait()
        return self._code

    def _alive(self, group):
        if group <= 1 or group == os.getpgrp():
            return False
        if group == self.pid and self.poll() is not None:
            return False  # reaped: the number may already belong to someone else
        try:
            os.killpg(group, 0)
            return True
        except (ProcessLookupError, PermissionError):
            return False

    def _signal(self, group, sig):
        if group <= 1 or group == os.getpgrp():
            return
        try:
            os.killpg(group, sig)
        except (ProcessLookupError, PermissionError):
            if group == self.pid and self.poll() is None:
                try:
                    self._proc.send_signal(sig)
                except ProcessLookupError:
                    pass


# ---- Saved commands: a short list kept in STATE_DIR, pasted into the shell from the page.
COMMANDS_FILE = "terminal-commands.json"
COMMANDS_MAX = 50
COMMAND_NAME_MAX = 60
COMMAND_TEXT_MAX = 2000


def _has_control(text):
    """True if text holds a control character other than tab (newlines included: a saved command
    is pasted, never run, so it can't carry its own Enter)."""
    return any(ch != "\t" and unicodedata.category(ch) == "Cc" for ch in text)


def check_commands(commands):
    """The list of {"name", "command"} as sent, or TerminalError 400 saying what is wrong."""
    def bad(message):
        return TerminalError(400, "bad_request", message)

    if not isinstance(commands, list):
        raise bad("Send commands as a list.")
    if len(commands) > COMMANDS_MAX:
        raise bad("At most %d commands can be saved." % COMMANDS_MAX)
    out = []
    for n, entry in enumerate(commands, 1):
        if not (isinstance(entry, dict) and set(entry) == {"name", "command"}
                and isinstance(entry["name"], str) and isinstance(entry["command"], str)):
            raise bad("Command %d: send it as {\"name\": ..., \"command\": ...}." % n)
        name, command = entry["name"], entry["command"]
        if not name.strip() or len(name) > COMMAND_NAME_MAX:
            raise bad("Command %d: the name is 1 to %d characters." % (n, COMMAND_NAME_MAX))
        if not command.strip() or len(command) > COMMAND_TEXT_MAX:
            raise bad("Command %d: the command is 1 to %d characters." % (n, COMMAND_TEXT_MAX))
        if _has_control(name) or _has_control(command):
            raise bad("Command %d: control characters (such as a line break) can't be saved; "
                      "a tab can." % n)
        out.append({"name": name, "command": command})
    return out


class CommandStore:
    """STATE_DIR/terminal-commands.json, {"version": N, "commands": [...]}. Every save replaces
    the whole list and needs the version it was based on, so a page with an old copy can't undo
    another page's change. The file is written owner-only and swapped in at once, as the
    certificate is, and never read through a link."""

    def __init__(self, state_dir):
        self.state_dir = Path(state_dir)
        self._lock = threading.Lock()

    @property
    def path(self):
        return self.state_dir / COMMANDS_FILE

    def _load(self):
        empty = {"version": 0, "commands": []}
        try:
            fd = os.open(str(self.path), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                         | getattr(os, "O_NONBLOCK", 0))
        except OSError:
            return empty
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                return empty
            with os.fdopen(fd, "r", encoding="utf-8") as f:
                fd = None
                data = json.load(f)
            version = data["version"]
            if type(version) is not int or version < 0:
                return empty
            return {"version": version, "commands": check_commands(data["commands"])}
        except (OSError, ValueError, KeyError, TypeError, TerminalError):
            # Damaged (edited by hand): read as empty, and the next save replaces it.
            return empty
        finally:
            if fd is not None:
                os.close(fd)

    def read(self):
        with self._lock:
            return self._load()

    def replace(self, version, commands):
        """Save commands in place of the list at `version`; the new {"version", "commands"}."""
        commands = check_commands(commands)
        with self._lock:
            current = self._load()
            if version != current["version"]:
                raise TerminalError(409, "stale", "The saved commands were changed on another "
                                    "page. Load them again, then make your change.")
            saved = {"version": current["version"] + 1, "commands": commands}
            try:
                self._write(saved)
            except OSError as exc:
                raise TerminalError(500, "save_failed", "The commands could not be saved in %s "
                                    "(%s)." % (self.state_dir, exc.strerror or exc)) from None
            return saved

    def _write(self, data):
        self.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        os.chmod(str(self.state_dir), 0o700)
        fd, tmp = tempfile.mkstemp(prefix="commands-", suffix=".tmp", dir=str(self.state_dir))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:  # mkstemp makes it 0600
                json.dump(data, f)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, str(self.path))  # replaces a link itself, never what it points to
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
