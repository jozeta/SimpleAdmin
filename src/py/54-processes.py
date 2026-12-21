# Processes section: the process list, ending a process and starting a command
# (docs/superpowers/specs/2026-12-21-processes-design.md). Linux reads /proc; macOS runs ps.
# A command is started as an argument list, never through a shell.
import os
import pwd
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time

MAX_COMMAND = 4096          # characters in a command line for "Start a command"
FIRST_SAMPLE_S = 0.25       # Linux: CPU on the first listing is measured over this long
PS = "/bin/ps"
PS_TIMEOUT_S = 10


class ProcessError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code


def parse_linux_stat(line):
    """The fields SimpleAdmin needs from one /proc/<pid>/stat line. The name sits in
    parentheses and may hold spaces and parentheses itself, so it ends at the last ')'."""
    head, _, rest = line.rpartition(")")
    pid, _, name = head.partition(" (")
    f = rest.split()
    # f[0] is field 3 (state): field n is f[n - 3].
    return {"pid": int(pid), "name": name, "ppid": int(f[1]), "ticks": int(f[11]) + int(f[12]),
            "start": f[19], "rss_pages": int(f[21])}


def parse_linux_status(text):
    """{tgid, uid} from /proc/<pid>/status: the process a thread belongs to, and the real user
    (the /proc/<pid> folder's owner is root for processes that made themselves non-dumpable,
    such as ssh-agent)."""
    out = {"tgid": None, "uid": None}
    for line in text.splitlines():
        key, _, value = line.partition(":")
        if key == "Tgid" and value.split():
            out["tgid"] = int(value.split()[0])
        elif key == "Uid" and value.split():
            out["uid"] = int(value.split()[0])
    return out


def parse_macos_ps(main, args, user_of):
    """Rows from `ps -o pid=,ppid=,uid=,pcpu=,rss=,lstart=,comm=` and `ps -o pid=,args=`."""
    commands = {}
    for line in args.splitlines():
        pid, _, command = line.strip().partition(" ")
        if pid.isdigit():
            commands[int(pid)] = command.strip()
    rows = []
    for line in main.splitlines():
        parts = line.split(None, 10)
        if len(parts) < 11 or not parts[0].isdigit():
            continue
        pid, ppid, uid, pcpu, rss = parts[:5]
        path = parts[10].strip()
        rows.append({"pid": int(pid), "ppid": int(ppid),
                     "name": path.rsplit("/", 1)[-1] or path,
                     "user": user_of(int(uid)) or uid,
                     "cpu_pct": float(pcpu), "mem": int(rss) * 1024,
                     "command": commands.get(int(pid), path),
                     # lstart, as ps writes it ("Fri Nov  6 08:15:49 2026"): the PID-reuse check
                     "start": "%s %s %2s %s %s" % tuple(parts[5:10]),
                     # comm is the program's full path, or only a name (kernel_task)
                     "path": path if path.startswith("/") else None})
    return rows


_libproc = None


def macos_program_path(pid):
    """The full path of a macOS process's program (libproc's proc_pidpath), or None."""
    global _libproc
    import ctypes
    try:
        if _libproc is None:
            lib = ctypes.CDLL("/usr/lib/libproc.dylib")
            lib.proc_pidpath.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_uint32]
            _libproc = lib
        buf = ctypes.create_string_buffer(4096)
        n = _libproc.proc_pidpath(pid, buf, 4096)
    except (OSError, AttributeError):
        return None
    if n <= 0:
        return None
    path = buf.raw[:n].decode("utf-8", "replace")
    return path if path.startswith("/") else None


def linux_program_path(exe, its_root, own_root):
    """The /proc/<pid>/exe link as a path here, or None: deleted, unknown, or named inside
    another root (a container or chroot), where the same path is another file."""
    if not exe or not exe.startswith("/") or exe.endswith(" (deleted)"):
        return None
    return exe if its_root is not None and its_root == own_root else None


def files_path_of(path, root):
    """`path` (a full path, already resolved) relative to the folder `root` as Files names it
    ("usr/bin/python3"), or None when it isn't inside root."""
    if not path or not path.startswith("/"):
        return None
    root = root.rstrip("/")
    if root and not path.startswith(root + "/"):
        return None
    return path[len(root) + 1:] or None


