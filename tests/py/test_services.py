"""Services: parsing systemctl and launchctl output, ids, rights and actions (tools faked)."""
import os
import subprocess
import sys
import unittest

from tests.helpers import load_built_python

sa = load_built_python()

UNITS = """\
accounts-daemon.service              loaded    active   running Accounts Service
apparmor.service                     loaded    active   exited  Load AppArmor profiles
auditd.service                       not-found inactive dead    auditd.service
\u25cf cloud-init.service              loaded    failed   failed  Cloud-init: Network Stage
nginx.service                        loaded    inactive dead    A high performance web server
ssh.service                          loaded    activating start OpenBSD Secure Shell server
getty@tty1.service                   loaded    active   running Getty on tty1
broken.service                       bad-setting active running Broken but running
rescue.service                       loaded    inactive dead    Rescue Shell
timesyncd.service                    masked    inactive dead    timesyncd.service
masked-running.service               masked    active   running Masked while running
masked-failed.service                masked    failed   failed  Masked after it failed
systemd-cryptsetup@home.service      loaded    active   exited  Cryptography Setup for home
systemd-nspawn@web.service           loaded    active   running Container web
systemd-vmspawn@vm1.service          loaded    active   running Virtual machine vm1
systemd-zram-setup@zram0.service     loaded    active   exited  Create swap on /dev/zram0
systemd-coredump@0-1234-0.service    loaded    inactive dead    Process Core Dump
debug-shell.service                  loaded    inactive dead    Early root shell
"""
UNIT_FILES = """\
accounts-daemon.service                    enabled         enabled
apparmor.service                           enabled         enabled
autovt@.service                            alias           -
nginx.service                              disabled        enabled
ssh.service                                enabled
postfix.service                            disabled        enabled
masked-thing.service                       masked          enabled
container-getty@.service                   static          -
broken.service                             enabled         enabled
systemd-reboot.service                     static          -
systemd-poweroff.service                   static          -
emergency.service                          static          -
legacy-init.service                        generated       -
uuidd.service                              indirect        enabled
systemd-hibernate-resume@dev-sda2.service  generated       -
systemd-cryptsetup@root.service            generated       -
"""
LAUNCHD = """\
gui/501 = {
\ttype = login
\tservices = {
\t\t    1783      - \tapplication.theboringteam.boringnotch.1950808.1950814
\t\t   91275   (jt) \tcom.apple.syncdefaultsd
\t\t       0      0 \tcom.apple.DataDetectorsLocalSources
\t\t       0      - \thomebrew.mxcl.postgresql@16
\t\t     512      - \tcom.example.agent
\t\t       0     78 \tcom.example.broken
\t\t       0   (pe) \tcom.example.pending
\t}
\tdisabled services = {
\t\t"com.example.off" => disabled
\t}
}
"""
LAUNCHD_INFO = """\
gui/501/com.example.agent = {
\tactive count = 1
\tpath = /Users/me/Library/LaunchAgents/com.example.agent.plist
\ttype = LaunchAgent
\tstate = running

\tprogram = /usr/local/bin/agent
\targuments = {
\t\t/usr/local/bin/agent
\t\t--serve
\t}
\tpid = 512
\tlast exit code = (never exited)
\tproperties = keepalive | runatload | inferred program
}
"""
SYSTEMD_SHOW = """\
Id=nginx.service
FragmentPath=/lib/systemd/system/nginx.service
ExecMainPID=0
ExecMainStatus=1
UnitFileState=disabled
ExecStart={ path=/usr/sbin/nginx ; argv[]=/usr/sbin/nginx -g daemon on; ; ignore_errors=no }
"""


