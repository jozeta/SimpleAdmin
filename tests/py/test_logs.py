"""Logs: query checks, matching, the three system sources and SimpleAdmin's record (tools faked)."""
import calendar
import gzip
import itertools
import json
import os
import pathlib
import re
import tempfile
import threading
import time
import unittest
from unittest import mock

from tests.helpers import load_built_python

sa = load_built_python()

NOW = 1_766_300_000.0


def query(**kw):
    raw = {k: str(v) for k, v in kw.items()}
    return sa.parse_log_query(raw, now=NOW)


def entry(t, message="hello", level="error", source="sshd", pid=10, user=None, unit=None):
    return {"id": f"x{t!r}", "time": t, "level": level, "source": source, "pid": pid,
            "user": user, "unit": unit, "message": message, "fields": {}}


class QueryTests(unittest.TestCase):
    def test_defaults(self):
        q = query()
        self.assertEqual(q["source"], "system")
        self.assertEqual(q["until"], NOW)
        self.assertEqual(q["since"], NOW - 900)
        self.assertEqual(q["levels"], {"critical", "error", "warning"})
        self.assertEqual((q["mode"], q["case"], q["limit"], q["skip"]), ("text", False, 500, 0))
        self.assertEqual(q["exclude"], [])

    def test_values(self):
        q = query(source="simpleadmin", since=100, until=200.5, levels="debug,info", q="Fail",
                  mode="word", case="1", exclude="cron\n\n  noise  ", unit="sshd.service",
                  pid=42, user="root", limit=2000, skip=3)
        self.assertEqual((q["since"], q["until"]), (100.0, 200.5))
        self.assertEqual(q["levels"], {"debug", "info"})
        self.assertEqual(q["exclude"], ["cron", "noise"])
        self.assertEqual((q["pid"], q["user"], q["unit"], q["case"]),
                         (42, "root", "sshd.service", True))

    def test_refused(self):
        bad = [dict(source="kernel"), dict(levels=""), dict(levels="error,loud"),
               dict(mode="glob"), dict(q="x" * 301), dict(mode="regex", q="(unclosed"),
               dict(since=10, until=5), dict(since="nan"), dict(until="inf"), dict(since="x"),
               dict(limit=0), dict(limit=2001), dict(skip=-1), dict(pid=0), dict(pid="1.5"),
               dict(exclude="\n".join(f"t{i}" for i in range(11))), dict(case="yes"),
               dict(unit="u" * 201), dict(user="u" * 65)]
        for kw in bad:
            with self.assertRaises(sa.LogsError, msg=kw) as cm:
                query(**kw)
            self.assertEqual(cm.exception.status, 400)

    def test_far_off_times_are_held_to_1970_and_a_day_from_now(self):
        q = query(since=-1e300, until=1e300)
        self.assertEqual((q["since"], q["until"]), (0.0, NOW + 86400))
        q = query(since=-5, until=1.1068e21)
        self.assertEqual((q["since"], q["until"]), (0.0, NOW + 86400))
        q = query(since=NOW + 5 * 86400, until=NOW + 6 * 86400)
        self.assertEqual((q["since"], q["until"]), (NOW + 86400, NOW + 86400))

    def test_bad_regex_says_why(self):
        with self.assertRaises(sa.LogsError) as cm:
            query(mode="regex", q="a(b")
        self.assertIn("regular expression", cm.exception.message)


class MatcherTests(unittest.TestCase):
    def match(self, e, **kw):
        kw.setdefault("since", 0)
        return sa.log_matcher(query(**kw))(e)

    def test_text_is_case_insensitive_by_default_and_looks_at_the_source(self):
        e = entry(1, "Failed password for root", source="sshd")
        self.assertTrue(self.match(e, q="failed PASSWORD"))
        self.assertTrue(self.match(e, q="SSHD"))
        self.assertFalse(self.match(e, q="failed", case="1"))
        self.assertTrue(self.match(e, q="Failed", case="1"))

    def test_word_and_regex(self):
        e = entry(1, "user rooted the box; root=0")
        self.assertTrue(self.match(e, q="root", mode="word"))
        self.assertFalse(self.match(entry(1, "rooted"), q="root", mode="word"))
        self.assertTrue(self.match(e, q=r"root=\d", mode="regex"))
        self.assertFalse(self.match(e, q=r"ROOT=\d", mode="regex", case="1"))
        self.assertTrue(self.match(entry(1, "a.b"), q="a.b", mode="word"))
        self.assertFalse(self.match(entry(1, "axb"), q="a.b", mode="word"))  # escaped

    def test_level_time_exclude_and_more_filters(self):
        e = entry(NOW - 10, "disk full", level="warning", source="kernel", pid=7, user="root")
        self.assertTrue(self.match(e))
        self.assertFalse(self.match(e, levels="error"))
        self.assertFalse(self.match(e, exclude="FULL"))
        self.assertTrue(self.match(e, since=NOW - 900))
        self.assertFalse(self.match(e, since=NOW - 5))
        self.assertFalse(self.match(e, until=NOW - 20, since=NOW - 30))
        self.assertTrue(self.match(e, unit="KERNEL", pid=7, user="root"))
        self.assertFalse(self.match(e, unit="kern"))
        self.assertFalse(self.match(e, pid=8))
        self.assertFalse(self.match(e, user="zeta"))
        self.assertTrue(self.match(dict(e, unit="ssh.service", source="sshd"), unit="ssh.service"))


class PageTests(unittest.TestCase):
    def test_newest_first_with_more_and_next(self):
        stream = [entry(NOW - i) for i in range(10)]
        page = sa.log_page(iter(stream), query(limit=4, since=0))
        self.assertEqual([e["time"] for e in page["entries"]], [NOW, NOW - 1, NOW - 2, NOW - 3])
        self.assertTrue(page["more"])
        self.assertEqual(page["next"], {"until": NOW - 3, "skip": 1})
        last = sa.log_page(iter(stream[6:]), query(limit=4, since=0))
        self.assertFalse(last["more"])
        self.assertIsNone(last["next"])

    def test_entries_sharing_a_time_are_not_lost_or_repeated(self):
        stream = [entry(NOW, "a"), entry(NOW - 1, "b"), entry(NOW - 1, "c"), entry(NOW - 1, "d"),
                  entry(NOW - 2, "e")]
        first = sa.log_page(iter(stream), query(limit=2, since=0))
        self.assertEqual([e["message"] for e in first["entries"]], ["a", "b"])
        self.assertEqual(first["next"], {"until": NOW - 1, "skip": 1})
        older = [e for e in stream if e["time"] <= NOW - 1]
        second = sa.log_page(iter(older), query(limit=2, since=0, until=NOW - 1, skip=1))
        self.assertEqual([e["message"] for e in second["entries"]], ["c", "d"])
        self.assertEqual(second["next"], {"until": NOW - 1, "skip": 3})

    def test_running_out_of_time_says_how_far_back_it_got(self):
        def slow():
            yield entry(NOW)
            yield entry(NOW - 50, "no match here", level="debug")
            raise sa.LogsTimeUp(reached=NOW - 50)
        page = sa.log_page(slow(), query(since=0))
        self.assertEqual(len(page["entries"]), 1)
        self.assertTrue(page["partial"])
        self.assertEqual(page["partial_reason"], "time")
        self.assertTrue(page["more"])
        self.assertEqual(page["next"], {"until": NOW - 50, "skip": 0})

    def test_running_out_of_time_with_nothing_found_can_still_go_on(self):
        def slow():
            raise sa.LogsTimeUp(reached=NOW - 600)
            yield  # a generator
        page = sa.log_page(slow(), query(since=NOW - 3600))
        self.assertEqual(page["next"], {"until": NOW - 600, "skip": 0})
        done = sa.log_page(slow(), query(since=NOW - 300))  # reached is past the start
        self.assertFalse(done["more"])
        self.assertFalse(done["partial"])


JOURNAL = [
    {"__CURSOR": "s=1;i=2", "__REALTIME_TIMESTAMP": "1766299990123456", "PRIORITY": "3",
     "SYSLOG_IDENTIFIER": "sshd", "_PID": "812", "_UID": "0", "_SYSTEMD_UNIT": "ssh.service",
     "MESSAGE": "Failed password for invalid user admin from 203.0.113.9 port 51234 ssh2",
     "_HOSTNAME": "box", "_BOOT_ID": "b1"},
    {"__CURSOR": "s=1;i=1", "__REALTIME_TIMESTAMP": "1766299980000000", "PRIORITY": "6",
     "_COMM": "cron", "MESSAGE": [104, 105], "_UID": "999999"},
]


class JournaldTests(unittest.TestCase):
    def test_entry(self):
        e = sa.journald_entry(JOURNAL[0], users={0: "root"})
        self.assertEqual(e["time"], 1766299990.123456)
        self.assertEqual((e["level"], e["source"], e["pid"], e["unit"], e["user"]),
                         ("error", "sshd", 812, "ssh.service", "root"))
        self.assertEqual(e["id"], "s=1;i=2")
        self.assertIn("203.0.113.9", e["message"])
        self.assertEqual(e["fields"]["_HOSTNAME"], "box")
        self.assertNotIn("MESSAGE", e["fields"])
        other = sa.journald_entry(JOURNAL[1], users={})
        self.assertEqual((other["level"], other["source"], other["message"], other["user"]),
                         ("info", "cron", "hi", "999999"))

    def test_levels(self):
        got = [sa.journald_entry({"__REALTIME_TIMESTAMP": "1", "PRIORITY": str(p), "MESSAGE": ""},
                                 users={})["level"] for p in range(8)]
        self.assertEqual(got, ["critical"] * 3 + ["error", "warning", "info", "info", "debug"])

    def test_long_messages_are_cut(self):
        e = sa.journald_entry({"__REALTIME_TIMESTAMP": "1", "MESSAGE": "x" * 20000}, users={})
        self.assertLessEqual(len(e["message"]), 16 * 1024 + 20)
        self.assertTrue(e["message"].endswith("[cut]"))

    def test_argv(self):
        argv = sa.journalctl_argv(query(levels="error,critical", pid=5, since=100.7, until=200.2))
        self.assertEqual(argv[:5], ["journalctl", "-o", "json", "-r", "--no-pager"])
        self.assertIn("--since=@100", argv)
        self.assertIn("--until=@201", argv)
        self.assertIn("-p", argv)
        self.assertEqual(argv[argv.index("-p") + 1], "0..3")
        self.assertIn("_PID=5", argv)
        self.assertEqual(sa.journalctl_argv(query(levels="debug"))[-2:], ["-p", "0..7"])


UNIFIED = {"messageType": "Error", "timestamp": "2026-12-21 10:42:11.794303+0100",
           "eventMessage": "auth failed for zeta", "processImagePath": "/usr/libexec/authd",
           "processID": 1297, "userID": 501, "subsystem": "com.apple.authd", "category": "x",
           "machTimestamp": 64500117624218, "bootUUID": "B", "senderImagePath": "/a/b"}


