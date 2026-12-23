# macOS account backend: dscl to read, sysadminctl, dseditgroup, pwpolicy and pkill to change.
import errno
import pty
import select
import signal

_PROMPT_RE = re.compile(r"(?i)password[^\n]*[:?]\s*$")
_FAILURE_RE = re.compile(
    r"(?i)\b(error|failed|failure|not authorized|not permitted|denied|refused|incorrect)\b")
# Lines sysadminctl logs after a change that worked; every other line with a failure word is a
# failure (fail closed). Each one is from sysadminctl's own messages:
_BENIGN_RE = re.compile(
    r"(?i)("
    # the login keychain still has the old password; the account password did change
    r"Failed to update keychain password"
    # the data-protection grace period call after a password change; not the change itself
    r"|### MKBDeviceSetGracePeriod error"
    r")")
_MAC_SYSTEM_UID = 500
_MAX_PROMPTS = 2  # password and its verification; anything more is not ours to answer


def run_with_prompt(argv: List[str], answer: str, timeout: float = 30) -> Tuple[int, str]:
    """Run argv on a pseudo-terminal and type `answer` at every password prompt.

    Returns (exit code, output) with the answer removed from the output. A command that runs
    longer than `timeout` seconds is killed and subprocess.TimeoutExpired is raised.
    """
    env = {"LC_ALL": "C", "PATH": ":".join(_TOOL_DIRS)}
    pid, fd = pty.fork()
    if pid == 0:  # child: only exec, never return into the server
        try:
            os.execve(argv[0], argv, env)
        finally:
            os._exit(127)
    buf = b""
    seen = 0  # bytes of buf already answered
    answered = 0
    deadline = time.monotonic() + timeout
    try:
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                os.kill(pid, signal.SIGKILL)
                raise subprocess.TimeoutExpired(argv[0], timeout)
            ready, _w, _x = select.select([fd], [], [], min(left, 0.2))
            if ready:
                try:
                    chunk = os.read(fd, 4096)
                except OSError as e:
                    if e.errno != errno.EIO:  # EIO: the child closed its end
                        raise
                    chunk = b""
                if not chunk:
                    break
                buf += chunk
                text = buf[seen:].decode("utf-8", errors="replace")
                if answered < _MAX_PROMPTS and _PROMPT_RE.search(text):
                    answered += 1
                    os.write(fd, (answer + "\n").encode("utf-8"))
                    seen = len(buf)
        _pid, status = os.waitpid(pid, 0)
    except BaseException:
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            os.waitpid(pid, 0)
        except OSError:
            pass
        raise
    finally:
        os.close(fd)
    code = os.waitstatus_to_exitcode(status) if hasattr(os, "waitstatus_to_exitcode") \
        else (os.WEXITSTATUS(status) if os.WIFEXITED(status) else -os.WTERMSIG(status))
    out = buf.decode("utf-8", errors="replace").replace("\r\n", "\n")
    if answer:
        out = out.replace(answer, "")
    return code, out


def parse_dscl_list(text: str) -> List[Tuple[str, int]]:
    """Rows of `dscl . -list /Users UniqueID` (name, number)."""
    rows = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        try:
            rows.append((parts[0], int(parts[1])))
        except ValueError:
            continue
    return rows


def parse_dscl_groups(text: str) -> Dict[str, List[str]]:
    """Rows of `dscl . -list /Groups GroupMembership`: group name -> member names."""
    groups: Dict[str, List[str]] = {}
    for line in text.splitlines():
        parts = line.split()
        if parts and not line[0].isspace():
            groups[parts[0]] = parts[1:]
    return groups


def parse_dscl_names(text: str) -> Dict[str, str]:
    """Rows of `dscl . -list /Users RealName`; a value may sit on the next, indented line."""
    names: Dict[str, str] = {}
    last = None
    for line in text.split("\n"):  # \n only: a real name may hold U+2028 and the like
        if not line.strip():
            continue
        if line[0].isspace():
            if last is not None:
                names[last] = line.strip()
            continue
        parts = re.split(r"\s{2,}|\s+", line.strip(), maxsplit=1)
        last = parts[0]
        names[last] = parts[1].strip() if len(parts) > 1 else ""
    return names


