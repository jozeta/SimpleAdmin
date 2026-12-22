# Updates section, step 1: which updates are waiting, from each package tool on this computer
# (docs/superpowers/specs/2026-12-21-updates-and-power-design.md). A check runs in the
# background (softwareupdate asks Apple and can take a minute); the page reads the last result.
# Tools run as argument lists, never through a shell.
import codecs
import collections
import grp
import json
import os
import pwd
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time

UPDATES_LIST_TIMEOUT_S = 300  # softwareupdate -l and dnf check-update can be slow
UPDATES_REFRESH_TIMEOUT_S = 300
UPDATES_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
_BREWS = ("/opt/homebrew/bin/brew", "/usr/local/bin/brew", "/home/linuxbrew/.linuxbrew/bin/brew")


UPDATES_JOB_LINES = 5000  # the newest lines of an install's output that are kept
UPDATES_LINE_MAX = 2000
UPDATES_POLL_S = 0.2
UPDATES_IDLE_HOLD_S = 4 * 3600  # an install holds off the idle timeout this long at most


class UpdatesError(Exception):
    """status and code are for the HTTP answer when it comes from a request."""

    def __init__(self, message, status=500, code="error"):
        super().__init__(message)
        self.status, self.code = status, code


# ---- parsers: text in, updates out ---------------------------------------------------------

_SU_LABEL = re.compile(r"^\s*\*\s*Label:\s*(.+?)\s*$")
_SU_FIELD = re.compile(r"(\w[\w ]*?):\s*([^,]*)")


def _update(uid, name, current, available, restart=False, security=False):
    return {"id": uid, "name": name, "current": current, "available": available,
            "restart": bool(restart), "security": bool(security)}


def parse_softwareupdate(text):
    """softwareupdate -l: '* Label: X' then a tab-indented 'Title: …, Version: …, …' line."""
    out, label = [], None
    for line in text.splitlines():
        m = _SU_LABEL.match(line)
        if m:
            label = m.group(1)
            continue
        if label is not None and line.strip().startswith("Title:"):
            fields = {k.strip(): v.strip() for k, v in _SU_FIELD.findall(line.strip())}
            title = fields.get("Title") or label
            out.append(_update(label, title, None, fields.get("Version") or None,
                               restart=fields.get("Action", "").lower() in ("restart",
                                                                           "shut down"),
                               security=bool(re.search(r"security", title, re.I))))
            label = None
    return out


def parse_brew_outdated(text):
    """brew outdated --json=v2: formulae and casks. Pinned ones are left out (brew won't
    upgrade them)."""
    try:
        data = json.loads(text)
    except ValueError:
        raise UpdatesError("brew outdated didn't answer with JSON.") from None
    if not isinstance(data, dict):
        raise UpdatesError("brew outdated didn't answer with JSON.")
    out = []
    for kind in ("formulae", "casks"):
        items = data.get(kind)
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict) or item.get("pinned"):
                continue
            name = item.get("name")
            if not isinstance(name, str) or not name:
                continue
            installed = item.get("installed_versions")
            current = installed[-1] if isinstance(installed, list) and installed else None
            available = item.get("current_version")
            out.append(_update(name, name, current if isinstance(current, str) else None,
                               available if isinstance(available, str) else None))
    return out


# apt list --upgradable:  name/suite,suite version arch [upgradable from: old]
_APT = re.compile(r"^([a-z0-9][a-z0-9+.\-]*)/(\S+)\s+(\S+)\s+\S+\s+\[upgradable from:\s*([^\]]+)\]")


def parse_apt(text):
    out = []
    for line in text.splitlines():
        m = _APT.match(line.strip())
        if m:
            out.append(_update(m.group(1), m.group(1), m.group(4).strip(), m.group(3),
                               security="-security" in m.group(2)))
    return out


# dnf check-update:  name.arch  version  repo
_DNF = re.compile(r"^([A-Za-z0-9_+.\-]+)\.([A-Za-z0-9_]+)\s+(\S+)\s+(\S+)\s*$")


_DNF_NAME_ONLY = re.compile(r"^[A-Za-z0-9_+.\-]+\.[A-Za-z0-9_]+\s*$")


def parse_dnf(text):
    """A name.arch too long for its column stands on a line of its own, its version and repo
    on the next, indented line: the two are joined."""
    out, seen = [], set()
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("Obsoleting"):
            break  # what follows lists obsoleted packages, not updates
        if _DNF_NAME_ONLY.match(line) and i + 1 < len(lines) and lines[i + 1][:1].isspace():
            line = line.rstrip() + " " + lines[i + 1].strip()
        m = _DNF.match(line)
        if m and m.group(1) not in seen:
            seen.add(m.group(1))
            out.append(_update(m.group(1), m.group(1), None, m.group(3)))
    return out