class UnifiedTests(unittest.TestCase):
    def test_entry(self):
        e = sa.unified_entry(UNIFIED, users={501: "zeta"})
        self.assertEqual((e["level"], e["source"], e["pid"], e["user"], e["unit"]),
                         ("error", "authd", 1297, "zeta", "com.apple.authd"))
        utc = calendar.timegm((2026, 12, 21, 9, 42, 11, 0, 0, 0)) + 0.794303
        self.assertAlmostEqual(e["time"], utc, places=5)
        self.assertEqual(e["fields"]["subsystem"], "com.apple.authd")
        levels = [sa.unified_entry(dict(UNIFIED, messageType=m), users={})["level"]
                  for m in ("Fault", "Error", "Default", "Info", "Debug")]
        self.assertEqual(levels, ["critical", "error", "info", "info", "debug"])

    def test_predicate_quotes_the_text(self):
        p = sa.unified_predicate(query(levels="error,critical", q='say "hi" \\ there', pid=3))
        self.assertIn("messageType == error", p)
        self.assertIn("messageType == fault", p)
        self.assertNotIn("default", p)
        self.assertIn(r'eventMessage CONTAINS[c] "say \"hi\" \\ there"', p)
        self.assertIn("processID == 3", p)
        self.assertNotIn("CONTAINS", sa.unified_predicate(query(q="x", mode="regex")))
        self.assertEqual(sa.unified_predicate(query(levels="info,debug,error,warning,critical")),
                         "")

    def test_argv_asks_for_info_and_debug_only_when_needed(self):
        self.assertNotIn("--info", sa.unified_argv(query(), 1, 2))
        argv = sa.unified_argv(query(levels="debug"), 100, 160)
        self.assertIn("--debug", argv)
        self.assertEqual(argv[argv.index("--start") + 1], "@100")
        self.assertEqual(argv[argv.index("--end") + 1], "@160")


class FakeLines:
    """Stands in for running a tool: argv -> the lines it prints."""

    def __init__(self, fn):
        self.fn = fn
        self.calls = []

    def __call__(self, argv, deadline, stop=None):
        self.calls.append(argv)
        return iter(self.fn(argv))


class LogsSearchTests(unittest.TestCase):
    def test_journald_stops_reading_once_enough_are_found(self):
        read = []

        def lines(argv):
            for i in range(100):
                read.append(i)
                yield json.dumps({"__REALTIME_TIMESTAMP": str(int((NOW - i) * 1e6)),
                                  "PRIORITY": "3", "MESSAGE": f"m{i}", "__CURSOR": str(i)})
        logs = sa.Logs(platform="linux", elevated=True, lines=FakeLines(lines),
                       has_journald=True)
        page = logs.search(query(limit=5, since=0))
        self.assertEqual(len(page["entries"]), 5)
        self.assertTrue(page["more"])
        self.assertLess(len(read), 10)
        self.assertEqual(page["kind"], "journald")

    def test_unified_reads_backwards_in_growing_windows(self):
        def lines(argv):
            start = int(argv[argv.index("--start") + 1][1:])
            end = int(argv[argv.index("--end") + 1][1:])
            # one entry a minute, on the minute
            for t in range(start - start % 60, end + 1, 60):
                if start <= t <= end:
                    stamp = time.strftime("%Y-%m-%d %H:%M:%S.000000%z", time.localtime(t))
                    yield json.dumps(dict(UNIFIED, timestamp=stamp, eventMessage=f"at {t}"))
        fake = FakeLines(lines)
        logs = sa.Logs(platform="darwin", elevated=True, lines=fake, has_journald=False)
        page = logs.search(query(limit=3, since=NOW - 3600))
        times = [e["time"] for e in page["entries"]]
        self.assertEqual(times, sorted(times, reverse=True))
        self.assertEqual(len(times), 3)
        self.assertEqual(len(set(times)), 3)
        self.assertTrue(all(t % 60 == 0 for t in times))
        self.assertTrue(page["more"])
        self.assertEqual(page["kind"], "unified")
        spans = [int(c[c.index("--end") + 1][1:]) - int(c[c.index("--start") + 1][1:])
                 for c in fake.calls]
        self.assertEqual(spans[0], 60)

    def test_unified_windows_grow_while_reading_is_quick(self):
        fake = FakeLines(lambda argv: ['{"count":0,"finished":1}'])  # log show's last line
        logs = sa.Logs(platform="darwin", elevated=True, lines=fake, has_journald=False,
                       clock=lambda: 0.0)
        page = logs.search(query(since=NOW - 7 * 86400))
        self.assertEqual(page["entries"], [])
        spans = [int(c[c.index("--end") + 1][1:]) - int(c[c.index("--start") + 1][1:])
                 for c in fake.calls]
        self.assertEqual(spans[:5], [60, 120, 240, 480, 960])
        self.assertEqual(max(spans), 6 * 3600)
        self.assertLess(len(spans), 40)

    def test_unified_windows_stop_growing_when_a_read_is_slow(self):
        clock = [0.0]

        def lines(argv):
            clock[0] += 3.0  # each read takes 3 s
            return []
        fake = FakeLines(lines)
        logs = sa.Logs(platform="darwin", elevated=True, lines=fake, has_journald=False,
                       clock=lambda: clock[0])
        page = logs.search(query(since=NOW - 3600))
        self.assertTrue(page["partial"])
        last = fake.calls[-1]  # read in full: the search went back to its start
        self.assertEqual(page["next"]["until"], int(last[last.index("--start") + 1][1:]))
        spans = {int(c[c.index("--end") + 1][1:]) - int(c[c.index("--start") + 1][1:])
                 for c in fake.calls}
        self.assertEqual(spans, {60})

    def test_unified_window_edges_give_no_duplicates(self):
        def lines(argv):
            start = int(argv[argv.index("--start") + 1][1:])
            end = int(argv[argv.index("--end") + 1][1:])
            for t in range(start, end + 1):  # both edges included, as log show does
                stamp = time.strftime("%Y-%m-%d %H:%M:%S.000000%z", time.localtime(t))
                yield json.dumps(dict(UNIFIED, timestamp=stamp))
        logs = sa.Logs(platform="darwin", elevated=True, lines=FakeLines(lines),
                       has_journald=False)
        page = logs.search(query(limit=2000, since=NOW - 200, until=NOW))
        times = [e["time"] for e in page["entries"]]
        self.assertEqual(len(times), len(set(times)))
        self.assertEqual(times[0], NOW)
        self.assertEqual(times[-1], NOW - 200)

    def test_not_elevated_says_so(self):
        logs = sa.Logs(platform="linux", elevated=False, lines=FakeLines(lambda a: []),
                       has_journald=True)
        page = logs.search(query())
        self.assertFalse(page["elevated"])
        self.assertTrue(any("administrator" in n for n in page["notes"]))

    def test_no_system_log(self):
        logs = sa.Logs(platform="linux", elevated=True, lines=FakeLines(lambda a: []),
                       has_journald=False, files=())
        page = logs.search(query())
        self.assertIsNone(page["kind"])
        self.assertEqual(page["entries"], [])
        self.assertTrue(page["notes"])


class SyslogFileTests(unittest.TestCase):
    def test_parse_lines(self):
        now = time.mktime((2026, 1, 2, 12, 0, 0, 0, 0, -1))
        e = sa.syslog_entry("Jan  2 11:59:58 box sshd[812]: Accepted publickey for zeta", 7, now)
        self.assertEqual((e["source"], e["pid"], e["level"]), ("sshd", 812, "info"))
        self.assertEqual(e["message"], "Accepted publickey for zeta")
        self.assertEqual(e["time"], now - 2)
        dec = sa.syslog_entry("Dec 31 23:00:00 box cron: job", 8, now)
        self.assertEqual(time.localtime(dec["time"]).tm_year, 2025)  # last year, not the future
        iso = sa.syslog_entry("2026-01-02T11:00:00.500000+00:00 box kernel: oops", 9, now)
        self.assertEqual(iso["time"], 1767351600.5)
        self.assertEqual(iso["source"], "kernel")
        self.assertIsNone(sa.syslog_entry("garbage", 1, now))

    def test_reads_newest_first_from_the_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "syslog")
            now = int(time.time())  # year-less syslog dates are read as this year
            with open(path, "w") as f:
                for i in range(3000):  # several blocks
                    t = time.localtime(now - 3000 + i)
                    f.write(f"{time.strftime('%b %d %H:%M:%S', t)} box app[1]: line {i}\n")
            logs = sa.Logs(platform="linux", elevated=True, lines=FakeLines(lambda a: []),
                           has_journald=False, files=(os.path.join(d, "missing"), path))
            page = logs.search(sa.parse_log_query(
                {"limit": "3", "levels": "info", "since": str(now - 3600), "q": "line"}, now=now))
            self.assertEqual([e["message"] for e in page["entries"]],
                             ["line 2999", "line 2998", "line 2997"])
            self.assertEqual(page["kind"], "file")


class FilePagingTests(unittest.TestCase):
    """A syslog file is only roughly in time order: its pages follow the file, not the time."""

    def write(self, d, times):
        path = os.path.join(d, "syslog")
        with open(path, "w") as f:
            for i, t in enumerate(times):
                f.write(f"{time.strftime('%b %d %H:%M:%S', time.localtime(t))} box app[1]: "
                        f"line {i}\n")
        return path

    def pages(self, logs, raw, now):
        seen, asked = [], dict(raw)
        for _ in range(50):
            page = logs.search(sa.parse_log_query(asked, now=now))
            seen += [e["message"] for e in page["entries"]]
            if not page["next"]:
                return seen
            asked = dict(raw, until=str(page["next"]["until"]), skip=str(page["next"]["skip"]),
                         before=str(page["next"]["before"]))
        self.fail("paging never ended")

    def test_load_older_follows_the_file(self):
        now = int(time.time())
        times = [now - 50, now - 40, now - 45, now - 30, now - 35, now - 20, now - 10, now - 15]
        with tempfile.TemporaryDirectory() as d:
            logs = sa.Logs(platform="linux", elevated=True, lines=FakeLines(lambda a: []),
                           has_journald=False, files=(self.write(d, times),))
            raw = {"limit": "3", "levels": "info", "since": str(now - 3600), "until": str(now)}
            self.assertEqual(self.pages(logs, raw, now), [f"line {i}" for i in range(7, -1, -1)])

    def test_a_time_up_goes_on_from_the_line_not_read(self):
        now = int(time.time())
        times = [now - 50 + (7 if i % 2 else 0) for i in range(40)]
        with tempfile.TemporaryDirectory() as d:
            ticks = itertools.count()
            logs = sa.Logs(platform="linux", elevated=True, lines=FakeLines(lambda a: []),
                           has_journald=False, files=(self.write(d, times),),
                           clock=lambda: next(ticks) * 3.0)  # 20 s are up every 7 lines or so
            raw = {"limit": "500", "levels": "info", "since": str(now - 3600), "until": str(now)}
            self.assertEqual(self.pages(logs, raw, now), [f"line {i}" for i in range(39, -1, -1)])


