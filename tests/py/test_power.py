"""Power: restart and shut down, behind root, never while an update is being installed."""
import unittest

from tests.helpers import load_built_python

sa = load_built_python()


class FakeTimer:
    """Runs nothing until fire(): the command would run after the answer has gone out."""

    def __init__(self):
        self.started = []

    def __call__(self, delay, fn):
        timer = self

        class _T:
            daemon = False

            def start(self):
                timer.started.append((delay, fn))
        return _T()

    def fire(self):
        for _, fn in self.started:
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
    def power(self, elevated=True, platform="linux", systemd=True, busy=None, run=None):
        self.timer = FakeTimer()
        self.run = run or Runs()
        self.said = []
        return sa.Power(elevated=lambda: elevated, platform=platform,
                        has_systemd=lambda: systemd, busy=busy or (lambda: None),
                        run=self.run, timer=self.timer, say=self.said.append)

    def test_commands(self):
        self.assertEqual(sa.power_argv("restart", "linux", True), ["systemctl", "reboot"])
        self.assertEqual(sa.power_argv("shutdown", "linux", True), ["systemctl", "poweroff"])
        self.assertEqual(sa.power_argv("restart", "linux", False), ["shutdown", "-r", "now"])
        self.assertEqual(sa.power_argv("shutdown", "linux", False), ["shutdown", "-h", "now"])
        self.assertEqual(sa.power_argv("restart", "darwin", False), ["shutdown", "-r", "now"])
        self.assertEqual(sa.power_argv("shutdown", "darwin", False), ["shutdown", "-h", "now"])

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

    def test_a_command_that_fails_is_recorded(self):
        p = self.power(run=Runs(code=1, stderr="Failed to talk to init daemon.\n"))
        p.request("shutdown")
        self.timer.fire()
        self.assertEqual(len(self.said), 1)
        self.assertIn("Failed to talk to init daemon.", self.said[0])
        self.assertTrue(self.said[0].startswith("Error"))

    def test_a_second_request_while_one_is_pending_is_refused(self):
        p = self.power()
        p.request("restart")
        with self.assertRaises(sa.PowerError) as cm:
            p.request("shutdown")
        self.assertEqual(cm.exception.status, 409)


if __name__ == "__main__":
    unittest.main()