# pacman -Qu / checkupdates:  name old -> new  [ignored]
_PACMAN = re.compile(r"^(\S+)\s+(\S+)\s+->\s+(\S+)")


def parse_pacman(text):
    out = []
    for line in text.splitlines():
        m = _PACMAN.match(line.strip())
        if m and "[ignored]" not in line:
            out.append(_update(m.group(1), m.group(1), m.group(2), m.group(3)))
    return out


def parse_zypper(text):
    """zypper list-updates: a table 'S | Repository | Name | Current | Available | Arch'."""
    out, header = [], None
    for line in text.splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) < 5:
            continue
        if header is None:
            # "Current Version" / "Available Version" (or just "Current", "Available")
            lowered = [c.lower().split(" ")[0] for c in cells]
            if "name" in lowered and "available" in lowered:
                header = lowered
            continue
        row = dict(zip(header, cells))
        name = row.get("name")
        if name:
            out.append(_update(name, name, row.get("current") or None,
                               row.get("available") or None))
    return out


# ---- the tools -------------------------------------------------------------------------------

def _first_line(*texts):
    for text in texts:
        for line in (text or "").splitlines():
            line = line.strip()
            if line and not line.upper().startswith("WARNING: APT DOES NOT HAVE A STABLE CLI"):
                return line
    return ""


def brew_admin_gids(platform=None):
    """Groups whose members can become root anyway (root's group and the administrators'), so
    a folder they may write to is no way in for them."""
    names = ADMIN_GROUPS["darwin" if (platform or sys.platform) == "darwin" else "linux"]
    gids = {0}
    for name in names:
        try:
            gids.add(grp.getgrnam(name).gr_gid)
        except KeyError:
            pass
    return gids


_BREW_MAX_LINKS = 40
_BREW_CODE = ("Library", "Library/Homebrew", "Library/Homebrew/brew.sh")  # what bin/brew runs
# read by brew when there: under the repository, and under the prefix of both the path as given
# and the real one
_BREW_OPTIONAL = ("Library/Taps", "etc/homebrew/brew.env")


def _walk(path, lstat, readlink, check):
    """The real path of path, found one name at a time from / with every link followed by
    hand, and every entry visited on the way (/, each folder, each link) passed to check(path,
    stat), which returns False to refuse. None when refused, missing or looping."""
    parts = [p for p in path.split("/") if p]
    current, hops = "/", 0
    if not check("/", lstat("/")):
        return None
    while parts:
        name = parts.pop(0)
        if name == ".":
            continue
        if name == "..":
            current = os.path.dirname(current)
            continue
        entry = os.path.join(current, name)
        st = lstat(entry)
        if not check(entry, st):
            return None
        if stat.S_ISLNK(st.st_mode):
            hops += 1
            if hops > _BREW_MAX_LINKS:
                return None
            target = readlink(entry)
            if target.startswith("/"):
                current = "/"
            parts = [p for p in target.split("/") if p] + parts
        else:
            current = entry
    return current


