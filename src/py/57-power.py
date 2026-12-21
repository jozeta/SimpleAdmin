# ---- Power: restart and shut down this computer

POWER_ACTIONS = ("restart", "shutdown")
POWER_DELAY_S = 1.0  # the command runs this long after the answer, so the page gets it
POWER_TIMEOUT_S = 30
# Still running this long after the command said yes: it didn't go down. Long, since a
# shutdown can take minutes (systemd gives each stuck service 90 s) and a second action
# mustn't be accepted while the first is still under way.
POWER_GRACE_S = 600
POWER_TIMEOUT_GRACE_S = 90  # after a command that didn't answer (and was killed)


class PowerError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def _tool_which(name):
    return shutil.which(name, path=_TOOL_ENV["PATH"])


def power_argv(action, platform, has_systemd, which=_tool_which):
    """The command for a power action, as an argument list; None when this system has none of
    the tools (systemctl with systemd; else shutdown; else BusyBox's reboot / poweroff)."""
    if platform.startswith("linux") and has_systemd and which("systemctl"):
        return ["systemctl", "reboot" if action == "restart" else "poweroff"]
    if which("shutdown"):
        return ["shutdown", "-r" if action == "restart" else "-h", "now"]
    if platform.startswith("linux"):
        alone = "reboot" if action == "restart" else "poweroff"
        if which(alone):
            return [alone]
    return None


class Power:
    """elevated() -> bool; busy() -> why it can't now (an update is being installed), or None.
    run, timer, platform, has_systemd, which and say can be replaced in tests."""

    def __init__(self, elevated, busy=lambda: None, run=subprocess.run, timer=threading.Timer,
                 platform=None, has_systemd=None, say=None, which=_tool_which):
        self._elevated = elevated
        self._busy = busy
        self._run = run
        self._timer = timer
        self._platform = platform or sys.platform
        self._has_systemd = has_systemd or (lambda: os.path.isdir("/run/systemd/system"))
        self._which = which
        self._say = say
        self._lock = threading.Lock()
        self._pending = None

    def _argv(self, action):
        return power_argv(action, self._platform, self._has_systemd(), self._which)

    def _why_busy(self):
        with self._lock:
            pending = self._pending
        if pending is not None:
            return "This computer is already going to %s." % (
                "restart" if pending == "restart" else "shut down")
        return self._busy()

    def status(self):
        how = {}
        for action in POWER_ACTIONS:
            argv = self._argv(action)
            how[action] = " ".join(argv) if argv else None
        return {"elevated": bool(self._elevated()), "actions": list(POWER_ACTIONS), "how": how,
                "busy": self._why_busy()}

    def request(self, action):
        """Checks, then runs the command POWER_DELAY_S later (after the answer). PowerError
        400 for another action, 403 when not root, 501 with no tool, 409 while busy or one is
        pending."""
        if not isinstance(action, str) or action not in POWER_ACTIONS:
            raise PowerError(400, "bad_request", "The action is restart or shutdown.")
        if not self._elevated():
            raise PowerError(403, "not_elevated", "Run SimpleAdmin as administrator / root to "
                             "restart or shut down this computer.")
        argv = self._argv(action)
        if argv is None:
            raise PowerError(501, "not_supported", "This computer has no shutdown, reboot or "
                             "poweroff command that SimpleAdmin knows.")
        busy = self._busy()
        if busy:
            raise PowerError(409, "busy", busy)
        with self._lock:
            if self._pending is not None:
                raise PowerError(409, "busy", "This computer is already going to %s." % (
                    "restart" if self._pending == "restart" else "shut down"))
            self._pending = action
        # Not a daemon: SimpleAdmin stopping in this second (Stop, the idle timeout) waits for
        # it, so an accepted request always runs.
        self._after(POWER_DELAY_S, lambda: self._go(action, argv), daemon=False)
        return {"action": action}

    def _after(self, delay, fn, daemon):
        timer = self._timer(delay, fn)
        timer.daemon = daemon
        timer.start()

    def _log(self, line):
        (self._say or say)(line)

    def _clear(self, action):
        with self._lock:
            if self._pending == action:
                self._pending = None

    def _go(self, action, argv):
        try:
            done = self._run(argv, capture_output=True, text=True, timeout=POWER_TIMEOUT_S,
                             env=_TOOL_ENV, errors="replace")
        except subprocess.TimeoutExpired:
            # Killed after POWER_TIMEOUT_S, so most likely nothing was queued, but it may have
            # been: pending for a short while, then it can be asked again.
            self._under_way(action, POWER_TIMEOUT_GRACE_S, "Warning: the %s command (%s) "
                            "didn't answer within %d s; this computer may still go down."
                            % (action, " ".join(argv), POWER_TIMEOUT_S))
            return
        except Exception as exc:  # OSError and anything else: it didn't run
            done, why = None, "%s: %s" % (type(exc).__name__, exc)
        if done is not None:
            if done.returncode == 0:
                # Said yes. Still running after the grace time (a cancelled or blocked job):
                # it can be asked again.
                self._under_way(action, POWER_GRACE_S, None)
                return
            why = (done.stderr or done.stdout or "").strip().splitlines()[:1]
            why = why[0] if why else "it ended with code %d" % done.returncode
        self._clear(action)  # it didn't happen: it may be asked again
        self._log("Error: the %s couldn't be started (%s): %s" % (
            action, " ".join(argv), _printable(why, 200)))

    def _under_way(self, action, grace, warning):
        """The command may have worked: the request stays pending for grace seconds. Nothing
        here may clear it early (a second action mustn't overtake the first)."""
        try:
            if warning:
                self._log(warning)
            # A daemon: it must not keep SimpleAdmin from stopping.
            self._after(grace, lambda: self._not_down(action, grace), daemon=True)
        except Exception:  # noqa: BLE001 (no thread or no log: it stays pending)
            pass

    def _not_down(self, action, grace):
        self._clear(action)
        self._log("Warning: the %s was started %d s ago but this computer didn't go down. "
                  "It can be asked for again." % (action, grace))