class ParseTests(unittest.TestCase):
    def test_systemd_units(self):
        units = sa.parse_systemd_units(UNITS)
        names = [u["name"] for u in units]
        self.assertNotIn("auditd.service", names)  # not-found: nothing to manage
        self.assertEqual(names[0], "accounts-daemon.service")
        by = {u["name"]: u for u in units}
        self.assertEqual(by["cloud-init.service"]["description"], "Cloud-init: Network Stage")
        self.assertEqual(sa.systemd_state("active", "running"), ("running", "running"))
        self.assertEqual(sa.systemd_state("active", "exited"), ("done", "exited"))
        self.assertEqual(sa.systemd_state("inactive", "dead"), ("stopped", "dead"))
        self.assertEqual(sa.systemd_state("failed", "failed"), ("failed", "failed"))
        self.assertEqual(sa.systemd_state("activating", "start"), ("starting", "start"))
        self.assertEqual(sa.systemd_state("deactivating", "stop"), ("stopping", "stop"))
        self.assertEqual(sa.systemd_state("reloading", "reload"), ("running", "reload"))

    def test_unit_files(self):
        files = sa.parse_unit_files(UNIT_FILES)
        self.assertEqual(files["nginx.service"], "disabled")
        self.assertEqual(files["ssh.service"], "enabled")  # the two-column format of older systemd
        self.assertEqual(files["autovt@.service"], "alias")

    def test_launchd_services(self):
        rows = sa.parse_launchd_services(LAUNCHD)
        labels = [r["label"] for r in rows]
        self.assertNotIn("application.theboringteam.boringnotch.1950808.1950814", labels)
        self.assertNotIn("com.example.off", labels)  # the disabled list isn't the services list
        by = {r["label"]: r for r in rows}
        self.assertEqual(by["com.example.agent"]["pid"], 512)
        self.assertEqual(sa.launchd_state(512, "-"), ("running", None))
        self.assertEqual(sa.launchd_state(None, "0"), ("stopped", None))
        self.assertEqual(sa.launchd_state(None, "-"), ("stopped", None))
        self.assertEqual(sa.launchd_state(None, "78"), ("failed", "last exit status 78"))
        self.assertEqual(sa.launchd_state(None, "(pe)"), ("stopped", None))
        self.assertIsNone(by["homebrew.mxcl.postgresql@16"]["pid"])

    def test_launchd_info(self):
        info = sa.parse_launchd_info(LAUNCHD_INFO)
        self.assertEqual(info["path"], "/Users/me/Library/LaunchAgents/com.example.agent.plist")
        self.assertEqual(info["program"], "/usr/local/bin/agent")
        self.assertEqual(info["pid"], 512)
        self.assertIsNone(info["last_exit"])
        self.assertTrue(info["keepalive"])
        self.assertFalse(sa.parse_launchd_info("x = {\n\tproperties = runatload\n}")["keepalive"])

    def test_systemd_info(self):
        info = sa.parse_systemd_show(SYSTEMD_SHOW)
        self.assertEqual(info, {"path": "/lib/systemd/system/nginx.service",
                                "program": "/usr/sbin/nginx", "pid": None, "last_exit": 1,
                                "boot": "disabled"})


class FakeRun:
    """Stands in for subprocess.run: answers by the command, records every call."""

    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def __call__(self, args, **kw):
        self.calls.append(list(args))
        line = " ".join(args)
        matches = [p for p in self.answers if line.startswith(p)]
        if not matches:
            raise AssertionError(f"unexpected command: {args!r}")
        code, out, err = self.answers[max(matches, key=len)]  # the most specific answer
        return subprocess.CompletedProcess(args, code, out, err)