def split_command(command):
    """A command line split as a shell would split it, for running without one."""
    if not isinstance(command, str) or "\x00" in command or len(command) > MAX_COMMAND:
        raise ProcessError(400, "bad_command", "Write the command as one line of at most %d "
                                               "characters." % MAX_COMMAND)
    try:
        args = shlex.split(command)
    except ValueError:
        raise ProcessError(400, "bad_command", "A quote in the command isn't closed.") from None
    if not args:
        raise ProcessError(400, "bad_command", "Write a command to start.")
    return args


class Processes:
    def __init__(self, elevated, home=None):
        self._elevated = elevated
        self._home = home or os.path.expanduser("~")  # where started commands run
        self._lock = threading.Lock()
        self._prev = None  # Linux: ({pid: (start, ticks)}, monotonic time) of the last listing
        self._users = {}

    # ---- listing

    def _user(self, uid):
        if uid not in self._users:
            try:
                self._users[uid] = pwd.getpwuid(uid).pw_name
            except KeyError:
                self._users[uid] = str(uid)
        return self._users[uid]

    def listing(self):
        rows = self._linux() if sys.platform.startswith("linux") else self._macos()
        return {"me": self._user(os.geteuid()), "elevated": bool(self._elevated()),
                "total_mem": _total_mem(), "processes": rows}

    def _linux_read(self):
        out = {}
        st = os.stat("/")
        own_root = (st.st_dev, st.st_ino)
        for entry in os.listdir("/proc"):
            if not entry.isdigit():
                continue
            try:
                with open("/proc/%s/stat" % entry, encoding="utf-8", errors="replace") as f:
                    row = parse_linux_stat(f.read())
                with open("/proc/%s/status" % entry, encoding="utf-8", errors="replace") as f:
                    uid = parse_linux_status(f.read())["uid"]
                if uid is None:
                    uid = os.stat("/proc/" + entry).st_uid
                with open("/proc/%s/cmdline" % entry, "rb") as f:
                    argv = f.read().rstrip(b"\x00").split(b"\x00")
            except (OSError, ValueError, IndexError):
                continue  # gone meanwhile, or unreadable
            row["uid"] = uid
            row["command"] = " ".join(a.decode("utf-8", "replace") for a in argv if a)
            try:
                exe = os.readlink("/proc/%s/exe" % entry)  # another user's: only as root
                st = os.stat("/proc/%s/root" % entry)
                its_root = (st.st_dev, st.st_ino)
            except OSError:
                exe = its_root = None
            row["path"] = linux_program_path(exe, its_root, own_root)
            out[row["pid"]] = row
        return out, time.monotonic()

    def _linux(self):
        with self._lock:
            if self._prev is None:
                self._prev = self._linux_read()
                time.sleep(FIRST_SAMPLE_S)
            before, then = self._prev
            now_rows, now = self._linux_read()
            self._prev = now_rows, now
        hz = os.sysconf("SC_CLK_TCK")
        page = os.sysconf("SC_PAGE_SIZE")
        span = max(now - then, 1e-3) * hz
        rows = []
        for pid, r in now_rows.items():
            old = before.get(pid)
            used = r["ticks"] - old["ticks"] if old and old["start"] == r["start"] else 0
            rows.append({"pid": pid, "ppid": r["ppid"], "name": r["name"],
                         "user": self._user(r["uid"]),
                         "cpu_pct": round(max(used, 0) * 100.0 / span, 1),
                         "mem": r["rss_pages"] * page,
                         "command": r["command"] or "[%s]" % r["name"], "start": r["start"],
                         "path": r["path"]})
        return rows

    def _ps(self, *columns):
        proc = subprocess.run([PS, "-axww", "-o", ",".join(c + "=" for c in columns)],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=PS_TIMEOUT_S, env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"})
        return proc.stdout.decode("utf-8", "replace")

    def _macos(self):
        main = self._ps("pid", "ppid", "uid", "pcpu", "rss", "lstart", "comm")
        args = self._ps("pid", "args")
        rows = parse_macos_ps(main, args, self._user)
        for row in rows:  # ps gives only the name for a program started by name ("sleep")
            row["path"] = macos_program_path(row["pid"]) or row["path"]
        return rows

    def _start_of(self, pid):
        """The start token of pid now, or None when there is no such process. On Linux a
        thread's ID opens in /proc too, but signalling it would hit its whole process (perhaps
        SimpleAdmin's own): only a process's own ID counts."""
        if sys.platform.startswith("linux"):
            try:
                with open("/proc/%d/status" % pid, encoding="utf-8", errors="replace") as f:
                    tgid = parse_linux_status(f.read())["tgid"]
                if tgid != pid:
                    return None
                with open("/proc/%d/stat" % pid, encoding="utf-8", errors="replace") as f:
                    return parse_linux_stat(f.read())["start"]
            except (OSError, ValueError, IndexError):
                return None
        proc = subprocess.run([PS, "-o", "lstart=", "-p", str(pid)], stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=PS_TIMEOUT_S,
                              env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"})
        parts = proc.stdout.decode("utf-8", "replace").split()
        return "%s %s %2s %s %s" % tuple(parts) if len(parts) == 5 else None

    # ---- ending

    def end(self, pid, start, force):
        if type(pid) is not int or pid < 0 or not isinstance(start, str) \
                or type(force) is not bool:
            raise ProcessError(400, "bad_request", "Send pid as a whole number, start as text "
                                                   "and force as true or false.")
        if pid <= 1 or pid in (os.getpid(), os.getppid()):
            raise ProcessError(400, "protected", "This process keeps the system or SimpleAdmin "
                                                 "running, so it can't be ended here.")
        now = self._start_of(pid)
        if now is None:
            raise ProcessError(404, "not_found", "That process has already ended.")
        if now != start:
            raise ProcessError(409, "changed", "That process has ended and its number now "
                                               "belongs to another one. Refresh the list.")
        try:
            os.kill(pid, signal.SIGKILL if force else signal.SIGTERM)
        except ProcessLookupError:
            raise ProcessError(404, "not_found", "That process has already ended.") from None
        except PermissionError:
            if not self._elevated():
                raise ProcessError(403, "not_elevated", "This process belongs to another user. "
                                   "Run SimpleAdmin as administrator / root to end it.") from None
            raise ProcessError(403, "permission_denied", "The system doesn't allow ending this "
                                                         "process.") from None

    # ---- starting

    def _program(self, name):
        """The absolute path of the program to run, checked where it will run: a relative path
        from the home folder (the command's working folder), a bare name on PATH without its
        relative entries ("", "."), which would also point into a different folder."""
        if name == "~" or name.startswith("~/"):
            name = os.path.join(self._home, name[2:])  # as a shell would expand it
        if "/" in name:
            path = name if os.path.isabs(name) else os.path.join(self._home, name)
            ok = os.path.isfile(path) and os.access(path, os.X_OK)
            return os.path.abspath(path) if ok else None
        dirs = [d for d in os.environ.get("PATH", os.defpath).split(os.pathsep)
                if d and os.path.isabs(d)]
        return shutil.which(name, path=os.pathsep.join(dirs))

    def start(self, command):
        args = split_command(command)
        program = self._program(args[0])
        if program is None:
            raise ProcessError(404, "not_found", "There is no program called %s." % args[0])
        try:
            child = subprocess.Popen(args, executable=program, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                     cwd=self._home, start_new_session=True,
                                     close_fds=True)
        except PermissionError:
            raise ProcessError(403, "permission_denied", "You may not run %s." % args[0]) \
                from None
        except OSError as exc:
            raise ProcessError(400, "bad_command", "%s couldn't be started: %s."
                               % (args[0], exc.strerror or exc)) from None
        # Collect its exit status when it ends, so it doesn't linger as a zombie.
        threading.Thread(target=child.wait, daemon=True).start()
        return child.pid


def _total_mem():
    try:
        return os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except (ValueError, OSError):
        return 0
