# Services: systemd units (Linux) and launchd jobs (macOS); list, details, start, stop, restart.
# Every tool runs as an argument list with a timeout; ids from the page must be in the listing.
import os
import re
import subprocess
import sys

SERVICE_TIMEOUT_S = 30.0
# systemctl start/stop/restart waits for the job, and systemd's default TimeoutStopSec (and
# TimeoutStartSec) is 90 s: wait longer than that rather than report a stop still under way.
SERVICE_ACTION_TIMEOUT_S = 100.0
# Unit-file states that can't be started as they are.
_NOT_STARTABLE = ("masked", "masked-runtime", "alias")
# An unloaded static unit has no [Install] section: others pull it in (reboot, power off, ...), so
# it isn't listed. Generated (SysV scripts) and indirect (socket-activated) units are services.
_PULLED_IN = ("static", "transient")
# systemd's own instances (systemd-cryptsetup@, fsck@, zram-setup@, coredump@, ...) are plumbing
# per device, crash or connection, not services: left out, apart from the ones that are
# (containers, virtual machines, journal namespaces). Decided after review: hiding by default is
# the safer mistake; a stuck instance can still be stopped from the Terminal.
_SYSTEMD_INSTANCE_SERVICES = ("systemd-nspawn@", "systemd-vmspawn@", "systemd-journald@")


def _plumbing(name):
    return (name.startswith("systemd-") and "@" in name
            and not name.startswith(_SYSTEMD_INSTANCE_SERVICES))


# Starting these powers off, reboots, sleeps or drops to a rescue shell: never listed, loaded or
# not (power is the Power section's, with its own confirmation). Best effort by name: a vendor
# unit can do the same under another name, which is why the page asks before every start.
_POWER_UNITS = frozenset("%s.service" % n for n in (
    "systemd-poweroff", "systemd-reboot", "systemd-halt", "systemd-kexec", "systemd-soft-reboot",
    "systemd-suspend", "systemd-hibernate", "systemd-hybrid-sleep",
    "systemd-suspend-then-hibernate", "systemd-sysupdate-reboot", "emergency", "rescue",
    "debug-shell"))
SERVICE_ACTIONS = ("start", "stop", "restart")
_UNIT_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9:_.@\\-]*\.service")
_TOOL_ENV = {"LC_ALL": "C", "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "SYSTEMD_COLORS": "0",
             "SYSTEMD_PAGER": ""}


class ServiceError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def _no_service():
    return ServiceError(404, "not_found", "There is no such service.")


# ---- systemd

def parse_systemd_units(text):
    """`systemctl list-units --type=service --all --no-legend --plain`: every unit systemd has in
    memory, with its load state; one whose file is gone and that isn't running is left out."""
    units = []
    for line in text.splitlines():
        parts = line.lstrip("\u25cf* ").split(None, 4)
        if len(parts) < 4 or not parts[0].endswith(".service"):
            continue
        if parts[0] in _POWER_UNITS or _plumbing(parts[0]):
            continue
        if parts[1] == "not-found" and parts[2] == "inactive":
            continue
        # Masking doesn't stop a unit: one with something still running stays, to be stopped.
        if parts[1] in _NOT_STARTABLE and parts[2] not in (
                "active", "activating", "deactivating", "reloading"):
            continue
        units.append({"name": parts[0], "load": parts[1], "active": parts[2], "sub": parts[3],
                      "description": parts[4].strip() if len(parts) > 4 else ""})
    return units


def parse_unit_files(text):
    """`systemctl list-unit-files --type=service --no-legend`: {unit: state}."""
    out = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].endswith(".service"):
            out[parts[0]] = parts[1]
    return out


def systemd_state(active, sub):
    """(state, detail) for the page from systemd's ACTIVE and SUB columns."""
    if active == "active":
        return ("done" if sub == "exited" else "running"), sub
    if active == "reloading":
        return "running", sub
    if active == "failed":
        return "failed", sub
    if active == "activating":
        return "starting", sub
    if active == "deactivating":
        return "stopping", sub
    return "stopped", sub


def _int_or_none(text):
    try:
        value = int(text)
    except (TypeError, ValueError):
        return None
    return value


