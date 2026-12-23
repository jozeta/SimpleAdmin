# Linux account backend: reads getent; runs useradd, chpasswd, gpasswd, usermod, userdel, loginctl
# and pkill.
import datetime
import json
import subprocess
import tempfile

_TOOL_DIRS = ("/usr/sbin", "/usr/bin", "/sbin", "/bin")
_LOGIN_DEFS = "/etc/login.defs"
_NO_LOGIN_SHELLS = ("nologin", "false")
_LOCKS_FILE = "account-locks.json"  # user name -> the shadow expiry field from before a lock
# (and "linger:<name>" -> "yes" for a user whose lingering End sessions turned off; ":" is never
# in a user name, so the two can't clash)
_LINGER_DIR = "/var/lib/systemd/linger"  # a file per lingering user, as loginctl keeps it
_EPOCH = datetime.date(1970, 1, 1)


class Runner:
    """Runs one command as an argument list (never a shell) and returns (code, stdout, stderr)."""

    def __call__(self, argv: List[str], input: Optional[str] = None,
                 timeout: float = 30) -> Tuple[int, str, str]:
        env = {"LC_ALL": "C", "PATH": ":".join(_TOOL_DIRS)}
        kw = {"input": input.encode("utf-8")} if input is not None \
            else {"stdin": subprocess.DEVNULL}
        # bytes, decoded here: text mode's universal newlines would turn a \r in a field
        # (a user's own GECOS) into a line break
        p = subprocess.run(argv, capture_output=True, timeout=timeout, env=env, shell=False, **kw)
        return (p.returncode, p.stdout.decode("utf-8", "replace"),
                p.stderr.decode("utf-8", "replace"))


def find_tool(name: str) -> Optional[str]:
    """Absolute path of a system tool from the fixed directories, or None."""
    for d in _TOOL_DIRS:
        path = os.path.join(d, name)
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None


def read_uid_min(text: str) -> int:
    """UID_MIN from login.defs text (default 1000)."""
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] == "UID_MIN":
            try:
                return int(parts[1])
            except ValueError:
                return 1000
    return 1000


def _passwd_rows(text: str):
    # Rows end at \n only: splitlines() also breaks at U+2028 and friends, which a user can put
    # in their own GECOS field with chfn to split their row and hide the account.
    for line in text.split("\n"):
        f = line.split(":")
        if len(f) < 7 or not f[0]:
            continue
        try:
            uid, gid = int(f[2]), int(f[3])
        except ValueError:
            continue
        yield f[0], uid, gid, f[4].split(",")[0], f[6]


def parse_getent_passwd(text: str, uid_min: int) -> List[User]:
    users = []
    for name, uid, _gid, gecos, shell in _passwd_rows(text):
        system = uid < uid_min or os.path.basename(shell.strip()) in _NO_LOGIN_SHELLS \
            or uid == 65534
        users.append(User(name=name, full_name=gecos, id=uid, groups=[], locked=None,
                          admin=False, system=system, current=False))
    return users


def parse_passwd_gids(text: str) -> Dict[str, int]:
    return {name: gid for name, _uid, gid, _g, _s in _passwd_rows(text)}


def parse_getent_group(text: str, uid_min: int = 1000) -> List[Group]:
    groups = []
    for line in text.split("\n"):
        f = line.split(":")
        if len(f) < 4 or not f[0]:
            continue
        try:
            gid = int(f[2])
        except ValueError:
            continue
        members = [m for m in f[3].split(",") if m]
        groups.append(Group(name=f[0], id=gid, members=members,
                            admin=f[0] in ADMIN_GROUPS["linux"], system=gid < uid_min))
    return groups


def _shadow_rows(text: str):
    for line in text.split("\n"):
        f = line.split(":")
        if f[0]:
            yield f


def _expired(expire: str, today: int) -> Optional[bool]:
    """Shadow field 8: empty or negative (-1, "never" for glibc and pam_unix) is not expired;
    a day number on or before today is. None when it can't be read."""
    if expire == "":
        return False
    try:
        day = int(expire)
    except ValueError:
        return None
    return 0 <= day <= today


def parse_shadow_locked(text: str, today: int) -> Dict[str, Optional[bool]]:
    """Per user: True when the account has expired (shadow field 8 set, not negative and
    <= today).

    A password hash starting with "!" or "*" is not a lock here: SSH-key-only accounts have
    one and can still sign in. None for a line that can't be read."""
    locked: Dict[str, Optional[bool]] = {}
    for f in _shadow_rows(text):
        locked[f[0]] = _expired(f[7].strip(), today) if len(f) >= 8 else None
    return locked