def _read_text(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


_ACCOUNT_ID = re.compile(r"[0-9]+")
_ACCOUNT_ID_MAX = 4294967294  # (uid_t) -1 is "none"


def _account_id(text):
    """A user or group number: ASCII digits only, 0 to _ACCOUNT_ID_MAX; else ValueError."""
    if not _ACCOUNT_ID.fullmatch(text) or int(text) > _ACCOUNT_ID_MAX:
        raise ValueError("not an account number")
    return int(text)


def _colon_rows(text, fields, ids):
    """The rows of an /etc/passwd or /etc/group text, lines ended at \n only (str.splitlines
    would also break at U+2028 inside a field), with the fields at `ids` as numbers. Blank and
    # lines are skipped; a line with fewer than `fields` fields, a NIS +/- line or a number
    that can't be read is a ValueError: fail closed."""
    rows = []
    for line in text.split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        f = line.split(":")
        if len(f) < fields or not f[0] or f[0].startswith(("+", "-")):
            raise ValueError("unreadable line")
        for i in ids:
            f[i] = _account_id(f[i])
        rows.append(f)
    return rows


def _nss_local_only(text):
    """"files" when nsswitch.conf has one passwd and one group line (and at most one
    initgroups line), each naming only files (actions in [...] aside); "systemd" when some
    name files then systemd (stock Debian, Ubuntu and Arch: systemd's userdb, which
    /etc/passwd doesn't show, must then be enumerated too); None for anything else (sss, ldap,
    nis, compat: a directory)."""
    found = {}
    for line in text.split("\n"):
        line = line.split("#", 1)[0]
        key, sep, rest = line.partition(":")
        key = key.strip()
        if sep and key in ("passwd", "group", "initgroups"):
            if key in found:
                return None  # which line counts isn't ours to guess
            found[key] = re.sub(r"\[[^\]]*\]", " ", rest).split()
    if not {"passwd", "group"} <= set(found):
        return None
    if not all(names in (["files"], ["files", "systemd"]) for names in found.values()):
        return None
    return "systemd" if any("systemd" in names for names in found.values()) else "files"


def brew_own_gids(uid, read=_read_text, platform=None, getgrgid=grp.getgrgid,
                  getpwall=pwd.getpwall, getgrall=grp.getgrall):
    """{uid's primary group} when it is the user's private group, as Linuxbrew's installer
    gives its folders (ug=rwx), and accounts are local only: /etc/nsswitch.conf names only
    files (or files then systemd) for passwd, group and initgroups, once each; every line of
    /etc/passwd and /etc/group can be read (no NIS +/- lines, numbers ASCII digits up to
    4294967294); the user has one line in /etc/passwd, which names the group; /etc/group has
    exactly one line with that number, named after the user, with no other member; no other
    /etc/passwd line has it as primary group; and the system's own lookup gives that group the
    same name and no other member. With systemd listed, the system's full account lists (with
    userdb) must show no other account with that primary group and one group with that
    number, the user's, with no other member. Otherwise (a directory account, a missing file,
    any error) and on macOS, empty."""
    if (platform or sys.platform) == "darwin":
        return set()
    try:
        sources = _nss_local_only(read("/etc/nsswitch.conf"))
        if sources is None:
            return set()
        users = _colon_rows(read("/etc/passwd"), 4, (2, 3))
        groups = _colon_rows(read("/etc/group"), 3, (2,))
        mine = [u for u in users if u[2] == uid]
        if len(mine) != 1:
            return set()
        name, gid = mine[0][0], mine[0][3]
        lines = [g for g in groups if g[2] == gid]
        members = {m for m in (lines[0][3] if len(lines) == 1 and len(lines[0]) > 3 else "")
                   .split(",") if m}
        if len(lines) != 1 or lines[0][0] != name or members - {name}:
            return set()
        if any(u is not mine[0] and u[3] == gid for u in users):
            return set()
        group = getgrgid(gid)
        if group.gr_name != name or set(group.gr_mem) - {name}:
            return set()
        if sources == "systemd":
            if any(p.pw_gid == gid and p.pw_uid != uid for p in getpwall()):
                return set()
            same = [g for g in getgrall() if g.gr_gid == gid]
            if len(same) != 1 or same[0].gr_name != name or set(same[0].gr_mem) - {name}:
                return set()
    except Exception:  # noqa: BLE001 - any surprise: the rule doesn't apply
        return set()
    return {gid}


def brew_trusted(path, uid, lstat=os.lstat, readlink=os.readlink, admin_gids=None,
                 own_gids=None):
    """_brew_trusted, False on any error: a check that breaks never runs brew, nor stops the
    other sources."""
    try:
        return _brew_trusted(path, uid, lstat, readlink, admin_gids, own_gids)
    except Exception:  # noqa: BLE001 - a broken check means "not trusted"
        return False


def _brew_trusted(path, uid, lstat, readlink, admin_gids, own_gids):
    """True when no account but uid, root and administrators can change what running `path`
    runs: every entry on the way from / to the program (each folder, and each link, whose own
    mode means nothing but whose owner does), the program (a regular, executable file), and the
    Homebrew code it runs (_BREW_CODE in the folder above its bin folder). Each is owned by uid
    or root, not writable by others, and writable by its group only when that is an
    administrators' group or uid's own private group (brew_own_gids). Links are followed by
    hand, never by the system, so nobody else can swap one in between this check and the run."""
    if admin_gids is None:
        admin_gids = brew_admin_gids()
    if own_gids is None:
        own_gids = brew_own_gids(uid)
    writers = set(admin_gids) | set(own_gids)  # groups that may write

    def check(_entry, st):
        if st.st_uid not in (uid, 0):
            return False
        if stat.S_ISLNK(st.st_mode):
            return True
        return not (st.st_mode & 0o002 or (st.st_mode & 0o020 and st.st_gid not in writers))

    def regular(where, executable):
        real = _walk(where, lstat, readlink, check)
        if real is None:
            return None
        st = lstat(real)
        if not stat.S_ISREG(st.st_mode) or (executable and not st.st_mode & 0o111):
            return None
        return real
    try:
        real = regular(path, True)
        if real is None:
            return False
        repo = os.path.dirname(os.path.dirname(real))
        for rel in _BREW_CODE:
            where = os.path.join(repo, rel)
            if rel.endswith(".sh"):
                if regular(where, False) is None:
                    return False
            elif _walk(where, lstat, readlink, check) is None:
                return False
        given = os.path.dirname(os.path.dirname(os.path.normpath(path)))
        for where in dict.fromkeys(os.path.join(prefix, rel) for prefix in (repo, given)
                                   for rel in _BREW_OPTIONAL):
            while True:  # missing is fine when the nearest folder that is there passes
                try:
                    if _walk(where, lstat, readlink, check) is None:
                        return False
                    break
                except FileNotFoundError:
                    if where == os.path.dirname(where):
                        return False
                    where = os.path.dirname(where)
    except OSError:
        return False
    return True


def update_sources(platform, elevated, which, home, trusted=brew_trusted, uid=None):
    """The sources on this computer: [{id, name, refresh, list, ok, parse, env, note}], in
    the order they're checked. refresh runs first when not None (and its failure is noted, not
    fatal); list's exit code must be in ok."""
    env = {"LC_ALL": "C", "PATH": UPDATES_PATH}
    out = []
    if platform == "darwin":
        if which("softwareupdate"):
            out.append({"id": "softwareupdate", "name": "macOS (Software Update)",
                        "refresh": None, "list": ["softwareupdate", "-l"], "ok": (0,),
                        "parse": parse_softwareupdate, "env": env, "note": None,
                        "install_all": ["softwareupdate", "-i", "-a"],
                        "install_some": ["softwareupdate", "-i"]})
    else:
        if which("apt-get") and which("apt"):
            out.append({"id": "apt", "name": "APT packages",
                        "refresh": ["apt-get", "update", "-q"] if elevated else None,
                        "list": ["apt", "list", "--upgradable"], "ok": (0,),
                        "parse": parse_apt, "env": env,
                        "note": None if elevated else "The package lists weren't refreshed "
                        "(that needs root): this is what apt knew at its last update.",
                        # never stop to ask about a changed configuration file: keep the
                        # one on this computer
                        "install_all": ["apt-get", "upgrade", "-y"] + _APT_KEEP,
                        "install_some": ["apt-get", "install", "--only-upgrade", "-y"]
                        + _APT_KEEP,
                        "install_env": dict(env, DEBIAN_FRONTEND="noninteractive",
                                            APT_LISTCHANGES_FRONTEND="none")})
        if which("dnf"):
            out.append({"id": "dnf", "name": "DNF packages", "refresh": None,
                        "list": ["dnf", "-q", "check-update"], "ok": (0, 100),
                        "parse": parse_dnf, "env": env, "note": None,
                        "install_all": ["dnf", "upgrade", "-y"],
                        "install_some": ["dnf", "upgrade", "-y"]})
        if which("pacman"):
            checkupdates = bool(which("checkupdates"))
            # checkupdates: 2 is "no updates", 1 a failure; pacman -Qu: 1 is "nothing listed"
            out.append({"id": "pacman", "name": "pacman packages", "refresh": None,
                        "list": ["checkupdates"] if checkupdates else ["pacman", "-Qu"],
                        "ok": (0, 2) if checkupdates else (0, 1), "parse": parse_pacman,
                        "env": env, "private_db": checkupdates,
                        "note": None if checkupdates else "The package database wasn't "
                        "refreshed: install pacman-contrib for checkupdates.",
                        # a selection would be a partial upgrade, which Arch doesn't support
                        "install_all": ["pacman", "-Syu", "--noconfirm"],
                        "install_some": None})
        if which("zypper"):
            out.append({"id": "zypper", "name": "zypper packages", "refresh": None,
                        "list": ["zypper", "--non-interactive", "--quiet", "list-updates"],
                        # 100-104 and 106 are information (106: a repository was skipped);
                        # 105 means a signal stopped it
                        "ok": (0, 100, 101, 102, 103, 104, 106),
                        "parse": parse_zypper, "env": env, "note": None,
                        "install_all": ["zypper", "--non-interactive", "update"],
                        "install_some": ["zypper", "--non-interactive", "update"]})
    brews = [path for path in _BREWS if which(path)]
    me = os.geteuid() if uid is None else uid

    def mine(path):
        try:
            return bool(trusted(path, me))
        except Exception:  # noqa: BLE001 - a broken check never stops the other sources
            return False
    # Running another user's brew would run their code (its Ruby) as this user: the first one
    # that only this user (or root, or an administrator) can change, or none.
    brew = next((path for path in brews if mine(path)), brews[0] if brews else None)
    if brew:
        note, skip = None, elevated
        if elevated:
            note = ("Homebrew refuses to run as root, so it isn't checked while SimpleAdmin "
                    "runs as root.")
        elif not mine(brew):
            skip = True
            note = ("Homebrew here belongs to another user (or sits in a folder another user "
                    "can change), so it isn't checked: run SimpleAdmin as that user to see its "
                    "updates.")
        brew_env = {"LC_ALL": "C", "PATH": os.path.dirname(brew) + ":" + UPDATES_PATH,
                    "HOME": home or "/", "HOMEBREW_NO_AUTO_UPDATE": "1",
                    "HOMEBREW_NO_ENV_HINTS": "1", "HOMEBREW_NO_ANALYTICS": "1",
                    "HOMEBREW_NO_COLOR": "1"}
        out.append({"id": "brew", "name": "Homebrew", "skip": skip,
                    "refresh": [brew, "update", "--quiet"],
                    "list": [brew, "outdated", "--json=v2"], "ok": (0, 1),
                    "parse": parse_brew_outdated, "env": brew_env, "note": note,
                    "install_all": [brew, "upgrade"], "install_some": [brew, "upgrade"],
                    "needs_root": False,
                    # checked again right before an install: time has passed since the check
                    "still_trusted": lambda: mine(brew)})
    for source in out:
        source.setdefault("needs_root", True)
        source["can_select"] = source.get("install_some") is not None
    return out


_APT_KEEP = ["-o", "Dpkg::Options::=--force-confdef", "-o", "Dpkg::Options::=--force-confold"]


def install_command(source, ids):
    """(argv, env) installing ids of source, or all its updates when ids is empty."""
    argv = list(source["install_some"]) + list(ids) if ids else list(source["install_all"])
    return argv, dict(source.get("install_env") or source["env"])


def _spawn_install(argv, env, out_fd):
    """Starts an install writing its output to out_fd, in its own session: Ctrl+C at
    SimpleAdmin's console doesn't reach it, and if SimpleAdmin stops the install goes on (its
    output goes to a file, not a pipe that would break)."""
    return subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=out_fd,
                            stderr=subprocess.STDOUT, env=env, start_new_session=True,
                            close_fds=True)


