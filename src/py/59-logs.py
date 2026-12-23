# ---- logs -----------------------------------------------------------------------------------
# The Logs section (docs/superpowers/specs/2026-12-21-logs-design.md): the system log (journald,
# the macOS unified log, or /var/log/syslog / messages) and SimpleAdmin's own record, searched
# newest first. Tools run as argument lists with a deadline; text from the request reaches a tool
# only as a quoted predicate literal (macOS) or a number (PIDs), never through a shell.
# Uses _TOOL_ENV and _int_or_none from 58-services.py.
import calendar
import collections
import errno
import gzip
import json
import math
import os
import pwd
import re
import select
import stat
import subprocess
import sys
import tempfile
import threading
import time
import zlib

LOG_LEVELS = ("critical", "error", "warning", "info", "debug")
LOG_DEFAULT_LEVELS = ("critical", "error", "warning")
LOG_DEFAULT_RANGE_S = 15 * 60
LOG_READ_LIMIT_S = 20.0
LOG_MAX_LIMIT = 2000
LOG_DEFAULT_LIMIT = 500
LOG_MAX_MESSAGE = 16 * 1024
LOG_MAX_FIELDS = 40
LOG_MAX_FIELD_VALUE = 2000
LOG_MAX_QUERY = 300
LOG_MAX_EXCLUDE = 10
LOG_RECORD_KEEP = 5000
LOG_SYSLOG_FILES = ("/var/log/syslog", "/var/log/messages")
LOG_NOT_ELEVATED_TEXT = ("Run SimpleAdmin as administrator / root to see every log entry: some "
                         "are hidden, or shown as <private>, without it.")
LOG_NONE_TEXT = "No system log was found here (no journald, /var/log/syslog or /var/log/messages)."

_JOURNAL_LEVELS = ("critical", "critical", "critical", "error", "warning", "info", "info", "debug")
_UNIFIED_LEVELS = {"fault": "critical", "error": "error", "default": "info", "info": "info",
                   "debug": "debug"}
_LEVEL_TO_PRIORITY = {"critical": 2, "error": 3, "warning": 4, "info": 6, "debug": 7}
_UNIFIED_FIELDS = ("subsystem", "category", "processImagePath", "senderImagePath", "userID",
                   "threadID", "activityIdentifier", "bootUUID", "formatString", "eventType",
                   "traceID")
_WINDOW_FIRST_S = 60
_WINDOW_MAX_S = 6 * 3600
_WINDOW_QUICK_S = 2.0  # a window read faster than this doubles the next one
_WINDOW_LINES = 50_000  # a window that prints more is read again, smaller
LOG_FILES_ROOT = "/var/log"
LOG_FILES_MAX = 500       # files listed at most
LOG_FILES_DEPTH = 2       # folders below LOG_FILES_ROOT that are listed
LOG_GZ_MAX_BYTES = 256 * 1024 * 1024  # text read at most from one .gz file
LOG_LINE_MAX = 64 * 1024  # bytes of one line kept when reading files (the rest is skipped)
_GZ_WINDOW_BYTES = 32 * 1024 * 1024  # lines of a .gz pass kept at most
LOG_UNTIMED_TEXT = ("Lines without a time are shown in file order and the time range doesn't "
                    "apply to them.")
LOG_GZ_DAMAGED_TEXT = ("This compressed file ends early or is damaged (it may still be being "
                       "written): lines after that point aren't searched.")
LOG_GZ_CUT_TEXT = ("Only the first 256 MB of this compressed file were read: newer lines in it "
                   "aren't searched.")
LOG_MAX_SEARCHES = 2  # system-log searches at once
LOG_REGEX_SCAN = 4096  # a regular expression looks at this much of each message
LOG_REGEX_ENTRY_S = 1.0  # longest a regular expression may take on one entry
# A search waits this long for a free slot: longer than a search runs (20 s, and a regex batch
# under way may finish up to 2 s later, twice at most).
LOG_SLOT_WAIT_S = LOG_READ_LIMIT_S + 10
LOG_MAX_WAITING = 4  # searches waiting for a slot; more are told the log is busy
LOG_MAX_LAST_S = 400 * 86400
LOG_MAX_AHEAD_S = 86400  # since and until are held to 1970 .. a day from now
LOG_MAX_FOLLOWS = 4       # logs followed at once (WS /ws/logs)
LOG_FOLLOW_BATCH = 200    # entries sent at most every LOG_FOLLOW_EVERY_S
LOG_FOLLOW_EVERY_S = 0.5
LOG_FOLLOW_QUEUE = 2000   # matching entries waiting to be sent; past it the oldest are dropped
_FOLLOW_READ_BYTES = 4 * 1024 * 1024  # of a followed file read at most on one pull
_STREAM_LINE_MAX = 1024 * 1024  # one JSON line of journalctl -f / log stream read at most
_FOLLOW_REGEX_S = 0.3  # time a take gives the regular expression for entries waiting
_FOLLOW_UNCHECKED = 20_000  # entries waiting for the regular expression at most
_FOLLOW_UNCHECKED_BYTES = 32 * 1024 * 1024  # and their text at most
_FOLLOW_DRAIN_S = 2.0  # sending what waits after the log stopped takes at most this long


def _entry_size(e):
    return len(e["message"]) + sum(len(k) + len(v) for k, v in e["fields"].items()) + 200
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_SYSLOG_BSD = re.compile(r"^([A-Z][a-z]{2}) +(\d{1,2}) (\d\d):(\d\d):(\d\d) (\S+) (.*)$")
_SYSLOG_ISO = re.compile(r"^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)(\.\d+)?"
                         r"(Z|[+-]\d\d:?\d\d)? (\S+) (.*)$")
_SYSLOG_TAG = re.compile(r"^([^\s:\[]{1,64})(?:\[(\d+)\])?: ?(.*)$", re.S)
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


class LogsError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


class LogsTimeUp(Exception):
    """Reading ran into LOG_READ_LIMIT_S; `reached` is how far back the log was read in full
    (None when the reader doesn't know)."""

    def __init__(self, reached=None, before=None):
        super().__init__("time is up")
        self.reached = reached
        self.before = before  # a file: read on from the lines that start before this offset


def _log_bad(message):
    return LogsError(400, "bad_request", message)


def _log_number(raw, name, integer=False):
    try:
        value = int(raw) if integer else float(raw)
    except ValueError:
        raise _log_bad("%s must be a number." % name) from None
    if not math.isfinite(value):
        raise _log_bad("%s must be a number." % name)
    return value


def parse_log_query(raw, now=None):
    """The /api/logs query string ({name: text}) as checked values; raises LogsError (400)."""
    now = time.time() if now is None else now
    for name in ("q", "unit", "user", "exclude"):
        text = raw.get(name, "")
        if name == "exclude":
            text = text.replace("\r", "").replace("\n", "")
        if _CONTROL.search(text):
            raise _log_bad("%s can't hold control characters." % name)
    out = {}
    out["source"] = raw.get("source") or "system"
    if out["source"] not in ("system", "simpleadmin", "file"):
        raise _log_bad("source must be system, simpleadmin or file.")
    out["file"] = None
    if out["source"] == "file":
        rel = raw.get("file", "")
        parts = rel.split("/")
        if not rel or len(rel) > 1024 or _CONTROL.search(rel) or rel.startswith("/") \
                or any(p in ("", ".", "..") for p in parts):
            raise _log_bad("file must be a path inside %s, as the file list gives it."
                           % LOG_FILES_ROOT)
        out["file"] = rel
    last = raw.get("last", "")
    if last != "":
        if raw.get("since", "") != "" or raw.get("until", "") != "":
            raise _log_bad("Give last, or since and until, not both.")
        span = _log_number(last, "last")
        if not 0 < span <= LOG_MAX_LAST_S:
            raise _log_bad("last must be from 1 second to 400 days.")
        raw = dict(raw, since=str(now - span))
    until = raw.get("until", "")
    out["until"] = float(now) if until == "" else _log_number(until, "until")
    since = raw.get("since", "")
    out["since"] = out["until"] - LOG_DEFAULT_RANGE_S if since == "" else _log_number(since,
                                                                                      "since")
    if out["since"] > out["until"]:
        raise _log_bad("since must be before until.")
    for name in ("since", "until"):  # nothing is logged before 1970 or after tomorrow
        out[name] = min(max(out[name], 0.0), float(now) + LOG_MAX_AHEAD_S)
    levels = raw.get("levels")
    names = LOG_DEFAULT_LEVELS if levels is None else [x.strip() for x in levels.split(",")]
    if not names or not all(n in LOG_LEVELS for n in names):
        raise _log_bad("levels must name one or more of %s." % ", ".join(LOG_LEVELS))
    out["levels"] = set(names)
    out["q"] = raw.get("q", "")
    if len(out["q"]) > LOG_MAX_QUERY:
        raise _log_bad("The search can be at most %d characters." % LOG_MAX_QUERY)
    out["mode"] = raw.get("mode") or "text"
    if out["mode"] not in ("text", "word", "regex"):
        raise _log_bad("mode must be text, word or regex.")
    case = raw.get("case", "")
    if case not in ("", "0", "1"):
        raise _log_bad("case must be 0 or 1.")
    out["case"] = case == "1"
    terms = [t.strip() for t in raw.get("exclude", "").split("\n")]
    out["exclude"] = [t for t in terms if t]
    if len(out["exclude"]) > LOG_MAX_EXCLUDE or any(len(t) > 100 for t in out["exclude"]):
        raise _log_bad("Exclude at most %d terms of up to 100 characters." % LOG_MAX_EXCLUDE)
    out["unit"] = raw.get("unit", "").strip()
    if len(out["unit"]) > 200:
        raise _log_bad("The source name can be at most 200 characters.")
    out["user"] = raw.get("user", "").strip()
    if len(out["user"]) > 64:
        raise _log_bad("The user can be at most 64 characters.")
    pid = raw.get("pid", "")
    out["pid"] = None if pid == "" else _log_number(pid, "pid", integer=True)
    if out["pid"] is not None and out["pid"] < 1:
        raise _log_bad("pid must be a positive whole number.")
    limit = raw.get("limit", "")
    out["limit"] = LOG_DEFAULT_LIMIT if limit == "" else _log_number(limit, "limit", integer=True)
    if not 1 <= out["limit"] <= LOG_MAX_LIMIT:
        raise _log_bad("limit must be from 1 to %d." % LOG_MAX_LIMIT)
    before = raw.get("before", "")
    out["before"] = None if before == "" else _log_number(before, "before", integer=True)
    if out["before"] is not None and out["before"] < 0:
        raise _log_bad("before must be 0 or more.")
    skip = raw.get("skip", "")
    out["skip"] = 0 if skip == "" else _log_number(skip, "skip", integer=True)
    if not 0 <= out["skip"] <= 1_000_000:
        raise _log_bad("skip must be 0 or more.")
    out["pattern"] = _log_pattern(out)
    return out