def expiry_argument(recorded) -> str:
    """The `usermod -e` value that gives back a recorded shadow expiry: YYYY-MM-DD for a
    day number, "" (no expiry) for anything else."""
    if not isinstance(recorded, str) or not re.fullmatch(r"[0-9]{1,6}", recorded):
        return ""
    try:
        return (_EPOCH + datetime.timedelta(days=int(recorded))).isoformat()
    except OverflowError:
        return ""


class LinuxBackend:
    def __init__(self, runner=None, find=find_tool, state_dir=None):
        self.runner = runner if runner is not None else Runner()
        self.find = find
        self.state_dir = Path(state_dir) if state_dir is not None \
            else Path(DEFAULT_STATE_DIR).expanduser()
        self.lexists = os.path.lexists
        self.euid = os.geteuid
        self.today = lambda: int(time.time() // 86400)  # days since 1970, as in shadow
        self.sleep = time.sleep

    # -- running tools ---------------------------------------------------
    def _call(self, tool: str, args: List[str], input: Optional[str] = None,
              secret: Optional[str] = None) -> Tuple[int, str, str]:
        path = self.find(tool)
        if not path:
            raise AccountError(502, "system_refused", "The tool %s is not available." % tool)
        try:
            return self.runner([path] + list(args), input=input, timeout=30)
        except subprocess.TimeoutExpired:
            raise AccountError(
                502, "system_refused", "%s took too long and was stopped." % tool) from None
        except OSError as e:
            raise AccountError(502, "system_refused", "%s could not run: %s" % (
                tool, self._clean(str(e), secret))) from None

    @staticmethod
    def _clean(text: str, secret: Optional[str]) -> str:
        if secret:
            text = text.replace(secret, "***")
        return text.strip()[:300]

    def _run(self, tool: str, args: List[str], input: Optional[str] = None,
             secret: Optional[str] = None) -> str:
        code, out, err = self._call(tool, args, input, secret)
        if code != 0:
            detail = self._clean(err or out, secret)
            raise AccountError(502, "system_refused", "%s failed%s" % (
                tool, ": " + detail if detail else " (exit code %d)." % code))
        return out

    # -- reading ---------------------------------------------------------
    def read_login_defs(self) -> str:
        try:
            with open(_LOGIN_DEFS, encoding="utf-8", errors="replace") as f:
                return f.read()
        except OSError:
            return ""

    def _load(self):
        uid_min = read_uid_min(self.read_login_defs())
        passwd_text = self._run("getent", ["passwd"])
        users = parse_getent_passwd(passwd_text, uid_min)
        gids = parse_passwd_gids(passwd_text)
        groups = parse_getent_group(self._run("getent", ["group"]), uid_min)
        by_gid = {g.id: g for g in groups}
        for u in users:  # primary-group members are not listed in /etc/group
            g = by_gid.get(gids.get(u.name))
            if g is not None:
                g.primary.append(u.name)
        for u in users:
            u.groups = [g.name for g in groups if u.name in g.members or u.name in g.primary]
            u.admin = any(g.admin for g in groups if u.name in g.members or u.name in g.primary)
        return users, groups

    def _shadow(self) -> Optional[str]:
        """All of `getent shadow` in one call, or None when not root or it can't be read.
        It holds password hashes: they never leave this backend."""
        if self.euid() != 0:
            return None
        try:
            code, out, _err = self._call("getent", ["shadow"])
        except AccountError:
            return None
        return out if code == 0 else None

    def list_users(self) -> List[User]:
        users, _groups = self._load()
        shadow = self._shadow()
        if shadow is None:
            return users  # only root can read whether other accounts are locked
        locked = parse_shadow_locked(shadow, self.today())
        for u in users:
            u.locked = locked.get(u.name)
        return users

    def list_groups(self) -> List[Group]:
        return self._load()[1]

    # -- changing --------------------------------------------------------
    def _home_base(self) -> Optional[str]:
        """useradd's HOME default (`useradd -D`), or None when it can't be read."""
        try:
            code, out, _err = self._call("useradd", ["-D"])
        except AccountError:
            return None
        if code != 0:
            return None
        for line in out.splitlines():
            if line.startswith("HOME="):
                base = line[5:].strip()
                return base if base.startswith("/") else None
        return None

    def _account_home(self, name: str) -> Optional[str]:
        """The home folder in the account's passwd entry, or None."""
        try:
            code, out, _err = self._call("getent", ["passwd", name])
        except AccountError:
            return None
        f = out.strip().split(":")
        return f[5] if code == 0 and len(f) >= 7 and f[0] == name else None

    def create_user(self, name: str, full_name: str, password: str) -> bool:
        """Create the account. Returns True when this create made its home folder (so a
        roll-back may remove it); a folder that was there before, or any doubt, gives False."""
        base = self._home_base()
        home = os.path.normpath(os.path.join(base, name)) if base else None
        home_before = self.lexists(home) if home else True
        self._run("useradd", ["-m", "-c", full_name, name])
        account_home = None if home_before else self._account_home(name)
        made_home = account_home is not None and os.path.normpath(account_home) == home
        try:
            self.set_password(name, password)
        except AccountError:
            try:
                self._run("userdel", (["-r"] if made_home else []) + [name])
            except AccountError:
                pass
            raise
        return made_home

    def set_password(self, name: str, password: str) -> None:
        self._run("chpasswd", [], input="%s:%s\n" % (name, password), secret=password)

    def add_to_group(self, name: str, group: str) -> None:
        self._run("gpasswd", ["-a", name, group])

    def remove_from_group(self, name: str, group: str) -> None:
        self._run("gpasswd", ["-d", name, group])

    # Lock = account expiry only (`usermod -e 1`): sshd and PAM refuse an expired account for
    # passwords and keys alike, and the password hash is never touched. The expiry the account
    # had before is kept in STATE_DIR and given back on unlock.
    def _locks_path(self) -> Path:
        return self.state_dir / _LOCKS_FILE

    def _read_locks(self) -> Dict[str, str]:
        """The recorded expiries; a missing or unreadable file is no records."""
        try:
            with open(self._locks_path(), encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return {}
        if not isinstance(data, dict):
            return {}
        return {k: v for k, v in data.items() if isinstance(k, str) and isinstance(v, str)}

    def _write_locks(self, locks: Dict[str, str]) -> None:
        """Replace the file in one step: a private temp file, then os.replace."""
        self.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix="locks-", suffix=".tmp", dir=str(self.state_dir))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:  # mkstemp makes it 0600
                json.dump(locks, f, sort_keys=True)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, str(self._locks_path()))
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    def _save_locks(self, locks: Dict[str, str]) -> None:
        try:
            self._write_locks(locks)
        except OSError as e:
            raise AccountError(502, "system_refused",
                               "The lock record in %s could not be saved: %s" % (
                                   self.state_dir, e.strerror or e)) from None

    def _expire_field(self, name: str) -> Optional[str]:
        """The user's shadow expiry field as it is now, or None when it can't be read."""
        for f in _shadow_rows(self._shadow() or ""):
            if f[0] == name and len(f) >= 8:
                return f[7].strip()
        return None

    def lock(self, name: str) -> None:
        current = self._expire_field(name)
        if current is None:  # never record a guess: unlock would put it back
            raise AccountError(502, "system_refused",
                               "Couldn't read %s's current account settings, so it wasn't "
                               "locked." % name)
        if _expired(current, self.today()) is True:
            return  # already expired: locked as it is; keep any record as it is
        before = self._read_locks()
        locks = dict(before)
        locks[name] = current  # exactly as it was
        self._save_locks(locks)
        try:
            self._run("usermod", ["-e", "1", name])
        except AccountError:
            try:
                self._write_locks(before)
            except OSError:
                pass
            raise

    def unlock(self, name: str) -> Optional[str]:
        """Give back the expiry recorded at lock time. An end date that has passed meanwhile
        is cleared instead (unlock means "let them in again"); the warning returned says so."""
        locks = self._read_locks()
        restore = expiry_argument(locks.get(name, ""))
        warning = None
        if restore and _expired(locks[name], self.today()):
            warning = ("%s's earlier end date (%s) has passed, so the account now has no end "
                       "date." % (name, restore))
            restore = ""
        self._run("usermod", ["-e", restore, name])
        changed = locks.pop(name, None) is not None
        linger_key = "linger:" + name
        if linger_key in locks:
            if self._enable_linger(name):
                del locks[linger_key]
                changed = True
            else:  # the record stays, so the next unlock tries again
                note = ("%s is unlocked, but their services that run without a login "
                        "(lingering) couldn't be turned back on." % name)
                warning = "%s %s" % (warning, note) if warning else note
        if changed:
            try:
                self._write_locks(locks)
            except OSError:
                pass  # the unlock worked; the next lock overwrites a stale record
        return warning

    def _enable_linger(self, name: str) -> bool:
        try:
            code, _out, _err = self._call("loginctl", ["enable-linger", name])
        except AccountError:
            return False
        return code == 0

    def _record_linger(self, name: str) -> None:
        """Before End sessions turns lingering off, note that the user had it on, with the
        lock records, so Unlock turns it back on. A record that can't be saved doesn't stop
        the sessions being ended."""
        if not self.lexists(os.path.join(_LINGER_DIR, name)):
            return
        locks = self._read_locks()
        locks["linger:" + name] = "yes"
        try:
            self._write_locks(locks)
        except OSError:
            pass

    def delete_user(self, name: str, keep_home: bool) -> None:
        try:
            self._run("userdel", ([] if keep_home else ["-r"]) + [name])
        except AccountError:
            # userdel can remove the account and then fail on its home folder or mail spool
            if self._account_gone(name):
                self._forget_locks(name)
            raise
        self._forget_locks(name)

    def _account_gone(self, name: str) -> bool:
        """True only when getent says there is no such account (exit 2)."""
        try:
            code, _out, _err = self._call("getent", ["passwd", name])
        except AccountError:
            return False
        return code == 2

    def _forget_locks(self, name: str) -> None:
        """Forget an account's lock records, so a new account of the same name doesn't get its
        old end date or lingering back at its first unlock."""
        locks = self._read_locks()
        if name in locks or "linger:" + name in locks:
            locks.pop(name, None)
            locks.pop("linger:" + name, None)
            try:
                self._write_locks(locks)
            except OSError:
                pass

    def end_sessions(self, name: str) -> None:
        try:
            # without linger, terminate-user also stops the user's systemd manager, so a
            # service of theirs isn't started again; "not lingering" is no failure.
            # Unlock turns it back on for a user who had it.
            self._record_linger(name)
            self._call("loginctl", ["disable-linger", name])
        except AccountError:
            pass  # no systemd
        try:
            code, _out, _err = self._call("loginctl", ["terminate-user", name])
        except AccountError:
            code = None  # no systemd: the kill rounds do it all
        if code == 0:
            self._wait_for_exit(name)
        self._kill_all(name)

    END_GRACE_S = 5.0  # how long logind's SIGTERM gets before anything is killed

    END_ROUNDS = 20  # with END_PAUSE_S between them: about 5 s

    END_PAUSE_S = 0.25

    FREEZE_TRIES = 5

    def _pids(self, name: str) -> Set[int]:
        """The PIDs of every process the user owns."""
        code, out, err = self._call("pgrep", ["-u", name])
        if code == 1:  # none
            return set()
        if code != 0:
            raise AccountError(502, "system_refused",
                               "pgrep failed: %s" % self._clean(err, None))
        return {int(line) for line in out.split() if line.isdigit()}

    def _signal(self, sig: str, name: str) -> None:
        code, _out, err = self._call("pkill", ["-" + sig, "-u", name])
        if code not in (0, 1):  # 1: none matched
            raise AccountError(502, "system_refused",
                               "pkill failed: %s" % self._clean(err, None))

    def _wait_for_exit(self, name: str) -> None:
        """loginctl terminate-user sends SIGTERM and kills only after a while, so programs
        can save their work: give the ones it is ending up to END_GRACE_S to go first."""
        first = self._pids(name)
        for _ in range(int(self.END_GRACE_S / self.END_PAUSE_S)):
            if not first:
                return
            self.sleep(self.END_PAUSE_S)
            first &= self._pids(name)

    def _freeze(self, name: str) -> Tuple[Set[int], bool]:
        """Stops (SIGSTOP) every process of the user and lists them again, until two listings
        in a row are the same. Then each one was running before and after a SIGSTOP sent to all,
        so all are stopped, and a stopped process cannot start another: none can slip away
        from the SIGKILL that follows. Returns the PIDs, and whether the listing came steady."""
        pids = self._pids(name)
        for _ in range(self.FREEZE_TRIES):
            if not pids:
                return pids, True
            self._signal("STOP", name)
            again = self._pids(name)
            if again == pids:
                return pids, True
            pids = again
        return pids, False

    def _kill_all(self, name: str) -> None:
        """Ends every process of the user: each round stops them all, then kills them all, so
        a chain of their own can't slip away. The system supervisors that could start the
        user's programs again (a lingering systemd manager, launchd's user domains) are
        stopped before this. Success only when a last listing finds no process of the user:
        a program still there, even one with a new PID (a supervisor that still restarts
        it), means the sessions weren't ended."""
        for _ in range(self.END_ROUNDS):
            pids, _steady = self._freeze(name)
            if not pids:
                return
            self._signal("KILL", name)
            self.sleep(self.END_PAUSE_S)
        if not self._pids(name):
            return
        raise AccountError(502, "system_refused",
                           "Some of %s's programs are still running." % name)

    def filevault_on(self) -> bool:
        return False

    def has_secure_token(self, name: str) -> bool:
        return False