class PagingEdgeTests(unittest.TestCase):
    def test_a_file_page_that_read_nothing_offers_no_same_page(self):
        q = query(since=0, before=500)
        page = sa.log_page(iter([entry(NOW - 1) | {"id": "f:499"}]), q, deadline=-1)
        self.assertTrue(page["partial"])
        self.assertIsNone(page["next"])

    def test_a_file_time_up_just_before_the_range_is_partial(self):
        # file lines can be a minute out of order: one 30 s older than since isn't the end
        q = query(since=NOW - 100, levels="error")
        entries = [entry(NOW - 50) | {"id": "f:900"}, entry(NOW - 130) | {"id": "f:800"}]
        ticks = iter([0])
        saved = sa.time.monotonic
        sa.time.monotonic = lambda: next(ticks, 100)
        try:
            page = sa.log_page(iter(entries), q, deadline=50)
        finally:
            sa.time.monotonic = saved
        self.assertTrue(page["partial"])
        self.assertEqual(page["next"]["before"], 801)

    def test_a_file_time_up_exactly_a_minute_before_since_is_partial(self):
        q = query(since=NOW - 100, levels="error")
        page = sa.log_page(iter([entry(NOW - 160) | {"id": "f:5"}]), q, deadline=-1)
        self.assertTrue(page["partial"])  # the reader still reads lines stamped since - 60

    def test_reached_says_how_far_back_reading_got(self):
        q = query(since=0)
        entries = [entry(NOW - 1) | {"id": "f:900"}, entry(NOW - 9) | {"id": "f:800"}]
        ticks = iter([0])
        saved = sa.time.monotonic
        sa.time.monotonic = lambda: next(ticks, 100)
        try:
            page = sa.log_page(iter(entries), q, deadline=50)
        finally:
            sa.time.monotonic = saved
        self.assertEqual(page["reached"], NOW - 9)
        self.assertEqual(sa.log_page(iter([]), q)["reached"], None)  # read it all

    def test_stuck_is_not_the_end(self):
        # ordered log, deadline on an entry newer than until: partial, no next, but more
        q = query(since=0, until=NOW)
        page = sa.log_page(iter([entry(NOW + 1)]), q, deadline=-1)
        self.assertTrue(page["partial"])
        self.assertIsNone(page["next"])
        self.assertTrue(page["more"])  # stuck, not "no more entries"


class RecordTests(unittest.TestCase):
    def test_keeps_the_newest_and_searches_them(self):
        rec = sa.ActivityRecord(keep=3, now=lambda: NOW)
        for i in range(5):
            rec.add(f"Login succeeded (from 192.168.0.{i})")
        rec.add("Warning: something")
        page = rec.search(query(source="simpleadmin", levels="info,warning", since=0))
        msgs = [e["message"] for e in page["entries"]]
        self.assertEqual(msgs, ["Warning: something", "Login succeeded (from 192.168.0.4)",
                                "Login succeeded (from 192.168.0.3)"])
        self.assertEqual(page["entries"][0]["level"], "warning")
        self.assertEqual(page["kind"], "simpleadmin")
        self.assertEqual(rec.search(query(source="simpleadmin", q="0.4", since=0))["entries"], [])
        self.assertEqual(
            len(rec.search(query(source="simpleadmin", q="0.4", levels="info", since=0))
                ["entries"]), 1)

    def test_levels_from_the_line(self):
        self.assertEqual(sa.record_level("Error: x"), "error")
        self.assertEqual(sa.record_level("Warning: x"), "warning")
        self.assertEqual(sa.record_level("Login failed: wrong password (from 1.2.3.4)"),
                         "warning")
        self.assertEqual(sa.record_level("Service x couldn't be started: y (from z)"), "error")
        self.assertEqual(sa.record_level("Saved /etc/hosts (from 1.2.3.4)"), "info")


if __name__ == "__main__":
    unittest.main()


