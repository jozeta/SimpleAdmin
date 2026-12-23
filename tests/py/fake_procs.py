"""A pretend process table for one user, answering loginctl, launchctl, pgrep and pkill, for
the tests of ending a user's sessions. Nothing real is run or signalled."""


class FakeProcs:
    """Kinds of process:
    plain  ends on SIGKILL
    term   also ends by itself once loginctl terminate-user has asked (logind's SIGTERM), after
           `term_calls` more pgrep listings
    chain  the user's own respawning chain: while it runs, it starts its next process (a new
           PID) and ends on every tool call, and a SIGKILL sent while it runs is outrun by the
           child it has just started; only a stopped one ends on SIGKILL
    agent  restarted by a system supervisor (launchd, systemd) with a new PID when killed,
           until `loginctl disable-linger` or `launchctl bootout` stops the supervisor (only
           when `supervisor_stops`)
    stuck  survives SIGKILL with the same PID (as one stuck in the kernel can)"""

    def __init__(self, kinds=(), term_calls=2, supervisor_stops=True):
        self.supervisor_on = True
        self.supervisor_stops = supervisor_stops
        self.next_pid = 100
        self.procs = {}  # pid -> kind
        self.stopped = set()
        self.killed = []  # the kinds ended by a SIGKILL
        self.term_calls = term_calls
        self.terminating = False
        self.calls = []
        for kind in kinds:
            self._add(kind)

    def _add(self, kind):
        pid = self.next_pid
        self.next_pid += 1
        self.procs[pid] = kind
        return pid

    def _tick(self):
        for pid, kind in list(self.procs.items()):
            if kind == "chain" and pid not in self.stopped:
                del self.procs[pid]
                self._add("chain")

    def kinds(self):
        return sorted(self.procs.values())

    def __call__(self, argv, _input=None):
        tool = argv[0].rsplit("/", 1)[-1]
        self.calls.append([tool] + list(argv[1:]))
        self._tick()
        if tool == "launchctl" or argv[1:2] == ["disable-linger"]:
            if self.supervisor_stops:
                self.supervisor_on = False
            return (0, "", "")
        if tool == "loginctl":
            self.terminating = True
            return (0, "", "")
        if tool == "pgrep":
            if self.terminating:
                if self.term_calls <= 0:
                    for pid, kind in list(self.procs.items()):
                        if kind == "term":
                            del self.procs[pid]
                self.term_calls -= 1
            if not self.procs:
                return (1, "", "")
            return (0, "".join(f"{p}\n" for p in sorted(self.procs)), "")
        assert tool == "pkill", tool
        if not self.procs:
            return (1, "", "")
        if argv[1] == "-STOP":
            self.stopped |= set(self.procs)
        elif argv[1] == "-KILL":
            for pid, kind in list(self.procs.items()):
                if kind == "stuck":
                    continue
                if kind == "chain" and pid not in self.stopped:
                    del self.procs[pid]  # its child got away
                    self._add("chain")
                    continue
                del self.procs[pid]
                self.stopped.discard(pid)
                self.killed.append(kind)
                if kind == "agent" and self.supervisor_on:
                    self._add("agent")
        else:
            raise AssertionError(argv)
        return (0, "", "")

    def signals(self):
        return [c[1] for c in self.calls if c[0] == "pkill"]