def parse_systemd_show(text):
    """The few `systemctl show` properties the details dialog uses."""
    props = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
    program = None
    m = re.search(r"\bpath=([^ ;]+)", props.get("ExecStart", ""))
    if m:
        program = m.group(1)
    pid = _int_or_none(props.get("ExecMainPID"))
    return {"path": props.get("FragmentPath") or None, "program": program,
            "pid": pid if pid else None, "last_exit": _int_or_none(props.get("ExecMainStatus")),
            "boot": props.get("UnitFileState") or None}


# ---- launchd

def parse_launchd_services(text):
    """The `services = {...}` block of `launchctl print <domain>`: [{label, pid, status}].
    Running apps that macOS registers there (application.*) aren't services."""
    rows = []
    inside = False
    for line in text.splitlines():
        if line == "\tservices = {":
            inside = True
            continue
        if inside and line == "\t}":
            break
        if not inside:
            continue
        parts = line.split()
        if len(parts) != 3 or parts[2].startswith("application."):
            continue
        pid = _int_or_none(parts[0])
        rows.append({"label": parts[2], "pid": pid if pid else None, "status": parts[1]})
    return rows


def launchd_state(pid, status):
    """(state, detail): running with a PID, failed with a non-zero last exit status, else
    stopped (including launchd's bracketed flags such as (jt))."""
    if pid:
        return "running", None
    code = _int_or_none(status)
    if code:
        return "failed", "last exit status %d" % code
    return "stopped", None


def parse_launchd_info(text):
    """The first level of `launchctl print <domain>/<label>`."""
    props = {}
    for line in text.splitlines():
        m = re.match(r"^\t([a-z][a-z ]*) = (.*)$", line)
        if m and not m.group(2).endswith("{"):
            props.setdefault(m.group(1), m.group(2))
    pid = _int_or_none(props.get("pid"))
    path = props.get("path")
    return {"path": path if path and path.startswith("/") else None,
            "program": props.get("program") or None,
            "pid": pid if pid else None,
            "last_exit": _int_or_none(props.get("last exit code")),
            "keepalive": "keepalive" in props.get("properties", "").split(" | ")}


# ---- the section

