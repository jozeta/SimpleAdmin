# ---- Power: restart and shut down this computer

POWER_ACTIONS = ("restart", "shutdown")
POWER_DELAY_S = 1.0  # the command runs this long after the answer, so the page gets it
POWER_TIMEOUT_S = 30


class PowerError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def power_argv(action, platform, has_systemd):
    """The command for a power action, as an argument list."""
    if platform.startswith("linux") and has_systemd:
        return ["systemctl", "reboot" if action == "restart" else "poweroff"]
    return ["shutdown", "-r" if action == "restart" else "-h", "now"]


class Power:
    """elevated() -> bool; busy() -> why it can't now (an update is being installed), or None.
    run, timer, platform, has_systemd and say can be replaced in tests."""

    def __init__(self, elevated, busy=lambda: None, run=subprocess.run, timer=threading.Timer,
                 platform=None, has_systemd=None, say=None):
        self._elevated = elevated
        self._busy = busy
        self._run = run
        self._timer = timer
        self._platform = platform or sys.platform
        self._has_systemd = has_systemd or (lambda: os.path.isdir("/run/systemd/system"))
        self._say = say
        self._lock = threading.Lock()
        self._pending = None

    def _argv(self, action):
        return power_argv(action, self._platform, self._has_systemd())

    def status(self):
        return {"elevated": bool(self._elevated()), "actions": list(POWER_ACTIONS),
                "how": {a: " ".join(self._argv(a)) for a in POWER_ACTIONS},
                "busy": self._busy()}

    def request(self, action):
        """Checks, then runs the command POWER_DELAY_S later (after the answer). PowerError
        400 for another action, 403 when not root, 409 while busy or one is pending."""
        if not isinstance(action, str) or action not in POWER_ACTIONS:
            raise PowerError(400, "bad_request", "The action is restart or shutdown.")
        if not self._elevated():
            raise PowerError(403, "not_elevated", "Run SimpleAdmin as administrator / root to "
                             "restart or shut down this computer.")
        busy = self._busy()
        if busy:
            raise PowerError(409, "busy", busy)
        argv = self._argv(action)
        with self._lock:
            if self._pending is not None:
                raise PowerError(409, "busy", "This computer is already going to %s." % (
                    "restart" if self._pending == "restart" else "shut down"))
            self._pending = action
        timer = self._timer(POWER_DELAY_S, lambda: self._go(action, argv))
        timer.daemon = True
        timer.start()
        return {"action": action}

    def _go(self, action, argv):
        try:
            done = self._run(argv, capture_output=True, text=True, timeout=POWER_TIMEOUT_S,
                             env=_TOOL_ENV, errors="replace")
            failed = done.returncode != 0
            why = (done.stderr or done.stdout or "").strip().splitlines()[:1]
            why = why[0] if why else "it ended with code %d" % done.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            failed, why = True, str(exc)
        if failed:
            with self._lock:
                self._pending = None  # it didn't happen: it may be asked again
            (self._say or say)("Error: the %s couldn't be started (%s): %s" % (
                action, " ".join(argv), _printable(why, 200)))