class MacBackend(LinuxBackend):
    """Same tool-running and error handling as the Linux backend, with the macOS tools."""

    def __init__(self, runner=None, prompt_runner=run_with_prompt, find=find_tool):
        super().__init__(runner=runner, find=find)
        self.prompt_runner = prompt_runner
        self.getpwnam = pwd.getpwnam

    # -- running tools ---------------------------------------------------
    def _prompt(self, tool: str, args: List[str], answer: str) -> Tuple[int, str]:
        """Run a tool whose password prompt is answered on a pty: (exit code, output)."""
        path = self.find(tool)
        if not path:
            raise AccountError(502, "system_refused", "The tool %s is not available." % tool)
        try:
            code, out = self.prompt_runner([path] + list(args), answer, timeout=30)
        except subprocess.TimeoutExpired:
            raise AccountError(
                502, "system_refused", "%s took too long and was stopped." % tool) from None
        except Exception as e:  # a pty or fork failure
            raise AccountError(502, "system_refused", "%s could not run: %s" % (
                tool, self._clean(str(e), answer))) from None
        return code, out

    def _refused(self, tool: str, code: int, out: str, secret: Optional[str]) -> AccountError:
        detail = self._clean(out, secret)
        return AccountError(502, "system_refused", "%s failed%s" % (
            tool, ": " + detail if detail else " (exit code %d)." % code))

    @staticmethod
    def _failure_lines(out: str) -> List[str]:
        """Lines with a failure word that are not one of sysadminctl's known-benign notices."""
        return [line for line in (out or "").splitlines()
                if _FAILURE_RE.search(line) and not _BENIGN_RE.search(line)]

    def _check_outcome(self, tool: str, code: int, out: str, secret: Optional[str]) -> None:
        # sysadminctl can exit 0 after logging an error, so look at its output too
        if code != 0 or _FAILURE_RE.search(out or ""):
            raise self._refused(tool, code, out, secret)

    def _exists(self, name: str) -> bool:
        code, _out, _err = self._call("dscl", [".", "-read", "/Users/" + name])
        return code == 0

    # -- reading ---------------------------------------------------------
    def _list(self, kind: str, attr: str) -> str:
        return self._run("dscl", [".", "-list", "/" + kind, attr])

    def _load(self):
        uids = parse_dscl_list(self._list("Users", "UniqueID"))
        gids_of = dict(parse_dscl_list(self._list("Users", "PrimaryGroupID")))
        names = parse_dscl_names(self._list("Users", "RealName"))
        membership = parse_dscl_groups(self._list("Groups", "GroupMembership"))
        group_ids = parse_dscl_list(self._list("Groups", "PrimaryGroupID"))
        users = [User(name=n, full_name=names.get(n, ""), id=uid, groups=[], locked=None,
                      admin=False, system=n.startswith("_") or uid < _MAC_SYSTEM_UID,
                      current=False) for n, uid in uids]
        groups = []
        for gname, gid in group_ids:
            primary = [u.name for u in users if gids_of.get(u.name) == gid]
            members = [m for m in membership.get(gname, []) if m not in primary]
            groups.append(Group(name=gname, id=gid, members=members,
                                admin=gname in ADMIN_GROUPS["darwin"],
                                system=gname.startswith("_") or gid < _MAC_SYSTEM_UID,
                                primary=primary))
        for u in users:
            mine = [g for g in groups if u.name in g.members or u.name in g.primary]
            u.groups = [g.name for g in mine]
            u.admin = any(g.admin for g in mine)
        return users, groups

    def list_users(self) -> List[User]:
        users, _groups = self._load()
        for u in users:
            try:
                code, out, _err = self._call(
                    "dscl", [".", "-read", "/Users/" + u.name, "AuthenticationAuthority"])
            except AccountError:
                continue
            u.locked = (";DisabledUser;" in out) if code == 0 else None
        return users

    # -- changing --------------------------------------------------------
    def create_user(self, name: str, full_name: str, password: str) -> bool:
        """Create the account. Returns True when this create made its home folder (so a
        roll-back may remove it); a folder that was there before, or any doubt, gives False."""
        args = ["-addUser", name] + (["-fullName", full_name] if full_name else []) \
            + ["-password", "-"]
        home = "/Users/" + name
        home_before = self.lexists(home)
        existed = self._exists(name)
        code, out = self._prompt("sysadminctl", args, password)
        if code != 0:
            error = self._refused("sysadminctl", code, out, password)
            if not existed:
                self._remove_partial(name, home, home_before)
            raise error
        if self._exists(name):  # created: the account is there whatever the tool logged
            return self._made_home(name, home, home_before)
        if self._failure_lines(out):
            raise self._refused("sysadminctl", code, out, password)
        raise AccountError(502, "system_refused",
                           "sysadminctl did not create the user %s." % name)

    def _made_home(self, name: str, home: str, home_before: bool) -> bool:
        """True when the account's record reads `home` as its home and that folder wasn't
        there before; False when the record can't be read."""
        if home_before:
            return False
        try:
            code, out, _err = self._call(
                "dscl", [".", "-read", "/Users/" + name, "NFSHomeDirectory"])
        except AccountError:
            code, out = 1, ""
        m = re.search(r"(?m)^NFSHomeDirectory:\s*(\S.*?)\s*$", out) if code == 0 else None
        # sysadminctl deletes the home the record holds: unless it was read and is the folder
        # this create made, keep it (any doubt keeps it)
        return bool(m) and os.path.normpath(m.group(1)) == home

    def _remove_partial(self, name: str, home: str, home_before: bool) -> None:
        """Delete an account a failed -addUser left behind (only ever one this call made),
        and its home folder only when this call made that too."""
        try:
            if self._exists(name):
                keep = [] if self._made_home(name, home, home_before) else ["-keepHome"]
                self._call("sysadminctl", ["-deleteUser", name] + keep)
        except Exception:  # noqa: BLE001  (the create's own error is the one to report)
            pass

    def set_password(self, name: str, password: str) -> None:
        code, out = self._prompt(
            "sysadminctl", ["-resetPasswordFor", name, "-newPassword", "-"], password)
        if code != 0 or self._failure_lines(out):  # fail closed on any unknown failure line
            raise self._refused("sysadminctl", code, out, password)

    def add_to_group(self, name: str, group: str) -> None:
        self._run("dseditgroup", ["-o", "edit", "-a", name, "-t", "user", group])

    def remove_from_group(self, name: str, group: str) -> None:
        self._run("dseditgroup", ["-o", "edit", "-d", name, "-t", "user", group])

    def lock(self, name: str) -> None:
        self._run("pwpolicy", ["-u", name, "disableuser"])

    def unlock(self, name: str) -> None:
        self._run("pwpolicy", ["-u", name, "enableuser"])

    def delete_user(self, name: str, keep_home: bool) -> None:
        code, out, err = self._call(
            "sysadminctl", ["-deleteUser", name] + (["-keepHome"] if keep_home else []))
        if not self._exists(name):
            return  # gone: the delete worked whatever the tool logged
        self._check_outcome("sysadminctl", code, "%s\n%s" % (out, err), None)
        raise AccountError(502, "system_refused",
                           "sysadminctl did not delete the user %s." % name)

    LAUNCHD_RESTART_S = 11.0  # longer than launchd waits before starting an agent again

    def end_sessions(self, name: str) -> None:
        """Boots out the user's launchd domains first (their login session and per-user
        agents), so launchd doesn't start a KeepAlive agent of theirs again, then ends
        whatever is left. A domain with nothing loaded is no failure."""
        try:
            uid = self.getpwnam(name).pw_uid
        except KeyError:
            uid = None
        if uid is not None:
            for domain in ("gui/%d" % uid, "user/%d" % uid):
                try:
                    self._call("launchctl", ["bootout", domain])
                except AccountError:
                    pass  # the kill rounds still run, and say so if programs are left
        self._kill_all(name)
        # launchd waits about 10 s before it starts a KeepAlive agent again, so the rounds can
        # find none while a domain that bootout didn't remove still holds one: look once more
        # after that wait, and say so if anything of theirs is back.
        self.sleep(self.LAUNCHD_RESTART_S)
        if self._pids(name):
            self._kill_all(name)
            raise AccountError(502, "system_refused",
                               "Some of %s's programs are still running." % name)

    def filevault_on(self) -> bool:
        try:
            code, _out, _err = self._call("fdesetup", ["isactive"])
        except AccountError:
            return False
        return code == 0

    def has_secure_token(self, name: str) -> bool:
        _code, out, err = self._call("sysadminctl", ["-secureTokenStatus", name])
        m = re.search(r"\b(ENABLED|DISABLED)\b", "%s\n%s" % (out, err))
        if not m:
            raise AccountError(502, "system_refused",
                               "The secure token status of %s could not be read." % name)
        return m.group(1) == "ENABLED"