def _log_pattern(q):
    if not q["q"]:
        return None
    if q["mode"] == "text":
        return None  # plain substring: no regular expression needed
    if q["mode"] == "regex" and _nested_repeat(q["q"]):
        raise _log_bad("The regular expression has a repeat inside a repeat, such as (a+)+, which "
                       "can take forever on a long line. Write it without one.")
    flags = 0 if q["case"] else re.IGNORECASE
    text = q["q"] if q["mode"] == "regex" else r"\b%s\b" % re.escape(q["q"])
    try:
        return re.compile(text, flags)
    except re.error as exc:
        raise _log_bad("The regular expression doesn't work: %s." % exc) from None


try:
    import re._parser as _re_parser  # Python 3.11 and later
except ImportError:  # pragma: no cover - Python 3.9 and 3.10
    import sre_parse as _re_parser

_REPEATS = ("MAX_REPEAT", "MIN_REPEAT", "POSSESSIVE_REPEAT")


def _subpatterns(av):
    """The parsed sub-patterns inside one node's arguments."""
    if hasattr(av, "data"):
        yield av
    elif isinstance(av, (tuple, list)):
        for item in av:
            yield from _subpatterns(item)


def _has_repeat(sub):
    for op, av in sub:
        if str(op) in _REPEATS and av[1] > 1:
            return True
        if any(_has_repeat(s) for s in _subpatterns(av)):
            return True
    return False


def _nested_repeat(text):
    """True when the regular expression repeats, without limit, something that itself repeats:
    the shape that backtracks for ever ((a+)+, (\\w+\\s?)+)."""
    try:
        parsed = _re_parser.parse(text)
    except Exception:  # noqa: BLE001 - re.compile says what is wrong
        return False

    def walk(sub):
        for op, av in sub:
            if str(op) in _REPEATS and av[1] == _re_parser.MAXREPEAT and _has_repeat(av[2]):
                return True
            if any(walk(s) for s in _subpatterns(av)):
                return True
        return False
    return walk(parsed)


_REGEX_HELPER = """
import json, re, sys
src, out = sys.stdin.buffer, sys.stdout.buffer
head = json.loads(src.readline())
pattern = re.compile(head["p"], head["f"])
for line in src:
    marks = (b"1" if any(pattern.search(t) for t in pair) else b"0" for pair in json.loads(line))
    out.write(b"".join(marks) + b"\\n")
    out.flush()
"""
_REGEX_BATCH = 64
_REGEX_BATCH_MAX_S = 2.0  # however many entries, a batch that takes longer is refused


class RegexHelper:
    """Runs a search's regular expression in a child Python, a batch of entries at a time, so
    one that backtracks for ever (Python's re can't be stopped, and holds the whole server while
    it runs) is killed after limit_s instead."""

    def __init__(self, pattern, limit_s=LOG_REGEX_ENTRY_S):
        self._limit = limit_s
        self._proc = None
        try:
            if not sys.executable:
                raise OSError("no Python to run")
            self._proc = subprocess.Popen([sys.executable, "-I", "-S", "-c", _REGEX_HELPER],
                                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                          stderr=subprocess.DEVNULL, env=_TOOL_ENV,
                                          close_fds=True)
            self._send({"p": pattern.pattern, "f": pattern.flags})
        except (OSError, LogsError):
            self.close()
            raise LogsError(502, "failed", "The regular expression couldn't be run.") from None

    def _send(self, value):
        try:
            self._proc.stdin.write(json.dumps(value).encode() + b"\n")
            self._proc.stdin.flush()
        except (OSError, ValueError):
            raise LogsError(502, "failed", "The regular expression couldn't be run.") from None

    def search_many(self, pairs):
        """[[message, source], ...] -> [True when the expression is found in either, ...].
        The batch may take limit_s an entry, at most _REGEX_BATCH_MAX_S: its own limit, not the
        search's deadline, so a batch always gets an answer or a refusal."""
        if self._proc is None:
            raise LogsError(502, "failed", "The regular expression couldn't be run.")
        self._send([[m[:LOG_REGEX_SCAN], s[:LOG_REGEX_SCAN]] for m, s in pairs])
        fd = self._proc.stdout.fileno()
        answer = b""
        end = time.monotonic() + min(self._limit * len(pairs), _REGEX_BATCH_MAX_S)
        while not answer.endswith(b"\n"):
            left = end - time.monotonic()
            ready, _, _ = select.select([fd], [], [], max(left, 0)) if left > 0 else ([], [], [])
            if not ready:
                self.close()
                raise _log_bad("The regular expression took too long on the log's entries (over "
                               "%g s an entry, or %g s for %d). Write a simpler one."
                               % (self._limit, _REGEX_BATCH_MAX_S, len(pairs)))
            chunk = os.read(fd, 65536)
            if not chunk:
                raise LogsError(502, "failed", "The regular expression couldn't be run.")
            answer += chunk
        return [c == ord("1") for c in answer[:len(pairs)]]

    def close(self):
        proc, self._proc = self._proc, None
        if proc is None:
            return
        if proc.poll() is None:
            proc.kill()
        proc.wait()
        for f in (proc.stdin, proc.stdout):
            try:
                f.close()
            except OSError:
                pass


def log_matcher(q, text=True):
    """entry -> True when it passes every filter of the query q (without its search text when
    text is False: log_page has a regular expression run in a RegexHelper)."""
    levels, since, until = q["levels"], q["since"], q["until"]
    pattern = q["pattern"]
    needle = q["q"] if q["case"] else q["q"].casefold()
    excludes = [t.casefold() for t in q["exclude"]]
    unit = q["unit"].casefold()
    user, pid = q["user"], q["pid"]
    check_text = text and bool(q["q"])

    def found(text):
        if pattern is not None:
            return pattern.search(text[:LOG_REGEX_SCAN]) is not None
        return needle in (text if q["case"] else text.casefold())

    def match(e):
        if e["level"] not in levels or (e["time"] is not None
                                        and not since <= e["time"] <= until):
            return False
        # An entry too large to read whole (cut) passes a filter on what couldn't be read: its
        # process, account, name or text past the cut, so a filter can't hide it.
        unread = e.get("unread") or ()
        if pid is not None and e.get("pid") != pid and "pid" not in unread:
            return False
        if unit and unit not in ((e.get("source") or "").casefold(),
                                 (e.get("unit") or "").casefold()) \
                and "source" not in unread and "unit" not in unread:
            return False
        if user and user != (e.get("user") or "") and user != str(e.get("uid", "")) \
                and "user" not in unread:
            return False
        if e.get("cut"):
            return True
        message = e["message"]
        if check_text and not (found(message) or found(e.get("source") or "")):
            return False
        if excludes:
            folded = message.casefold()
            if any(t in folded for t in excludes):
                return False
        return True
    return match


def _file_start(e):
    """Where a syslog file entry's line starts in the file ("f:<offset>" ids), else None."""
    entry_id = e.get("id") or ""
    return int(entry_id[2:]) if entry_id.startswith("f:") else None


def _matches(entries, q, helper, deadline, stop=None):
    """The entries that pass q, in order. With a helper, the regular expression is run on
    batches, each finished even past the deadline (it has its own limit). At the deadline,
    LogsTimeUp names the newest entry not yet checked: the next page starts there, so nothing
    is skipped (on a log slightly out of order a few may show twice)."""
    match = log_matcher(q, text=helper is None)
    batch = []
    def verdicts():
        nonlocal batch
        pending, batch = batch, []
        found = helper.search_many([(e["message"], e.get("source") or "") for e in pending])
        return [e for e, ok in zip(pending, found) if ok]
    try:
        for e in entries:
            if (deadline is not None and time.monotonic() > deadline) \
                    or (stop is not None and stop.is_set()):
                if batch:
                    yield from verdicts()
                start = _file_start(e)
                raise LogsTimeUp(reached=e["time"], before=None if start is None else start + 1)
            if match(e):
                if helper is None:
                    yield e
                elif e.get("cut"):  # its text can't be searched; after the newer ones waiting
                    if batch:
                        yield from verdicts()
                    yield e
                else:
                    batch.append(e)
                    if len(batch) >= _REGEX_BATCH:
                        yield from verdicts()
    except LogsTimeUp:  # from the reader, or above: the batch so far is checked first
        if batch:
            yield from verdicts()
        raise
    if batch:
        yield from verdicts()


def log_page(entries, q, regex_entry_s=LOG_REGEX_ENTRY_S, deadline=None):
    """The first q['limit'] matches of `entries` (newest first), after skipping q['skip'] matches
    stamped exactly q['until']; with `more` and the `next` page's {until, skip}. Reading stops
    at the monotonic `deadline`, when given."""
    limit, skip = q["limit"], q["skip"]
    out, more, partial, reached, before = [], False, None, None, None
    helper = matches = None
    try:
        if q["mode"] == "regex" and q["pattern"] is not None:
            helper = RegexHelper(q["pattern"], regex_entry_s)
        matches = _matches(entries, q, helper, deadline)
        for e in matches:
            # entries with a borrowed time come after the real ones at that time (the readers
            # see to it), so a skip takes the real ones, shown last page, first
            if skip and e["time"] == q["until"]:
                skip -= 1
                continue
            if len(out) == limit:
                more = True
                break
            out.append(e)
    except LogsTimeUp as exc:
        reached, before = exc.reached, exc.before
        # A file's lines can be up to a minute out of order (_file_entries reads that far).
        # The same cut-off as the reader's: it reads on while a line isn't older than this.
        if before is not None:
            unfinished = reached is None or reached >= q["since"] - 60
        else:
            unfinished = reached is None or reached > q["since"]
        if unfinished:
            partial, more = "time", True
    finally:
        if matches is not None:
            matches.close()
        if helper is not None:
            helper.close()
        close = getattr(entries, "close", None)
        if close:
            close()
    nxt = None
    # A syslog file is only roughly in time order: its pages go by position in the file.
    if partial and before is not None:
        if q["before"] is not None and before >= q["before"]:
            return _page(out, more, None, partial, q, reached)  # read nothing: no way on
        return _page(out, more, {"until": q["until"], "skip": 0, "before": before}, partial, q,
                     reached)
    if more and out and _file_start(out[-1]) is not None:
        return _page(out, more, {"until": q["until"], "skip": 0,
                                 "before": _file_start(out[-1])}, partial, q, reached)
    if partial and reached is not None:
        # Go on from where reading stopped: everything newer was checked, matched or not.
        last = min(reached, q["until"])
    elif more and out:
        last = out[-1]["time"]
    else:
        last = None
    if last is not None:
        same = sum(1 for e in out if e["time"] == last)
        if last == q["until"]:
            same += q["skip"]
        nxt = {"until": last, "skip": same}
        if nxt == {"until": q["until"], "skip": q["skip"]}:
            nxt = None  # stuck (this same page again): no next page, but not "no more" either
    return _page(out, more, nxt, partial, q, reached)


