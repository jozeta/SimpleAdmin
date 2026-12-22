"""Scheduled tasks (read-only): cron, systemd timers and launchd jobs, parsed from fixtures."""
# The fixtures are tool output as printed, wide columns and all.
# ruff: noqa: E501
import datetime
import json
import os
import plistlib
import subprocess
import tempfile
import time
import unittest

from tests.helpers import load_built_python

sa = load_built_python()


def at(y, mo, d, h, mi):
    """A local time as a Unix time, the way cron and launchd read their schedules."""
    return time.mktime(datetime.datetime(y, mo, d, h, mi).timetuple())


# Mon 2026-12-21 10:30 local
NOW = at(2026, 12, 21, 10, 30)

USER_CRONTAB = """\
# m h dom mon dow command
MAILTO=me@example.org
SHELL = /bin/bash

15 3 * * * /usr/local/bin/backup --all
*/5 * * * * /usr/bin/check
0 22 * * 1-5 /home/me/bin/weekday.sh
@reboot /home/me/bin/start.sh
1,31 4-6 * * * /odd/one
not a cron line
"""
SYSTEM_CRONTAB = """\
SHELL=/bin/sh
PATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin
17 *\t* * *\troot    cd / && run-parts --report /etc/cron.hourly
25 6\t* * *\troot\ttest -x /usr/sbin/anacron || ( cd / && run-parts --report /etc/cron.daily )
@weekly www-data /usr/bin/php /srv/clean.php
"""

TIMERS_TEXT = """\
NEXT                        LEFT          LAST                        PASSED       UNIT                         ACTIVATES
Mon 2026-12-21 11:09:43 UTC 39min left    Mon 2026-12-21 10:09:43 UTC 20min ago    phpsessionclean.timer        phpsessionclean.service
Tue 2026-12-22 00:00:00 UTC 13h left      Mon 2026-12-21 00:00:01 UTC 10h ago      logrotate.timer              logrotate.service
-                           -             -                           -            fstrim.timer                 fstrim.service

3 timers listed.
"""
TIMERS_OLD_TEXT = """\
NEXT                         LEFT     LAST                         PASSED  UNIT                         ACTIVATES
n/a                          n/a      Mon 2026-12-21 06:58:01 UTC  3h ago  apt-daily-upgrade.timer      apt-daily-upgrade.service
"""
TIMERS_JSON = json.dumps([
    {"next": 1797851383000000, "left": 2340000000, "last": 1797847783000000, "passed": 1200000000,
     "unit": "phpsessionclean.timer", "activates": "phpsessionclean.service"},
    {"next": None, "left": None, "last": None, "passed": None, "unit": "fstrim.timer",
     "activates": "fstrim.service"},
])
TIMER_SHOW = """\
Id=phpsessionclean.timer
ActiveState=active
FragmentPath=/lib/systemd/system/phpsessionclean.timer
TimersCalendar={ OnCalendar=*-*-* *:09,39:00 ; next_elapse=Mon 2026-12-21 11:09:43 UTC }

Id=logrotate.timer
ActiveState=active
FragmentPath=/lib/systemd/system/logrotate.timer
TimersCalendar={ OnCalendar=*-*-* 00:00:00 ; next_elapse=Tue 2026-12-22 00:00:00 UTC }

Id=fstrim.timer
ActiveState=inactive
FragmentPath=/lib/systemd/system/fstrim.timer
TimersCalendar={ OnCalendar=Mon *-*-* 00:00:00 ; next_elapse=n/a }
TimersMonotonic={ OnBootSec=15min ; next_elapse=0 }
"""
SERVICE_SHOW = """\
Id=phpsessionclean.service
Result=success
ExecMainStatus=0
User=
ExecStart={ path=/usr/lib/php/sessionclean ; argv[]=/usr/lib/php/sessionclean ; ignore_errors=no ; start_time=[n/a] ; stop_time=[n/a] ; pid=0 ; code=(null) ; status=0/0 }

Id=logrotate.service
Result=exit-code
ExecMainStatus=1
User=syslog
ExecStart={ path=/usr/sbin/logrotate ; argv[]=/usr/sbin/logrotate /etc/logrotate.conf ; ignore_errors=no ; start_time=[n/a] ; stop_time=[n/a] ; pid=0 ; code=(null) ; status=0/0 }

Id=fstrim.service
Result=success
ExecMainStatus=0
User=
ExecStart={ path=/sbin/fstrim ; argv[]=/sbin/fstrim --listed-in /etc/fstab ; ignore_errors=no ; start_time=[n/a] ; stop_time=[n/a] ; pid=0 ; code=(null) ; status=0/0 }
"""