class ReviewFixTests(unittest.TestCase):
    def test_control_characters_are_refused(self):
        for kw in (dict(q="a\nb"), dict(q="a\x00"), dict(unit="x\ty"), dict(user="r\x1b"),
                   dict(exclude="ok\n\x07bad")):
            with self.assertRaises(sa.LogsError, msg=kw):
                query(**kw)
        self.assertEqual(query(exclude="a\nb")["exclude"], ["a", "b"])  # newlines separate terms

    def test_last_seconds_uses_the_servers_clock(self):
        q = query(last=3600)
        self.assertEqual((q["since"], q["until"]), (NOW - 3600, NOW))
        for kw in (dict(last=3600, since=5), dict(last=0), dict(last=-1), dict(last="x")):
            with self.assertRaises(sa.LogsError, msg=kw):
                query(**kw)

    def test_nested_repeats_are_refused(self):
        for bad in ("(a+)+$", r"(\w+\s?)+$", "(a*)*", "(?:x+y?)+", "((ab)+)+", "(a{2,})+"):
            with self.assertRaises(sa.LogsError, msg=bad) as cm:
                query(mode="regex", q=bad)
            self.assertIn("repeat", cm.exception.message)
        for ok in (r"Failed password for \w+ from (\d+\.){3}\d+", "(foo|bar)+", r"a+b*c?",
                   r"\(a+\)+", "[(]a+[)]+"):
            query(mode="regex", q=ok)

    def test_regex_looks_at_the_first_4_kb(self):
        long = entry(1, "x" * 5000 + "needle")
        self.assertFalse(sa.log_matcher(query(mode="regex", q="needle", since=0))(long))
        self.assertTrue(sa.log_matcher(query(mode="text", q="needle", since=0))(long))

    def test_user_matches_a_name_or_a_number(self):
        e = entry(1, user="root")
        e["uid"] = 0
        m = lambda u: sa.log_matcher(query(user=u, since=0))(e)  # noqa: E731
        self.assertTrue(m("root"))
        self.assertTrue(m("0"))
        self.assertFalse(m("1"))
        self.assertEqual(sa.journald_entry(JOURNAL[0], users={0: "root"})["uid"], 0)
        self.assertEqual(sa.unified_entry(UNIFIED, users={})["uid"], 501)

    def test_journalctl_shows_long_fields(self):
        self.assertIn("--all", sa.journalctl_argv(query()))

    def test_a_failing_tool_is_an_error_not_an_empty_log(self):
        argv = ["/bin/sh", "-c", "echo 'Bad predicate' >&2; exit 64"]
        with self.assertRaises(sa.LogsError) as cm:
            list(sa.run_lines(argv, time.monotonic() + 5))
        self.assertEqual(cm.exception.status, 502)
        self.assertIn("Bad predicate", cm.exception.message)
        self.assertEqual(list(sa.run_lines(["/bin/echo", "hi"], time.monotonic() + 5)), ["hi"])

    def test_a_huge_line_is_cut_and_the_lines_after_it_still_come(self):
        # a local user's journald entry can be hundreds of MB: at most a cap of it is kept
        script = ("printf 'first\\n'; head -c 3000000 /dev/zero | tr '\\0' x; "
                  "printf '\\nafter\\n'; head -c 2000 /dev/zero | tr '\\0' y")
        lines = list(sa.run_lines(["/bin/sh", "-c", script], time.monotonic() + 20,
                                  line_max=100_000))
        self.assertEqual(lines[0], "first")
        self.assertNotIsInstance(lines[0], sa.LogCutLine)
        self.assertEqual(lines[1], "x" * 100_000)
        self.assertIsInstance(lines[1], sa.LogCutLine)  # its start, and how long it was
        self.assertEqual(lines[1].size, 3_000_000)
        self.assertEqual(lines[2], "after")
        self.assertEqual(lines[3], "y" * 2000)
        self.assertEqual(len(lines), 4)
        self.assertEqual(sa._STREAM_LINE_MAX, 1024 * 1024)  # the default, as when following

    def test_a_line_of_exactly_the_cap_is_whole(self):
        lines = list(sa.run_lines(["/bin/sh", "-c", "printf 'abcde\\nab\\n'"],
                                  time.monotonic() + 5, line_max=5))
        self.assertEqual(lines, ["abcde", "ab"])

    def test_closing_early_is_not_a_failure(self):
        lines = sa.run_lines(["/bin/sh", "-c", "yes"], time.monotonic() + 5)
        self.assertEqual(next(lines), "y")
        lines.close()  # kills yes: no error

    def test_lines_from_people_not_logged_in_cannot_push_out_actions(self):
        rec = sa.ActivityRecord(keep=3, keep_outside=2, now=lambda: NOW)
        rec.add("Logged in (from 10.0.0.1)")
        rec.add("Deleted /etc/x (from 10.0.0.1)")
        for i in range(50):
            rec.add(f"Login failed: wrong password (from fd00::{i})")
            rec.add(f"Refused connection from 8.8.8.{i} (not in ALLOWED_NETWORKS)")
        msgs = [e["message"] for e in rec.search(query(source="simpleadmin", since=0,
                                                       levels="info,warning"))["entries"]]
        self.assertIn("Logged in (from 10.0.0.1)", msgs)
        self.assertIn("Deleted /etc/x (from 10.0.0.1)", msgs)
        self.assertEqual(len(msgs), 4)

    def test_too_many_lines_in_a_window_make_it_smaller(self):
        def lines(argv):
            start = int(argv[argv.index("--start") + 1][1:])
            end = int(argv[argv.index("--end") + 1][1:])
            for t in range(start, end + 1):  # one entry a second
                stamp = time.strftime("%Y-%m-%d %H:%M:%S.000000%z", time.localtime(t))
                yield json.dumps(dict(UNIFIED, timestamp=stamp))
        fake = FakeLines(lines)
        logs = sa.Logs(platform="darwin", elevated=True, lines=fake, has_journald=False,
                       clock=lambda: 0.0, window_lines=100)
        page = logs.search(query(limit=2000, since=NOW - 1000))
        self.assertGreater(len(page["entries"]), 900)
        spans = [int(c[c.index("--end") + 1][1:]) - int(c[c.index("--start") + 1][1:])
                 for c in fake.calls]
        self.assertTrue(all(s <= 100 for s in spans[2:]), spans)

    def test_a_slow_regular_expression_is_stopped_not_left_running(self):
        # (a|aa)+$ passes the shape check but backtracks for ever on a long run of a's.
        q = query(mode="regex", q="(a|aa)+$", since=0)
        entries = [entry(NOW - 1, "fine"), entry(NOW - 2, "a" * 60 + "!")]
        began = time.monotonic()
        with self.assertRaises(sa.LogsError) as cm:
            sa.log_page(iter(entries), q, regex_entry_s=0.5)
        self.assertLess(time.monotonic() - began, 5)
        self.assertIn("took too long", cm.exception.message)

    def test_regular_expressions_match_in_a_helper(self):
        q = query(mode="regex", q=r"fail\w+ for (\w+)", since=0)
        entries = [entry(NOW - 1, "failed for root"), entry(NOW - 2, "ok"),
                   entry(NOW - 3, "x" * 5000 + "failed for late")]
        page = sa.log_page(iter(entries), q)
        self.assertEqual([e["message"] for e in page["entries"]], ["failed for root"])

    def test_the_deadline_holds_while_matching(self):
        q = query(mode="regex", q="needle", since=0)
        entries = [entry(NOW - i, "hay") for i in range(10)]
        page = sa.log_page(iter(entries), q, deadline=time.monotonic() - 1)
        self.assertTrue(page["partial"])
        self.assertIsNone(page["next"])  # nothing was checked: no way on to offer

    def test_a_slow_batch_under_its_limit_is_not_refused(self):
        # each entry takes ~0.04 s here, a batch of 30 over a second: slow, but not refused
        saved = sa._nested_repeat
        sa._nested_repeat = lambda text: False  # let it past the shape check for the test
        try:
            q = query(mode="regex", q=r"(x+x+)+y", since=0)
        finally:
            sa._nested_repeat = saved
        entries = [entry(NOW - i, "x" * 21) for i in range(30)]
        cap, sa._REGEX_BATCH_MAX_S = sa._REGEX_BATCH_MAX_S, 30.0  # only the per-entry rule here
        try:
            page = sa.log_page(iter(entries), q, regex_entry_s=1.0)
        finally:
            sa._REGEX_BATCH_MAX_S = cap
        self.assertEqual(page["entries"], [])

    def test_a_time_up_with_a_batch_waiting_still_matches_it(self):
        q = query(mode="regex", q="needle", since=0)
        entries = [entry(NOW - i, "needle" if i % 2 else "hay") for i in range(10)]
        ticks = iter([0] * 6)  # the deadline passes at the seventh entry
        saved = sa.time.monotonic
        sa.time.monotonic = lambda: next(ticks, 100)
        try:
            page = sa.log_page(iter(entries), q, deadline=50)
        finally:
            sa.time.monotonic = saved
        self.assertEqual([e["time"] for e in page["entries"]], [NOW - 1, NOW - 3, NOW - 5])
        self.assertEqual(page["next"]["until"], NOW - 6)  # the first entry not checked

    def test_a_runaway_expression_is_refused_even_with_the_deadline_near(self):
        saved = sa._nested_repeat
        sa._nested_repeat = lambda text: False
        try:
            q = query(mode="regex", q="(a|aa)+$", since=0)
        finally:
            sa._nested_repeat = saved
        entries = [entry(NOW - 1, "a" * 60 + "!")] + [entry(NOW - 2 - i) for i in range(300)]
        with self.assertRaises(sa.LogsError) as cm:
            sa.log_page(iter(entries), q, deadline=time.monotonic() + 3)
        self.assertIn("took too long", cm.exception.message)

    def test_the_next_page_always_moves_on(self):
        # page 2 (until=NOW): a match a second older, then the deadline at a line stamped later
        q = query(since=0, q="needle", until=NOW)
        entries = [entry(NOW - 1, "needle"), entry(NOW + 1, "hay")]
        ticks = iter([0])
        saved = sa.time.monotonic
        sa.time.monotonic = lambda: next(ticks, 100)
        try:
            page = sa.log_page(iter(entries), q, deadline=50)
        finally:
            sa.time.monotonic = saved
        # time order broken (files page by position instead): no next page, rather than this one
        self.assertIsNone(page["next"])
        self.assertTrue(page["more"])  # stuck, not the end

    def test_no_next_page_when_nothing_could_be_checked(self):
        q = query(since=0, q="needle", until=NOW)
        entries = [entry(NOW - 2, "hay"), entry(NOW + 1, "hay")]
        ticks = iter([0])
        saved = sa.time.monotonic
        sa.time.monotonic = lambda: next(ticks, 100)
        try:
            page = sa.log_page(iter(entries), q, deadline=50)
        finally:
            sa.time.monotonic = saved
        self.assertIsNone(page["next"])
        page = sa.log_page(iter([entry(NOW + 1, "hay")]), q, deadline=-1)
        self.assertTrue(page["partial"])
        self.assertIsNone(page["next"])  # nothing to go on from: not this same page again

    def test_reached_is_the_newest_entry_not_checked(self):
        q = query(since=0, q="needle")
        entries = [entry(NOW - 5, "hay"), entry(NOW - 3, "hay"), entry(NOW - 4, "hay")]
        clock = iter([0, 0, 100, 100])  # the deadline passes at the third entry
        saved = sa.time.monotonic
        sa.time.monotonic = lambda: next(clock, 100)
        try:
            page = sa.log_page(iter(entries), q, deadline=50)
        finally:
            sa.time.monotonic = saved
        self.assertEqual(page["next"]["until"], NOW - 4)  # never checked: not skipped

    def test_regular_expressions_go_to_the_helper_in_batches(self):
        calls = []
        real = sa.RegexHelper.search_many

        def counted(self, pairs):
            calls.append(len(pairs))
            return real(self, pairs)
        sa.RegexHelper.search_many = counted
        try:
            q = query(mode="regex", q=r"needle\d", since=0, limit=5)
            entries = [entry(NOW - i / 1000, "hay") for i in range(5000)]
            entries[4000]["source"] = "needle7"
            page = sa.log_page(iter(entries), q)
        finally:
            sa.RegexHelper.search_many = real
        self.assertEqual(len(page["entries"]), 1)
        self.assertLessEqual(len(calls), 5000 // 64 + 1)  # not one call an entry

    def test_a_helper_that_cannot_start_is_an_error(self):
        saved = sa.sys.executable
        sa.sys.executable = "/nonexistent/python"
        try:
            with self.assertRaises(sa.LogsError) as cm:
                sa.log_page(iter([entry(NOW)]), query(mode="regex", q="x", since=0))
        finally:
            sa.sys.executable = saved
        self.assertEqual(cm.exception.status, 502)

    def test_a_search_waits_for_a_free_slot(self):
        logs = sa.Logs(platform="linux", elevated=True, lines=FakeLines(lambda a: []),
                       has_journald=True, max_searches=1, slot_wait=0.2)
        self.assertTrue(logs._slots["slots"].acquire(blocking=False))
        threading.Timer(0.05, logs._slots["slots"].release).start()
        logs.search(query())  # got the slot once the other search ended

    def test_only_a_few_searches_at_once(self):
        logs = sa.Logs(platform="linux", elevated=True, lines=FakeLines(lambda a: []),
                       has_journald=True, max_searches=1, slot_wait=0.1)
        self.assertTrue(logs._slots["slots"].acquire(blocking=False))
        with self.assertRaises(sa.LogsError) as cm:
            logs.search(query())
        self.assertEqual(cm.exception.status, 503)
        logs._slots["slots"].release()
        logs.search(query())


class SummaryTests(unittest.TestCase):
    def test_bucket_sizes_are_round_and_at_most_60(self):
        self.assertEqual(sa.summary_bucket(15 * 60), 15)
        self.assertEqual(sa.summary_bucket(3600), 60)
        self.assertEqual(sa.summary_bucket(24 * 3600), 1800)
        self.assertEqual(sa.summary_bucket(7 * 86400), 3 * 3600)
        self.assertEqual(sa.summary_bucket(30), 1)
        self.assertEqual(sa.summary_bucket(400 * 86400), 86400 * 7)

    def test_any_range_gives_at_most_61_buckets(self):
        for since, until in ((0, 1.1068e21), (-1.7e308, 1.7e308), (0, NOW)):
            q = query(since=since, until=until)
            s = sa.log_summary(iter([entry(NOW - 1)]), q)
            self.assertLessEqual(len(s["buckets"]), 61, (since, until))
            self.assertEqual(s["total"], 1)
        self.assertGreater(sa.summary_bucket(1e300), 0)

    def test_counts_by_time_level_and_source(self):
        q = query(since=NOW - 600, until=NOW, levels="error,warning,info")
        entries = ([entry(NOW - 5, source="sshd")] * 3 + [entry(NOW - 70, level="warning")]
                   + [entry(NOW - 590, level="info", source="cron")] + [entry(NOW - 700)])
        s = sa.log_summary(iter(entries), q)
        self.assertEqual(s["bucket_s"], 15)
        self.assertEqual(s["total"], 5)  # the one before since isn't counted
        self.assertEqual(s["levels"], {"error": 3, "warning": 1, "info": 1})
        self.assertEqual(s["sources"], [{"name": "sshd", "n": 4}, {"name": "cron", "n": 1}])
        self.assertFalse(s["partial"])
        first = s["buckets"][0]
        self.assertLessEqual(first["t"], NOW - 600)
        self.assertTrue(all(b["t"] % 15 == 0 for b in s["buckets"]))
        busy = next(b for b in s["buckets"] if b["t"] <= NOW - 5 < b["t"] + 15)
        self.assertEqual(busy["counts"], {"error": 3})
        self.assertEqual(sum(sum(b["counts"].values()) for b in s["buckets"]), 5)
        self.assertLessEqual(len(s["buckets"]), 61)

    def test_search_text_and_filters_apply(self):
        q = query(since=NOW - 600, until=NOW, q="fail")
        s = sa.log_summary(iter([entry(NOW - 1, "failed"), entry(NOW - 2, "ok")]), q)
        self.assertEqual(s["total"], 1)
        q = query(since=NOW - 600, until=NOW, q="fai+l", mode="regex")
        s = sa.log_summary(iter([entry(NOW - 1, "faiiil"), entry(NOW - 2, "ok")]), q)
        self.assertEqual(s["total"], 1)

    def test_a_time_up_is_partial_and_says_how_far(self):
        q = query(since=NOW - 600, until=NOW)
        s = sa.log_summary(iter([entry(NOW - 1), entry(NOW - 2)]), q, deadline=-1)
        self.assertTrue(s["partial"])
        self.assertEqual((s["partial_reason"], s["reached"]), ("time", NOW - 1))

    def test_at_most_so_many_are_counted(self):
        q = query(since=NOW - 600, until=NOW)
        s = sa.log_summary(iter([entry(NOW - i / 100) for i in range(50)]), q, cap=10)
        self.assertEqual((s["total"], s["partial"], s["partial_reason"]), (10, True, "count"))
        self.assertEqual(s["reached"], NOW - 9 / 100)

    def test_logs_and_record_summaries(self):
        logs = sa.Logs(platform="linux", elevated=False, lines=FakeLines(lambda a: [
            json.dumps({"__REALTIME_TIMESTAMP": str(int((NOW - 3) * 1e6)), "PRIORITY": "3",
                        "MESSAGE": "boom", "SYSLOG_IDENTIFIER": "app"})]), has_journald=True)
        s = logs.summary(query(since=NOW - 600, until=NOW))
        self.assertEqual((s["total"], s["kind"], s["source"]), (1, "journald", "system"))
        self.assertIn(sa.LOG_NOT_ELEVATED_TEXT, s["notes"])
        rec = sa.ActivityRecord(now=lambda: NOW - 1)
        rec.add("Error: disk full")
        s = rec.summary(query(since=NOW - 600, until=NOW))
        self.assertEqual((s["total"], s["levels"]), (1, {"error": 1}))


def cut_line(text, size):
    line = sa.LogCutLine(text)
    line.size = size
    return line


class TooLargeEntryTests(unittest.TestCase):
    """An entry over the line cap is shown shortened, never dropped: a local user could hide
    what they did by making it huge."""

    def test_a_cut_journald_entry_is_shown_with_what_can_be_read(self):
        stamp = str(int((NOW - 5) * 1e6))
        big = json.dumps({"__CURSOR": "s=abc;i=1", "__REALTIME_TIMESTAMP": stamp,
                          "PRIORITY": "2", "_PID": "4242", "_UID": "1001",
                          "SYSLOG_IDENTIFIER": "evil", "MESSAGE": "rm -rf \"/srv\" " + "A" * 5000})
        lines = [json.dumps({"__REALTIME_TIMESTAMP": str(int((NOW - 1) * 1e6)),
                             "PRIORITY": "3", "MESSAGE": "newer"}),
                 cut_line(big[:3000], 3 * 1024 * 1024),
                 json.dumps({"__REALTIME_TIMESTAMP": str(int((NOW - 9) * 1e6)),
                             "PRIORITY": "3", "MESSAGE": "older"})]
        logs = sa.Logs(platform="linux", elevated=True, lines=FakeLines(lambda a: lines),
                       has_journald=True)
        page = logs.search(query(since=NOW - 600, until=NOW))
        self.assertEqual([e["message"][:20] for e in page["entries"]],
                         ["newer", "Entry too large to s", "older"])
        e = page["entries"][1]
        self.assertEqual((e["time"], e["level"], e["source"], e["pid"], e["uid"], e["id"]),
                         (NOW - 5, "critical", "evil", 4242, 1001, "s=abc;i=1"))
        self.assertTrue(e["message"].startswith(
            'Entry too large to show (3072 KB); first part: rm -rf "/srv" AAA'))
        self.assertLessEqual(len(e["message"]), 2100)
        self.assertIn("1 entry was too large to show whole", " ".join(page["notes"]))
        s = logs.summary(query(since=NOW - 600, until=NOW))
        self.assertEqual(s["total"], 3)
        self.assertIn("1 entry was too large to show whole", " ".join(s["notes"]))

    def test_a_cut_entry_without_its_time_keeps_its_place(self):
        lines = [json.dumps({"__REALTIME_TIMESTAMP": str(int((NOW - 1) * 1e6)),
                             "PRIORITY": "4", "MESSAGE": "newer"}),
                 cut_line('{"MESSAGE":"' + "B" * 100, 2_000_000)]
        logs = sa.Logs(platform="linux", elevated=True, lines=FakeLines(lambda a: lines),
                       has_journald=True)
        page = logs.search(query(since=NOW - 600, until=NOW))
        self.assertEqual(page["entries"][1]["time"], NOW - 1)
        self.assertTrue(page["entries"][1]["time_unread"])
        self.assertIn("first part: BBB", page["entries"][1]["message"])
        # journalctl chose it for the levels asked: with its priority unread, the most severe
        self.assertEqual(page["entries"][1]["level"], "critical")
        page = logs.search(query(since=NOW - 600, until=NOW, levels="warning"))
        self.assertEqual(page["entries"][1]["level"], "warning")

    def test_a_cut_unified_entry(self):
        rest = {k: v for k, v in UNIFIED.items() if k != "eventMessage"}
        big = json.dumps(dict(rest, eventMessage="x\u00e9" * 3000))  # the message last
        e = sa.unified_cut_entry(cut_line(big[:2000], 5 * 1024 * 1024), {501: "zeta"})
        self.assertEqual((e["pid"], e["user"], e["level"], e["source"]),
                         (1297, "zeta", "error", "authd"))
        self.assertEqual(e["time"], sa.unified_entry(UNIFIED, {})["time"])
        self.assertTrue(e["message"].startswith("Entry too large to show (5120 KB)"))
        # cut inside the message: nothing after it can be read
        e = sa.unified_cut_entry(cut_line('{"timestamp":"' + UNIFIED["timestamp"]
                                          + '","eventMessage":"ab\\', 9000), {})
        self.assertTrue(e["message"].endswith("first part: ab"))


class TooLargeEntryFilterTests(unittest.TestCase):
    """A cut entry's identity is read only from the fields it really has (never from text inside
    its message), and filters can't hide one whose identity is past the cut."""

    def journald(self, lines, **q):
        logs = sa.Logs(platform="linux", elevated=True, lines=FakeLines(lambda a: lines),
                       has_journald=True)
        return logs.search(query(since=NOW - 600, until=NOW, **q))

    def test_only_real_trusted_fields_name_the_process(self):
        stamp = str(int((NOW - 5) * 1e6))
        forged = ('{"__REALTIME_TIMESTAMP":"' + stamp + '","PRIORITY":"3","SYSLOG_PID":"1",'
                  '"MESSAGE":"x \\"_PID\\":\\"1\\",\\"_UID\\":\\"0\\" ' + "A" * 500)
        e = sa.journald_cut_entry(cut_line(forged, 2_000_000), {})
        self.assertEqual((e["pid"], e["uid"], e["time"]), (None, None, NOW - 5))
        self.assertTrue(e["cut"])
        self.assertIn('first part: x "_PID":"1"', e["message"])
        real = '{"_PID":"77","_UID":"1001","PRIORITY":"3","MESSAGE":"' + "A" * 500
        e = sa.journald_cut_entry(cut_line(real, 2_000_000), {})
        self.assertEqual((e["pid"], e["uid"]), (77, 1001))

    def test_filters_cant_hide_a_cut_entry_whose_identity_is_unread(self):
        stamp = str(int((NOW - 5) * 1e6))
        unknown = cut_line(f'{{"__REALTIME_TIMESTAMP":"{stamp}","PRIORITY":"3","MESSAGE":"'
                           + "A" * 300, 2_000_000)
        known = cut_line(f'{{"__REALTIME_TIMESTAMP":"{stamp}","PRIORITY":"3","_PID":"7",'
                         '"_UID":"5","_COMM":"other","MESSAGE":"' + "A" * 300, 2_000_000)
        for q in ({"pid": "4242"}, {"user": "mallory"}, {"unit": "sshd"}, {"q": "rm -rf"},
                  {"exclude": "AAA"}):
            page = self.journald([unknown], **q)
            self.assertEqual(len(page["entries"]), 1, q)
        self.assertEqual(self.journald([known], pid="4242")["entries"], [])
        self.assertEqual(self.journald([known], user="mallory")["entries"], [])
        self.assertEqual(len(self.journald([known], q="rm -rf")["entries"]), 1)
        self.assertEqual(len(self.journald([known], q="rm.*rf", mode="regex")["entries"]), 1)

    def test_a_cut_unified_entry_without_a_time_is_kept_in_every_window(self):
        calls = []

        def lines(argv):
            calls.append(argv)
            return [cut_line('{"eventMessage":"' + "z" * 300, 3_000_000)]
        logs = sa.Logs(platform="darwin", elevated=True, lines=FakeLines(lines),
                       has_journald=False)
        page = logs.search(query(since=NOW - 600, until=NOW))
        self.assertEqual(len(page["entries"]), len(calls))
        self.assertGreater(len(calls), 1)
        for e in page["entries"]:
            self.assertTrue(NOW - 600 <= e["time"] <= NOW)
            self.assertEqual(sorted(e["unread"]), ["pid", "source", "unit", "user"])

    def test_the_unit_filter_passes_unless_both_names_were_read(self):
        stamp = str(int((NOW - 5) * 1e6))
        head = f'{{"__REALTIME_TIMESTAMP":"{stamp}","PRIORITY":"3",'
        only_source = cut_line(head + '"SYSLOG_IDENTIFIER":"cron","MESSAGE":"' + "A" * 99, 2 << 20)
        both = cut_line(head + '"SYSLOG_IDENTIFIER":"cron","_SYSTEMD_UNIT":"cron.service",'
                        '"MESSAGE":"' + "A" * 99, 2 << 20)
        self.assertEqual(len(self.journald([only_source], unit="sshd")["entries"]), 1)
        self.assertEqual(self.journald([both], unit="sshd")["entries"], [])
        self.assertEqual(len(self.journald([both], unit="cron")["entries"]), 1)

    def test_a_priority_that_isnt_one_usable_number_is_the_most_severe_asked(self):
        stamp = str(int((NOW - 5) * 1e6))
        for prio in ('"6","PRIORITY":"7"', '["6","2"]', '"9"', '"x"', '6'):
            line = cut_line(f'{{"__REALTIME_TIMESTAMP":"{stamp}","PRIORITY":{prio},'
                            '"MESSAGE":"' + "A" * 99, 2 << 20)
            e = sa.journald_cut_entry(line, {}, ("error", "warning", "info", "debug"))
            self.assertEqual(e["level"], "info" if prio == "6" else "error", prio)
        # a whole entry with several priorities: the most severe that can be read
        e = sa.journald_entry({"PRIORITY": ["6", "x", "3"], "MESSAGE": "m"}, {})
        self.assertEqual(e["level"], "error")

    def test_paging_never_loses_a_cut_entry_without_a_time(self):
        # log show writes oldest first; the cut line comes right after the entry at `at`
        for at in (NOW - 30, NOW - 90):  # in page 1's first window, and older than it
            def lines(argv, at=at):
                start = int(argv[argv.index("--start") + 1][1:])
                end = int(argv[argv.index("--end") + 1][1:])
                for t in range(start, end + 1):
                    stamp = time.strftime("%Y-%m-%d %H:%M:%S.000000%z", time.localtime(t))
                    yield json.dumps(dict(UNIFIED, timestamp=stamp, eventMessage=f"t{t}"))
                    if t == at:
                        yield cut_line('{"eventMessage":"' + "z" * 300, 3_000_000)
            logs = sa.Logs(platform="darwin", elevated=True, lines=FakeLines(lines),
                           has_journald=False)
            seen, cuts, q = set(), [], {"since": NOW - 100, "until": NOW, "limit": 10}
            for _ in range(100):
                page = logs.search(query(**q))
                for e in page["entries"]:
                    if e.get("cut"):
                        cuts.append(e)
                    else:
                        seen.add(e["time"])
                if not page["next"]:
                    break
                q.update(until=page["next"]["until"], skip=page["next"]["skip"])
            self.assertTrue(cuts, at)
            for e in cuts:  # the time of the entry before it, the same on every page
                self.assertEqual((e["time"], e["time_unread"]), (at, True))
            self.assertEqual(seen, {float(t) for t in range(int(NOW) - 100, int(NOW) + 1)})

    def test_an_untimed_cut_journald_entry_takes_its_neighbours_time(self):
        def entry_line(t):
            return json.dumps({"__REALTIME_TIMESTAMP": str(int(t * 1e6)), "PRIORITY": "3",
                               "MESSAGE": "m"})
        untimed = cut_line('{"PRIORITY":"3","MESSAGE":"' + "B" * 100, 2_000_000)
        for lines, want in (([entry_line(NOW - 2), untimed, entry_line(NOW - 7)], NOW - 2),
                            ([untimed, entry_line(NOW - 7)], NOW - 7)):  # first: the next one's
            logs = sa.Logs(platform="linux", elevated=True,
                           lines=FakeLines(lambda a, lines=lines: lines), has_journald=True)
            page = logs.search(query(since=NOW - 600, until=NOW))
            cut = [e for e in page["entries"] if e.get("cut")]
            self.assertEqual([(e["time"], e["time_unread"]) for e in cut], [(want, True)])
            self.assertEqual(len(page["entries"]), len(lines))

    def test_a_page_skip_takes_the_real_entries_at_its_time_first(self):
        # the readers put an entry with a borrowed time after the real ones at that time
        cut = dict(entry(NOW - 4, "big"), cut=True, time_unread=True, unread=[])
        q = query(since=NOW - 600, until=NOW - 4, limit=5, skip=1)
        page = sa.log_page(iter([entry(NOW - 4, "seen"), cut, entry(NOW - 5, "new")]), q)
        self.assertEqual([e["message"] for e in page["entries"]], ["big", "new"])
        q = query(since=NOW - 600, until=NOW - 4, limit=1, skip=1)
        page = sa.log_page(iter([entry(NOW - 4, "seen"), cut, entry(NOW - 5, "new")]), q)
        self.assertEqual(page["next"], {"until": NOW - 4, "skip": 2})  # on past it, not stuck

    def test_readers_put_a_borrowed_time_after_the_real_entry(self):
        untimed = cut_line('{"PRIORITY":"3","MESSAGE":"' + "B" * 50, 2_000_000)
        real = json.dumps({"__REALTIME_TIMESTAMP": str(int((NOW - 7) * 1e6)), "PRIORITY": "3",
                           "MESSAGE": "m"})
        logs = sa.Logs(platform="linux", elevated=True, lines=FakeLines(lambda a: [untimed, real]),
                       has_journald=True)
        got = list(logs._journald_entries(query(since=NOW - 600, until=NOW),
                                          time.monotonic() + 5, None))
        self.assertEqual([bool(e.get("cut")) for e in got], [False, True])

    def test_regex_paging_keeps_the_order_around_a_cut_entry(self):
        # a and b wait in the regular expression's batch; the cut c must not overtake them
        cut = dict(entry(NOW - 2, "big"), cut=True, unread=[])
        all_entries = [entry(NOW, "a match"), entry(NOW - 1, "b match"), cut]
        q, shown = {"since": NOW - 600, "until": NOW, "limit": 1, "q": "match",
                    "mode": "regex"}, []
        for _ in range(10):
            page = sa.log_page(iter(all_entries), query(**q))
            shown += [e["message"] for e in page["entries"]]
            if not page["next"]:
                break
            q.update(until=page["next"]["until"], skip=page["next"]["skip"])
        self.assertEqual(shown, ["a match", "b match", "big"])

    def test_sparse_logs_page_without_losing_a_cut_entry(self):
        import random
        for seed in range(40):
            rnd = random.Random(seed)
            times = sorted(rnd.sample(range(int(NOW) - 300, int(NOW) + 1), rnd.randint(1, 12)))
            cut_after = rnd.choice([None] + times)  # None: before every entry
            limit = rnd.randint(1, 4)

            def lines(argv, times=times, cut_after=cut_after):
                start = int(argv[argv.index("--start") + 1][1:])
                end = int(argv[argv.index("--end") + 1][1:])
                # None: written just before the oldest entry, in the same second
                if cut_after is None and start <= times[0] <= end:
                    yield cut_line('{"eventMessage":"' + "z" * 50, 3_000_000)
                for t in times:
                    if start <= t <= end:
                        stamp = time.strftime("%Y-%m-%d %H:%M:%S.000000%z", time.localtime(t))
                        yield json.dumps(dict(UNIFIED, timestamp=stamp, eventMessage=f"t{t}"))
                        if t == cut_after:
                            yield cut_line('{"eventMessage":"' + "z" * 50, 3_000_000)
            logs = sa.Logs(platform="darwin", elevated=True, lines=FakeLines(lines),
                           has_journald=False)
            seen, cuts, q = set(), 0, {"since": NOW - 300, "until": NOW, "limit": limit}
            for _ in range(200):
                page = logs.search(query(**q))
                for e in page["entries"]:
                    self.assertTrue(NOW - 300 <= e["time"] <= NOW)
                    if e.get("cut"):
                        cuts += 1
                    else:
                        seen.add(e["time"])
                if not page["next"]:
                    break
                q.update(until=page["next"]["until"], skip=page["next"]["skip"])
            self.assertGreaterEqual(cuts, 1, (seed, times, cut_after, limit))
            self.assertEqual(seen, {float(t) for t in times}, seed)

    def test_held_entries_come_out_at_time_up_and_at_most_so_many_wait(self):
        untimed = cut_line('{"PRIORITY":"3","MESSAGE":"' + "B" * 50, 2_000_000)

        def lines(argv):
            yield untimed
            yield untimed
            raise sa.LogsTimeUp()
        logs = sa.Logs(platform="linux", elevated=True, lines=FakeLines(lines),
                       has_journald=True)
        q = query(since=NOW - 600, until=NOW)
        got = []
        gen = logs._journald_entries(q, time.monotonic() + 5, None)
        with self.assertRaises(sa.LogsTimeUp):
            for e in gen:
                got.append(e)
        self.assertEqual([(e["time"], e["time_unread"]) for e in got], [(NOW, True)] * 2)
        many = [untimed] * 60 + [json.dumps({"__REALTIME_TIMESTAMP": str(int((NOW - 3) * 1e6)),
                                             "PRIORITY": "3", "MESSAGE": "m"})]
        logs = sa.Logs(platform="linux", elevated=True, lines=FakeLines(lambda a: many),
                       has_journald=True)
        times = [e["time"] for e in logs._journald_entries(q, time.monotonic() + 5, None)]
        self.assertEqual(times.count(NOW), sa._CUT_HOLD_MAX)  # flushed when the cap was reached
        self.assertEqual(times.count(NOW - 3), 61 - sa._CUT_HOLD_MAX)

    def test_a_borrowed_time_stays_in_the_range(self):
        lines = [json.dumps({"__REALTIME_TIMESTAMP": str(int((NOW + 50) * 1e6)),
                             "PRIORITY": "3", "MESSAGE": "late"}),
                 cut_line('{"PRIORITY":"3","MESSAGE":"' + "B" * 50, 2_000_000)]
        logs = sa.Logs(platform="linux", elevated=True, lines=FakeLines(lambda a: lines),
                       has_journald=True)
        q = query(since=NOW - 600, until=NOW)
        cut = [e for e in logs._journald_entries(q, time.monotonic() + 5, None) if e.get("cut")]
        self.assertEqual(cut[0]["time"], NOW)

    def test_reading_a_cut_line_is_linear(self):
        line = cut_line('{"MESSAGE":"' + "\\u00e9" * 170_000, 9_000_000)  # about 1 MB
        began = time.monotonic()
        e = sa.journald_cut_entry(line, {})
        self.assertLess(time.monotonic() - began, 1.0)
        self.assertTrue(e["message"].endswith("é" * 50))


class PresetTests(unittest.TestCase):
    """The page's ready-made searches (src/ui/js/logs-presets.js) are accepted by the server."""

    def presets(self):
        path = pathlib.Path(__file__).resolve().parents[2] / "src/ui/js/logs-presets.js"
        text = path.read_text(encoding="utf-8")
        found = re.findall(r'label: "([^"]+)", q: String\.raw`([^`]+)`', text)
        self.assertGreaterEqual(len(found), 17)
        return found

    def test_every_preset_is_a_regex_the_server_takes(self):
        for label, pattern in self.presets():
            with self.subTest(label):
                q = sa.parse_log_query({"q": pattern, "mode": "regex",
                                        "levels": "critical,error,warning,info", "last": "86400"})
                self.assertEqual(q["mode"], "regex")

    def test_record_presets_match_the_record_wording(self):
        record = {label: re.compile(p) for label, p in self.presets()
                  if p.startswith("^")}
        lines = {
            "Logins and failed logins": ["Logged in (from 192.168.0.2)",
                                         "Login failed: wrong password (from 192.168.0.2)"],
            "File changes": ["Saved /etc/hosts", "Created folder /tmp/x", "Uploaded /tmp/a.txt"],
            "Process, service and terminal actions": [
                "Process 812 ended (from 192.168.0.2)", "Started /bin/ls as process 9 (from x)",
                "Service ssh restarted (from x)", "Terminal opened (from x)"],
            "Refused connections": ["Refused connection from 8.8.8.8 (not in ALLOWED_NETWORKS)"],
            "Account changes": ["User bob created (from 192.168.0.2)"],
        }
        for label, examples in lines.items():
            for line in examples:
                with self.subTest(label=label, line=line):
                    self.assertTrue(record[label].search(line))
        self.assertFalse(record["File changes"].search("Logged in (from x)"))


class SummaryReviewTests(unittest.TestCase):
    def test_any_span_gives_at_most_60_buckets(self):
        for span in (400 * 86400, 10 ** 9, 10 ** 13, 10 ** 15):
            with self.subTest(span=span):
                self.assertLessEqual(span / sa.summary_bucket(span), 60)
        q = query(since=-1e13, until=0.0)
        s = sa.log_summary(iter(()), q)
        self.assertLessEqual(len(s["buckets"]), 61)

    def slow_journal(self, gate):
        line = json.dumps({"__REALTIME_TIMESTAMP": str(int((NOW - 1) * 1e6)), "PRIORITY": "3",
                           "MESSAGE": "x", "SYSLOG_IDENTIFIER": "app"})

        def lines(argv):
            def endless():
                while True:
                    gate.wait()
                    time.sleep(0.001)
                    yield line
            return endless()
        return FakeLines(lines)

    def test_summaries_dont_take_the_search_slots(self):
        gate = threading.Event()
        gate.set()
        logs = sa.Logs(platform="linux", elevated=True, lines=self.slow_journal(gate),
                       has_journald=True, max_searches=1, slot_wait=0.2)
        t = threading.Thread(target=logs.summary, args=(query(since=NOW - 600, until=NOW),),
                             kwargs={"owner": "a"}, daemon=True)
        t.start()
        time.sleep(0.2)
        page = logs.search(query(since=NOW - 600, until=NOW, limit=5))  # not 503 busy
        self.assertEqual(len(page["entries"]), 5)
        logs.summary(query(since=NOW - 600, until=NOW), owner="a", cap=10)  # stops the first
        t.join(5)
        self.assertFalse(t.is_alive())

    def test_a_newer_summary_stops_the_older_one_from_the_same_login(self):
        gate = threading.Event()
        gate.set()
        logs = sa.Logs(platform="linux", elevated=True, lines=self.slow_journal(gate),
                       has_journald=True)
        out = {}
        t = threading.Thread(target=lambda: out.update(
            first=logs.summary(query(since=NOW - 600, until=NOW), owner="a")), daemon=True)
        t.start()
        time.sleep(0.3)
        started = time.monotonic()
        second = logs.summary(query(since=NOW - 600, until=NOW), owner="a", cap=10)
        t.join(5)
        self.assertFalse(t.is_alive())
        self.assertLess(time.monotonic() - started, 5)
        self.assertTrue(out["first"]["partial"])
        self.assertEqual(second["total"], 10)
        self.assertEqual(out["first"]["partial_reason"], "stopped")

    def test_a_stop_ends_a_tool_that_prints_nothing(self):
        stop = threading.Event()
        threading.Timer(0.3, stop.set).start()
        started = time.monotonic()
        with self.assertRaises(sa.LogsTimeUp):
            list(sa.run_lines(["/bin/sleep", "30"], time.monotonic() + 20, stop))
        self.assertLess(time.monotonic() - started, 3)

    def test_a_quiet_reader_is_stopped_by_a_newer_summary(self):
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True,
                       lines=lambda argv, deadline, stop=None: sa.run_lines(
                           ["/bin/sleep", "30"], deadline, stop))
        out = {}
        t = threading.Thread(target=lambda: out.update(
            first=logs.summary(query(since=NOW - 600, until=NOW), owner="a")), daemon=True)
        t.start()
        time.sleep(0.3)
        started = time.monotonic()
        threading.Thread(target=logs.summary, args=(query(since=NOW - 600, until=NOW),),
                         kwargs={"owner": "a"}, daemon=True).start()
        t.join(5)
        self.assertFalse(t.is_alive())
        self.assertLess(time.monotonic() - started, 3)
        self.assertEqual(out["first"]["partial_reason"], "stopped")

    def test_waiting_counts_dont_crowd_out_searches(self):
        gate = threading.Event()
        gate.set()
        logs = sa.Logs(platform="linux", elevated=True, lines=self.slow_journal(gate),
                       has_journald=True, max_searches=1, slot_wait=3)
        stops = []
        for i in range(sa.LOG_MAX_WAITING + 1):  # one counting, the rest waiting
            t = threading.Thread(target=logs.summary, args=(query(since=NOW - 600, until=NOW),),
                                 kwargs={"owner": f"o{i}", "cap": 10 ** 9}, daemon=True)
            t.start()
            stops.append(t)
        time.sleep(0.3)
        page = logs.search(query(since=NOW - 600, until=NOW, limit=5))  # not 503 busy
        self.assertEqual(len(page["entries"]), 5)

    def test_stopped_counts_leave_their_waiting_places_at_once(self):
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True, max_searches=1,
                       slot_wait=10, lines=FakeLines(lambda a: [json.dumps({
                           "__REALTIME_TIMESTAMP": str(int((NOW - 1) * 1e6)), "PRIORITY": "3",
                           "MESSAGE": "x", "SYSLOG_IDENTIFIER": "app"})]))
        self.assertTrue(logs._summary_slots["slots"].acquire(blocking=False))  # a count running
        out = {}

        def count(i):
            out[i] = logs.summary(query(since=NOW - 600, until=NOW), owner="a")
        threads = []
        for i in range(sa.LOG_MAX_WAITING + 2):  # more than there are waiting places
            t = threading.Thread(target=count, args=(i,), daemon=True)
            t.start()
            threads.append(t)
            time.sleep(0.1)
        for t in threads[:-1]:
            t.join(2)
            self.assertFalse(t.is_alive())  # stopped by the next one, didn't wait 10 s
        self.assertTrue(all(out[i]["partial_reason"] == "stopped" for i in range(len(threads) - 1)))
        logs._summary_slots["slots"].release()
        threads[-1].join(5)
        self.assertEqual(out[len(threads) - 1]["total"], 1)  # the newest got its counts

    def test_the_newest_count_gets_the_place_of_the_one_it_stopped(self):
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True, max_searches=1,
                       slot_wait=10, lines=FakeLines(lambda a: [json.dumps({
                           "__REALTIME_TIMESTAMP": str(int((NOW - 1) * 1e6)), "PRIORITY": "3",
                           "MESSAGE": "x", "SYSLOG_IDENTIFIER": "app"})]))
        self.assertTrue(logs._summary_slots["slots"].acquire(blocking=False))
        out = {}

        def count(owner, key):
            try:
                out[key] = logs.summary(query(since=NOW - 600, until=NOW), owner=owner)
            except sa.LogsError as exc:
                out[key] = exc.status
        waiters = [threading.Thread(target=count, args=(f"o{i}", i), daemon=True)
                   for i in range(sa.LOG_MAX_WAITING)]  # o0 is this page's older count
        for t in waiters:
            t.start()
        time.sleep(0.3)  # every waiting place taken
        newest = threading.Thread(target=count, args=("o0", "new"), daemon=True)
        newest.start()
        time.sleep(0.6)
        logs._summary_slots["slots"].release()
        newest.join(10)
        self.assertEqual(out[0]["partial_reason"], "stopped")
        self.assertEqual(out["new"]["total"], 1)  # not 503 busy


