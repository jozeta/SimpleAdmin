"""Power: restart and shut down, behind root, never while an update is being installed."""
import unittest

from tests.helpers import load_built_python

sa = load_built_python()


class FakeTimer:
    """Runs nothing until fire(): the command would run after the answer has gone out."""

    def __init__(self):
        self.started = []
        self.made = []

    def __call__(self, delay, fn):
        timer = self

        class _T:
            daemon = None

            def start(self):
                timer.started.append((delay, fn))
        t = _T()
        self.made.append(t)
        return t

    def fire(self):
        """Runs the timers started so far (not the ones they start)."""
        started, self.started = self.started, []
        for _, fn in started:
            fn()


class Runs:
    def __init__(self, code=0, stderr=""):
        self.argvs = []
        self.code, self.stderr = code, stderr

    def __call__(self, argv, **kw):
        self.argvs.append(argv)
        return type("Done", (), {"returncode": self.code, "stderr": self.stderr,
                                 "stdout": ""})()


class PowerTests(unittest.TestCase):
    def power(self, elevated=True, platform="linux", systemd=True, busy=None, run=None,
              tools=("systemctl", "shutdown", "reboot", "poweroff")):
        self.timer = FakeTimer()
        self.run = run or Runs()
        self.said = []
        self.now = 1000.0
        return sa.Power(elevated=lambda: elevated, platform=platform,
                        has_systemd=lambda: systemd, busy=busy or (lambda: None),
                        run=self.run, timer=self.timer, say=self.said.append,
                        which=lambda name: name if name in tools else None,
                        clock=lambda: self.now)

    def test_commands(self):
        every = lambda name: "/sbin/" + name  # noqa: E731
        self.assertEqual(sa.power_argv("restart", "linux", True, every), ["systemctl", "reboot"])
        self.assertEqual(sa.power_argv("shutdown", "linux", True, every),
                         ["systemctl", "poweroff"])
        self.assertEqual(sa.power_argv("restart", "linux", False, every),
                         ["shutdown", "-r", "now"])
        self.assertEqual(sa.power_argv("shutdown", "linux", False, every),
                         ["shutdown", "-h", "now"])
        self.assertEqual(sa.power_argv("restart", "darwin", False, every),
                         ["shutdown", "-r", "now"])
        self.assertEqual(sa.power_argv("shutdown", "darwin", False, every),
                         ["shutdown", "-h", "now"])
        # BusyBox / OpenRC (Alpine): no shutdown, but reboot and poweroff
        busybox = lambda name: name if name in ("reboot", "poweroff") else None  # noqa: E731
        self.assertEqual(sa.power_argv("restart", "linux", False, busybox), ["reboot"])
        self.assertEqual(sa.power_argv("shutdown", "linux", False, busybox), ["poweroff"])
        self.assertIsNone(sa.power_argv("restart", "linux", False, lambda name: None))

    def test_no_tool_is_said_up_front(self):
        p = self.power(systemd=False, tools=())
        self.assertEqual(p.status()["how"], {"restart": None, "shutdown": None})
        with self.assertRaises(sa.PowerError) as cm:
            p.request("restart")
        self.assertEqual((cm.exception.status, cm.exception.code), (501, "not_supported"))
        self.assertEqual(self.timer.started, [])

    def test_the_command_waits_for_its_second_even_when_simpleadmin_stops(self):
        self.power().request("restart")
        self.assertIs(self.timer.made[0].daemon, False)

    def test_a_pending_request_shows_as_busy(self):
        p = self.power()
        p.request("restart")
        self.assertEqual(p.status()["busy"], "This computer is already going to restart.")

    def test_a_computer_that_didnt_go_down_can_be_asked_again(self):
        p = self.power()
        p.request("shutdown")
        self.timer.fire()  # the command ran and said it worked
        self.assertEqual(self.timer.started, [])  # no more threads: a deadline
        self.now += sa.POWER_GRACE_S
        self.assertIsNotNone(p.status()["busy"])  # still within the deadline
        self.now += sa.POWER_DELAY_S + sa.POWER_TIMEOUT_S + 1
        self.assertIsNone(p.status()["busy"])
        self.assertEqual(sum("didn't go down" in line for line in self.said), 1)
        self.assertIn(f"{int(sa.POWER_GRACE_S + sa.POWER_DELAY_S + sa.POWER_TIMEOUT_S + 1)} s",
                      self.said[-1])  # the real time since it was asked for
        self.now += 3 * 3600
        self.assertIsNone(p.status()["busy"])
        self.assertEqual(sum("didn't go down" in line for line in self.said), 1)  # said once
        p.request("restart")

    def test_status(self):
        self.assertEqual(self.power().status(), {
            "elevated": True, "actions": ["restart", "shutdown"],
            "how": {"restart": "systemctl reboot", "shutdown": "systemctl poweroff"},
            "busy": None})
        status = self.power(elevated=False, busy=lambda: "An update is being installed.").status()
        self.assertEqual((status["elevated"], status["busy"]),
                         (False, "An update is being installed."))

    def test_a_request_runs_the_command_after_the_answer(self):
        p = self.power()
        self.assertEqual(p.request("restart"), {"action": "restart"})
        self.assertEqual(self.run.argvs, [])  # not yet: the answer goes out first
        self.assertEqual(len(self.timer.started), 1)
        self.assertGreater(self.timer.started[0][0], 0)
        self.timer.fire()
        self.assertEqual(self.run.argvs, [["systemctl", "reboot"]])

    def test_refusals(self):
        for action in ("reboot", "", None, ["restart"]):
            with self.assertRaises(sa.PowerError) as cm:
                self.power().request(action)
            self.assertEqual(cm.exception.status, 400, action)
        with self.assertRaises(sa.PowerError) as cm:
            self.power(elevated=False).request("restart")
        self.assertEqual((cm.exception.status, cm.exception.code), (403, "not_elevated"))
        with self.assertRaises(sa.PowerError) as cm:
            self.power(busy=lambda: "An update is being installed.").request("shutdown")
        self.assertEqual((cm.exception.status, cm.exception.code), (409, "busy"))
        self.assertEqual(self.timer.started, [])

    def test_claims_before_asking_the_updates_so_one_of_two_at_once_sees_the_other(self):
        seen = []
        p = None

        def busy():
            seen.append(p.pending())
            return "Updates from APT packages are being installed."
        p = self.power(busy=busy)
        with self.assertRaises(sa.PowerError):
            p.request("restart")
        self.assertEqual(seen, ["restart"])  # pending while the updates were asked
        self.assertIsNone(p.pending())  # and no longer once refused
        self.assertEqual(self.timer.started, [])

    def test_a_command_that_fails_is_recorded(self):
        p = self.power(run=Runs(code=1, stderr="Failed to talk to init daemon.\n"))
        p.request("shutdown")
        self.timer.fire()
        self.assertEqual(len(self.said), 1)
        self.assertIn("Failed to talk to init daemon.", self.said[0])
        self.assertTrue(self.said[0].startswith("Error"))

    def test_a_command_that_timed_out_may_still_be_going_down(self):
        def slow(argv, **kw):
            raise sa.subprocess.TimeoutExpired(argv, 30)
        p = self.power(run=slow)
        p.request("shutdown")
        self.timer.fire()
        self.assertTrue(any("didn't answer" in line for line in self.said))
        # The job may be queued and a shutdown can take minutes: pending for the whole grace
        # time, so a second action can't overtake it.
        self.now += sa.POWER_GRACE_S
        self.assertIsNotNone(p.status()["busy"])
        self.now += sa.POWER_DELAY_S + sa.POWER_TIMEOUT_S + 1
        self.assertIsNone(p.status()["busy"])

    def test_a_log_that_fails_doesnt_keep_the_request_for_ever(self):
        def slow(argv, **kw):
            raise sa.subprocess.TimeoutExpired(argv, 30)

        def full_disk(line):
            raise OSError("No space left on device")
        p = self.power(run=slow)
        p._say = full_disk
        p.request("restart")
        self.timer.fire()
        self.now += sa.POWER_GRACE_S + sa.POWER_DELAY_S + sa.POWER_TIMEOUT_S + 1
        self.assertIsNone(p.status()["busy"])

    def test_an_odd_answer_from_the_command_clears_the_request(self):
        def odd(argv, **kw):
            return type("Done", (), {"returncode": 1, "stderr": b"bytes", "stdout": None})()
        p = self.power(run=odd)
        p.request("restart")
        self.timer.fire()
        self.assertIsNone(p.status()["busy"])

    def test_an_unexpected_error_clears_the_request(self):
        def broken(argv, **kw):
            raise ValueError("bad argument")
        p = self.power(run=broken)
        p.request("restart")
        self.timer.fire()
        self.assertIsNone(p.status()["busy"])
        self.assertTrue(any(line.startswith("Error") for line in self.said))

    def test_a_request_that_cant_be_scheduled_isnt_left_pending(self):
        def no_threads(delay, fn):
            raise RuntimeError("can't start new thread")
        p = self.power()
        p._timer = no_threads
        with self.assertRaises(RuntimeError):
            p.request("restart")
        self.assertIsNone(p.status()["busy"])

    def test_the_grace_time_outlasts_a_slow_shutdown(self):
        self.assertGreaterEqual(sa.POWER_GRACE_S, 600)  # systemd: 90 s per stuck service

    def test_a_second_request_while_one_is_pending_is_refused(self):
        p = self.power()
        p.request("restart")
        with self.assertRaises(sa.PowerError) as cm:
            p.request("shutdown")
        self.assertEqual(cm.exception.status, 409)


if __name__ == "__main__":
    unittest.main()