LAUNCHD_GUI = """\
gui/501 = {
\ttype = login
\tservices = {
\t\t       0      0 \tcom.example.nightly
\t\t       0     78 \tcom.example.broken
\t\t       0      - \tcom.apple.cleanup
\t}
}
"""
LAUNCHD_SYSTEM = """\
system = {
\ttype = system
\tservices = {
\t\t       0      0 \tcom.example.daemon
\t}
}
"""


class CronTests(unittest.TestCase):
    def test_parse_user_crontab(self):
        rows = sa.parse_crontab(USER_CRONTAB)
        self.assertEqual([r["schedule"] for r in rows],
                         ["15 3 * * *", "*/5 * * * *", "0 22 * * 1-5", "@reboot", "1,31 4-6 * * *"])
        self.assertEqual(rows[0]["command"], "/usr/local/bin/backup --all")
        self.assertEqual(rows[0]["line"], 5)
        self.assertIsNone(rows[0]["user"])

    def test_parse_system_crontab(self):
        rows = sa.parse_crontab(SYSTEM_CRONTAB, system=True)
        self.assertEqual([(r["schedule"], r["user"]) for r in rows],
                         [("17 * * * *", "root"), ("25 6 * * *", "root"), ("@weekly", "www-data")])
        self.assertEqual(rows[0]["command"], "cd / && run-parts --report /etc/cron.hourly")
        self.assertEqual(rows[2]["command"], "/usr/bin/php /srv/clean.php")

    def test_plain_words_for_the_simple_cases(self):
        cases = {
            "15 3 * * *": "every day at 03:15",
            "*/5 * * * *": "every 5 minutes",
            "* * * * *": "every minute",
            "0 * * * *": "every hour, on the hour",
            "17 * * * *": "every hour at minute 17",
            "0 */2 * * *": "every 2 hours, on the hour",
            "0 22 * * 1-5": "every Monday to Friday at 22:00",
            "30 8 * * mon,wed,fri": "every Monday, Wednesday and Friday at 08:30",
            "0 0 * * 0": "every Sunday at 00:00",
            "0 0 * * 7": "every Sunday at 00:00",
            "0 4 1 * *": "every month on day 1 at 04:00",
            "@daily": "every day at 00:00",
            "@midnight": "every day at 00:00",
            "@hourly": "every hour, on the hour",
            "@weekly": "every Sunday at 00:00",
            "@monthly": "every month on day 1 at 00:00",
            "@yearly": "every year on 1 January at 00:00",
            "@annually": "every year on 1 January at 00:00",
            "@reboot": "at startup",
        }
        for schedule, text in cases.items():
            self.assertEqual(sa.cron_text(schedule), text, schedule)
        for odd in ("1,31 4-6 * * *", "0 0 1 1 *", "0 0 13 * 5", "*/7 */3 * * *", "61 * * * *",
                    "0 0 * * 9", "a b c d e", "@sometimes", "0 0 * *"):
            self.assertIsNone(sa.cron_text(odd), odd)

    def test_next_run_for_simple_cases_only(self):
        self.assertEqual(sa.cron_next("15 3 * * *", NOW), at(2026, 12, 22, 3, 15))
        self.assertEqual(sa.cron_next("45 10 * * *", NOW), at(2026, 12, 21, 10, 45))
        self.assertEqual(sa.cron_next("*/5 * * * *", NOW), at(2026, 12, 21, 10, 35))
        self.assertEqual(sa.cron_next("0 22 * * 1-5", at(2026, 12, 25, 23, 0)),  # a Friday
                         at(2026, 12, 28, 22, 0))
        self.assertEqual(sa.cron_next("@monthly", NOW), at(2027, 1, 1, 0, 0))
        self.assertEqual(sa.cron_next("@weekly", NOW), at(2026, 12, 27, 0, 0))
        self.assertIsNone(sa.cron_next("@reboot", NOW))
        self.assertIsNone(sa.cron_next("1,31 4-6 * * *", NOW))