_ANSI = re.compile(r"\x1b(\[[0-9;?]*[ -/]*[@-~]|\][^\x07]*(\x07|\x1b\\)|[@-Z\\-_])")


def _clean_line(text, cap=True):
    text = _ANSI.sub("", text)
    text = "".join(ch if ch.isprintable() or ch == "\t" else " " for ch in text).rstrip()
    return text[:UPDATES_LINE_MAX] if cap else text


def _run_tool(argv, env, timeout):
    done = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          errors="replace", env=env, timeout=timeout)
    return done.returncode, done.stdout, done.stderr


def _which(name):
    if os.path.isabs(name):
        return name if os.access(name, os.X_OK) else None
    return shutil.which(name, path=UPDATES_PATH)


def check_source(source, run):
    """{id, name, updates, note, error} for one source; never raises."""
    result = {"id": source["id"], "name": source["name"], "updates": [],
              "note": source.get("note"), "error": None, "skipped": bool(source.get("skip")),
              "can_select": bool(source.get("can_select")),
              "needs_root": bool(source.get("needs_root"))}
    if result["skipped"]:
        return result
    notes = [source["note"]] if source.get("note") else []
    if source.get("refresh"):
        # a refresh that fails, hangs or can't start is a note: the listing still runs
        why = None
        try:
            code, out, err = run(source["refresh"], source["env"], UPDATES_REFRESH_TIMEOUT_S)
            if code != 0:
                why = _first_line(err, out) or "exit code %d" % code
        except subprocess.TimeoutExpired:
            why = "no answer within %d s" % UPDATES_REFRESH_TIMEOUT_S
        except OSError as exc:
            why = "%s couldn't be started: %s" % (os.path.basename(source["refresh"][0]),
                                                  exc.strerror or exc)
        if why:
            notes.append("Refreshing the list failed (%s), so it may be out of date." % why)
    env, private = source["env"], None
    try:
        if source.get("private_db"):
            # checkupdates' own default, /tmp/checkup-db-<uid>, is a name another local user
            # can take first and fill with links: a new folder only this account can open
            private = tempfile.mkdtemp(prefix="simpleadmin-checkup-")
            env = dict(env, CHECKUPDATES_DB=private)
        code, out, err = run(source["list"], env, UPDATES_LIST_TIMEOUT_S)
        if code not in source["ok"]:
            raise UpdatesError(_first_line(err, out) or "%s ended with code %d"
                               % (os.path.basename(source["list"][0]), code))
        result["updates"] = source["parse"](out)
    except subprocess.TimeoutExpired as exc:
        result["error"] = "%s didn't answer within %d s." % (
            os.path.basename(exc.cmd[0]) if exc.cmd else "The tool", exc.timeout)
    except UpdatesError as exc:
        result["error"] = str(exc)
    except OSError as exc:
        result["error"] = "%s couldn't be started: %s" % (
            os.path.basename(source["list"][0]), exc.strerror or exc)
    finally:
        if private:
            shutil.rmtree(private, ignore_errors=True)  # never follows the links in it
    result["note"] = " ".join(notes) or None
    return result


