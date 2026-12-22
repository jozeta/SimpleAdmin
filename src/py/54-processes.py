# Processes section: the process list, ending a process and starting a command
# (docs/superpowers/specs/2026-12-21-processes-design.md). Linux reads /proc; macOS runs ps.
# A command is started as an argument list, never through a shell.
import os
import pwd
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time

MAX_COMMAND = 4096          # characters in a command line for "Start a command"
FIRST_SAMPLE_S = 0.25       # Linux: CPU on the first listing is measured over this long
PS = "/bin/ps"
PS_TIMEOUT_S = 10
LSOF = "/usr/sbin/lsof"     # ships with macOS
LSOF_TIMEOUT_S = 15
PROC = "/proc"
MAX_OPEN_FILES = 200        # open files listed in a process's details
# A command line is a local user's argv, up to megabytes: read at most this many bytes of it,
# and end a longer one with CUT_MARK
LIST_COMMAND_MAX = 4096     # in the listing
INFO_COMMAND_MAX = 256 * 1024  # in a process's details
CUT_MARK = " …"
NO_FILES_NOTE = "Run as root to see this program's open files."
# /proc/net/tcp's st column
TCP_STATES = {"01": "established", "02": "syn_sent", "03": "syn_recv", "04": "fin_wait1",
              "05": "fin_wait2", "06": "time_wait", "07": "close", "08": "close_wait",
              "09": "last_ack", "0A": "listen", "0B": "closing"}
# lsof's TST= names, as /proc names them
LSOF_STATES = {"fin_wait_1": "fin_wait1", "fin_wait_2": "fin_wait2", "syn_received": "syn_recv",
               "closed": "close"}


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


def read_cmdline(path, limit):
    """/proc/<pid>/cmdline as one line, at most limit bytes of it read; a longer one ends
    in CUT_MARK."""
    with open(path, "rb") as f:
        data = f.read(limit + 1)
    cut = len(data) > limit
    argv = data[:limit].rstrip(b"\x00").split(b"\x00")
    command = " ".join(a.decode("utf-8", "replace") for a in argv if a)
    return command + CUT_MARK if cut else command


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


# ---- ports and connections

def _proc_net_address(text, family, little):
    """("127.0.0.1", 8443) from /proc/net's "0100007F:20FB": the address is in the kernel's
    byte order per 32-bit word."""
    host, port = text.split(":")
    raw = bytes.fromhex(host)
    if len(raw) != (4 if family == 4 else 16):
        raise ValueError(text)
    if little:
        raw = b"".join(raw[i:i + 4][::-1] for i in range(0, len(raw), 4))
    return socket.inet_ntop(socket.AF_INET if family == 4 else socket.AF_INET6, raw), \
        int(port, 16)


def parse_proc_net(text, proto, family, little=sys.byteorder == "little"):
    """Rows of /proc/net/{tcp,tcp6,udp,udp6}, with the socket's uid and inode. A UDP socket
    bound to a port and not connected is "listen"; one bound to no port is left out."""
    rows = []
    for line in text.splitlines()[1:]:
        f = line.split()
        if len(f) < 10:
            continue
        try:
            local, local_port = _proc_net_address(f[1], family, little)
            remote, remote_port = _proc_net_address(f[2], family, little)
            st, uid, inode = f[3].upper(), int(f[7]), int(f[9])
        except ValueError:
            continue
        if remote_port == 0 and remote in ("0.0.0.0", "::"):
            remote = remote_port = None
        if proto == "udp":
            if local_port == 0:
                continue
            state = "listen" if remote is None else "established"
        else:
            state = TCP_STATES.get(st, st.lower())
        rows.append({"proto": proto, "family": family, "local": local, "local_port": local_port,
                     "remote": remote, "remote_port": remote_port, "state": state,
                     "uid": uid, "inode": inode})
    return rows


def socket_inode(link):
    """12345 from an fd link "socket:[12345]", else None."""
    if link.startswith("socket:[") and link.endswith("]") and link[8:-1].isdigit():
        return int(link[8:-1])
    return None


def linux_socket_owners():
    """{socket inode: pid} for every process whose open files this account may read."""
    owners = {}
    for entry in os.listdir(PROC):
        if not entry.isdigit():
            continue
        fd_dir = "%s/%s/fd" % (PROC, entry)
        try:
            fds = os.listdir(fd_dir)
        except OSError:
            continue  # another user's, or gone
        for fd in fds:
            try:
                inode = socket_inode(os.readlink(fd_dir + "/" + fd))
            except OSError:
                continue
            if inode is not None:
                owners.setdefault(inode, int(entry))
    return owners