class SystemdTests(unittest.TestCase):
    def test_list_timers_text(self):
        rows = sa.parse_list_timers(TIMERS_TEXT)
        self.assertEqual([r["unit"] for r in rows], ["phpsessionclean.timer", "logrotate.timer",
                                                     "fstrim.timer"])
        self.assertEqual(rows[0]["activates"], "phpsessionclean.service")
        self.assertEqual(rows[0]["next"], 1797851383)
        self.assertEqual(rows[0]["last"], 1797847783)
        self.assertIsNone(rows[2]["next"])
        self.assertIsNone(rows[2]["last"])
        old = sa.parse_list_timers(TIMERS_OLD_TEXT)
        self.assertIsNone(old[0]["next"])
        self.assertEqual(old[0]["unit"], "apt-daily-upgrade.timer")
        self.assertEqual(old[0]["last"], 1797836281)

    def test_list_timers_json(self):
        rows = sa.parse_list_timers(TIMERS_JSON)
        self.assertEqual(rows[0], {"unit": "phpsessionclean.timer",
                                   "activates": "phpsessionclean.service",
                                   "next": 1797851383, "last": 1797847783})
        self.assertIsNone(rows[1]["next"])

    def test_show_blocks(self):
        blocks = sa.parse_show_blocks(TIMER_SHOW)
        self.assertEqual(len(blocks), 3)
        self.assertEqual(blocks[2]["TimersMonotonic"], ["{ OnBootSec=15min ; next_elapse=0 }"])

    def test_timer_schedule(self):
        by = {b["Id"][0]: b for b in sa.parse_show_blocks(TIMER_SHOW)}
        self.assertEqual(sa.timer_schedule(by["logrotate.timer"]),
                         ("*-*-* 00:00:00", "every day at 00:00"))
        self.assertEqual(sa.timer_schedule(by["phpsessionclean.timer"]),
                         ("*-*-* *:09,39:00", None))
        self.assertEqual(sa.timer_schedule(by["fstrim.timer"]),
                         ("Mon *-*-* 00:00:00; OnBootSec=15min",
                          "every Monday at 00:00; 15min after startup"))

    def test_calendar_text(self):
        self.assertEqual(sa.calendar_text("*-*-* 03:15:00"), "every day at 03:15")
        self.assertEqual(sa.calendar_text("*-*-* *:00:00"), "every hour, on the hour")
        self.assertEqual(sa.calendar_text("Mon..Fri *-*-* 22:00:00"),
                         "every Monday to Friday at 22:00")
        self.assertEqual(sa.calendar_text("Sat,Sun *-*-* 10:00:00"),
                         "every Saturday and Sunday at 10:00")
        self.assertEqual(sa.calendar_text("*-*-01 00:00:00"), "every month on day 1 at 00:00")
        self.assertEqual(sa.calendar_text("*-*-* *:*:00"), "every minute")
        self.assertIsNone(sa.calendar_text("*-*-* 06,18:00:00"))
        self.assertIsNone(sa.calendar_text("2027-01-01 00:00:00"))


def _fake_run(outputs):
    """subprocess.run stand-in: outputs maps a tuple of the first arguments to (rc, out, err)."""
    calls = []

    def run(args, **kw):
        calls.append(list(args))
        for key, (rc, out, err) in outputs.items():
            if tuple(args[:len(key)]) == key:
                return subprocess.CompletedProcess(args, rc, out, err)
        raise FileNotFoundError(2, "No such file or directory")
    run.calls = calls
    return run


class LinuxListingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        os.makedirs(self.root + "/etc/cron.d")
        with open(self.root + "/etc/debian_version", "w") as f:
            f.write("12.8\n")  # Debian's name rule applies; see test_cronie_names
        os.makedirs(self.root + "/etc/cron.daily")
        os.makedirs(self.root + "/var/spool/cron/crontabs")
        with open(self.root + "/etc/crontab", "w") as f:
            f.write(SYSTEM_CRONTAB)
        with open(self.root + "/etc/cron.d/certbot", "w") as f:
            f.write("0 */12 * * * root certbot -q renew\n")
        for name in ("logrotate", ".placeholder", "notexec", "apt.dpkg-dist"):
            with open(self.root + "/etc/cron.daily/" + name, "w") as f:
                f.write("#!/bin/sh\n")
            if name != "notexec":
                os.chmod(self.root + "/etc/cron.daily/" + name, 0o755)
        # cron (Debian) and run-parts skip these names
        for name in ("certbot.dpkg-old", "my.job"):
            with open(self.root + "/etc/cron.d/" + name, "w") as f:
                f.write("0 1 * * * root /bin/true\n")
        with open(self.root + "/var/spool/cron/crontabs/alice", "w") as f:
            f.write(USER_CRONTAB)

    def tearDown(self):
        self.tmp.cleanup()

    def scheduled(self, elevated, crontab=(0, "15 3 * * * /home/me/backup\n", "")):
        run = _fake_run({
            ("systemctl", "list-timers"): (0, TIMERS_JSON, ""),
            ("systemctl", "show", "-p", "Id", "-p", "ActiveState"): (0, TIMER_SHOW, ""),
            ("systemctl", "show"): (0, SERVICE_SHOW, ""),
            ("crontab", "-l"): crontab,
        })
        return sa.Scheduled(elevated=lambda: elevated, run=run, platform="linux",
                            has_systemd=lambda: True, fs_root=self.root, now=lambda: NOW,
                            user_name=lambda: "me"), run

    def test_root_sees_every_crontab_and_timer(self):
        s, run = self.scheduled(True)
        body = s.listing()
        self.assertEqual(set(body), {"tasks", "notes"})
        tasks = body["tasks"]
        keys = {"id", "source", "name", "schedule", "schedule_text", "next", "last",
                "last_result", "command", "user", "file", "enabled", "off_reason"}
        for t in tasks:
            self.assertEqual(set(t), keys, t)
        by = {t["id"]: t for t in tasks}
        php = by["systemd-timer:phpsessionclean.timer"]
        self.assertEqual(php["name"], "phpsessionclean")
        self.assertEqual(php["next"], 1797851383)
        self.assertEqual(php["last_result"], {"ok": True, "text": "Succeeded"})
        self.assertEqual(php["command"], "/usr/lib/php/sessionclean")
        self.assertEqual(php["user"], "root")
        self.assertEqual(php["file"], "/lib/systemd/system/phpsessionclean.timer")
        self.assertTrue(php["enabled"])
        fstrim = by["systemd-timer:fstrim.timer"]
        self.assertIsNone(fstrim["last_result"])  # never ran
        self.assertFalse(fstrim["enabled"])
        cert = by["cron:/etc/cron.d/certbot:1"]
        self.assertEqual(cert["file"], "/etc/cron.d/certbot")  # as the computer names it
        self.assertEqual(cert["user"], "root")
        self.assertEqual(cert["schedule_text"], "every 12 hours, on the hour")
        daily = {t["name"]: t for t in tasks if t["schedule"] == "cron.daily"}
        self.assertEqual(set(daily), {"logrotate", "notexec", "apt.dpkg-dist"})
        self.assertEqual(daily["logrotate"]["schedule_text"], "every day")
        self.assertTrue(daily["logrotate"]["enabled"])
        self.assertIsNone(daily["logrotate"]["off_reason"])
        self.assertFalse(daily["notexec"]["enabled"])
        self.assertIn("executable", daily["notexec"]["off_reason"])
        self.assertFalse(daily["apt.dpkg-dist"]["enabled"])
        self.assertIn("name", daily["apt.dpkg-dist"]["off_reason"])
        skipped = [t for t in tasks if (t["file"] or "").startswith("/etc/cron.d/")
                   and t["file"] != "/etc/cron.d/certbot"]
        self.assertEqual(sorted(t["file"] for t in skipped),
                         ["/etc/cron.d/certbot.dpkg-old", "/etc/cron.d/my.job"])
        for t in skipped:
            self.assertFalse(t["enabled"])
            self.assertIsNone(t["next"])
            self.assertIn("name", t["off_reason"])
        self.assertTrue(cert["enabled"])
        alice = [t for t in tasks if t["user"] == "alice"]
        self.assertEqual(len(alice), 5)
        backup = next(t for t in alice if t["schedule"] == "15 3 * * *")
        self.assertEqual(backup["next"], at(2026, 12, 22, 3, 15))
        self.assertEqual(backup["file"], "/var/spool/cron/crontabs/alice")
        self.assertEqual(backup["name"], "/usr/local/bin/backup")
        self.assertNotIn(["crontab", "-l"], run.calls)  # root reads the spool
        self.assertEqual(body["notes"], [])
        # soonest first, never-scheduled last
        nexts = [t["next"] for t in tasks if t["next"] is not None]
        self.assertEqual(nexts, sorted(nexts))
        self.assertIsNone(tasks[-1]["next"])

    def test_any_execute_bit_counts(self):
        # run-parts runs as root: an execute bit for anyone will do, not only for this account
        path = self.root + "/etc/cron.daily/othersonly"
        with open(path, "w") as f:
            f.write("#!/bin/sh\n")
        os.chmod(path, 0o601)
        os.symlink(self.root + "/etc/cron.daily/logrotate", self.root + "/etc/cron.daily/linked")
        s, _ = self.scheduled(True)
        by = {t["name"]: t for t in s.listing()["tasks"] if t["schedule"] == "cron.daily"}
        self.assertTrue(by["othersonly"]["enabled"])
        self.assertTrue(by["linked"]["enabled"])  # a link to an executable file, as cron runs it

    def test_cronie_names(self):
        # Without /etc/debian_version (Fedora, RHEL, Arch, Alpine: cronie) names with dots run.
        # crond (database.c, not_a_crontab) skips in /etc/cron.d only names ending in ~,
        # .rpmsave, .rpmorig or .rpmnew, or starting with # (and hidden ones, never listed).
        os.remove(self.root + "/etc/debian_version")
        for name in ("x.rpmnew", "w.rpmsave", "v.rpmorig", "y~", "job.swp", "a,v", "#b#"):
            with open(self.root + "/etc/cron.d/" + name, "w") as f:
                f.write("0 1 * * * root /bin/true\n")
        # cronie's run-parts skips *~ *, *,v *.rpmsave *.rpmorig *.rpmnew *.swp *.cfsaved, not #x#
        daily_names = ("#backup#", "foo,", "bar~", "c,v", "d.rpmsave", "e.rpmorig", "f.rpmnew",
                       "g.swp", "h.cfsaved", "plain.name")
        for name in daily_names:
            path = self.root + "/etc/cron.daily/" + name
            with open(path, "w") as f:
                f.write("#!/bin/sh\n")
            os.chmod(path, 0o755)
        s, _ = self.scheduled(True)
        tasks = s.listing()["tasks"]
        cron_d = {t["file"][len("/etc/cron.d/"):]: t for t in tasks
                  if (t["file"] or "").startswith("/etc/cron.d/")}
        for name in ("my.job", "certbot.dpkg-old", "job.swp", "a,v"):
            self.assertTrue(cron_d[name]["enabled"], name)
            self.assertIsNone(cron_d[name]["off_reason"], name)
        for name in ("x.rpmnew", "w.rpmsave", "v.rpmorig", "y~", "#b#"):
            self.assertFalse(cron_d[name]["enabled"], name)
            self.assertIn("crond", cron_d[name]["off_reason"])
            self.assertNotIn("letters, digits", cron_d[name]["off_reason"])
        daily = {t["name"]: t for t in tasks if t["schedule"] == "cron.daily"}
        for name in ("#backup#", "plain.name", "apt.dpkg-dist", "logrotate"):
            self.assertTrue(daily[name]["enabled"], name)
        for name in ("foo,", "bar~", "c,v", "d.rpmsave", "e.rpmorig", "f.rpmnew", "g.swp",
                     "h.cfsaved"):
            self.assertFalse(daily[name]["enabled"], name)
            self.assertIn("run-parts", daily[name]["off_reason"])
            self.assertNotIn("letters, digits", daily[name]["off_reason"])
        self.assertIn("executable", daily["notexec"]["off_reason"])

    def test_debian_names_in_both_places(self):
        for name in ("job.swp",):
            with open(self.root + "/etc/cron.d/" + name, "w") as f:
                f.write("0 1 * * * root /bin/true\n")
        path = self.root + "/etc/cron.daily/#backup#"
        with open(path, "w") as f:
            f.write("#!/bin/sh\n")
        os.chmod(path, 0o755)
        s, _ = self.scheduled(True)
        tasks = s.listing()["tasks"]
        job = next(t for t in tasks if t["file"] == "/etc/cron.d/job.swp")
        backup = next(t for t in tasks if t["name"] == "#backup#")
        for t in (job, backup):
            self.assertFalse(t["enabled"])
            self.assertIn("letters, digits", t["off_reason"])

    def test_without_root_only_your_own_crontab(self):
        s, run = self.scheduled(False)
        body = s.listing()
        self.assertIn(["crontab", "-l"], run.calls)
        mine = [t for t in body["tasks"] if t["source"] == "cron" and t["user"] == "me"]
        self.assertEqual(len(mine), 1)
        self.assertIsNone(mine[0]["file"])
        self.assertFalse([t for t in body["tasks"] if t["user"] == "alice"])
        self.assertTrue(any("root" in n for n in body["notes"]))

    def test_no_crontab_is_not_an_error(self):
        s, _ = self.scheduled(False, crontab=(1, "", "no crontab for me\n"))
        body = s.listing()
        self.assertFalse([n for n in body["notes"] if "crontab" in n.lower() and "read" in n])

    def test_a_failing_crontab_is_a_note(self):
        s, _ = self.scheduled(False, crontab=(1, "", "crontab: permission denied\n"))
        self.assertTrue(any("permission denied" in n for n in s.listing()["notes"]))

    def test_text_timers_when_json_is_not_supported(self):
        s, run = self.scheduled(True)
        s._run = _fake_run({
            ("systemctl", "list-timers"): (0, TIMERS_TEXT, ""),
            ("systemctl", "show", "-p", "Id", "-p", "ActiveState"): (0, TIMER_SHOW, ""),
            ("systemctl", "show"): (0, SERVICE_SHOW, ""),
        })
        by = {t["id"]: t for t in s.listing()["tasks"]}
        log = by["systemd-timer:logrotate.timer"]
        self.assertEqual(log["last_result"], {"ok": False, "text": "Exit status 1"})
        self.assertEqual(log["user"], "syslog")
        self.assertEqual(log["command"], "/usr/sbin/logrotate /etc/logrotate.conf")

    def test_systemctl_failing_is_a_note(self):
        s, _ = self.scheduled(True)
        s._run = _fake_run({("systemctl", "list-timers"): (1, "", "Failed to connect to bus\n")})
        body = s.listing()
        self.assertTrue(any("Failed to connect to bus" in n for n in body["notes"]))
        self.assertTrue(body["tasks"])  # cron still listed


class MacListingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        home = self.root + "/Users/me"
        for d in ("/Library/LaunchDaemons", "/Library/LaunchAgents",
                  "/System/Library/LaunchAgents", "/Users/me/Library/LaunchAgents"):
            os.makedirs(self.root + d)
        self.home = home

        def put(path, data, binary=False):
            with open(self.root + path, "wb") as f:
                plistlib.dump(data, f, fmt=plistlib.FMT_BINARY if binary else plistlib.FMT_XML)
        put("/Users/me/Library/LaunchAgents/com.example.nightly.plist", {
            "Label": "com.example.nightly", "ProgramArguments": ["/usr/local/bin/sync", "--all"],
            "StartCalendarInterval": {"Hour": 3, "Minute": 15}})
        put("/Users/me/Library/LaunchAgents/com.example.broken.plist", {
            "Label": "com.example.broken", "Program": "/bin/broken",
            "StartInterval": 3600}, binary=True)
        put("/Users/me/Library/LaunchAgents/com.example.keepalive.plist", {
            "Label": "com.example.keepalive", "Program": "/bin/keep", "KeepAlive": True})
        put("/Library/LaunchDaemons/com.example.daemon.plist", {
            "Label": "com.example.daemon", "ProgramArguments": ["/opt/d", "run"],
            "UserName": "_d", "StartCalendarInterval": [{"Weekday": 1, "Hour": 4, "Minute": 0},
                                                        {"Weekday": 5, "Hour": 4, "Minute": 0}]})
        put("/Library/LaunchDaemons/com.example.unloaded.plist", {
            "Label": "com.example.unloaded", "Program": "/opt/u", "StartInterval": 90})
        put("/Library/LaunchAgents/com.example.every.plist", {
            "Label": "com.example.every", "Program": "/opt/e",
            "StartCalendarInterval": {"Minute": 7, "Day": 3, "Month": 2}})
        put("/System/Library/LaunchAgents/com.apple.cleanup.plist", {
            "Label": "com.apple.cleanup", "Program": "/usr/libexec/cleanup",
            "StartInterval": 86400})
        with open(self.root + "/Library/LaunchAgents/broken.plist", "w") as f:
            f.write("not a plist")

    def tearDown(self):
        self.tmp.cleanup()

    def test_launchd_jobs_with_a_schedule(self):
        run = _fake_run({
            ("launchctl", "print", "system"): (0, LAUNCHD_SYSTEM, ""),
            ("launchctl", "print", "gui/501"): (0, LAUNCHD_GUI, ""),
            ("crontab", "-l"): (1, "", "crontab: no crontab for me\n"),
        })
        s = sa.Scheduled(elevated=lambda: False, run=run, platform="darwin", uid=lambda: 501,
                         fs_root=self.root, now=lambda: NOW, user_name=lambda: "me",
                         home=lambda: "/Users/me")
        body = s.listing()
        by = {t["name"]: t for t in body["tasks"]}
        self.assertEqual(set(by), {"com.example.nightly", "com.example.broken",
                                   "com.example.daemon", "com.example.unloaded",
                                   "com.example.every", "com.apple.cleanup"})
        n = by["com.example.nightly"]
        self.assertEqual(n["source"], "launchd")
        self.assertEqual(n["schedule"], "Hour 3, Minute 15")
        self.assertEqual(n["schedule_text"], "every day at 03:15")
        self.assertEqual(n["next"], at(2026, 12, 22, 3, 15))
        self.assertEqual(n["last_result"], {"ok": True, "text": "Succeeded"})
        self.assertEqual(n["command"], "/usr/local/bin/sync --all")
        self.assertEqual(n["user"], "me")
        self.assertEqual(n["file"], "/Users/me/Library/LaunchAgents/com.example.nightly.plist")
        self.assertTrue(n["enabled"])
        b = by["com.example.broken"]
        self.assertEqual(b["schedule"], "StartInterval 3600")
        self.assertEqual(b["schedule_text"], "every hour")
        self.assertIsNone(b["next"])
        self.assertEqual(b["last_result"], {"ok": False, "text": "Exit status 78"})
        d = by["com.example.daemon"]
        self.assertEqual(d["user"], "_d")
        self.assertEqual(d["schedule_text"], "every Monday at 04:00; every Friday at 04:00")
        self.assertEqual(d["next"], at(2026, 12, 25, 4, 0))
        self.assertEqual(d["command"], "/opt/d run")
        u = by["com.example.unloaded"]
        self.assertFalse(u["enabled"])
        self.assertEqual(u["user"], "root")
        self.assertEqual(u["schedule_text"], "every 90 seconds")
        e = by["com.example.every"]
        self.assertIsNone(e["user"])  # every signed-in user's
        self.assertIsNone(e["schedule_text"])
        self.assertEqual(e["schedule"], "Month 2, Day 3, Minute 7")
        self.assertEqual(e["next"], at(2027, 2, 3, 0, 7))
        self.assertIsNone(by["com.apple.cleanup"]["last_result"])  # loaded, never ran
        self.assertEqual(by["com.apple.cleanup"]["schedule_text"], "every day")
        self.assertTrue(any("broken.plist" in note for note in body["notes"]))

    def test_an_account_without_a_passwd_entry(self):
        def missing(uid):
            raise KeyError(f"getpwuid(): uid not found: {uid}")
        real = sa.pwd.getpwuid
        sa.pwd.getpwuid = missing
        try:
            run = _fake_run({("launchctl", "print"): (0, LAUNCHD_GUI, ""),
                             ("crontab", "-l"): (0, "15 3 * * * /bin/x\n", "")})
            s = sa.Scheduled(elevated=lambda: False, run=run, platform="darwin", uid=lambda: 1234,
                             fs_root=self.root, now=lambda: NOW)
            body = s.listing()
        finally:
            sa.pwd.getpwuid = real
        mine = [t for t in body["tasks"] if t["source"] == "cron"]
        self.assertEqual(mine[0]["user"], str(os.getuid()))
        self.assertTrue(any(t["source"] == "launchd" for t in body["tasks"]))

    def test_no_home_folder(self):
        # No passwd entry and no $HOME: no per-user folder, and no agent is taken for yours
        run = _fake_run({("launchctl", "print"): (0, LAUNCHD_GUI, ""),
                         ("crontab", "-l"): (1, "", "no crontab for 1234\n")})
        for home in ("", "relative/path"):
            s = sa.Scheduled(elevated=lambda: False, run=run, platform="darwin", uid=lambda: 501,
                             fs_root=self.root, now=lambda: NOW, user_name=lambda: "1234",
                             home=lambda h=home: h)
            tasks = s.listing()["tasks"]
            ids = [t["id"] for t in tasks]
            self.assertEqual(len(ids), len(set(ids)), home)
            self.assertNotIn("com.example.nightly", [t["name"] for t in tasks])
            self.assertFalse([t for t in tasks if t["user"] == "1234"], home)

    def test_a_source_that_breaks_is_a_note(self):
        def run(args, **kw):
            if args[0] == "launchctl":
                raise ValueError("odd output")
            return subprocess.CompletedProcess(args, 0, "15 3 * * * /bin/x\n", "")
        s = sa.Scheduled(elevated=lambda: False, run=run, platform="darwin", uid=lambda: 501,
                         fs_root=self.root, now=lambda: NOW, user_name=lambda: "me",
                         home=lambda: "/Users/me")
        body = s.listing()
        self.assertTrue(any("launchd" in n for n in body["notes"]))
        self.assertEqual([t["source"] for t in body["tasks"]], ["cron"])

    def test_unsupported_platform_lists_nothing(self):
        s = sa.Scheduled(elevated=lambda: False, run=_fake_run({}), platform="sunos5",
                         fs_root=self.root, now=lambda: NOW)
        self.assertEqual(s.listing(), {"tasks": [], "notes": []})


@unittest.skipUnless(os.uname().sysname == "Darwin", "reads this Mac's launchd jobs")
class RealMacTests(unittest.TestCase):
    def test_this_mac(self):
        body = sa.Scheduled(elevated=lambda: os.geteuid() == 0).listing()
        for t in body["tasks"]:
            self.assertIn(t["source"], ("launchd", "cron"))
            json.dumps(t)
        self.assertTrue(any(t["name"].startswith("com.apple.") for t in body["tasks"]))


if __name__ == "__main__":
    unittest.main()