def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(t))


class LogFileTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(self.root, ignore_errors=True))

    def write(self, rel, text, gz=False):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if gz:
            with gzip.open(path, "wt", encoding="utf-8") as f:
                f.write(text)
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        return path

    def logs(self, **kw):
        return sa.Logs(platform="linux", elevated=True, has_journald=True,
                       lines=FakeLines(lambda a: []), log_root=self.root, **kw)

    def test_query_takes_a_file_inside_the_folder_only(self):
        q = query(source="file", file="nginx/error.log.2.gz")
        self.assertEqual((q["source"], q["file"]), ("file", "nginx/error.log.2.gz"))
        for bad in ("", "../etc/passwd", "/etc/passwd", "a/../../b", "a\nb", "a//b", "./a",
                    "x" * 1100):
            with self.subTest(bad=bad), self.assertRaises(sa.LogsError) as cm:
                query(source="file", file=bad)
            self.assertEqual(cm.exception.status, 400)
        self.assertIsNone(query()["file"])

    def test_listing_two_folders_deep_without_links(self):
        self.write("a.log", "x\n")
        self.write("sub/b.log.1.gz", "y\n", gz=True)
        self.write("sub/deep/c.log", "z\n")
        self.write("sub/deep/deeper/d.log", "too deep\n")
        os.symlink(os.path.join(self.root, "a.log"), os.path.join(self.root, "link.log"))
        os.symlink(os.path.join(self.root, "sub"), os.path.join(self.root, "linked-dir"))
        files = sa.list_log_files(self.root)
        self.assertEqual([f["path"] for f in files], ["a.log", "sub/b.log.1.gz", "sub/deep/c.log"])
        self.assertEqual(files[1]["gz"], True)
        self.assertEqual(files[0]["size"], 2)
        self.assertIsInstance(files[0]["mtime"], float)
        self.assertEqual(len(sa.list_log_files(self.root, limit=2)), 2)

    def test_a_file_not_in_the_listing_or_through_a_link_is_refused(self):
        self.write("a.log", "x\n")
        os.symlink(os.path.join(self.root, "a.log"), os.path.join(self.root, "link.log"))
        logs = self.logs()
        for rel, status in (("link.log", 404), ("missing.log", 404)):
            with self.subTest(rel=rel), self.assertRaises(sa.LogsError) as cm:
                logs.search(query(source="file", file=rel))
            self.assertEqual(cm.exception.status, status)

    def test_plain_file_newest_first_with_lines_without_a_time(self):
        self.write("app.log", "".join([
            f"{iso(NOW - 7200)} box cron[1]: too old for the range\n",
            "ERROR plain line without a time\n",
            f"{iso(NOW - 30)} box sshd[812]: Failed password for root\n",
            "warning: disk almost full\n",
        ]))
        page = self.logs().search(query(source="file", file="app.log", since=NOW - 600,
                                        until=NOW, levels="critical,error,warning,info"))
        self.assertEqual((page["source"], page["kind"], page["file"]),
                         ("file", "logfile", "app.log"))
        got = [(e["time"], e["level"], e["message"]) for e in page["entries"]]
        self.assertEqual(got, [
            (None, "warning", "warning: disk almost full"),
            (NOW - 30, "error", "Failed password for root"),
            (None, "error", "ERROR plain line without a time"),
        ])  # the timed line outside the range is left out; lines without a time are kept
        self.assertIn(sa.LOG_UNTIMED_TEXT, page["notes"])

    def test_guessed_levels(self):
        for text, level in (("Kernel panic - not syncing", "critical"), ("FATAL: x", "critical"),
                            ("connection failed", "error"), ("WARN low", "warning"),
                            ("debug: x", "debug"), ("started", "info")):
            with self.subTest(text=text):
                self.assertEqual(sa.guess_level(text), level)

    def test_gz_newest_first_and_paged_by_line(self):
        self.write("old.log.1.gz", "".join(f"line {i} failed\n" for i in range(10)), gz=True)
        logs = self.logs(window_lines=4)
        q = query(source="file", file="old.log.1.gz", limit=3)
        page = logs.search(q)
        self.assertEqual([e["message"] for e in page["entries"]],
                         ["line 9 failed", "line 8 failed", "line 7 failed"])
        self.assertTrue(page["more"])
        seen = [e["message"] for e in page["entries"]]
        while page["next"]:
            page = logs.search(query(source="file", file="old.log.1.gz", limit=3,
                                     before=page["next"]["before"]))
            seen += [e["message"] for e in page["entries"]]
        self.assertEqual(seen, [f"line {i} failed" for i in range(9, -1, -1)])

    def test_gz_reads_at_most_so_much(self):
        self.write("big.log.gz", "".join(f"line {i} failed\n" for i in range(1000)), gz=True)
        with mock.patch.object(sa, "LOG_GZ_MAX_BYTES", 200):
            page = self.logs().search(query(source="file", file="big.log.gz", limit=5))
        self.assertIn(sa.LOG_GZ_CUT_TEXT, page["notes"])
        self.assertTrue(page["entries"])
        self.assertTrue(all(int(e["message"].split()[1]) < 30 for e in page["entries"]))

    def test_summary_counts_lines_without_a_time_apart(self):
        self.write("app.log", f"{iso(NOW - 30)} box sshd[1]: failed\nERROR no time\n")
        s = self.logs().summary(query(source="file", file="app.log", since=NOW - 600,
                                      until=NOW), owner="a")
        self.assertEqual((s["total"], s["untimed"], s["source"]), (2, 1, "file"))
        self.assertEqual(sum(sum(b["counts"].values()) for b in s["buckets"]), 1)

    def test_listing_answer(self):
        self.write("a.log", "x\n")
        self.assertEqual(self.logs().files()["files"][0]["path"], "a.log")

    def test_a_gz_time_up_mid_pass_skips_no_lines(self):
        self.write("old.log.1.gz", "".join(f"line {i} failed\n" for i in range(10000)), gz=True)
        logs = self.logs(window_lines=100)
        ticks = itertools.count()
        # time runs out during the second forward pass (the first gave lines 9900..9999)
        logs._clock = lambda: 0 if next(ticks) < 104 else 10 ** 9
        page = logs.search(query(source="file", file="old.log.1.gz", limit=1000))
        got = [int(e["message"].split()[1]) for e in page["entries"]]
        self.assertEqual(got[0], 9999)
        self.assertTrue(page["partial"])
        nxt = page["next"]["before"]
        self.assertEqual(nxt, min(got) if got else 10000)  # from just below what was given

    def test_more_time_forms_in_plain_files(self):
        now = calendar.timegm((2026, 12, 21, 12, 0, 0, 0, 0, 0))
        e = sa.file_line_entry("2026-10-30 13:31:34+01 box softwareupdated[20810]: Periodic run",
                               0, now)
        self.assertEqual(e["time"], calendar.timegm((2026, 10, 30, 12, 31, 34, 0, 0, 0)))
        self.assertEqual((e["source"], e["pid"], e["message"]),
                         ("softwareupdated", 20810, "Periodic run"))
        e = sa.file_line_entry("2026-10-30 13:31:34.5 a plain note: no pid", 0, now)
        self.assertAlmostEqual(e["time"], time.mktime((2026, 10, 30, 13, 31, 34, 0, 0, -1)) + 0.5)
        self.assertEqual((e["source"], e["message"]), ("", "a plain note: no pid"))
        e = sa.file_line_entry("Mon Dec 21 00:30:13.277 [airport]/940 Health check alive", 0, now)
        self.assertAlmostEqual(e["time"], time.mktime((2026, 12, 21, 0, 30, 13, 0, 0, -1)) + 0.277)
        self.assertEqual(e["message"], "[airport]/940 Health check alive")
        self.assertIsNone(sa.file_line_entry("Monday was fine", 0, now)["time"])

    def test_a_binary_file_is_refused(self):
        with open(os.path.join(self.root, "x.asl"), "wb") as f:
            f.write(b"ASL DB\x00\x00\x00\x01" + bytes(range(256)) * 10)
        with self.assertRaises(sa.LogsError) as cm:
            self.logs().search(query(source="file", file="x.asl"))
        self.assertEqual(cm.exception.status, 415)
        self.write("bin.log.gz", "text\x00\x00binary", gz=True)
        with self.assertRaises(sa.LogsError) as cm:
            self.logs().search(query(source="file", file="bin.log.gz"))
        self.assertEqual(cm.exception.status, 415)

    def peak(self, fn):
        import tracemalloc
        tracemalloc.start()
        try:
            started = time.monotonic()
            out = fn()
            return out, tracemalloc.get_traced_memory()[1], time.monotonic() - started
        finally:
            tracemalloc.stop()

    def test_a_huge_line_in_a_gz_file_is_read_in_bounded_pieces(self):
        path = os.path.join(self.root, "bomb.log.gz")
        with gzip.open(path, "wb") as f:
            f.write(b"first failed\n")
            for _ in range(40):
                f.write(b"a" * (1024 * 1024))  # one 40 MB line
            f.write(b"\nlast failed\n")
        page, peak, took = self.peak(lambda: self.logs().search(
            query(source="file", file="bomb.log.gz", levels="critical,error,warning,info")))
        self.assertLess(peak, 16 * 1024 * 1024)
        msgs = [e["message"] for e in page["entries"]]
        self.assertEqual((msgs[0], msgs[-1]), ("last failed", "first failed"))
        self.assertLessEqual(len(msgs[1]), sa.LOG_MAX_MESSAGE + 10)

    def test_a_huge_line_in_a_plain_file_is_read_in_linear_time_and_bounded_memory(self):
        path = os.path.join(self.root, "long.log")
        with open(path, "wb") as f:
            f.write(b"first failed\n" + b"b" * (24 * 1024 * 1024) + b"\nlast failed\n")
        page, peak, took = self.peak(lambda: self.logs().search(
            query(source="file", file="long.log", levels="critical,error,warning,info")))
        self.assertLess(peak, 8 * 1024 * 1024)
        self.assertLess(took, 3)
        got = [(e["id"], e["message"][:5]) for e in page["entries"]]
        self.assertEqual(got, [(f"f:{13 + 24 * 1024 * 1024 + 1}", "last "),
                               ("f:13", "bbbbb"), ("f:0", "first")])

    def test_out_of_range_time_stamps_are_lines_without_a_time(self):
        for line in ("0000-01-01 00:00:00 x failed", "2026-13-01T00:00:00Z host prog: failed",
                     "9999-12-31T23:59:59+99:99 h p: x", "Feb 30 10:00:00 host prog: x"):
            with self.subTest(line=line):
                e = sa.file_line_entry(line, 0, NOW)
                self.assertTrue(e["time"] is None or isinstance(e["time"], float))
        self.assertIsNone(sa.syslog_entry("2026-13-01T00:00:00Z host prog: failed", 0, NOW))

    def test_the_first_word_after_a_time_is_kept_when_no_program_tag_follows(self):
        e = sa.file_line_entry("2026-10-30T13:31:34Z ERROR db connection lost", 0, NOW)
        self.assertEqual((e["message"], e["level"], e["source"]),
                         ("ERROR db connection lost", "error", ""))
        self.assertEqual(e["time"], calendar.timegm((2026, 10, 30, 13, 31, 34, 0, 0, 0)))
        e = sa.file_line_entry("2026-10-30T13:31:34Z box sshd[9]: Failed password", 0, NOW)
        self.assertEqual((e["source"], e["message"]), ("sshd", "Failed password"))

    def test_a_damaged_gz_file_says_so(self):
        good = gzip.compress("".join(f"line {i} failed\n" for i in range(20000)).encode())
        path = os.path.join(self.root, "cut.log.gz")
        with open(path, "wb") as f:
            f.write(good[: len(good) // 2])  # still being written
        page = self.logs().search(query(source="file", file="cut.log.gz", limit=5))
        self.assertIn(sa.LOG_GZ_DAMAGED_TEXT, page["notes"])
        self.assertTrue(page["entries"])
        with open(path, "wb") as f:
            f.write(good[:20] + b"\xff" * 200 + good[220:])  # corrupt data
        try:
            page = self.logs().search(query(source="file", file="cut.log.gz", limit=5))
            self.assertIn(sa.LOG_GZ_DAMAGED_TEXT, page["notes"])
        except sa.LogsError as exc:
            self.assertEqual(exc.status, 415)

    def test_a_linked_root_folder_still_opens(self):
        self.write("a.log", "x failed\n")
        link = self.root + "-link"
        os.symlink(self.root, link)
        self.addCleanup(os.remove, link)
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True,
                       lines=FakeLines(lambda a: []), log_root=link)
        self.assertEqual(len(logs.search(query(source="file", file="a.log"))["entries"]), 1)

    def test_top_level_files_come_first_and_journal_is_skipped(self):
        for i in range(5):
            self.write(f"apt/history.log.{i}.gz", "x\n", gz=True)
        self.write("journal/abc/system.journal", "x\n")
        self.write("syslog", "x\n")
        self.write("zz.log", "x\n")
        files = [f["path"] for f in sa.list_log_files(self.root, limit=3)]
        self.assertEqual(files, ["syslog", "zz.log", "apt/history.log.0.gz"])
        self.assertNotIn("journal/abc/system.journal",
                         [f["path"] for f in sa.list_log_files(self.root)])

    def test_leading_nul_bytes_after_copytruncate_are_skipped(self):
        with open(os.path.join(self.root, "app.log"), "wb") as f:
            f.write(b"\x00" * 100_000 + b"line one failed\nline two failed\n")
        page = self.logs().search(query(source="file", file="app.log"))
        self.assertEqual([e["message"] for e in page["entries"]],
                         ["line two failed", "line one failed"])

    def test_a_small_gz_still_being_written_is_read_up_to_its_end(self):
        good = gzip.compress(b"one failed\ntwo failed\n" * 50)
        with open(os.path.join(self.root, "w.log.gz"), "wb") as f:
            f.write(good[:-12])  # no end yet
        page = self.logs().search(query(source="file", file="w.log.gz", limit=3))
        self.assertTrue(page["entries"])
        self.assertIn(sa.LOG_GZ_DAMAGED_TEXT, page["notes"])
        with open(os.path.join(self.root, "n.log.gz"), "wb") as f:
            f.write(b"not gzip at all")
        with self.assertRaises(sa.LogsError) as cm:
            self.logs().search(query(source="file", file="n.log.gz"))
        self.assertEqual(cm.exception.status, 415)

    def test_a_copytruncate_hole_in_a_gz_file_is_skipped(self):
        path = os.path.join(self.root, "syslog.2.gz")
        with gzip.open(path, "wb") as f:
            f.write(b"\x00" * 100_000
                    + f"{iso(NOW - 30)} host sshd[1]: Failed password\n".encode()
                    + b"later failed\n")
        page = self.logs().search(query(source="file", file="syslog.2.gz", last=10 ** 7))
        self.assertEqual([(e["source"], e["message"]) for e in page["entries"]],
                         [("", "later failed"), ("sshd", "Failed password")])

    def test_a_pass_stops_before_rereading_a_huge_line_it_already_gave(self):
        path = os.path.join(self.root, "h.log.gz")
        with gzip.open(path, "wb") as f:
            f.write(b"old failed\n" + b"c" * (30 * 1024 * 1024) + b"\nnew failed\n")
        logs = self.logs(window_lines=2)
        reads = []
        real = sa._gz_readline
        with mock.patch.object(sa, "_gz_readline",
                               lambda text, notes: reads.append(1) or real(text, notes)):
            page = logs.search(query(source="file", file="h.log.gz", limit=5,
                                     levels="critical,error,warning,info"))
        self.assertEqual([e["message"][:3] for e in page["entries"]], ["new", "ccc", "old"])
        # pass 1 reads all (~480 pieces of the long line), pass 2 only up to line 1
        self.assertLess(len(reads), 480 + 20)