class SystemdTests(unittest.TestCase):
    def make(self, elevated, extra=None):
        answers = {
            "systemctl list-units": (0, UNITS, ""),
            "systemctl list-unit-files": (0, UNIT_FILES, ""),
        }
        answers.update(extra or {})
        run = FakeRun(answers)
        return sa.Services(elevated=lambda: elevated, run=run, platform="linux",
                           has_systemd=lambda: True), run

    def test_listing(self):
        svc, _ = self.make(False)
        body = svc.listing()
        self.assertEqual((body["supported"], body["manager"], body["elevated"]),
                         (True, "systemd", False))
        by = {s["id"]: s for s in body["services"]}
        nginx = by["nginx.service"]
        self.assertEqual((nginx["name"], nginx["state"], nginx["boot"], nginx["scope"],
                          nginx["needs_admin"]), ("nginx", "stopped", "disabled", "system", True))
        self.assertEqual(by["cloud-init.service"]["state"], "failed")
        self.assertEqual(by["getty@tty1.service"]["name"], "getty@tty1")
        # A unit systemd has unloaded (a disabled service after it stops) is still listed.
        self.assertEqual((by["postfix.service"]["state"], by["postfix.service"]["boot"]),
                         ("stopped", "disabled"))
        for gone in ("masked-thing.service", "container-getty@.service", "autovt@.service",
                     # unloaded static units: pulled in by others, such as reboot and power off
                     "systemd-reboot.service", "systemd-poweroff.service", "emergency.service",
                     "rescue.service", "debug-shell.service",  # loaded, but power or a root shell
                     "timesyncd.service",  # masked
                     # generated per device: starting one is never what an admin means
                     "systemd-hibernate-resume@dev-sda2.service",
                     "systemd-cryptsetup@root.service",
                     "systemd-cryptsetup@home.service",  # loaded: still system plumbing
                     "systemd-zram-setup@zram0.service", "systemd-coredump@0-1234-0.service",
                     "masked-failed.service"):  # masked with nothing running: nothing to do

            self.assertNotIn(gone, by)
        # Masking doesn't stop a service: a running masked one can still be stopped.
        self.assertEqual((by["masked-running.service"]["state"],
                          by["masked-running.service"]["detail"]), ("running", "masked"))
        self.assertEqual(by["systemd-nspawn@web.service"]["state"], "running")  # a container
        self.assertEqual(by["systemd-vmspawn@vm1.service"]["state"], "running")  # a VM
        for real in ("legacy-init.service", "uuidd.service"):  # SysV scripts, socket-activated
            self.assertEqual(by[real]["state"], "stopped")
        # A unit with a broken file keeps its real state, not "stopped, not loaded".
        self.assertEqual((by["broken.service"]["state"], by["broken.service"]["detail"]),
                         ("running", "bad-setting"))
        self.assertEqual(sum(1 for s in body["services"] if s["id"] == "broken.service"), 1)

    def test_a_masked_unit_can_only_be_stopped(self):
        svc, run = self.make(True, {"systemctl --no-ask-password": (0, "", "")})
        for action in ("start", "restart"):
            with self.assertRaises(sa.ServiceError) as cm:
                svc.action("masked-running.service", action)
            self.assertEqual((cm.exception.status, cm.exception.code), (409, "masked"))
        self.assertFalse(any(c[1] == "--no-ask-password" for c in run.calls))
        svc.action("masked-running.service", "stop")

    def test_an_unloaded_unit_can_be_started(self):
        svc, run = self.make(True, {"systemctl --no-ask-password start": (0, "", "")})
        svc.action("postfix.service", "start")
        self.assertIn(["systemctl", "--no-ask-password", "start", "--", "postfix.service"],
                      run.calls)

    def test_actions_wait_longer_than_systemds_stop_timeout(self):
        seen = {}

        def run(args, **kw):
            seen[args[2] if len(args) > 2 else args[1]] = kw.get("timeout")
            return FakeRun({"systemctl list-units": (0, UNITS, ""),
                            "systemctl list-unit-files": (0, UNIT_FILES, ""),
                            "systemctl --no-ask-password": (0, "", "")})(args, **kw)

        svc = sa.Services(elevated=lambda: True, run=run, platform="linux",
                          has_systemd=lambda: True)
        svc.action("nginx.service", "stop")
        self.assertGreater(seen["stop"], 90)  # systemd's default TimeoutStopSec

    def test_a_listing_that_fails_after_the_action_still_reports_success(self):
        svc, run = self.make(True, {"systemctl --no-ask-password stop": (0, "", "")})
        calls = {"n": 0}
        real = svc._run

        def flaky(args, **kw):
            if args[1] == "list-units":
                calls["n"] += 1
                if calls["n"] > 1:
                    raise subprocess.TimeoutExpired(args, 30)
            return real(args, **kw)

        svc._run = flaky
        entry = svc.action("nginx.service", "stop")
        self.assertEqual(entry["id"], "nginx.service")

    def test_actions_need_rights_and_a_listed_unit(self):
        svc, run = self.make(False)
        with self.assertRaises(sa.ServiceError) as cm:
            svc.action("nginx.service", "start")
        self.assertEqual(cm.exception.code, "not_elevated")
        self.assertFalse(any(c[:2] == ["systemctl", "--no-ask-password"] for c in run.calls))
        svc, run = self.make(True, {"systemctl --no-ask-password start": (0, "", "")})
        for bad_id in ("nginx", "../nginx.service", "-x.service", "auditd.service", "",
                       "nope.service", 5):
            with self.assertRaises(sa.ServiceError, msg=bad_id) as cm:
                svc.action(bad_id, "start")
            self.assertIn(cm.exception.code, ("not_found", "bad_request"))
        with self.assertRaises(sa.ServiceError) as cm:
            svc.action("nginx.service", "enable")
        self.assertEqual(cm.exception.code, "bad_request")
        entry = svc.action("nginx.service", "start")
        self.assertEqual(entry["id"], "nginx.service")
        self.assertIn(["systemctl", "--no-ask-password", "start", "--", "nginx.service"], run.calls)

    def test_a_failing_tool_gives_its_first_line(self):
        svc, _ = self.make(True, {"systemctl --no-ask-password restart": (
            1, "", "Job for nginx.service failed because the control process exited.\nSee x\n")})
        with self.assertRaises(sa.ServiceError) as cm:
            svc.action("nginx.service", "restart")
        self.assertEqual((cm.exception.status, cm.exception.code), (502, "failed"))
        self.assertEqual(cm.exception.message,
                         "Job for nginx.service failed because the control process exited.")

    def test_info(self):
        svc, run = self.make(False, {"systemctl show": (0, SYSTEMD_SHOW, "")})
        info = svc.info("nginx.service")
        self.assertEqual((info["id"], info["path"], info["keepalive"]),
                         ("nginx.service", "/lib/systemd/system/nginx.service", None))
        self.assertIn("--", run.calls[-1])

    def test_without_systemd(self):
        svc = sa.Services(elevated=lambda: True, run=FakeRun({}), platform="linux",
                          has_systemd=lambda: False)
        self.assertEqual(svc.listing(), {"supported": False, "manager": None, "elevated": True,
                                         "services": []})
        with self.assertRaises(sa.ServiceError) as cm:
            svc.action("nginx.service", "start")
        self.assertEqual(cm.exception.code, "not_supported")