def _page(out, more, nxt, partial, q, reached):
    """`reached`: how far back reading got when it stopped early, else None."""
    return {"entries": out, "more": bool(more), "next": nxt, "partial": partial is not None,
            "partial_reason": partial, "since": q["since"], "until": q["until"],
            "reached": reached if partial else None}


LOG_SUMMARY_CAP = 200_000  # entries counted at most for one summary
_BUCKETS = (1, 5, 15, 60, 300, 900, 1800, 3600, 3 * 3600, 6 * 3600, 86400, 7 * 86400)
LOG_SUMMARY_TOP = 10


def summary_bucket(span):
    """The smallest round bucket size (seconds) that splits `span` into at most 60 buckets."""
    for size in _BUCKETS:
        if span / size <= 60:
            return size
    if not span < 1e15:  # far past any range a query can give
        span = 1e15
    return math.ceil(span / 60 / 86400) * 86400  # whole days, however long the range


def log_summary(entries, q, deadline=None, cap=LOG_SUMMARY_CAP, stop=None):
    """Every entry that passes q in its range, counted: by time bucket and level, by level and
    by source (the top LOG_SUMMARY_TOP). Stops at the deadline, after `cap` entries or once the
    `stop` event is set, saying so (partial, reached)."""
    since, until = q["since"], q["until"]
    size = summary_bucket(until - since)
    first = math.floor(since / size) * size
    count = int((until - first) // size) + 1
    if not 1 <= count <= 61:
        raise _log_bad("The range is too long to count.")
    buckets = [{"t": first + i * size, "counts": {}} for i in range(count)]
    levels, sources = collections.Counter(), collections.Counter()
    total, partial, reached, last, untimed = 0, None, None, None, 0
    helper = matches = None
    try:
        if q["mode"] == "regex" and q["pattern"] is not None:
            helper = RegexHelper(q["pattern"])
        matches = _matches(entries, q, helper, deadline, stop)
        for e in matches:
            if total >= cap:
                partial, reached = "count", last
                break
            total += 1
            levels[e["level"]] += 1
            sources[e.get("source") or ""] += 1
            if e["time"] is None:  # a line without a time: counted, but not on the timeline
                untimed += 1
                continue
            last = e["time"]
            counts = buckets[min(int((e["time"] - first) // size), len(buckets) - 1)]["counts"]
            counts[e["level"]] = counts.get(e["level"], 0) + 1
    except LogsTimeUp as exc:
        if stop is not None and stop.is_set():
            partial, reached = "stopped", exc.reached  # a newer count took over
        elif exc.reached is None or exc.reached > since:
            partial, reached = "time", exc.reached
    finally:
        if matches is not None:
            matches.close()
        if helper is not None:
            helper.close()
        close = getattr(entries, "close", None)
        if close:
            close()
    return {"since": since, "until": until, "bucket_s": size, "buckets": buckets,
            "levels": dict(levels), "total": total, "untimed": untimed,
            "sources": [{"name": n, "n": c} for n, c in sources.most_common(LOG_SUMMARY_TOP)],
            "partial": partial is not None, "partial_reason": partial, "reached": reached}


def _cut(text, size=LOG_MAX_MESSAGE):
    return text if len(text) <= size else text[:size] + " [cut]"


def _user_name(uid, users):
    if uid is None:
        return None
    if uid not in users:
        try:
            users[uid] = pwd.getpwuid(uid).pw_name
        except (KeyError, OverflowError):
            users[uid] = None
    return users[uid] or str(uid)


def _journal_text(value):
    if isinstance(value, list):  # journald sends non-UTF-8 text as a list of bytes
        try:
            return bytes(v & 0xFF for v in value if isinstance(v, int)).decode("utf-8", "replace")
        except (TypeError, ValueError):
            return ""
    return value if isinstance(value, str) else ""


def _journal_priority(value):
    """A PRIORITY as 0-7, or None; of several (a list), the most severe that can be read."""
    values = value if isinstance(value, list) else [value]
    found = [p for p in (_int_or_none(v) if isinstance(v, (str, int)) else None for v in values)
             if p is not None and 0 <= p <= 7]
    return min(found) if found else None


def journald_entry(obj, users):
    """One `journalctl -o json` object as a log entry."""
    priority = _journal_priority(obj.get("PRIORITY"))
    level = _JOURNAL_LEVELS[priority] if priority is not None else "info"
    stamp = _int_or_none(obj.get("__REALTIME_TIMESTAMP")) or 0
    fields = {}
    for key, value in obj.items():
        if key == "MESSAGE" or key.startswith("__") or len(fields) >= LOG_MAX_FIELDS:
            continue
        text = _journal_text(value)
        if text:
            fields[key] = _cut(text, LOG_MAX_FIELD_VALUE)
    return {"id": _journal_text(obj.get("__CURSOR")) or str(stamp),
            "time": stamp / 1e6,
            "level": level,
            "source": _journal_text(obj.get("SYSLOG_IDENTIFIER")) or _journal_text(obj.get("_COMM"))
            or "",
            "pid": _int_or_none(obj.get("_PID") or obj.get("SYSLOG_PID")),
            "user": _user_name(_int_or_none(obj.get("_UID")), users),
            "uid": _int_or_none(obj.get("_UID")),
            "unit": _journal_text(obj.get("_SYSTEMD_UNIT")) or None,
            "message": _cut(_journal_text(obj.get("MESSAGE"))),
            "fields": fields}


def journalctl_argv(q):
    lowest = max(_LEVEL_TO_PRIORITY[n] for n in q["levels"])
    # --all: without it journalctl writes fields over 4 KB (long messages) as null
    argv = ["journalctl", "-o", "json", "-r", "--no-pager", "--all",
            "--since=@%d" % math.floor(q["since"]), "--until=@%d" % math.ceil(q["until"])]
    if q["pid"] is not None:
        argv.append("_PID=%d" % q["pid"])
    return argv + ["-p", "0..%d" % lowest]


def _unified_time(stamp):
    # "2026-12-21 10:42:11.794303+0100"
    try:
        base = time.strptime(stamp[:19], "%Y-%m-%d %H:%M:%S")
        rest = stamp[19:]
        frac = 0.0
        if rest.startswith("."):
            digits = re.match(r"\.(\d+)", rest).group(1)
            frac = int(digits) / (10 ** len(digits))
            rest = rest[1 + len(digits):]
        sign = -1 if rest[:1] == "-" else 1
        offset = sign * (int(rest[1:3]) * 3600 + int(rest[3:5]) * 60) if rest else None
    except (ValueError, AttributeError):
        return 0.0
    if offset is None:
        return time.mktime(base) + frac
    return calendar.timegm(base) - offset + frac


def unified_entry(obj, users):
    """One `log show --style ndjson` object as a log entry."""
    path = obj.get("processImagePath") or ""
    fields = {}
    for key in _UNIFIED_FIELDS:
        value = obj.get(key)
        if value not in (None, ""):
            fields[key] = _cut(str(value), LOG_MAX_FIELD_VALUE)
    message = obj.get("eventMessage")
    return {"id": "%s:%s" % (obj.get("machTimestamp", ""), obj.get("processID", "")),
            "time": _unified_time(str(obj.get("timestamp", ""))),
            "level": _UNIFIED_LEVELS.get(str(obj.get("messageType", "")).lower(), "info"),
            "source": os.path.basename(path) if isinstance(path, str) else "",
            "pid": _int_or_none(obj.get("processID")),
            "user": _user_name(_int_or_none(obj.get("userID")), users),
            "uid": _int_or_none(obj.get("userID")),
            "unit": obj.get("subsystem") or None,
            "message": _cut(message if isinstance(message, str) else ""),
            "fields": fields}


def _predicate_text(text):
    return '"%s"' % text.replace("\\", "\\\\").replace('"', '\\"')


def unified_types(q):
    """The macOS message types for the query's levels (macOS has no warning level)."""
    return {t for t, level in _UNIFIED_LEVELS.items() if level in q["levels"]}


def unified_predicate(q):
    """The `log show --predicate` for the query's levels, text (text mode) and PID; "" for none."""
    parts = []
    types = unified_types(q)
    if types != set(_UNIFIED_LEVELS):
        parts.append("(%s)" % " OR ".join("messageType == %s" % t for t in sorted(types)))
    if q["q"] and q["mode"] == "text":
        lit = _predicate_text(q["q"])
        parts.append("(eventMessage CONTAINS[c] %s OR process CONTAINS[c] %s OR subsystem "
                     "CONTAINS[c] %s)" % (lit, lit, lit))
    if q["pid"] is not None:
        parts.append("processID == %d" % q["pid"])
    return " AND ".join(parts)


def unified_argv(q, start, end):
    argv = ["/usr/bin/log", "show", "--style", "ndjson", "--no-pager", "--start", "@%d" % start,
            "--end", "@%d" % end]
    if "info" in q["levels"]:
        argv.append("--info")
    if "debug" in q["levels"]:
        argv.append("--debug")
    predicate = unified_predicate(q)
    if predicate:
        argv += ["--predicate", predicate]
    return argv


def syslog_entry(line, offset, now):
    """One /var/log/syslog or messages line as a log entry, or None when it doesn't parse (a
    time stamp out of range included)."""
    try:
        stamped = _syslog_time(line, now)
    except (ValueError, OverflowError, OSError):
        return None
    if stamped is None:
        return None
    t, host, rest = stamped
    tag = _SYSLOG_TAG.match(rest)
    source, pid, message = (tag.group(1), _int_or_none(tag.group(2)), tag.group(3)) if tag \
        else ("", None, rest)
    return {"id": "f:%d" % offset, "time": t, "level": "info", "source": source, "pid": pid,
            "user": None, "uid": None, "unit": None, "message": _cut(message),
            "fields": {"host": host}}


def _syslog_time(line, now):
    """(time, host, rest) of a syslog line, else None."""
    m = _SYSLOG_ISO.match(line)
    if m:
        y, mo, d, hh, mm, ss, frac, zone, host, rest = m.groups()
        parts = (int(y), int(mo), int(d), int(hh), int(mm), int(ss))
        if zone in (None, ""):
            t = time.mktime(parts + (0, 0, -1))
        else:
            off = 0
            if zone != "Z":
                z = zone.replace(":", "")
                off = (1 if z[0] == "+" else -1) * (int(z[1:3]) * 3600 + int(z[3:5]) * 60)
            t = calendar.timegm(parts + (0, 0, 0)) - off
        t += float(frac) if frac else 0.0
    else:
        m = _SYSLOG_BSD.match(line)
        if not m or m.group(1) not in _MONTHS:
            return None
        mon, d, hh, mm, ss, host, rest = m.groups()
        year = time.localtime(now).tm_year
        fields = (year, _MONTHS.index(mon) + 1, int(d), int(hh), int(mm), int(ss), 0, 0, -1)
        t = time.mktime(fields)
        if t > now + 86400:  # December lines read in January
            t = time.mktime((year - 1,) + fields[1:])
    return t, host, rest


def _line_end(f, at, block=65536):
    """The offset just past the newline that ends the line holding byte `at` (or the file's
    end)."""
    f.seek(at)
    while True:
        chunk = f.read(block)
        if not chunk:
            return f.tell()
        cut = chunk.find(b"\n")
        if cut >= 0:
            return f.tell() - len(chunk) + cut + 1


def _lines_backwards(path, block=65536, below=None):
    """(offset, line) from the end of a text file (a path, or a file open for binary reading)
    to its start; with `below`, only the lines that start before that offset."""
    with (_kept_open(path) if hasattr(path, "read") else open(path, "rb")) as f:
        f.seek(0, os.SEEK_END)
        pos = f.tell()
        if below is not None:
            pos = _line_end(f, min(below, pos) - 1) if below > 0 else 0
        # The line not yet ended (read backwards, its start not reached) is kept to its first
        # LOG_LINE_MAX bytes, its true length counted apart: a huge line costs time in
        # proportion to its size, and bounded memory.
        tail, tail_len = b"", 0
        while pos > 0:
            step = min(block, pos)
            pos -= step
            f.seek(pos)
            chunk = f.read(step) + tail
            lines = chunk.split(b"\n")
            tail_len = len(lines[0]) if len(lines) > 1 else step + tail_len
            tail = lines[0].lstrip(b"\x00")[:LOG_LINE_MAX]  # NULs: copytruncate's hole
            at = pos + tail_len + 1
            starts = []
            for part in lines[1:]:
                starts.append((at, part))
                at += len(part) + 1
            for start, part in reversed(starts):
                if part:
                    yield start, part.decode("utf-8", "replace")
        if tail:
            yield 0, tail.decode("utf-8", "replace")


class _kept_open:
    """`with` for a file someone else closes."""

    def __init__(self, f):
        self.f = f

    def __enter__(self):
        return self.f

    def __exit__(self, *exc):
        return False


_LEVEL_WORDS = (
    ("critical", re.compile(r"\b(panic|fatal|emerg(ency)?|crit(ical)?|alert)\b", re.I)),
    ("error", re.compile(r"\b(err(or)?s?|fail(ed|ure|s)?|denied|refused|segfault)\b", re.I)),
    ("warning", re.compile(r"\b(warn(ing)?s?)\b", re.I)),
    ("debug", re.compile(r"\b(debug|trace)\b", re.I)),
)


def guess_level(text):
    """A level for a line that has none (a plain log file), from the words in it."""
    for level, words in _LEVEL_WORDS:
        if words.search(text[:LOG_MAX_MESSAGE]):
            return level
    return "info"


# Other time stamps that start lines of plain log files (macOS install.log, wifi.log and the
# like): "2026-10-30 13:31:34+01 ...", "Mon Dec 21 00:30:13.277 ...".
_PLAIN_ISO = re.compile(r"^(\d{4})-(\d\d)-(\d\d)[ T](\d\d):(\d\d):(\d\d)([.,]\d+)?"
                        r" ?(Z|[+-]\d\d(?::?\d\d)?)?\s+(.*)$", re.S)
_PLAIN_BSD = re.compile(r"^(?:(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) )?([A-Z][a-z]{2}) +(\d{1,2}) "
                        r"(\d\d):(\d\d):(\d\d)(\.\d+)?\s+(.*)$", re.S)
_HOST_TAG = re.compile(r"^(\S{1,255}) ([^\s:\[]{1,64})\[(\d+)\]: ?(.*)$", re.S)


def _plain_time(line, now):
    """(time, rest) for a line that starts with one of the other time stamps, else None."""
    m = _PLAIN_ISO.match(line)
    if m:
        y, mo, d, hh, mm, ss, frac, zone, rest = m.groups()
        parts = (int(y), int(mo), int(d), int(hh), int(mm), int(ss))
        if not (1 <= parts[1] <= 12 and 1 <= parts[2] <= 31 and parts[3] < 24 and parts[4] < 60
                and parts[5] < 61):
            return None
        if not zone:
            t = time.mktime(parts + (0, 0, -1))
        else:
            off = 0
            if zone != "Z":
                z = zone.replace(":", "")
                off = (1 if z[0] == "+" else -1) * (int(z[1:3]) * 3600 + int(z[3:5] or 0) * 60)
            t = calendar.timegm(parts + (0, 0, 0)) - off
        return t + (float("0." + frac[1:]) if frac else 0.0), rest
    m = _PLAIN_BSD.match(line)
    if m and m.group(1) in _MONTHS:
        mon, d, hh, mm, ss, frac, rest = m.groups()
        year = time.localtime(now).tm_year
        fields = (year, _MONTHS.index(mon) + 1, int(d), int(hh), int(mm), int(ss), 0, 0, -1)
        t = time.mktime(fields)
        if t > now + 86400:  # December lines read in January
            t = time.mktime((year - 1,) + fields[1:])
        return t + (float(frac) if frac else 0.0), rest
    return None


def file_line_entry(line, offset, now):
    """A line of a file in /var/log as an entry: syslog lines get their time and source, lines
    with another time stamp their time (and source when a [pid] shows it), other lines no time
    (None). The level is guessed from the words."""
    e = syslog_entry(line, offset, now)
    if e is not None and not e["source"]:
        e = None  # no "program:" after the word taken for a host: an app log, read as plain
    if e is None:
        e = {"id": "f:%d" % offset, "time": None, "level": "info", "source": "", "pid": None,
             "user": None, "uid": None, "unit": None, "message": _cut(line), "fields": {}}
        try:
            stamped = _plain_time(line, now)
        except (ValueError, OverflowError, OSError):
            stamped = None  # a time stamp out of range: a line without a time
        if stamped is not None:
            e["time"], rest = stamped
            tag = _HOST_TAG.match(rest)
            if tag:
                e["fields"] = {"host": tag.group(1)}
                e["source"], e["pid"], rest = tag.group(2), int(tag.group(3)), tag.group(4)
            e["message"] = _cut(rest)
    e["level"] = guess_level(e["message"])
    return e


def _gz_readline(text, notes):
    """At most LOG_LINE_MAX bytes of the next line of a .gz file; b"" at its end, and also
    where it is cut short or damaged (with a note): what came before is still searched."""
    try:
        return text.readline(LOG_LINE_MAX)
    except (OSError, EOFError, zlib.error):
        if LOG_GZ_DAMAGED_TEXT not in notes:
            notes.append(LOG_GZ_DAMAGED_TEXT)
        return b""


def _refuse_binary_file(f):
    """LogsError 415 when a plain file isn't text (its start, or its end when the start is all
    NUL bytes, as copytruncate leaves it)."""
    head = f.read(65536)
    if not head.strip(b"\x00"):
        f.seek(max(0, os.fstat(f.fileno()).st_size - 4096))
        head = f.read(4096)
    _refuse_binary(head)


def _refuse_binary(head):
    """LogsError 415 when the first bytes of a file hold NUL bytes (after any leading ones,
    which logrotate's copytruncate leaves): it isn't text."""
    if b"\x00" in head.lstrip(b"\x00")[:4096]:
        raise LogsError(415, "not_text", "This file isn't text (it holds binary data), so it "
                                         "can't be searched.")


def list_log_files(root=LOG_FILES_ROOT, depth=LOG_FILES_DEPTH, limit=LOG_FILES_MAX):
    """The readable regular files in `root` and its folders `depth` deep, no links followed, in
    path order, at most `limit`: [{path (relative), size, mtime, gz}]."""
    out = []
    # Breadth first (the folder's own files before those in its folders), so when the cap is
    # reached it is deep rotated files that are left out, not the main logs. journald's folder
    # holds only binary files.
    level_folders = [(root, "")]
    for level in range(depth + 1):
        deeper = []
        for folder, rel in level_folders:
            deeper += _list_folder(folder, rel, level < depth, out, limit)
            if len(out) >= limit:
                return out
        level_folders = deeper
    return out


def _list_folder(folder, rel, into, out, limit):
    """Appends the readable files of one folder to `out`; returns its folders to list next."""
    folders = []
    try:
        with os.scandir(folder) as it:
            items = sorted(it, key=lambda d: d.name)
    except OSError:
        return folders
    for d in items:
        if len(out) >= limit:
            return folders
        name = d.name if not rel else rel + "/" + d.name
        try:
            if d.is_symlink():
                continue
            if d.is_dir(follow_symlinks=False):
                if into and not (not rel and d.name == "journal") and not _CONTROL.search(name):
                    folders.append((d.path, name))
                continue
            if not d.is_file(follow_symlinks=False) or not os.access(d.path, os.R_OK):
                continue
            st = d.stat(follow_symlinks=False)
        except OSError:
            continue
        if _CONTROL.search(name):
            continue
        out.append({"path": name, "size": st.st_size, "mtime": st.st_mtime,
                    "gz": name.endswith(".gz")})
    return folders


def open_log_file(root, rel):
    """`rel` inside `root` opened for binary reading, one folder at a time with no link
    followed anywhere (O_NOFOLLOW); LogsError 404 for a link, a missing or a non-regular file."""
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
    gone = LogsError(404, "not_found", "That file isn't in %s (any more)." % root)
    parts = rel.split("/")
    try:
        # the root itself may be a link (log2ram and the like); nothing under it may
        fd = os.open(root, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
                     | getattr(os, "O_CLOEXEC", 0))
    except OSError:
        raise gone from None
    try:
        for part in parts[:-1]:
            nxt = os.open(part, flags | getattr(os, "O_DIRECTORY", 0), dir_fd=fd)
            os.close(fd)
            fd = nxt
        file_fd = os.open(parts[-1], flags | getattr(os, "O_NONBLOCK", 0), dir_fd=fd)
    except OSError as exc:
        if exc.errno in (errno.EACCES, errno.EPERM):
            raise LogsError(403, "forbidden", "That file can't be read by the account "
                                              "SimpleAdmin runs as.") from None
        raise gone from None
    finally:
        os.close(fd)
    if not stat.S_ISREG(os.fstat(file_fd).st_mode):
        os.close(file_fd)
        raise gone
    return os.fdopen(file_fd, "rb")


def _in_range(t, q):
    return min(max(t, q["since"]), q["until"])


def _borrow_time(waiting, t, q):
    """Empties `waiting` (untimed cut entries), each given the time t within q's range."""
    held = list(waiting)
    waiting.clear()
    for e in held:
        e["time"] = _in_range(t, q)
        yield e


class LogCutLine(str):
    """The start of a line longer than run_lines keeps; size is its whole length in bytes."""
    size = 0


_CUT_FIRST_PART = 2000  # characters of a too-large entry's message shown
_CUT_HOLD_MAX = 50  # untimed cut entries held for the next entry's time at most
LOG_CUT_NOTE = ("%d %s too large to show whole: shown with the start of the message, and "
                "what else could be read.")
_JSON_DECODER = json.JSONDecoder()
_JSON_SPACE = re.compile(r"[ \t\r\n]*")


def _cut_string(text, pos):
    """The start of a JSON string that begins at text[pos] and is cut short: at most
    _CUT_FIRST_PART characters, read from a bounded slice."""
    part = text[pos:pos + 6 * _CUT_FIRST_PART]
    for end in range(len(part), max(len(part) - 6, -1), -1):  # an escape cut in two
        try:
            return json.loads('"%s"' % part[:end])[:_CUT_FIRST_PART]
        except ValueError:
            continue
    return ""


def _cut_json(text, keys, message_key):
    """What can be read from the start of a JSON object cut short: its top-level `keys` that
    are whole (read in order, as a JSON reader would, so text inside a value can never pass for
    a field), and message_key's value as far as it goes. Each value is read once: linear."""
    obj, first, seen = {}, "", set()
    pos = _JSON_SPACE.match(text).end()
    if text[pos:pos + 1] == "{":
        pos += 1
        while True:
            pos = _JSON_SPACE.match(text, pos).end()
            if text[pos:pos + 1] == ",":
                pos = _JSON_SPACE.match(text, pos + 1).end()
            try:
                key, pos = _JSON_DECODER.raw_decode(text, pos)
            except ValueError:
                break
            pos = _JSON_SPACE.match(text, pos).end()
            if not isinstance(key, str) or text[pos:pos + 1] != ":":
                break
            pos = _JSON_SPACE.match(text, pos + 1).end()
            try:
                value, pos = _JSON_DECODER.raw_decode(text, pos)
            except ValueError:  # cut inside this value: nothing after it can be read
                if key == message_key and text[pos:pos + 1] == '"':
                    first = _cut_string(text, pos + 1)
                break
            if key == message_key:
                first = value[:_CUT_FIRST_PART] if isinstance(value, str) else ""
            elif key in seen:  # twice: neither can be trusted
                obj.pop(key, None)
            elif key in keys:
                obj[key] = value
            seen.add(key)
    obj[message_key] = first
    return obj


def _cut_message(line, first):
    text = "Entry too large to show (%d KB)" % (line.size // 1024)
    return text + "; first part: " + first if first else text


# journald sets the _ and __ fields itself (a program can't); SYSLOG_PID is the program's say,
# so it never names a cut entry's process
_JOURNAL_CUT_KEYS = ("__CURSOR", "__REALTIME_TIMESTAMP", "PRIORITY", "_PID", "_UID",
                     "SYSLOG_IDENTIFIER", "_COMM", "_SYSTEMD_UNIT")
_UNIFIED_CUT_KEYS = ("timestamp", "messageType", "processImagePath", "processID", "userID",
                     "subsystem", "category", "machTimestamp", "eventType")


def _most_severe(levels):
    return next((level for level in LOG_LEVELS if level in levels), "info")


def journald_cut_entry(line, users, levels=LOG_LEVELS):
    """A placeholder entry for a journalctl JSON line cut short (a LogCutLine). journalctl
    chose it for one of `levels`: with its PRIORITY past the cut, it gets the most severe."""
    obj = _cut_json(line, _JOURNAL_CUT_KEYS, "MESSAGE")
    e = journald_entry(obj, users)
    priority = obj.get("PRIORITY")
    if not isinstance(priority, (str, int)) or _journal_priority(priority) is None:
        e["level"] = _most_severe(levels)  # missing, several or unusable
    e["message"] = _cut_message(line, obj["MESSAGE"])
    e["cut"] = True
    e["unread"] = [name for name, key in (("pid", "_PID"), ("user", "_UID"),
                                          ("source", "SYSLOG_IDENTIFIER"),
                                          ("unit", "_SYSTEMD_UNIT")) if key not in obj]
    return e


def unified_cut_entry(line, users, levels=LOG_LEVELS):
    """A placeholder entry for a `log show` JSON line cut short (a LogCutLine), as above."""
    obj = _cut_json(line, _UNIFIED_CUT_KEYS, "eventMessage")
    e = unified_entry(obj, users)
    kind = obj.get("messageType")
    if not isinstance(kind, str) or kind.lower() not in _UNIFIED_LEVELS:
        e["level"] = _most_severe(levels)
    e["message"] = _cut_message(line, obj["eventMessage"])
    e["cut"] = True
    e["unread"] = [name for name, key in (("pid", "processID"), ("user", "userID"),
                                          ("source", "processImagePath"),
                                          ("unit", "subsystem")) if key not in obj]
    return e


def run_lines(argv, deadline, stop=None, line_max=_STREAM_LINE_MAX):
    """The lines a tool prints, read as they come; LogsTimeUp at the deadline, or within about a
    second of the `stop` event being set (even while the tool prints nothing). Closing the
    generator (enough found) ends the tool. A tool that prints nothing and fails is a LogsError
    (502) with what it said, not an empty log. At most line_max bytes of a line are kept (a local
    user can write a journald entry of hundreds of MB): the rest is skipped, and that line comes
    as a LogCutLine, so the lines after it still come."""
    errors = tempfile.TemporaryFile()
    proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=errors, env=_TOOL_ENV, close_fds=True)
    buf = bytearray()
    size = 0  # bytes of the current line, kept or not

    def line():
        text = buf.decode("utf-8", "replace")
        if size <= line_max:
            return text
        text = LogCutLine(text)
        text.size = size
        return text
    printed = False
    try:
        fd = proc.stdout.fileno()
        while True:
            left = deadline - time.monotonic()
            if left <= 0 or (stop is not None and stop.is_set()):
                raise LogsTimeUp()
            ready, _, _ = select.select([fd], [], [], min(left, 1.0))
            if not ready:
                continue
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            printed = True
            start = 0
            while True:  # newlines are looked for in the new chunk only
                nl = chunk.find(b"\n", start)
                piece = chunk[start:] if nl < 0 else chunk[start:nl]
                size += len(piece)
                buf += piece[:max(line_max - len(buf), 0)]
                if nl < 0:
                    break
                yield line()
                buf, size, start = bytearray(), 0, nl + 1
        if size:
            yield line()
        if proc.wait() != 0 and not printed:
            errors.seek(0)
            said = " ".join(errors.read(400).decode("utf-8", "replace").split())
            raise LogsError(502, "failed", "The system log tool failed (%s)%s" % (
                os.path.basename(argv[0]), ": " + said if said else "."))
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.stdout.close()
        proc.wait()
        errors.close()


class Logs:
    """The system log, searched newest first (docs/api.md "Logs")."""

    def __init__(self, platform=None, elevated=False, lines=run_lines, has_journald=None,
                 files=LOG_SYSLOG_FILES, clock=time.monotonic, window_lines=_WINDOW_LINES,
                 max_searches=LOG_MAX_SEARCHES, slot_wait=LOG_SLOT_WAIT_S,
                 log_root=LOG_FILES_ROOT, max_follows=LOG_MAX_FOLLOWS,
                 follow_queue=LOG_FOLLOW_QUEUE):
        self._log_root = log_root
        self._follow_slots = threading.BoundedSemaphore(max_follows)
        self._follow_queue = follow_queue
        self._slot_wait = slot_wait
        self._waiting_lock = threading.Lock()
        self._platform = platform or sys.platform
        self._window_lines = window_lines
        self._slots = {"slots": threading.BoundedSemaphore(max_searches), "waiting": 0}
        # Counting for the overview has slots (and waiting places) of its own, so it never holds
        # up a search, and a newer count from the same page stops the older one.
        self._summary_slots = {"slots": threading.BoundedSemaphore(max_searches), "waiting": 0}
        self._summary_stops = {}
        self._elevated = elevated
        self._lines = lines
        self._files = files
        self._clock = clock
        if has_journald is None:
            has_journald = (self._platform.startswith("linux")
                            and os.path.isdir("/run/systemd/journal"))
        self._journald = has_journald
        self._users = {}

    def _kind(self):
        if self._platform == "darwin":
            return "unified", None
        if self._journald:
            return "journald", None
        for path in self._files:
            if os.path.isfile(path):
                return "file", path
        return None, None

    def search(self, q):
        return self._run(q, lambda entries, deadline: log_page(entries, q, deadline=deadline),
                         lambda: _page([], False, None, None, q, None), self._slots)

    def summary(self, q, owner=None, cap=LOG_SUMMARY_CAP):
        """Counts over the whole range (log_summary), read from the newest entry down. A newer
        summary for the same `owner` (a login) stops this one."""
        q = dict(q, skip=0, before=None)
        stop = threading.Event()
        with self._waiting_lock:
            older = self._summary_stops.pop(owner, None)
            if older is not None:
                older.set()
            if len(self._summary_stops) >= 256:
                self._summary_stops.clear()
            self._summary_stops[owner] = stop
        try:
            return self._run(q, lambda entries, deadline: log_summary(entries, q, deadline, cap,
                                                                      stop),
                             lambda: log_summary(iter(()), q), self._summary_slots, stop,
                             lambda: dict(log_summary(iter(()), q), partial=True,
                                          partial_reason="stopped"))
        finally:
            with self._waiting_lock:
                if self._summary_stops.get(owner) is stop:
                    del self._summary_stops[owner]

    def follow(self, q, record=None):
        """A LogFollow of the new entries that match q (its time range left out), from now on.
        LogsError 503 when LOG_MAX_FOLLOWS are open already, 404 with no log, 400 for a .gz."""
        if not self._follow_slots.acquire(blocking=False):
            raise LogsError(503, "busy", "%d logs are followed already: stop one first."
                            % LOG_MAX_FOLLOWS)
        try:
            return self._follow(follow_query(q), record)
        except BaseException:
            self._follow_slots.release()
            raise

    def _follow(self, q, record):
        elevated = self._elevated() if callable(self._elevated) else self._elevated
        release = self._follow_slots.release
        if q["source"] == "simpleadmin":
            info = {"source": "simpleadmin", "kind": "simpleadmin", "elevated": True, "notes": []}
            return LogFollow(q, _RecordFeed(record or activity_record), info, release,
                             self._follow_queue)
        if q["source"] == "file":
            if q["file"].endswith(".gz"):
                raise LogsError(400, "not_followable",
                                "A compressed file doesn't change: search it instead.")
            if q["file"] not in {f["path"] for f in list_log_files(self._log_root)}:
                raise LogsError(404, "not_found",
                                "That file isn't in %s (any more)." % self._log_root)
            root, rel = self._log_root, q["file"]
            with open_log_file(root, rel) as peek:
                _refuse_binary_file(peek)  # as a search would
            feed = _FileFeed(lambda: open_log_file(root, rel),
                             lambda line, at: file_line_entry(line, at, time.time()))
            info = {"source": "file", "kind": "logfile", "file": rel, "elevated": True,
                    "notes": []}
            return LogFollow(q, feed, info, release, self._follow_queue)
        kind, path = self._kind()
        if kind is None:
            raise LogsError(404, "no_log", LOG_NONE_TEXT)
        info = {"source": "system", "kind": kind, "elevated": bool(elevated),
                "notes": [] if elevated else [LOG_NOT_ELEVATED_TEXT]}
        if kind == "file":
            folder, name = os.path.split(path)
            feed = _FileFeed(lambda: open_log_file(folder, name),
                             lambda line, at: syslog_entry(line, at, time.time()))
            return LogFollow(q, feed, info, release, self._follow_queue)
        if kind == "unified" and not unified_types(q):
            # only "warning" asked for, which macOS doesn't have: nothing will ever match
            return LogFollow(q, _NoFeed(), info, release, self._follow_queue)
        users = self._users
        if kind == "journald":
            parse = lambda obj: journald_entry(obj, users)  # noqa: E731
        else:
            def parse(obj):
                if "timestamp" not in obj or obj.get("eventType", "logEvent") != "logEvent":
                    return None
                return unified_entry(obj, users)
        return LogFollow(q, _StreamFeed(follow_argv(kind, q), parse), info, release,
                         self._follow_queue)

    def files(self):
        """The files in /var/log that can be searched (source=file)."""
        return {"root": self._log_root, "files": list_log_files(self._log_root)}

    def _run(self, q, use, empty, pool, stop=None, stopped=None):
        if q["source"] == "file":
            return self._run_file(q, use, pool, stop, stopped)
        kind, path = self._kind()
        elevated = self._elevated() if callable(self._elevated) else self._elevated
        notes = [] if elevated else [LOG_NOT_ELEVATED_TEXT]
        if kind is None:
            page = empty()
            notes.append(LOG_NONE_TEXT)
        else:
            # Every search ends by its deadline, so waiting here is bounded; only a few wait.
            slots = pool["slots"]
            if self._wait(pool, stop) is None:  # stopped while waiting: nothing read
                page = stopped()
                page.update(source="system", kind=kind, elevated=bool(elevated), notes=notes)
                return page
            try:
                deadline = self._clock() + LOG_READ_LIMIT_S
                source = {"journald": self._journald_entries, "unified": self._unified_entries,
                          "file": self._file_entries}[kind]
                cut = {"n": 0}
                page = use(source(q, deadline, path, stop, cut),
                           time.monotonic() + LOG_READ_LIMIT_S)
            finally:
                slots.release()
            if cut["n"]:
                notes.append(LOG_CUT_NOTE % (cut["n"], "entry was" if cut["n"] == 1
                                             else "entries were"))
        page.update(source="system", kind=kind, elevated=bool(elevated), notes=notes)
        return page

    def _run_file(self, q, use, pool, stop, stopped):
        """A file in /var/log: only one in the current listing, opened with no link followed."""
        if q["file"] not in {f["path"] for f in list_log_files(self._log_root)}:
            raise LogsError(404, "not_found", "That file isn't in %s (any more)." % self._log_root)
        notes = []
        f = open_log_file(self._log_root, q["file"])
        try:
            if q["file"].endswith(".gz"):
                head = b""
                with gzip.GzipFile(fileobj=f, mode="rb") as peek:
                    try:
                        while len(head) < 65536:
                            piece = peek.read(4096)
                            if not piece:
                                break
                            head += piece
                    except EOFError:
                        pass  # cut short (still being written): the rest says so later
                    except (OSError, zlib.error):
                        if not head:
                            raise LogsError(415, "not_text",
                                            "This file isn't a readable gzip file.") from None
                _refuse_binary(head)
            else:
                _refuse_binary_file(f)
            got = self._wait(pool, stop)
            if got is None:
                page = stopped()
            else:
                try:
                    deadline = self._clock() + LOG_READ_LIMIT_S
                    gz = q["file"].endswith(".gz")
                    reader = (self._gz_entries if gz else self._plain_entries)(
                        q, deadline, f, stop, notes)
                    page = use(reader, time.monotonic() + LOG_READ_LIMIT_S)
                finally:
                    pool["slots"].release()
        finally:
            f.close()
        shown = page.get("entries")
        if (shown is None and page.get("untimed")) or any(e["time"] is None for e in shown or ()):
            notes.append(LOG_UNTIMED_TEXT)
        page.update(source="file", kind="logfile", file=q["file"], elevated=True, notes=notes)
        return page

    def _wait(self, pool, stop):
        """A slot of `pool`: True, or None when stopped first; LogsError 503 when busy."""
        slots = pool["slots"]
        # A count that just stopped an older one may find that one still holding a waiting
        # place: stopped waits leave within 0.1 s, so a count looks again for a moment.
        ends = time.monotonic() + (0.5 if stop is not None else 0)
        while True:
            with self._waiting_lock:
                crowded = pool["waiting"] >= LOG_MAX_WAITING
                pool["waiting"] += not crowded
            if not crowded or time.monotonic() >= ends:
                break
            time.sleep(0.05)
        got = False
        if not crowded:
            try:
                got = self._acquire(slots, stop)
            finally:
                with self._waiting_lock:
                    pool["waiting"] -= 1
        if got is False:
            raise LogsError(503, "busy", "Other searches of the system log are still running. "
                                         "Try again in a moment.")
        return got

    def _plain_entries(self, q, deadline, f, stop, notes):
        now = time.time()
        reached = q["until"]
        for offset, line in _lines_backwards(f, below=q["before"]):
            if self._clock() > deadline or (stop is not None and stop.is_set()):
                raise LogsTimeUp(reached=reached, before=offset + 1)  # this line not read
            line = line.lstrip("\x00")
            if not line:
                continue
            e = file_line_entry(line, offset, now)
            if e["time"] is not None:
                reached = min(reached, e["time"])
                if e["time"] < q["since"] - 60:  # timed lines are in order, give or take
                    return
            yield e

    def _gz_entries(self, q, deadline, f, stop, notes):
        """A compressed file can only be read forwards: each pass keeps the newest
        window_lines lines below `before` (a line number) and gives them newest first; the next
        pass reads up to the oldest of them. At most LOG_GZ_MAX_BYTES of text are read."""
        now = time.time()
        below = q["before"] if q["before"] is not None else math.inf
        reached = q["until"]
        while below > 0:
            window = collections.deque(maxlen=self._window_lines)
            f.seek(0)
            read = 0
            # A time-up in a pass has given nothing of it yet: the next page goes on from where
            # the last pass ended (the file's end on the first pass: that page is then stuck,
            # not short).
            late = LogsTimeUp(reached=reached, before=below if below != math.inf else sys.maxsize)
            kept = 0  # bytes in the window
            with gzip.GzipFile(fileobj=f, mode="rb") as text:
                number = -1
                while True:
                    # At most LOG_LINE_MAX bytes of a line are kept; the rest is read in pieces
                    # of that size and skipped, counted against the cap and the deadline.
                    raw = _gz_readline(text, notes)
                    if not raw:
                        break
                    number += 1
                    if number >= below:  # given by the last pass: don't read it again
                        break
                    read += len(raw)
                    # NULs at the start (copytruncate's hole) are skipped, piece by piece
                    while raw and not raw.lstrip(b"\x00") and not raw.endswith(b"\n") \
                            and read <= LOG_GZ_MAX_BYTES:
                        raw = _gz_readline(text, notes)
                        read += len(raw)
                    raw = raw.lstrip(b"\x00")
                    rest = raw
                    while not rest.endswith(b"\n") and read <= LOG_GZ_MAX_BYTES:
                        rest = _gz_readline(text, notes)
                        if not rest:
                            break
                        read += len(rest)
                        if self._late(deadline, stop):
                            raise late
                    if read > LOG_GZ_MAX_BYTES:
                        if LOG_GZ_CUT_TEXT not in notes:
                            notes.append(LOG_GZ_CUT_TEXT)
                        break
                    if number % 4096 == 0 and self._late(deadline, stop):
                        raise late
                    # Only the start of a line is shown (LOG_MAX_MESSAGE): the window keeps that
                    # much, and at most _GZ_WINDOW_BYTES in all.
                    raw = raw[:LOG_MAX_MESSAGE + 1024]
                    if len(window) == window.maxlen:
                        kept -= len(window[0][1])
                    window.append((number, raw))
                    kept += len(raw)
                    while kept > _GZ_WINDOW_BYTES:
                        kept -= len(window.popleft()[1])
            if not window:
                return
            for number, raw in reversed(window):
                if self._clock() > deadline or (stop is not None and stop.is_set()):
                    raise LogsTimeUp(reached=reached, before=number + 1)
                line = raw.rstrip(b"\r\n").decode("utf-8", "replace")
                if not line:
                    continue
                e = file_line_entry(line, number, now)
                if e["time"] is not None:
                    reached = min(reached, e["time"])
                    if e["time"] < q["since"] - 60:
                        return
                yield e
            below = window[0][0]

    def _late(self, deadline, stop):
        return self._clock() > deadline or (stop is not None and stop.is_set())

    def _acquire(self, slots, stop):
        """A slot within slot_wait: True, False (none came free) or None (stopped first). A
        stopped wait gives its place up at once, so stale counts can't crowd out the newest."""
        if stop is None:
            return slots.acquire(timeout=self._slot_wait)
        ends = time.monotonic() + self._slot_wait
        while not stop.is_set():
            left = ends - time.monotonic()
            if left <= 0:
                return False
            if slots.acquire(timeout=min(left, 0.1)):
                if stop.is_set():
                    slots.release()
                    return None
                return True
        return None

    def _journald_entries(self, q, deadline, _path, stop=None, cut=None):
        lines = self._lines(journalctl_argv(q), deadline, stop)
        reached = q["until"]
        prev, waiting = None, []  # untimed cut entries waiting for the next entry's time
        try:
            for line in lines:
                if isinstance(line, LogCutLine):  # shown shortened, never dropped
                    e = journald_cut_entry(line, self._users, q["levels"])
                    if cut is not None:
                        cut["n"] += 1
                    if not e["time"]:
                        # its time was past the cut: the time of the entry before it (or, for
                        # the first, after it), within the range
                        e["time_unread"] = True
                        if prev is None:
                            waiting.append(e)
                            if len(waiting) >= _CUT_HOLD_MAX:
                                yield from _borrow_time(waiting, q["until"], q)
                            continue
                        e["time"] = _in_range(prev, q)
                    yield e
                    continue
                try:
                    obj = json.loads(line)
                except ValueError:
                    continue
                if isinstance(obj, dict):
                    e = journald_entry(obj, self._users)
                    prev = e["time"]
                    reached = min(reached, e["time"])
                    yield e  # first: the held ones come after the real entry at their time
                    yield from _borrow_time(waiting, prev, q)
            yield from _borrow_time(waiting, q["until"], q)  # nothing with a time came
        except LogsTimeUp:
            yield from _borrow_time(waiting, q["until"], q)
            raise LogsTimeUp(reached=reached) from None
        finally:
            close = getattr(lines, "close", None)
            if close:
                close()

    def _unified_entries(self, q, deadline, _path, stop=None, cut=None):
        end = math.ceil(q["until"])
        floor = math.floor(q["since"])
        if not unified_types(q):
            return  # only "warning" asked for, which macOS doesn't have
        span = _WINDOW_FIRST_S
        ceiling = _WINDOW_MAX_S  # lowered when a window printed too much
        upper = None  # entries at or after this time came in the previous window
        while end >= floor:
            start = max(floor, end - span)
            began = self._clock()
            found = []
            try:
                window = self._window(unified_argv(q, start, end), deadline, span > 1, stop)
            except LogsTimeUp:
                raise LogsTimeUp(reached=min(end, q["until"])) from None  # this window unread
            if window is None:  # too much in this window: read it again in smaller pieces
                ceiling = span = max(1, span // 2)
                continue
            prev, waiting = None, []  # as in _journald_entries, in log show's (oldest first) order
            for line in window:
                if isinstance(line, LogCutLine) and line.startswith("{"):
                    e = unified_cut_entry(line, self._users, q["levels"])
                    if cut is not None:
                        cut["n"] += 1
                    if not e["time"]:
                        e["time_unread"] = True
                        if prev is None:
                            waiting.append(e)
                            if len(waiting) >= _CUT_HOLD_MAX:
                                found.extend(_borrow_time(waiting, min(end, q["until"]), q))
                        else:
                            e["time"] = _in_range(prev, q)
                            found.append(e)
                        continue
                    if upper is not None and e["time"] >= upper:
                        continue  # came in the previous window
                    found.append(e)
                    continue
                if not line.startswith("{"):
                    continue
                try:
                    obj = json.loads(line)
                except ValueError:
                    continue
                # log show ends with {"count": n, "finished": 1}, which is no entry
                if not isinstance(obj, dict) or "timestamp" not in obj \
                        or obj.get("eventType", "logEvent") != "logEvent":
                    continue
                e = unified_entry(obj, self._users)
                prev = e["time"]
                # untimed: never taken for a repeat of the last window's
                found.extend(_borrow_time(waiting, prev, q))
                if upper is not None and e["time"] >= upper:
                    continue
                found.append(e)
            found.extend(_borrow_time(waiting, min(end, q["until"]), q))
            # newest first, real entries before borrowed times at the same time; stable
            found.sort(key=lambda e: (e["time"], not e.get("time_unread")), reverse=True)
            yield from found
            if self._clock() > deadline or (stop is not None and stop.is_set()):
                raise LogsTimeUp(reached=start)
            # Each run of log show costs about 0.7 s however short its window, so windows grow
            # while they read quickly; a window that took long keeps its size.
            if self._clock() - began < _WINDOW_QUICK_S:
                span = min(span * 2, ceiling)
            upper = start
            end = start
            if start == floor:
                break

    def _window(self, argv, deadline, capped, stop=None):
        """The lines of one log show run, or None when it printed more than window_lines (only
        when capped: a window of one second is read whole)."""
        lines = self._lines(argv, deadline, stop)
        out = []
        try:
            for line in lines:
                out.append(line)
                if capped and len(out) > self._window_lines:
                    return None
        finally:
            close = getattr(lines, "close", None)
            if close:
                close()
        return out

    def _file_entries(self, q, deadline, path, stop=None, cut=None):
        now = time.time()
        reached = q["until"]
        for offset, line in _lines_backwards(path, below=q["before"]):
            if self._clock() > deadline or (stop is not None and stop.is_set()):
                raise LogsTimeUp(reached=reached, before=offset + 1)  # this line not read
            e = syslog_entry(line, offset, now)
            if e is None:
                continue
            reached = min(reached, e["time"])
            if e["time"] < q["since"] - 60:  # files are in order, give or take a little
                return
            yield e


def record_level(line):
    """The level of one of SimpleAdmin's own console lines."""
    if line.startswith("Error"):
        return "error"
    if line.startswith("Warning") or line.startswith("Refused") or line.startswith("Login failed") \
            or line.startswith("Login refused"):
        return "warning"
    if "couldn't" in line or "failed" in line.split(" (from ")[0].lower():
        return "error"
    return "info"


# The line for an internal error on a request without a session (Handler._dispatch).
OUTSIDE_ERROR_PREFIX = "Warning: internal error on a request from someone not logged in"


class ActivityRecord:
    """SimpleAdmin's own console lines since it started, the newest `keep` in memory."""

    OUTSIDE = ("Refused", "Login failed", "Login refused", OUTSIDE_ERROR_PREFIX)

    def __init__(self, keep=LOG_RECORD_KEEP, now=time.time, keep_outside=LOG_RECORD_KEEP // 5):
        # Lines from people who aren't logged in are kept apart, so however many of them come
        # they never push out logins, logouts and changes.
        self._lines = collections.deque(maxlen=keep)
        self._outside = collections.deque(maxlen=keep_outside)
        self._now = now
        self._seq = 0
        self._lock = threading.Lock()

    def add(self, line):
        with self._lock:
            self._seq += 1
            ring = self._outside if line.startswith(self.OUTSIDE) else self._lines
            ring.append({"id": "s:%d" % self._seq, "seq": self._seq, "time": self._now(),
                                "level": record_level(line), "source": "simpleadmin",
                                "pid": os.getpid(), "user": None, "uid": None, "unit": None,
                                "message": _cut(line), "fields": {}})

    def last_seq(self):
        with self._lock:
            return self._seq

    def after(self, seq):
        """The lines added after `seq` that are still kept, oldest first."""
        with self._lock:
            newer = [e for e in list(self._lines) + list(self._outside) if e["seq"] > seq]
        newer.sort(key=lambda e: e["seq"])
        return newer

    def _newest_first(self):
        with self._lock:
            snapshot = list(self._lines) + list(self._outside)
        snapshot.sort(key=lambda e: e["seq"], reverse=True)
        return iter([{k: v for k, v in e.items() if k != "seq"} for e in snapshot])

    def search(self, q):
        page = log_page(self._newest_first(), q, deadline=time.monotonic() + LOG_READ_LIMIT_S)
        page.update(source="simpleadmin", kind="simpleadmin", elevated=True, notes=[])
        return page

    def summary(self, q):
        out = log_summary(self._newest_first(), q, time.monotonic() + LOG_READ_LIMIT_S)
        out.update(source="simpleadmin", kind="simpleadmin", elevated=True, notes=[])
        return out


activity_record = ActivityRecord()


# ---- Following: new entries as they come (WS /ws/logs)

def follow_query(q):
    """q without its time range: following takes every new entry, whatever its time stamp."""
    return dict(q, since=-math.inf, until=math.inf)


def follow_argv(kind, q):
    """The tool that prints a system log's new entries as they come."""
    if kind == "journald":
        lowest = max(_LEVEL_TO_PRIORITY[n] for n in q["levels"])
        argv = ["journalctl", "-o", "json", "-f", "-n", "0", "--no-pager", "--all",
                "-p", "0..%d" % lowest]
        if q["pid"] is not None:
            argv.append("_PID=%d" % q["pid"])
        return argv
    argv = ["/usr/bin/log", "stream", "--style", "ndjson"]
    if "debug" in q["levels"]:
        argv += ["--level", "debug"]
    elif "info" in q["levels"]:
        argv += ["--level", "info"]
    predicate = unified_predicate(q)
    if predicate:
        argv += ["--predicate", predicate]
    return argv


class _StreamFeed:
    """A tool that prints one JSON object a line for ever (journalctl -f, log stream). A thread
    reads it; pull() gives the entries read since the last pull."""

    def __init__(self, argv, parse):
        self._argv = argv
        self._parse = parse
        self._proc = None
        self._thread = None
        self.failed = None

    def start(self, sink, lost=None):
        self._lost = lost or (lambda: None)
        self._errors = tempfile.TemporaryFile()
        self._proc = subprocess.Popen(self._argv, stdin=subprocess.DEVNULL,
                                      stdout=subprocess.PIPE, stderr=self._errors,
                                      env=_TOOL_ENV, close_fds=True)
        self._thread = threading.Thread(target=self._read, args=(sink,), daemon=True)
        self._thread.start()

    def _read(self, sink):
        proc = self._proc
        try:
            for raw in iter(lambda: proc.stdout.readline(_STREAM_LINE_MAX), b""):
                if not raw.endswith(b"\n") and len(raw) == _STREAM_LINE_MAX:
                    # longer than can be kept: the rest skipped, and the entry counted as lost
                    while True:
                        more = proc.stdout.readline(_STREAM_LINE_MAX)
                        if not more or more.endswith(b"\n"):
                            break
                    self._lost()
                    continue
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("{"):
                    continue  # "Filtering the log data using …" and the like
                try:
                    obj = json.loads(line)
                except ValueError:
                    continue
                if isinstance(obj, dict):
                    e = self._parse(obj)
                    if e is not None:
                        sink(e)
        except (OSError, ValueError):
            pass
        code = proc.wait()
        if self._proc is None:
            return  # closed: that is why it ended
        said = ""
        try:
            self._errors.seek(0)
            said = " ".join(self._errors.read(400).decode("utf-8", "replace").split())
        except (OSError, ValueError):
            pass
        self.failed = "The log tool stopped (%s%s)%s" % (
            os.path.basename(self._argv[0]), "" if code == 0 else ", code %d" % code,
            ": " + said if said else ".")

    def pull(self):
        return []

    def close(self):
        proc, self._proc = self._proc, None
        if proc is not None:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            proc.stdout.close()
        if self._thread is not None:
            self._thread.join(2)
        errors = getattr(self, "_errors", None)
        if errors is not None:
            errors.close()


class _FileFeed:
    """A file read on from where it ended: whole new lines on each pull. A file renamed away
    (rotated) is read to its end and the new file of that name from its start; a file cut
    shorter (copytruncate) is read again from its start."""

    def __init__(self, opener, parse):
        self._opener = opener
        self._parse = parse
        self._f = None
        self._at = 0     # where the next read starts
        self._line_at = 0  # where the line held in _rest starts
        self._rest = b""
        self.failed = None

    def start(self, _sink, _lost=None):
        self._f = self._opener()
        self._at = self._line_at = os.fstat(self._f.fileno()).st_size

    def pull(self):
        if self._f is None:
            return []
        out = self._read_new()
        if self._at < os.fstat(self._f.fileno()).st_size:
            return out  # more of this file to read first (the next pull goes on)
        try:
            renamed = self._opener()
        except LogsError:
            return out  # gone for now (being rotated): the next pull looks again
        except OSError:
            return out
        old, new = os.fstat(self._f.fileno()), os.fstat(renamed.fileno())
        if (old.st_dev, old.st_ino) != (new.st_dev, new.st_ino):
            # Read to its end: only a last line without a newline is left, then the new file.
            out += self._read_new(final=True)
            self._f.close()
            self._f, self._at, self._line_at, self._rest = renamed, 0, 0, b""
        else:
            renamed.close()
        return out

    def _read_new(self, final=False):
        """The whole new lines, at most LOG_FOLLOW_QUEUE entries and _FOLLOW_READ_BYTES read: a
        file that grew by more is read on at the next pull, from the first line not read."""
        size = os.fstat(self._f.fileno()).st_size
        if size < self._at:  # cut shorter: written again from its start
            self._at = self._line_at = 0
            self._rest = b""
        out = []
        budget = _FOLLOW_READ_BYTES
        while self._at < size and budget > 0 and len(out) < LOG_FOLLOW_QUEUE:
            self._f.seek(self._at)
            chunk = self._f.read(min(size - self._at, 256 * 1024, budget))
            if not chunk:
                break
            budget -= len(chunk)
            pos = 0
            while len(out) < LOG_FOLLOW_QUEUE:
                nl = chunk.find(b"\n", pos)
                if nl < 0:  # the start of a line still being written: held (at most a line's worth)
                    self._rest = (self._rest + chunk[pos:])[:LOG_LINE_MAX]
                    pos = len(chunk)
                    break
                line, self._rest = (self._rest + chunk[pos:nl])[:LOG_LINE_MAX], b""
                self._take(line, self._line_at, out)
                self._line_at = self._at + nl + 1
                pos = nl + 1
            self._at += pos  # with the cap reached, the next pull starts at the next line
        if final and self._rest and self._at >= size:
            self._take(self._rest, self._line_at, out)
            self._rest = b""
        return out

    def _take(self, piece, start, out):
        line = piece.decode("utf-8", "replace").rstrip("\r").lstrip("\x00")
        if line:
            e = self._parse(line, start)
            if e is not None:
                out.append(e)

    def close(self):
        f, self._f = self._f, None
        if f is not None:
            f.close()


class _NoFeed:
    """A log in which nothing can match."""
    failed = None

    def start(self, _sink, _lost=None):
        pass

    def pull(self):
        return []

    def close(self):
        pass


class _RecordFeed:
    """SimpleAdmin's own record, by line number."""

    def __init__(self, record):
        self._record = record
        self._seq = 0
        self.failed = None

    def start(self, _sink, _lost=None):
        self._seq = self._record.last_seq()

    def pull(self):
        newer = self._record.after(self._seq)
        if newer:
            self._seq = newer[-1]["seq"]
        return [{k: v for k, v in e.items() if k != "seq"} for e in newer]

    def close(self):
        pass


class LogFollow:
    """The new entries of one log that match a query, taken in batches (take). Entries waiting
    are kept up to `queue`; past that the oldest go, counted as dropped."""

    def __init__(self, q, feed, info, release, queue=LOG_FOLLOW_QUEUE):
        self.info = info
        self._q = q
        self._feed = feed
        self._release = release
        self._lock = threading.Lock()
        self._waiting = collections.deque()  # matches, ready to send
        self._unchecked = collections.deque()  # waiting for the regular expression
        self._unchecked_bytes = 0
        self._regex_failed = False  # set under the lock with the waiting entries counted
        self._queue = queue
        self._dropped = 0
        self._closed = False
        self._regex = None
        self._failed = None
        # the regular expression runs in a helper, on each batch (it can't be stopped in here)
        regex = q["mode"] == "regex" and q["pattern"] is not None
        self._match = log_matcher(q, text=not regex)
        try:
            if regex:
                self._regex = RegexHelper(q["pattern"])
            feed.start(self._add, self._lose)
        except BaseException:
            # Logs.follow frees the place when this fails: only this one's own parts end here.
            self._release = lambda: None
            self.close()
            raise

    @property
    def failed(self):
        return self._failed or self._feed.failed

    def _add(self, e):
        if self._failed or not self._match(e):
            return
        with self._lock:
            if self._regex_failed:
                return
            if self._regex is not None:
                # checked in take(); kept apart so entries that don't match never push out
                # matches (a busy log may still outrun the expression: then counted)
                self._unchecked.append(e)
                self._unchecked_bytes += _entry_size(e)
                while len(self._unchecked) > _FOLLOW_UNCHECKED \
                        or self._unchecked_bytes > _FOLLOW_UNCHECKED_BYTES:
                    self._unchecked_bytes -= _entry_size(self._unchecked.popleft())
                    self._dropped += 1
                return
            self._queue_match(e)

    def _queue_match(self, e):
        self._waiting.append(e)
        if len(self._waiting) > self._queue:
            self._waiting.popleft()
            self._dropped += 1

    def _check_regex(self):
        """Runs the regular expression on entries waiting for it: a batch, then more for up to
        _FOLLOW_REGEX_S."""
        end = time.monotonic() + _FOLLOW_REGEX_S
        while True:
            with self._lock:
                batch = [self._unchecked.popleft()
                         for _ in range(min(_REGEX_BATCH, len(self._unchecked)))]
                self._unchecked_bytes -= sum(_entry_size(e) for e in batch)
            if not batch:
                return
            try:
                found = self._regex.search_many([(e["message"], e.get("source") or "")
                                                 for e in batch])
            except LogsError:
                with self._lock:  # this batch, and all still waiting, are lost: counted
                    self._regex_failed = True
                    self._dropped += len(batch) + len(self._unchecked)
                    self._unchecked.clear()
                    self._unchecked_bytes = 0
                raise
            with self._lock:
                for e, ok in zip(batch, found):
                    if ok:
                        self._queue_match(e)
            if time.monotonic() >= end:
                return

    def _lose(self):
        with self._lock:
            self._dropped += 1

    def take(self, n=LOG_FOLLOW_BATCH):
        """{entries: up to n, oldest first, dropped: how many were left out since the last}."""
        for e in self._feed.pull():
            self._add(e)
        if self._regex is not None and not self._failed:
            try:
                self._check_regex()
            except LogsError as exc:
                self._failed = exc.message
        with self._lock:
            batch = [self._waiting.popleft() for _ in range(min(n, len(self._waiting)))]
            dropped, self._dropped = self._dropped, 0
        return {"entries": batch, "dropped": dropped}

    def drain(self, n=LOG_FOLLOW_BATCH, limit_s=_FOLLOW_DRAIN_S):
        """After the log stopped: the batches still waiting, one at a time (each as take gives
        it), for up to limit_s; the caller checks the session between them."""
        end = time.monotonic() + limit_s
        while True:
            if time.monotonic() >= end:
                with self._lock:  # what is left isn't sent: counted
                    left = len(self._unchecked) + len(self._waiting) + self._dropped
                    self._unchecked.clear()
                    self._waiting.clear()
                    self._unchecked_bytes = self._dropped = 0
                if left:
                    yield {"entries": [], "dropped": left}
                return
            batch = self.take(n)
            if batch["entries"] or batch["dropped"]:
                yield batch
            with self._lock:
                done = not self._unchecked and not self._waiting
                left = 0
                if not done and self._failed and not self._waiting:
                    # the expression failed: what still waits for it is counted, not lost
                    left, self._dropped = len(self._unchecked) + self._dropped, 0
                    self._unchecked.clear()
                    self._unchecked_bytes = 0
                    done = True
            if left:
                yield {"entries": [], "dropped": left}
            if done:
                return

    def close(self):
        with self._lock:
            if self._closed:
                return
            self._closed = True
        try:
            self._feed.close()
        finally:
            if self._regex is not None:
                self._regex.close()
            self._release()