def _lsof_endpoint(text, family):
    """("::1", 631) from lsof's "[::1]:631"; "*" is any address, a port "*" is None."""
    if text.startswith("["):
        host, _, port = text[1:].partition("]:")
    else:
        host, _, port = text.rpartition(":")
    if host == "*":
        host = "0.0.0.0" if family == 4 else "::"
    return host, int(port) if port.isdigit() else None


def parse_lsof_ports(text):
    """Rows from `lsof -nP -iTCP -iUDP -F pcLnPTt`: a p line starts a process (c its name,
    L its user), an f line starts one of its files (t IPv4/IPv6, P TCP/UDP, n the addresses,
    T TST=state). The same socket shared by several processes is listed for each of them."""
    rows, seen = [], set()
    proc = {}
    cur = None

    def flush():
        if cur is None or "n" not in cur or cur.get("P") not in ("TCP", "UDP"):
            return
        family = 6 if cur.get("t") == "IPv6" else 4
        local, _, remote = cur["n"].partition("->")
        local, local_port = _lsof_endpoint(local, family)
        if local_port is None:
            return  # bound to no port
        remote, remote_port = _lsof_endpoint(remote, family) if remote else (None, None)
        proto = cur["P"].lower()
        if proto == "udp":
            state = "listen" if remote is None else "established"
        else:
            state = cur.get("ST", "").lower()  # the T line "TST=LISTEN"
            state = LSOF_STATES.get(state, state) or "unknown"
        row = {"proto": proto, "family": family, "local": local, "local_port": local_port,
               "remote": remote, "remote_port": remote_port, "state": state,
               "pid": proc.get("p"), "name": proc.get("c"), "user": proc.get("L")}
        key = tuple(row.values())
        if key not in seen:
            seen.add(key)
            rows.append(row)

    for line in text.splitlines():
        if not line:
            continue
        tag, value = line[0], line[1:]
        if tag == "p":
            flush()
            cur = None
            proc = {"p": int(value) if value.isdigit() else None}
        elif tag in ("c", "L") and cur is None:
            proc[tag] = value
        elif tag == "f":
            flush()
            cur = {}
        elif cur is not None and tag == "T":
            key, _, val = value.partition("=")
            cur[key] = val
        elif cur is not None:
            cur[tag] = value
    flush()
    return rows


def parse_lsof_files(text):
    """(cwd, [{fd, path}]) from `lsof -nP -p PID -F fn`: numbered descriptors only (so the list
    matches Linux's /proc/<pid>/fd), in order."""
    cwd, files, fd = None, [], None
    for line in text.splitlines():
        if line.startswith("f"):
            fd = line[1:]
        elif line.startswith("n") and fd is not None:
            if fd == "cwd":
                cwd = line[1:]
            elif fd.isdigit():
                files.append({"fd": int(fd), "path": line[1:]})
            fd = None
    files.sort(key=lambda f: f["fd"])
    return cwd, files


def macos_started(lstart):
    """Seconds since 1970 from ps's lstart ("Fri Nov  6 08:15:49 2026", local time)."""
    try:
        return int(time.mktime(time.strptime(lstart, "%a %b %d %H:%M:%S %Y")))
    except ValueError:
        return None