class Services:
    """elevated() -> bool. run, platform, uid and has_systemd can be replaced in tests."""

    def __init__(self, elevated, run=subprocess.run, platform=None, uid=os.getuid,
                 has_systemd=None):
        self._elevated = elevated
        self._run = run
        self._platform = platform or sys.platform
        self._uid = uid
        self._has_systemd = has_systemd or (lambda: os.path.isdir("/run/systemd/system"))

    @property
    def manager(self):
        if self._platform == "darwin":
            return "launchd"
        if self._platform.startswith("linux") and self._has_systemd():
            return "systemd"
        return None

    def _tool(self, args, timeout=SERVICE_TIMEOUT_S):
        try:
            done = self._run(args, capture_output=True, text=True, timeout=timeout,
                             env=_TOOL_ENV, errors="replace")
        except subprocess.TimeoutExpired:
            raise ServiceError(502, "failed", "%s didn't answer within %d s."
                               % (args[0], timeout)) from None
        except OSError as exc:
            raise ServiceError(502, "failed", "%s couldn't be run: %s"
                               % (args[0], exc.strerror or exc)) from None
        return done

    def _output(self, args):
        done = self._tool(args)
        if done.returncode != 0:
            raise ServiceError(502, "failed", self._first_line(done, args))
        return done.stdout

    @staticmethod
    def _first_line(done, args):
        for text in (done.stderr, done.stdout):
            for line in (text or "").splitlines():
                if line.strip():
                    return line.strip()[:300]
        return "%s failed (exit status %d)." % (args[0], done.returncode)

    # ---- listing

    def _entries(self):
        manager = self.manager
        if manager == "systemd":
            return self._systemd_entries()
        if manager == "launchd":
            return self._launchd_entries()
        return []

    def _systemd_entries(self):
        units = parse_systemd_units(self._output(
            ["systemctl", "list-units", "--type=service", "--all", "--no-legend", "--no-pager",
             "--plain"]))
        try:
            files = parse_unit_files(self._output(
                ["systemctl", "list-unit-files", "--type=service", "--no-legend", "--no-pager"]))
        except ServiceError:
            files = {}
        out = []
        for u in units:
            state, detail = systemd_state(u["active"], u["sub"])
            if u["load"] != "loaded":
                detail = u["load"]  # bad-setting, error, ...: worth seeing
            out.append({"id": u["name"], "name": u["name"][:-len(".service")],
                        "description": u["description"], "state": state, "detail": detail,
                        "pid": None, "boot": files.get(u["name"]), "scope": "system",
                        "needs_admin": True})
        # systemd unloads a unit nothing refers to (a disabled service once it has stopped):
        # it is still installed and can be started, so its unit file is listed as stopped.
        loaded = {u["name"] for u in units}
        for name, boot in files.items():
            # "@": a template or an instance generated per device (cryptsetup, fsck, resume).
            if (name in loaded or "@" in name or boot in _NOT_STARTABLE
                    or boot in _PULLED_IN or name in _POWER_UNITS):
                continue
            if not _UNIT_RE.fullmatch(name):
                continue
            out.append({"id": name, "name": name[:-len(".service")], "description": "",
                        "state": "stopped", "detail": "not loaded", "pid": None, "boot": boot,
                        "scope": "system", "needs_admin": True})
        return out

    def _launchd_domains(self):
        return [("system", "system"), ("gui/%d" % self._uid(), "user")]

    def _launchd_entries(self):
        out = []
        for domain, scope in self._launchd_domains():
            try:
                text = self._output(["launchctl", "print", domain])
            except ServiceError:
                if scope == "user":
                    continue  # no login session for this account (e.g. run over ssh)
                raise
            for row in parse_launchd_services(text):
                state, detail = launchd_state(row["pid"], row["status"])
                out.append({"id": "%s/%s" % (domain, row["label"]), "name": row["label"],
                            "description": "", "state": state, "detail": detail,
                            "pid": row["pid"], "boot": None, "scope": scope,
                            "needs_admin": scope == "system"})
        return out

    def listing(self):
        entries = self._entries()
        entries.sort(key=lambda e: e["name"].lower())
        return {"supported": self.manager is not None, "manager": self.manager,
                "elevated": bool(self._elevated()), "services": entries}

    def _find(self, service_id):
        """The listing entry for an id the page sent back, or 404: nothing else reaches a tool."""
        if self.manager is None:
            raise ServiceError(501, "not_supported",
                               "Services need systemd, which this computer doesn't use.")
        if not isinstance(service_id, str) or not service_id:
            raise ServiceError(400, "bad_request", "Send the id of a service.")
        if self.manager == "systemd" and not _UNIT_RE.fullmatch(service_id):
            raise _no_service()
        if self.manager == "launchd":
            domain, _, label = service_id.rpartition("/")
            if domain not in dict(self._launchd_domains()) or not label:
                raise _no_service()
        for entry in self._entries():
            if entry["id"] == service_id:
                return entry
        raise _no_service()

    # ---- details

    def info(self, service_id):
        entry = self._find(service_id)
        if self.manager == "systemd":
            details = parse_systemd_show(self._output(
                ["systemctl", "show", "-p", "FragmentPath", "-p", "ExecMainPID", "-p",
                 "ExecMainStatus", "-p", "UnitFileState", "-p", "ExecStart", "--", entry["id"]]))
            details["keepalive"] = None
        else:
            details = parse_launchd_info(self._output(["launchctl", "print", entry["id"]]))
            details["boot"] = None
        details.update(id=entry["id"], name=entry["name"])
        return details

    # ---- actions

    def action(self, service_id, action):
        if action not in SERVICE_ACTIONS:
            raise ServiceError(400, "bad_request", "The action is start, stop or restart.")
        entry = self._find(service_id)
        if entry["needs_admin"] and not self._elevated():
            raise ServiceError(403, "not_elevated",
                               "Run SimpleAdmin as administrator / root to manage this service.")
        if entry["detail"] == "masked" and action != "stop":
            raise ServiceError(409, "masked", "%s is masked, so it can't be started: unmask it "
                               "first (systemctl unmask)." % entry["name"])
        if self.manager == "systemd":
            args = ["systemctl", "--no-ask-password", action, "--", entry["id"]]
        elif action == "start":
            args = ["launchctl", "kickstart", entry["id"]]
        elif action == "stop":
            args = ["launchctl", "kill", "SIGTERM", entry["id"]]
        else:
            args = ["launchctl", "kickstart", "-k", entry["id"]]
        done = self._tool(args, SERVICE_ACTION_TIMEOUT_S)
        if done.returncode != 0:
            raise ServiceError(502, "failed", self._first_line(done, args))
        # The action worked: a listing that fails now mustn't turn that into an error.
        try:
            fresh = self._entries()
        except ServiceError:
            return entry
        return next((e for e in fresh if e["id"] == entry["id"]), entry)
