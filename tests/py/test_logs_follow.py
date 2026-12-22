"""Logs follow: new entries as they come, from a tool's stream, a file or SimpleAdmin's record."""
import atexit
import json
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

from tests.helpers import load_built_python

sa = load_built_python()


def query(**kw):
    return sa.parse_log_query({k: str(v) for k, v in kw.items()})


def journal(message, priority=3, pid=7, ident="sshd"):
    return json.dumps({"MESSAGE": message, "PRIORITY": str(priority), "_PID": str(pid),
                       "SYSLOG_IDENTIFIER": ident,
                       "__REALTIME_TIMESTAMP": str(int(time.time() * 1e6)),
                       "__CURSOR": "c-" + message})


def script(lines, then="time.sleep(30)", stderr="", code=0):
    """argv of a Python that prints `lines`, then runs `then` (or writes stderr and exits)."""
    body = "import sys, time\n"
    for line in lines:
        body += f"print({line!r}, flush=True)\n"
    if stderr:
        body += f"sys.stderr.write({stderr!r}); sys.exit({code})\n"
    else:
        body += then + "\n"
    # a file, not "-c": Linux allows at most 128 KiB in one argument
    fd, path = tempfile.mkstemp(suffix=".py")
    with os.fdopen(fd, "w") as f:
        f.write(body)
    atexit.register(lambda: os.path.exists(path) and os.unlink(path))
    return [sys.executable, path]


def wait_for(follow, count, timeout=5.0):
    got, dropped = [], 0
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        batch = follow.take()
        got += batch["entries"]
        dropped += batch["dropped"]
        if len(got) >= count or follow.failed:
            break
        time.sleep(0.05)
    return got, dropped


class ArgvTests(unittest.TestCase):
    def test_journalctl_follows_from_now_with_levels_and_pid(self):
        argv = sa.follow_argv("journald", query(pid=5))
        self.assertEqual(argv[0], "journalctl")
        for part in ("-f", "-o", "json", "--all", "--no-pager"):
            self.assertIn(part, argv)
        self.assertEqual(argv[argv.index("-n") + 1], "0")
        self.assertEqual(argv[argv.index("-p") + 1], "0..4")
        self.assertIn("_PID=5", argv)
        self.assertFalse(any(a.startswith("--since") for a in argv))

    def test_log_stream_with_levels_and_text(self):
        argv = sa.follow_argv("unified", query(levels="error,info", q="disk"))
        self.assertEqual(argv[:4], ["/usr/bin/log", "stream", "--style", "ndjson"])
        self.assertEqual(argv[argv.index("--level") + 1], "info")
        predicate = argv[argv.index("--predicate") + 1]
        self.assertIn("messageType == error", predicate)
        self.assertIn('CONTAINS[c] "disk"', predicate)
        argv = sa.follow_argv("unified", query(levels="debug"))
        self.assertEqual(argv[argv.index("--level") + 1], "debug")