def _status_field(text, key):
    for line in text.splitlines():
        k, _, value = line.partition(":")
        if k == key and value.split():
            return value.split()[0]
    return None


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
        for entry in os.listdir(PROC):
            if not entry.isdigit():
                continue
            base = "%s/%s" % (PROC, entry)
            try:
                with open(base + "/stat", encoding="utf-8", errors="replace") as f:
                    row = parse_linux_stat(f.read())
                with open(base + "/status", encoding="utf-8", errors="replace") as f:
                    uid = parse_linux_status(f.read())["uid"]
                if uid is None:
                    uid = os.stat(base).st_uid
                command = read_cmdline(base + "/cmdline", LIST_COMMAND_MAX)
            except (OSError, ValueError, IndexError):
                continue  # gone meanwhile, or unreadable
            row["uid"] = uid
            row["command"] = command
            try:
                exe = os.readlink(base + "/exe")  # another user's: only as root
                st = os.stat(base + "/root")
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

    def _ps(self, *columns, line_max=LIST_COMMAND_MAX + 32):
        """ps's row for every process, each read up to line_max bytes: a longer one (a local
        user's huge command line) ends in CUT_MARK, and the rest is skipped, never kept."""
        proc = subprocess.Popen([PS, "-axww", "-o", ",".join(c + "=" for c in columns)],
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL,
                                env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"})
        timed_out = []

        def stop():
            timed_out.append(True)
            proc.kill()
        timer = threading.Timer(PS_TIMEOUT_S, stop)
        timer.start()
        lines = []
        try:
            while True:
                line = proc.stdout.readline(line_max + 1)
                if not line:
                    break
                if len(line) > line_max and not line.endswith(b"\n"):
                    while True:  # skip the rest of this row
                        rest = proc.stdout.readline(65536)
                        if not rest or rest.endswith(b"\n"):
                            break
                    line = line[:line_max] + CUT_MARK.encode() + b"\n"
                lines.append(line)
            proc.wait()
        finally:
            timer.cancel()
            proc.stdout.close()
            if proc.poll() is None:  # only when reading failed
                proc.kill()
                proc.wait()
        if timed_out:
            raise subprocess.TimeoutExpired(PS, PS_TIMEOUT_S)
        return b"".join(lines).decode("utf-8", "replace")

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

    # ---- ports and connections

    def ports(self):
        rows = self._linux_ports() if sys.platform.startswith("linux") else self._macos_ports()
        rows["ports"].sort(key=lambda r: (r["state"] != "listen", r["proto"], r["local_port"],
                                          r["family"], r["pid"] or 0))
        return rows

    def _linux_name(self, pid):
        try:
            with open("%s/%d/stat" % (PROC, pid), encoding="utf-8", errors="replace") as f:
                return parse_linux_stat(f.read())["name"]
        except (OSError, ValueError, IndexError):
            return None

    def _linux_ports(self):
        rows = []
        for table, proto, family in (("tcp", "tcp", 4), ("tcp6", "tcp", 6), ("udp", "udp", 4),
                                     ("udp6", "udp", 6)):
            try:
                with open("%s/net/%s" % (PROC, table), encoding="ascii", errors="replace") as f:
                    rows += parse_proc_net(f.read(), proto, family)
            except OSError:
                continue  # no IPv6, say
        owners = linux_socket_owners() if rows else {}
        names = {}
        for row in rows:
            pid = owners.get(row.pop("inode"))
            if pid is not None and pid not in names:
                names[pid] = self._linux_name(pid)
            row.update(pid=pid, name=names.get(pid), user=self._user(row.pop("uid")))
        # Without root, other users' processes' open files can't be read: their sockets have
        # no owner here.
        return {"ports": rows, "complete": bool(self._elevated())}

    def _macos_ports(self):
        try:
            proc = subprocess.run([LSOF, "-nP", "-w", "-iTCP", "-iUDP", "-F", "pcLnPTt"],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  timeout=LSOF_TIMEOUT_S,
                                  env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"})
        except OSError:
            raise ProcessError(502, "failed", "lsof, which lists the ports, couldn't be run.") \
                from None
        # lsof sees only this account's processes without root
        return {"ports": parse_lsof_ports(proc.stdout.decode("utf-8", "replace")),
                "complete": bool(self._elevated())}

    # ---- one process's details

    def info(self, pid, start):
        if not isinstance(pid, str) or not pid.isdigit() or len(pid) > 10 \
                or not isinstance(start, str) or not start:
            raise ProcessError(400, "bad_request", "Send pid as a whole number and start as "
                                                   "text.")
        pid = int(pid)
        now = self._start_of(pid)
        if now is None:
            raise ProcessError(404, "not_found", "That process has already ended.")
        if now != start:
            raise ProcessError(409, "changed", "That process has ended and its number now "
                                               "belongs to another one. Refresh the list.")
        return self._linux_info(pid) if sys.platform.startswith("linux") \
            else self._macos_info(pid)

    def _no_files_note(self):
        return NO_FILES_NOTE if not self._elevated() else "The open files couldn't be read."

    def _linux_info(self, pid):
        base = "%s/%d" % (PROC, pid)
        try:
            with open(base + "/stat", encoding="utf-8", errors="replace") as f:
                stat = parse_linux_stat(f.read())
            with open(base + "/status", encoding="utf-8", errors="replace") as f:
                status = f.read()
            command = read_cmdline(base + "/cmdline", INFO_COMMAND_MAX)
        except (OSError, ValueError, IndexError):
            raise ProcessError(404, "not_found", "That process has already ended.") from None
        uid = parse_linux_status(status)["uid"]
        threads = _status_field(status, "Threads")
        try:
            cwd = os.readlink(base + "/cwd")  # another user's: only as root
        except OSError:
            cwd = None
        try:
            st = os.stat(base + "/root")
            its_root = (st.st_dev, st.st_ino)
            st = os.stat("/")
            cwd_here = linux_program_path(cwd, its_root, (st.st_dev, st.st_ino))
        except OSError:
            cwd_here = None
        try:
            fds = sorted(int(fd) for fd in os.listdir(base + "/fd") if fd.isdigit())
        except OSError:
            fds = None
        files, gone = [], 0
        for fd in (fds or [])[:MAX_OPEN_FILES]:
            try:
                files.append({"fd": fd, "path": os.readlink("%s/fd/%d" % (base, fd))})
            except OSError:
                gone += 1  # closed meanwhile (for this very process: the listing's own)
        children = []
        for entry in os.listdir(PROC):
            if entry.isdigit() and int(entry) != pid:
                try:
                    with open("%s/%s/stat" % (PROC, entry), encoding="utf-8",
                              errors="replace") as f:
                        row = parse_linux_stat(f.read())
                except (OSError, ValueError, IndexError):
                    continue
                if row["ppid"] == pid:
                    children.append({"pid": row["pid"], "name": row["name"]})
        children.sort(key=lambda c: c["pid"])
        parent_name = self._linux_name(stat["ppid"]) if stat["ppid"] > 0 else None
        started = None
        try:
            with open(PROC + "/stat", encoding="ascii", errors="replace") as f:
                btime = [line.split()[1] for line in f if line.startswith("btime ")]
            if btime:
                started = int(int(btime[0]) + int(stat["start"]) / os.sysconf("SC_CLK_TCK"))
        except (OSError, ValueError):
            pass
        return {"pid": pid, "ppid": stat["ppid"],
                "parent": {"pid": stat["ppid"], "name": parent_name} if parent_name else None,
                "children": children,
                "command": command or "[%s]" % stat["name"],
                "cwd": cwd, "cwd_here": cwd_here, "started": started,
                "user": self._user(uid) if uid is not None else None,
                "threads": int(threads) if threads and threads.isdigit() else None,
                "files": files, "files_total": None if fds is None else len(fds) - gone,
                "files_note": self._no_files_note() if fds is None else None}

    def _macos_info(self, pid):
        rows = parse_macos_ps(self._ps("pid", "ppid", "uid", "pcpu", "rss", "lstart", "comm"),
                              self._ps("pid", "args", line_max=INFO_COMMAND_MAX + 32),
                              self._user)
        me = next((r for r in rows if r["pid"] == pid), None)
        if me is None:
            raise ProcessError(404, "not_found", "That process has already ended.")
        parent = next((r for r in rows if r["pid"] == me["ppid"] and r["pid"] != pid), None)
        env = {"LC_ALL": "C", "PATH": "/usr/bin:/bin"}
        threads = subprocess.run([PS, "-M", "-p", str(pid)], stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, timeout=PS_TIMEOUT_S, env=env)
        threads = len(threads.stdout.splitlines()) - 1
        try:
            proc = subprocess.run([LSOF, "-nP", "-w", "-p", str(pid), "-F", "fn"],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  timeout=LSOF_TIMEOUT_S, env=env)
            cwd, files = parse_lsof_files(proc.stdout.decode("utf-8", "replace"))
        except OSError:
            cwd, files = None, []
        allowed = cwd is not None or bool(files)
        return {"pid": pid, "ppid": me["ppid"],
                "parent": {"pid": parent["pid"], "name": parent["name"]} if parent else None,
                # SimpleAdmin's own ps and lsof, run for this answer or a ports listing, aren't
                # its children in any sense that matters
                "children": sorted(({"pid": r["pid"], "name": r["name"]} for r in rows
                                    if r["ppid"] == pid and r["pid"] != pid
                                    and not (pid == os.getpid() and r["path"] in (PS, LSOF))),
                                   key=lambda c: c["pid"]),
                "command": me["command"], "cwd": cwd, "cwd_here": cwd,
                "started": macos_started(me["start"]), "user": me["user"],
                "threads": threads if threads > 0 else None,
                "files": files[:MAX_OPEN_FILES], "files_total": len(files) if allowed else None,
                "files_note": None if allowed else self._no_files_note()}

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