class LaunchdTests(unittest.TestCase):
    def make(self, elevated, extra=None, uid=501):
        system = LAUNCHD.replace("gui/501", "system").replace("com.example.agent",
                                                              "com.example.daemon")
        answers = {"launchctl print system": (0, system, ""),
                   f"launchctl print gui/{uid}": (0, LAUNCHD, "")}
        answers.update(extra or {})
        run = FakeRun(answers)
        return sa.Services(elevated=lambda: elevated, run=run, platform="darwin",
                           uid=lambda: uid), run

    def test_listing(self):
        svc, _ = self.make(False)
        by = {s["id"]: s for s in svc.listing()["services"]}
        agent = by["gui/501/com.example.agent"]
        self.assertEqual((agent["name"], agent["state"], agent["pid"], agent["scope"],
                          agent["needs_admin"], agent["boot"]),
                         ("com.example.agent", "running", 512, "user", False, None))
        daemon = by["system/com.example.daemon"]
        self.assertEqual((daemon["scope"], daemon["needs_admin"]), ("system", True))
        self.assertEqual(by["gui/501/com.example.broken"]["state"], "failed")

    def test_actions(self):
        svc, run = self.make(False, {"launchctl kill": (0, "", ""),
                                     "launchctl kickstart": (0, "", "")})
        svc.action("gui/501/com.example.agent", "stop")
        self.assertIn(["launchctl", "kill", "SIGTERM", "gui/501/com.example.agent"], run.calls)
        svc.action("gui/501/com.example.agent", "restart")
        self.assertIn(["launchctl", "kickstart", "-k", "gui/501/com.example.agent"], run.calls)
        svc.action("gui/501/homebrew.mxcl.postgresql@16", "start")
        self.assertIn(["launchctl", "kickstart", "gui/501/homebrew.mxcl.postgresql@16"],
                      run.calls)
        with self.assertRaises(sa.ServiceError) as cm:
            svc.action("system/com.example.daemon", "stop")  # a system service, not elevated
        self.assertEqual(cm.exception.code, "not_elevated")
        for bad_id in ("gui/502/com.example.agent", "gui/501/com.example.nope", "user/501/x",
                       "gui/501/application.theboringteam.boringnotch.1950808.1950814",
                       "system/com.example.agent", "gui/501", "com.example.agent"):
            with self.assertRaises(sa.ServiceError, msg=bad_id) as cm:
                svc.action(bad_id, "start")
            self.assertEqual(cm.exception.code, "not_found", bad_id)

    def test_info(self):
        svc, _ = self.make(False, {"launchctl print gui/501/com.example.agent": (
            0, LAUNCHD_INFO, "")})
        info = svc.info("gui/501/com.example.agent")
        self.assertEqual((info["program"], info["keepalive"], info["boot"]),
                         ("/usr/local/bin/agent", True, None))


@unittest.skipUnless(sys.platform == "darwin" or os.path.isdir("/run/systemd/system"),
                     "needs launchd or systemd")
class LiveTests(unittest.TestCase):
    def test_this_computer_lists_services(self):
        body = sa.Services(elevated=lambda: os.geteuid() == 0).listing()
        self.assertTrue(body["supported"])
        self.assertGreater(len(body["services"]), 5)
        for s in body["services"][:50]:
            self.assertEqual(set(s), {"id", "name", "description", "state", "detail", "pid",
                                      "boot", "scope", "needs_admin"})
            self.assertIn(s["state"], ("running", "stopped", "failed", "starting", "stopping",
                                       "done"))