class StreamFollowTests(unittest.TestCase):
    def logs(self, **kw):
        return sa.Logs(platform="linux", elevated=True, has_journald=True, **kw)

    def follow(self, lines, q=None, logs=None, **kw):
        logs = logs or self.logs()
        with mock.patch.object(sa, "follow_argv", lambda kind, q: script(lines, **kw)):
            f = logs.follow(q or query())
        self.addCleanup(f.close)
        return f

    def test_new_entries_that_match_come_oldest_first(self):
        f = self.follow([journal("one failed"), journal("quiet", priority=6),
                         "not json", journal("two failed")])
        got, dropped = wait_for(f, 2)
        self.assertEqual([e["message"] for e in got], ["one failed", "two failed"])
        self.assertEqual(dropped, 0)
        self.assertEqual(f.info["kind"], "journald")
        self.assertEqual(f.info["source"], "system")

    def test_search_text_exclude_and_regex_filter(self):
        lines = [journal("disk full"), journal("disk full cron"), journal("net down")]
        got, _ = wait_for(self.follow(lines, query(q="disk", exclude="cron")), 1)
        time.sleep(0.2)
        self.assertEqual([e["message"] for e in got], ["disk full"])
        got, _ = wait_for(self.follow(lines, query(q="^(disk|net) (full|down)$",
                                                     mode="regex")), 3)
        self.assertEqual([e["message"] for e in got], ["disk full", "net down"])

    def test_the_time_range_doesnt_apply(self):
        old = json.dumps({"MESSAGE": "old failed", "PRIORITY": "3",
                          "__REALTIME_TIMESTAMP": "1000000"})
        got, _ = wait_for(self.follow([old], query(last=60)), 1)
        self.assertEqual([e["message"] for e in got], ["old failed"])

    def test_more_than_the_queue_keeps_the_newest_and_counts_the_rest(self):
        f = self.follow([journal(f"m{i}") for i in range(10)],
                        logs=self.logs(follow_queue=3))
        time.sleep(1.0)
        batch = f.take()
        self.assertEqual([e["message"] for e in batch["entries"]], ["m7", "m8", "m9"])
        self.assertEqual(batch["dropped"], 7)
        self.assertEqual(f.take(), {"entries": [], "dropped": 0})

    def test_a_batch_is_at_most_n_entries(self):
        f = self.follow([journal(f"m{i}") for i in range(5)])
        time.sleep(1.0)
        self.assertEqual(len(f.take(2)["entries"]), 2)
        self.assertEqual(len(f.take(10)["entries"]), 3)

    def test_a_tool_that_stops_says_why(self):
        f = self.follow([], stderr="No journal files were opened due to insufficient permissions.",
                        code=1)
        wait_for(f, 1)
        self.assertIn("insufficient permissions", f.failed)

    def test_close_ends_the_tool_and_frees_the_place(self):
        logs = self.logs(max_follows=1)
        f = self.follow([journal("x")], logs=logs)
        with mock.patch.object(sa, "follow_argv", lambda kind, q: script([])):
            with self.assertRaises(sa.LogsError) as cm:
                logs.follow(query())
            self.assertEqual(cm.exception.status, 503)
        f.close()
        f.close()  # twice is fine
        with mock.patch.object(sa, "follow_argv", lambda kind, q: script([])):
            g = logs.follow(query())
        g.close()

    def test_no_log_is_a_404(self):
        logs = sa.Logs(platform="linux", elevated=True, has_journald=False, files=())
        with self.assertRaises(sa.LogsError) as cm:
            logs.follow(query())
        self.assertEqual(cm.exception.status, 404)


class FileFollowTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(self.root, ignore_errors=True))
        self.path = os.path.join(self.root, "app.log")
        self.append("before failed\n")

    def append(self, text, path=None):
        with open(path or self.path, "a", encoding="utf-8") as f:
            f.write(text)

    def follow(self, **kw):
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True, log_root=self.root)
        f = logs.follow(query(source="file", file="app.log", **kw))
        self.addCleanup(f.close)
        return f

    def test_lines_added_after_the_start_come_whole(self):
        f = self.follow()
        self.assertEqual(f.take()["entries"], [])
        self.append("one failed\ntwo fail")
        got, _ = wait_for(f, 1)
        self.assertEqual([e["message"] for e in got], ["one failed"])
        self.append("ed\n")
        got, _ = wait_for(f, 1)
        self.assertEqual([e["message"] for e in got], ["two failed"])
        self.assertEqual(f.info, {"source": "file", "kind": "logfile", "file": "app.log",
                                  "elevated": True, "notes": []})

    def test_a_rotated_file_is_followed_under_its_name(self):
        f = self.follow()
        self.append("last old failed\n")
        os.rename(self.path, self.path + ".1")
        self.append("first new failed\n")
        got, _ = wait_for(f, 2)
        self.assertEqual([e["message"] for e in got], ["last old failed", "first new failed"])

    def test_a_truncated_file_is_read_from_its_start(self):
        f = self.follow()
        f.take()
        with open(self.path, "w", encoding="utf-8") as out:
            out.write("again failed\n")
        got, _ = wait_for(f, 1)
        self.assertEqual([e["message"] for e in got], ["again failed"])

    def test_compressed_and_unlisted_files_are_refused(self):
        with open(os.path.join(self.root, "old.gz"), "wb") as out:
            out.write(b"\x1f\x8b")
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True, log_root=self.root)
        with self.assertRaises(sa.LogsError) as cm:
            logs.follow(query(source="file", file="old.gz"))
        self.assertEqual((cm.exception.status, cm.exception.code), (400, "not_followable"))
        with self.assertRaises(sa.LogsError) as cm:
            logs.follow(query(source="file", file="nope.log"))
        self.assertEqual(cm.exception.status, 404)

    def test_the_syslog_file_is_followed_when_there_is_no_journal(self):
        syslog = os.path.join(self.root, "syslog")
        self.append("Dec 21 10:00:00 host sshd[1]: old\n", syslog)
        logs = sa.Logs(platform="linux", elevated=True, has_journald=False, files=(syslog,))
        f = logs.follow(query(levels="info"))
        self.addCleanup(f.close)
        self.append("Dec 21 10:00:01 host sshd[2]: Accepted key\n", syslog)
        got, _ = wait_for(f, 1)
        self.assertEqual([(e["source"], e["message"]) for e in got], [("sshd", "Accepted key")])
        self.assertEqual(f.info["kind"], "file")


class RecordFollowTests(unittest.TestCase):
    def test_lines_added_after_the_start(self):
        record = sa.ActivityRecord()
        record.add("Error: before")
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True)
        f = logs.follow(query(source="simpleadmin", levels="error,warning,info"), record=record)
        self.addCleanup(f.close)
        record.add("Logged in (from 10.0.0.2)")
        record.add("Login failed (from 10.0.0.9)")
        got, _ = wait_for(f, 2)
        self.assertEqual([e["message"] for e in got],
                         ["Logged in (from 10.0.0.2)", "Login failed (from 10.0.0.9)"])
        self.assertEqual(f.info["kind"], "simpleadmin")


if __name__ == "__main__":
    unittest.main()


