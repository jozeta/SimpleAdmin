# ---- Power: restart and shut down this computer

POWER_ACTIONS = ("restart", "shutdown")
POWER_DELAY_S = 1.0  # the command runs this long after the answer, so the page gets it
POWER_TIMEOUT_S = 30
# A request stays pending until the command fails, or this long after it ran (said yes or
# didn't answer): then this computer didn't go down and it can be asked again. Long, since a
# shutdown can take minutes (systemd gives each stuck service 90 s) and a second action
# mustn't be accepted while the first is still under way.
POWER_GRACE_S = 600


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
                 platform=None, has_systemd=None, say=None, which=_tool_which,
                 clock=time.monotonic):
        self._elevated = elevated
        self._busy = busy
        self._run = run
        self._timer = timer
        self._platform = platform or sys.platform
        self._has_systemd = has_systemd or (lambda: os.path.isdir("/run/systemd/system"))
        self._which = which
        self._say = say
        self._clock = clock
        self._lock = threading.Lock()
        self._pending = None  # the action asked for, until _until or until its command fails
        self._asked = self._until = 0.0

    def _argv(self, action):
        return power_argv(action, self._platform, self._has_systemd(), self._which)

    def _current(self):
        """The pending action, or None. A deadline, checked here, rather than a timer: nothing
        that fails later (a thread, the log) can keep it pending for ever."""
        expired = None
        with self._lock:
            now = self._clock()
            if self._pending is not None and now > self._until:
                expired, self._pending = self._pending, None
                ago = now - self._asked
            pending = self._pending
        if expired is not None:
            self._log_safely("Warning: the %s was asked for %d s ago but this computer didn't go "
                             "down. It can be asked for again." % (expired, ago))
        return pending

    def pending(self):
        """The restart or shutdown asked for and not yet failed or expired, or None."""
        return self._current()

    def _why_busy(self):
        pending = self._current()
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
        self._current()  # an expired request is cleared (and said) first
        with self._lock:
            if self._pending is not None:
                raise PowerError(409, "busy", "This computer is already going to %s." % (
                    "restart" if self._pending == "restart" else "shut down"))
            self._pending = action
            self._asked = self._clock()
            self._until = self._asked + POWER_DELAY_S + POWER_TIMEOUT_S + POWER_GRACE_S
        # Claimed first, then the updates asked (they do the same the other way round): of a
        # restart and an install asked for at once, at least one sees the other. Not under
        # the lock, so the two locks are never held together.
        try:
            busy = self._busy()
        except BaseException:
            self._clear(action)
            raise
        if busy:
            self._clear(action)
            raise PowerError(409, "busy", busy)
        # Not a daemon: SimpleAdmin stopping in this second (Stop, the idle timeout) waits for
        # it, so an accepted request always runs.
        try:
            self._after(POWER_DELAY_S, lambda: self._go(action, argv), daemon=False)
        except BaseException:
            self._clear(action)  # it won't run: not pending
            raise
        return {"action": action}

    def _after(self, delay, fn, daemon):
        timer = self._timer(delay, fn)
        timer.daemon = daemon
        timer.start()

    def _log_safely(self, line):
        try:
            (self._say or say)(line)
        except Exception:  # noqa: BLE001 (a log that fails must not change what happens)
            pass

    def _clear(self, action):
        with self._lock:
            if self._pending == action:
                self._pending = None

    def _go(self, action, argv):
        """Runs the command. It failed: the request is cleared. It said yes or didn't answer
        (killed, but the job may be queued): the request stays until its deadline."""
        done = False
        why = "it didn't run"
        try:
            result = self._run(argv, capture_output=True, text=True, timeout=POWER_TIMEOUT_S,
                               env=_TOOL_ENV, errors="replace")
            if result.returncode == 0:
                done = True
                return
            why = "it ended with code %s" % result.returncode
            for text in (result.stderr, result.stdout):
                if isinstance(text, str) and text.strip():
                    why = text.strip().splitlines()[0]
                    break
        except subprocess.TimeoutExpired:
            done = True
            self._log_safely("Warning: the %s command (%s) didn't answer within %d s; this "
                             "computer may still go down." % (action, " ".join(argv),
                                                               POWER_TIMEOUT_S))
        except Exception as exc:  # noqa: BLE001 (OSError and anything else: it didn't run)
            why = "%s: %s" % (type(exc).__name__, exc)
        finally:
            if not done:
                self._clear(action)  # it didn't happen: it may be asked again
                self._log_safely("Error: the %s couldn't be started (%s): %s" % (
                    action, " ".join(argv), _printable(why, 200)))