class Updates:
    """The waiting updates, checked in the background. elevated() -> bool. run, which,
    platform, exists, home, clock and thread can be replaced in tests."""

    def __init__(self, elevated, run=_run_tool, which=_which, platform=None,
                 exists=os.path.exists, home=None, clock=time.time, thread=threading.Thread,
                 spawn=_spawn_install, sleep=time.sleep, say=None, power_pending=lambda: None,
                 brew_trusted=brew_trusted):
        self._elevated = elevated
        self._brew_trusted = brew_trusted
        self._run = run
        self._which = which
        self._platform = platform or sys.platform
        self._exists = exists
        self._home = home if home is not None else os.path.expanduser("~")
        self._clock = clock
        self._thread = thread
        self._lock = threading.Lock()
        self._checking = False
        self._checked_at = None
        self._sources = None  # the last full check's results
        self._partial = []    # results of the check under way, as they come
        self._defs = {}       # source id -> how to install, from the last check
        self._spawn = spawn
        self._power_pending = power_pending
        self._sleep = sleep
        self._say = say if say is not None else (lambda line: globals()["say"](line))
        self._job = None      # the last install: {id, source, name, ids, state, ...}
        self._jobs = 0
        self._lines = collections.deque(maxlen=UPDATES_JOB_LINES)  # [{seq, text}]
        self._seq = 0
        self._job_first = 1
        self._claimed = False

    def state(self):
        """The last result (checked_at None: never checked). Nothing starts a check but
        check(): the pages ask for one when there has been none."""
        with self._lock:
            sources = self._sources if self._sources is not None else list(self._partial)
            body = {"checking": self._checking, "checked_at": self._checked_at,
                    "elevated": bool(self._elevated()), "sources": sources,
                    "restart_needed": self._restart_needed(),
                    "job": dict(self._job) if self._job else None}
        return body

    def _restart_needed(self):
        """Installed updates wait for a restart (Debian and Ubuntu say so in a file)."""
        return self._platform != "darwin" and self._exists("/var/run/reboot-required")

    def check(self):
        """Starts a check unless one runs, or an install (a check follows it). Returns the
        state."""
        with self._lock:
            if self._checking or self._running():
                start = False
            else:
                self._checking, self._partial, start = True, [], True
        if start:
            self._start_check()
        return self.state()

    def _start_check(self):
        """Starts the check thread for a check already marked as running."""
        try:
            self._thread(target=self._check, daemon=True, name="updates-check").start()
        except Exception:
            with self._lock:
                self._checking = False
            raise

    def _check(self):
        results, defs = [], {}
        try:
            sources = update_sources(self._platform, bool(self._elevated()), self._which,
                                     self._home, trusted=self._brew_trusted)
            defs = {s["id"]: s for s in sources if not s.get("skip")}
            for source in sources:
                result = check_source(source, self._run)
                results.append(result)
                with self._lock:
                    self._partial = list(results)
        finally:
            with self._lock:
                self._sources = results
                self._defs = defs
                self._checked_at = self._clock()
                self._checking = False

    # ---- installing: one job at a time, kept going whatever happens to the page

    def _running(self):
        """An install runs, or one is being started (claimed)."""
        return self._claimed or (bool(self._job) and self._job["state"] == "running")

    def installing(self):
        with self._lock:
            return self._running()

    def holds_idle(self):
        """True while an install runs, for UPDATES_IDLE_HOLD_S at most: a tool that hangs
        mustn't keep SimpleAdmin up on the network for ever (Power and Stop still wait)."""
        with self._lock:
            if self._claimed:
                return True
            return self._running() and self._clock() - self._job["started"] < UPDATES_IDLE_HOLD_S

    def _log(self, line):
        try:
            self._say(_clean_line(line))
        except Exception:  # noqa: BLE001 (a log that fails must not change what happens)
            pass

    def busy_reason(self):
        """Why restarting or stopping must wait, or None."""
        with self._lock:
            if self._claimed:
                return "Updates are being installed."
            if self._running():
                return "Updates from %s are being installed." % self._job["name"]
        return None

    def install(self, source_id, ids, who=None):
        """Starts installing ids (all when empty) of one source from the last check. Returns
        the job. UpdatesError (status, code) when it can't."""
        if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
            raise UpdatesError("Send the updates as a list of their ids.", 400, "bad_request")
        ids = list(dict.fromkeys(ids))
        with self._lock:
            if self._running():
                raise UpdatesError("Updates are being installed already: wait for them to "
                                   "finish.", 409, "busy")
            if self._checking:
                raise UpdatesError("A check for updates is running: try again when it's "
                                   "done.", 409, "busy")
            if self._sources is None:
                raise UpdatesError("Check for updates first.", 409, "not_checked")
            result = next((s for s in self._sources
                           if s["id"] == source_id and not s.get("skipped")), None)
            source = self._defs.get(source_id)
            if result is None or source is None or result["error"]:
                raise UpdatesError("There is no such update tool to install from.", 400,
                                   "unknown_source")
            if source["needs_root"] and not self._elevated():
                raise UpdatesError("Installing updates needs administrator rights: start "
                                   "SimpleAdmin as root (sudo).", 403, "not_elevated")
            if ids and not source["can_select"]:
                raise UpdatesError("%s installs all its updates at once, not a selection."
                                   % source["name"], 400, "select_not_supported")
            if source.get("still_trusted") and not source["still_trusted"]():
                raise UpdatesError("%s here has changed hands since the check: check again."
                                   % source["name"], 409, "not_checked")
            listed = {u["id"] for u in result["updates"]}
            if any(i not in listed or i.startswith("-") for i in ids):
                raise UpdatesError("An update asked for isn't in the last check: check "
                                   "again.", 400, "unknown_update")
            # claimed, not yet begun: the last install and its output stay until Power is asked
            self._claimed = True
        # Claimed first, then Power asked (it does the same the other way round): of an
        # install and a restart asked for at once, at least one sees the other.
        try:
            going = self._power_pending()
        except BaseException:
            going = "unknown"
        with self._lock:
            self._claimed = False
            if not going:
                self._jobs += 1
                self._job = {"id": self._jobs, "source": source_id, "name": source["name"],
                             "ids": ids, "state": "running", "started": self._clock(),
                             "ended": None, "code": None}
                self._lines.clear()
                self._job_first = self._seq + 1  # the first line number of this job
                job = dict(self._job)
        if going:
            raise UpdatesError("This computer is going to %s: install the updates after it."
                               % ("restart" if going == "restart" else "shut down"),
                               409, "busy")
        argv, env = install_command(source, ids)
        self._log("Installing updates from %s: %s%s" % (
            source["name"], ", ".join(ids) if ids else "all",
            " (from %s)" % who if who else ""))
        try:
            self._thread(target=lambda: self._run_job(argv, env), daemon=True,
                         name="updates-install").start()
        except Exception:
            self._finish(None, "The install couldn't be started.")
            raise
        return job

    def _add(self, text):
        """One line of output, kept in pieces of UPDATES_LINE_MAX when longer."""
        text = _clean_line(text, cap=False)
        with self._lock:
            for i in range(0, len(text), UPDATES_LINE_MAX):
                self._seq += 1
                self._lines.append({"seq": self._seq, "text": text[i:i + UPDATES_LINE_MAX]})

    def _finish(self, code, why=None, then_check=False):
        """Ends the job. then_check: a check is marked as running in the same step (a page
        asking in between never sees the job done and no check), and started after."""
        if why:
            self._add(why)
        with self._lock:
            job = self._job
            job["code"] = code
            job["state"] = "done" if code == 0 else "failed"
            job["ended"] = self._clock()
            if then_check:
                then_check = not self._checking
                if then_check:
                    self._checking, self._partial = True, []
        if code == 0:
            self._log("Updates from %s installed." % job["name"])
        else:
            self._log("Error: installing updates from %s failed (%s)." % (
                job["name"], "exit code %d" % code if code is not None else why or "not run"))
        if then_check:
            try:
                self._start_check()  # the list changed
            except Exception:  # noqa: BLE001 (the check is marked as not running again)
                pass

    def _run_job(self, argv, env):
        code, why = None, None
        try:
            fd, path = tempfile.mkstemp(prefix="simpleadmin-updates-")
            try:
                reader = os.open(path, os.O_RDONLY)
            except BaseException:
                os.close(fd)
                raise
            finally:
                os.unlink(path)  # gone from the folder; both ends stay open
            try:
                try:
                    proc = self._spawn(argv, env, fd)
                except OSError as exc:
                    why = "%s couldn't be started: %s" % (os.path.basename(argv[0]),
                                                          exc.strerror or exc)
                    return
                finally:
                    os.close(fd)
                decoder = codecs.getincrementaldecoder("utf-8")("replace")
                pending = ""
                while True:
                    code = proc.poll()
                    while True:
                        chunk = os.read(reader, 65536)
                        if not chunk:
                            break
                        pending += decoder.decode(chunk)
                        parts = re.split(r"\r\n|\r|\n", pending)
                        pending = parts.pop()
                        for part in parts:
                            self._add(part)
                        while len(pending) > UPDATES_LINE_MAX:  # a line with no end, in pieces
                            self._add(pending[:UPDATES_LINE_MAX])
                            pending = pending[UPDATES_LINE_MAX:]
                    if code is not None:
                        break
                    self._sleep(UPDATES_POLL_S)
                pending += decoder.decode(b"", final=True)
                if pending:
                    self._add(pending)
            finally:
                os.close(reader)
        except Exception as exc:  # never leave the job running for ever
            why = why or "The install couldn't be followed: %s" % exc
        finally:
            self._finish(code, why, then_check=True)

    def job_since(self, since):
        """The job and its output lines after line `since`; dropped: lines after `since`
        that are no longer kept."""
        with self._lock:
            lines = [dict(x) for x in self._lines if x["seq"] > since]
            first = lines[0]["seq"] if lines else self._seq + 1
            # only this job's lines count: those of an earlier one aren't dropped
            since = max(since, self._job_first - 1)
            return {"job": dict(self._job) if self._job else None, "lines": lines,
                    "next": self._seq, "dropped": max(0, first - since - 1)}

    def summary_check(self):
        """The Security section's "Updates" item, from the last result."""
        body = self.state()
        title = "Updates"
        if body["checked_at"] is None:
            return {"id": "updates", "title": title, "state": "unknown", "how": "",
                    "detail": "Checking for updates… this can take a minute."
                    if body["checking"] else "Updates haven't been checked yet."}
        sources = body["sources"]
        skipped = [s for s in sources if s.get("skipped")]
        sources = [s for s in sources if not s.get("skipped")]
        checked = [s for s in sources if not s["error"]]
        waiting = [u for s in checked for u in s["updates"]]
        security = sum(1 for u in waiting if u["security"])
        failed = [s for s in sources if s["error"]]
        if not sources and skipped:
            return {"id": "updates", "title": title, "state": "unknown", "how": "",
                    "detail": " ".join(s["note"] or "%s wasn't checked." % s["name"]
                                       for s in skipped)}
        if not sources:
            return {"id": "updates", "title": title, "state": "unknown", "how": "",
                    "detail": "No update tool SimpleAdmin knows was found."}
        if not checked:
            return {"id": "updates", "title": title, "state": "unknown", "how": "",
                    "detail": "The update tools couldn't be asked: %s" % failed[0]["error"]}
        parts = []
        if waiting:
            parts.append("%d update%s waiting%s." % (
                len(waiting), "s are" if len(waiting) != 1 else " is",
                " (%d for security)" % security if security else ""))
            restarts = sum(1 for u in waiting if u["restart"])
            if restarts:
                parts.append("%d of them restart%s the computer." % (
                    restarts, "s" if restarts == 1 else ""))
        else:
            parts.append("No updates are waiting in what was checked." if skipped
                         else "No updates are waiting.")
        if body["restart_needed"]:
            parts.append("A restart is needed to finish installing updates.")
        if failed:
            parts.append("%s couldn't be checked." % ", ".join(s["name"] for s in failed))
        # Skipped for a fixed reason (root, or another account's Homebrew) that this run can't
        # clear: said, not a failure, so it doesn't lower the state.
        for s in skipped:
            parts.append("%s wasn't checked: %s" % (s["name"], s["note"] or "it was skipped."))
        attention = bool(waiting) or body["restart_needed"]
        how = ""
        if waiting:
            how = "See them, and install them, on the Updates page."
        elif body["restart_needed"]:
            how = "Restart this computer (Power) when it suits."
        return {"id": "updates", "title": title, "how": how,
                "state": "attention" if attention else ("unknown" if failed else "ok"),
                "detail": " ".join(parts)}