class FollowReviewTests(unittest.TestCase):
    def test_a_follow_that_fails_to_start_frees_its_place_once(self):
        root = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
        with open(os.path.join(root, "a.log"), "w") as f:
            f.write("x\n")
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True, log_root=root,
                       max_follows=1)
        gone = sa.LogsError(404, "not_found", "gone")
        with mock.patch.object(sa, "open_log_file", side_effect=gone):
            for _ in range(3):
                with self.assertRaises(sa.LogsError):
                    logs.follow(query(source="file", file="a.log"))
        f = logs.follow(query(source="file", file="a.log"))  # the one place is free
        f.close()

    def test_a_file_growing_by_many_short_lines_is_read_a_bounded_batch_at_a_time(self):
        root = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
        path = os.path.join(root, "busy.log")
        with open(path, "w") as f:
            f.write("start\n")
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True, log_root=root,
                       follow_queue=10 ** 6)
        f = logs.follow(query(source="file", file="busy.log", levels="info,error"))
        self.addCleanup(f.close)
        with open(path, "a") as out:
            out.write("".join(f"e{i} failed\n" for i in range(5000)))
        first = f.take(10 ** 6)["entries"]
        self.assertLessEqual(len(first), sa.LOG_FOLLOW_QUEUE)
        got = first
        for _ in range(10):
            got += f.take(10 ** 6)["entries"]
        self.assertEqual([e["message"] for e in got], [f"e{i} failed" for i in range(5000)])
        self.assertEqual(len({e["id"] for e in got}), 5000)

    def test_a_rotated_file_with_much_unread_is_read_to_its_end_first(self):
        root = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
        path = os.path.join(root, "r.log")
        with open(path, "w") as f:
            f.write("start\n")
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True, log_root=root,
                       follow_queue=10 ** 6)
        f = logs.follow(query(source="file", file="r.log", levels="info,error"))
        self.addCleanup(f.close)
        with open(path, "a") as out:
            out.write("".join(f"old{i} failed\n" for i in range(4500)))
        os.rename(path, path + ".1")
        with open(path, "w") as out:
            out.write("new failed\n")
        got = []
        for _ in range(10):
            got += f.take(10 ** 6)["entries"]
        self.assertEqual([e["message"] for e in got],
                         [f"old{i} failed" for i in range(4500)] + ["new failed"])

    def test_macos_with_only_warning_waits_quietly(self):
        logs = sa.Logs(platform="darwin", elevated=True)
        with mock.patch.object(sa, "follow_argv", side_effect=AssertionError("no tool")):
            f = logs.follow(query(levels="warning"))
        self.addCleanup(f.close)
        self.assertEqual(f.take(), {"entries": [], "dropped": 0})
        self.assertIsNone(f.failed)

    def test_a_stream_line_too_long_to_keep_is_counted_as_left_out(self):
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True)
        size = sa._STREAM_LINE_MAX + 10
        after = journal("after failed")
        then = (f"import json; print(json.dumps({{'MESSAGE': 'big failed ' + 'x' * {size}, "
                f"'PRIORITY': '3'}}), flush=True); print({after!r}, flush=True); time.sleep(30)")
        with mock.patch.object(sa, "follow_argv", lambda kind, q: script([], then=then)):
            f = logs.follow(query())
        self.addCleanup(f.close)
        got, dropped = wait_for(f, 1)
        time.sleep(0.3)
        batch = f.take()
        self.assertEqual([e["message"] for e in got + batch["entries"]], ["after failed"])
        self.assertEqual(dropped + batch["dropped"], 1)

    def test_a_binary_file_is_refused_as_for_a_search(self):
        root = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
        with open(os.path.join(root, "wtmp"), "wb") as f:
            f.write(b"\x07\x00\x00\x00ts/0\x00\x00root" * 20)
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True, log_root=root)
        with self.assertRaises(sa.LogsError) as cm:
            logs.follow(query(source="file", file="wtmp"))
        self.assertEqual((cm.exception.status, cm.exception.code), (415, "not_text"))
        logs.follow(query(source="simpleadmin")).close()  # and its place is free

    def test_a_long_stream_line_arrives_whole(self):
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True)
        big = "big failed " + "x" * 90_000
        with mock.patch.object(sa, "follow_argv",
                               lambda kind, q: script([journal(big), journal("after failed")])):
            f = logs.follow(query())
        self.addCleanup(f.close)
        got, _ = wait_for(f, 2)
        self.assertEqual([e["message"][:10] for e in got], ["big failed", "after fail"])
        self.assertEqual(len(got[0]["message"]), len(sa._cut(big)))

    def test_entries_waiting_when_the_tool_stops_are_still_taken(self):
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True)
        lines = [journal(f"m{i} failed") for i in range(500)]
        with mock.patch.object(sa, "follow_argv",
                               lambda kind, q: script(lines, stderr="vacuumed", code=1)):
            f = logs.follow(query())
        self.addCleanup(f.close)
        deadline = time.monotonic() + 5
        while not f.failed and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertTrue(f.failed)
        self.assertEqual(sum(len(b["entries"]) for b in f.drain()), 500)

    def test_regex_matches_are_not_pushed_out_by_entries_that_dont_match(self):
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True, follow_queue=50)
        lines = [journal(f"noise {i}") for i in range(3000)] + [journal("sshd Accepted key")]
        with mock.patch.object(sa, "follow_argv", lambda kind, q: script(lines)):
            f = logs.follow(query(q="Accepted", mode="regex"))
        self.addCleanup(f.close)
        got, dropped = wait_for(f, 1, timeout=15)
        self.assertEqual([e["message"] for e in got], ["sshd Accepted key"])
        self.assertEqual(dropped, 0)

    def test_entries_waiting_for_the_regex_are_bounded_by_size_too(self):
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True)
        with mock.patch.object(sa, "follow_argv", lambda kind, q: script([])):
            f = logs.follow(query(q="x", mode="regex"))
        self.addCleanup(f.close)
        big = {"id": "b", "time": 1.0, "level": "error", "source": "s", "pid": 1, "user": None,
               "uid": None, "unit": None, "message": "m" * 16_000,
               "fields": {f"F{i}": "v" * 2000 for i in range(40)}}
        for _ in range(2000):
            f._add(dict(big))
        self.assertLessEqual(f._unchecked_bytes, sa._FOLLOW_UNCHECKED_BYTES)
        self.assertLess(len(f._unchecked), 2000)
        self.assertGreater(f.take()["dropped"], 0)

    def test_drain_is_a_generator_bounded_in_time(self):
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True)
        with mock.patch.object(sa, "follow_argv", lambda kind, q: script([])):
            f = logs.follow(query())
        self.addCleanup(f.close)
        for i in range(1000):
            f._add({"id": str(i), "time": 1.0, "level": "error", "source": "", "pid": None,
                    "user": None, "uid": None, "unit": None, "message": "m", "fields": {}})
        batches = f.drain()
        self.assertFalse(isinstance(batches, list))
        self.assertEqual(len(next(batches)["entries"]), 200)

    def regex_follow(self):
        logs = sa.Logs(platform="linux", elevated=True, has_journald=True)
        with mock.patch.object(sa, "follow_argv", lambda kind, q: script([])):
            f = logs.follow(query(q="wanted", mode="regex"))
        self.addCleanup(f.close)
        return f

    @staticmethod
    def plain(i, message="noise"):
        return {"id": str(i), "time": 1.0, "level": "error", "source": "", "pid": None,
                "user": None, "uid": None, "unit": None, "message": message, "fields": {}}

    def test_drain_checks_every_waiting_entry_or_counts_it(self):
        f = self.regex_follow()
        for i in range(3000):
            f._add(self.plain(i))
        f._add(self.plain(3000, "wanted"))
        with mock.patch.object(sa, "_FOLLOW_REGEX_S", 0.0):  # one regex batch a take
            batches = list(f.drain())
        sent = [e["message"] for b in batches for e in b["entries"]]
        self.assertEqual(sent, ["wanted"])
        with mock.patch.object(sa, "_FOLLOW_REGEX_S", 0.0):
            for i in range(3000):
                f._add(self.plain(i))
            batches = list(f.drain(limit_s=0.0))
        self.assertEqual(sum(b["dropped"] for b in batches), 3000)

    def test_a_failing_regex_counts_what_it_lost_and_stops_storing(self):
        f = self.regex_follow()
        for i in range(100):
            f._add(self.plain(i))
        too_slow = sa.LogsError(400, "bad_request", "too long")
        with mock.patch.object(f._regex, "search_many", side_effect=too_slow):
            batch = f.take()
        self.assertEqual(f.failed, "too long")
        self.assertEqual(batch["dropped"], 100)
        f._add(self.plain(200))
        self.assertEqual(len(f._unchecked), 0)

    def test_an_entry_added_as_the_regex_fails_is_counted(self):
        f = self.regex_follow()
        f._add(self.plain(1))
        too_slow = sa.LogsError(400, "bad_request", "too long")
        with mock.patch.object(f._regex, "search_many", side_effect=too_slow):
            first = f.take()
        # a reader thread that got past its check before the failure was recorded
        f._unchecked.append(self.plain(2))
        f._add(self.plain(3))  # after the failure: not stored
        rest = list(f.drain())
        self.assertEqual(first["dropped"] + sum(b["dropped"] for b in rest), 2)
        self.assertEqual(len(f._unchecked), 0)
