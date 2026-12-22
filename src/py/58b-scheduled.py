# Scheduled tasks, read-only: systemd timers and cron (Linux), launchd jobs with a schedule and
# the user's crontab (macOS). Nothing here starts, changes or removes a task.
# (docs/superpowers/specs/2026-12-21-picked-features-design.md F)
import calendar
import datetime
import json
import os
import plistlib
import pwd
import re
import shlex
import stat
import subprocess
import sys
import time

SCHEDULED_TIMEOUT_S = 20.0
_SCHED_MAX_FILE = 1024 * 1024    # a crontab or plist bigger than this isn't read
_SCHED_MAX_ENTRIES = 2000        # per folder
_CRON_MACROS = {
    "@yearly": "0 0 1 1 *", "@annually": "0 0 1 1 *", "@monthly": "0 0 1 * *",
    "@weekly": "0 0 * * 0", "@daily": "0 0 * * *", "@midnight": "0 0 * * *",
    "@hourly": "0 * * * *",
}
_CRON_MACRO_TEXT = {"@yearly": "every year on 1 January at 00:00",
                    "@annually": "every year on 1 January at 00:00"}
_DAY_NAMES = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")
_DAY_SHORT = ("sun", "mon", "tue", "wed", "thu", "fri", "sat")
_MONTH_SHORT = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
                "dec")
_CRON_ENV_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\s*=")
_CRON_DIRS = (("cron.hourly", "every hour"), ("cron.daily", "every day"),
              ("cron.weekly", "every week"), ("cron.monthly", "every month"))
_OK = {"ok": True, "text": "Succeeded"}
# Which files in /etc/cron.d and /etc/cron.{hourly,...} cron and run-parts actually run.
# Debian's cron and run-parts (Debian, Ubuntu: /etc/debian_version exists) take only names of
# letters, digits, "-" and "_", so *.dpkg-old and anything with a dot never runs, in both places.
# Elsewhere (cronie: Fedora, RHEL, Arch, Alpine) crond skips in /etc/cron.d only names starting
# with # or ending in ~, .rpmsave, .rpmorig or .rpmnew (database.c, not_a_crontab), and
# cronie's run-parts script skips names ending in ~ or "," (its *[^~,] glob), ,v, .rpmsave,
# .rpmorig, .rpmnew, .swp and .cfsaved. Both skip hidden names, which aren't listed at all.
_DEBIAN_NAME_RE = re.compile(r"[A-Za-z0-9_-]+")
_CRONIE_CROND_SKIP_RE = re.compile(r"^[.#]|(~|\.rpmsave|\.rpmorig|\.rpmnew)$")
_CRONIE_RUN_PARTS_SKIP_RE = re.compile(
    r"^\.|(~|,|,v|\.rpmsave|\.rpmorig|\.rpmnew|\.swp|\.cfsaved)$")
_DEBIAN_RULE = ("whose name has anything but letters, digits, \"-\" and \"_\" (a dot, for one), "
                "so this never runs.")
_SKIPPED = {
    ("cron.d", True): "On Debian and Ubuntu cron skips files in /etc/cron.d " + _DEBIAN_RULE,
    ("run-parts", True): "On Debian and Ubuntu run-parts skips files " + _DEBIAN_RULE,
    ("cron.d", False): ("crond skips files in /etc/cron.d whose name starts with # or ends in ~, "
                        ".rpmsave, .rpmorig or .rpmnew (editor backups and package leftovers), "
                        "so this never runs."),
    ("run-parts", False): ("run-parts skips backups and package leftovers (names ending in ~, "
                           "\",\", ,v, .rpmsave, .rpmorig, .rpmnew, .swp or .cfsaved), so this "
                           "never runs."),
}
_NOT_EXECUTABLE = "run-parts skips files that aren't executable, so this never runs."


def _executable_file(path):
    """A regular file (a link to one counts, as cron follows it) with any execute bit: run-parts
    runs as root, so SimpleAdmin's own access doesn't matter."""
    try:
        mode = os.stat(path).st_mode
    except OSError:
        return False
    return stat.S_ISREG(mode) and bool(mode & 0o111)


def _own_name():
    """This account's name, or its user ID as text when it has no passwd entry (a container
    run with --user 1234)."""
    try:
        return pwd.getpwuid(os.getuid()).pw_name
    except KeyError:
        return str(os.getuid())


def _own_home():
    try:
        return pwd.getpwuid(os.getuid()).pw_dir
    except KeyError:
        return os.environ.get("HOME", "")


def _plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def _and(words):
    return words[0] if len(words) == 1 else "%s and %s" % (", ".join(words[:-1]), words[-1])


# ---- cron

def parse_crontab(text, system=False):
    """[{line, schedule, user, command}] from a crontab; a system one (/etc/crontab, cron.d)
    names the user after the schedule. Comments, settings and lines it can't read are skipped."""
    rows = []
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or _CRON_ENV_RE.match(line):
            continue
        if line.startswith("@"):
            parts = line.split(None, 2 if system else 1)
            fields = 1
        else:
            parts = line.split(None, 6 if system else 5)
            fields = 5
        if len(parts) < fields + (2 if system else 1):
            continue
        schedule = " ".join(parts[:fields])
        if fields == 5 and _cron_sets(schedule) is None:
            continue
        if fields == 1 and parts[0] not in _CRON_MACROS and parts[0] != "@reboot":
            continue
        rows.append({"line": number, "schedule": schedule,
                     "user": parts[fields] if system else None, "command": parts[-1]})
    return rows


def _cron_value(text, names):
    text = text.lower()
    if names and text in names:
        return names.index(text) + (1 if names is _MONTH_SHORT else 0)
    if not text.isdigit():
        raise ValueError(text)
    return int(text)


def _cron_field(text, lo, hi, names=None):
    """The set of values a cron field allows, or ValueError."""
    values = set()
    for part in text.split(","):
        step = None
        if "/" in part:
            part, step_text = part.split("/", 1)
            if not step_text.isdigit() or int(step_text) < 1:
                raise ValueError(text)
            step = int(step_text)
        if part == "*":
            first, last = lo, hi
        elif "-" in part:
            a, b = part.split("-", 1)
            first, last = _cron_value(a, names), _cron_value(b, names)
        else:
            first = _cron_value(part, names)
            last = hi if step else first
        if not lo <= first <= last <= hi:
            raise ValueError(text)
        values.update(range(first, last + 1, step or 1))
    return values


def _cron_sets(schedule):
    """(minutes, hours, days, months, weekdays, day restricted, weekday restricted) or None."""
    schedule = _CRON_MACROS.get(schedule, schedule)
    parts = schedule.split()
    if len(parts) != 5:
        return None
    try:
        minutes = _cron_field(parts[0], 0, 59)
        hours = _cron_field(parts[1], 0, 23)
        days = _cron_field(parts[2], 1, 31)
        months = _cron_field(parts[3], 1, 12, _MONTH_SHORT)
        weekdays = {d % 7 for d in _cron_field(parts[4], 0, 7, _DAY_SHORT)}
    except ValueError:
        return None
    return (minutes, hours, days, months, weekdays, parts[2] != "*", parts[4] != "*")


def _time_text(hour, minute):
    return "%02d:%02d" % (hour, minute)


def _weekday_text(days):
    """"Monday to Friday" or "Monday, Wednesday and Friday" (Monday first, Sunday last)."""
    order = sorted(days, key=lambda d: (d - 1) % 7)
    keys = [(d - 1) % 7 for d in order]
    if len(order) > 2 and keys == list(range(keys[0], keys[0] + len(keys))):
        return "%s to %s" % (_DAY_NAMES[order[0]], _DAY_NAMES[order[-1]])
    return _and([_DAY_NAMES[d] for d in order])


def _simple_text(minute, hour, day, month, weekday):
    """Plain words for the simple shapes, from the five fields as text; None otherwise."""
    if month != "*":
        return None
    if hour == "*" and day == "*" and weekday == "*":
        if minute == "*":
            return "every minute"
        m = re.fullmatch(r"\*/(\d+)", minute)
        if m and 1 <= int(m.group(1)) <= 59 and 60 % int(m.group(1)) == 0:
            return "every %s" % _plural(int(m.group(1)), "minute")
        if minute.isdigit() and int(minute) <= 59:
            return ("every hour, on the hour" if int(minute) == 0
                    else "every hour at minute %d" % int(minute))
        return None
    if not (minute.isdigit() and int(minute) <= 59):
        return None
    m = re.fullmatch(r"\*/(\d+)", hour)
    if m and day == "*" and weekday == "*":
        n = int(m.group(1))
        if not 1 <= n <= 23 or 24 % n:
            return None
        at = "on the hour" if int(minute) == 0 else "at minute %d" % int(minute)
        return "every %s, %s" % (_plural(n, "hour"), at) if n > 1 else "every hour, " + at
    if not (hour.isdigit() and int(hour) <= 23):
        return None
    at = _time_text(int(hour), int(minute))
    if day == "*" and weekday == "*":
        return "every day at %s" % at
    if day == "*":
        if not re.fullmatch(r"[A-Za-z0-9,\-]+", weekday):
            return None
        try:
            days = {d % 7 for d in _cron_field(weekday, 0, 7, _DAY_SHORT)}
        except ValueError:
            return None
        if len(days) == 7:
            return "every day at %s" % at
        return "every %s at %s" % (_weekday_text(days), at)
    if weekday == "*" and day.isdigit() and 1 <= int(day) <= 31:
        return "every month on day %d at %s" % (int(day), at)
    return None


def cron_text(schedule):
    """A cron schedule in plain words for the simple cases (fixed minute and hour, */n, weekday
    lists, @daily and friends), else None: the page shows it as written."""
    if schedule == "@reboot":
        return "at startup"
    if schedule in _CRON_MACRO_TEXT:
        return _CRON_MACRO_TEXT[schedule]
    schedule = _CRON_MACROS.get(schedule, schedule)
    parts = schedule.split()
    if len(parts) != 5 or _cron_sets(schedule) is None:
        return None
    return _simple_text(*parts)


def _next_match(sets, now):
    """The first minute after `now` (a Unix time) that the sets allow, in local time; None when
    there is none within about four years."""
    minutes, hours, days, months, weekdays, day_set, weekday_set = sets
    start = datetime.datetime.fromtimestamp(now).replace(second=0, microsecond=0)
    start += datetime.timedelta(minutes=1)
    day = start.date()
    for _ in range(1500):
        if day.month in months:
            dom = day.day in days
            dow = (day.isoweekday() % 7) in weekdays
            # cron: when both are restricted, either one matching is enough
            ok = (dom or dow) if day_set and weekday_set else (dom and dow)
            if ok:
                for h in sorted(hours):
                    for m in sorted(minutes):
                        when = datetime.datetime(day.year, day.month, day.day, h, m)
                        if when >= start:
                            return int(time.mktime(when.timetuple()))
        day += datetime.timedelta(days=1)
    return None


def cron_next(schedule, now):
    """The next run of a simple cron schedule (one cron_text explains), else None."""
    if schedule == "@reboot" or cron_text(schedule) is None:
        return None
    sets = _cron_sets(schedule)
    return _next_match(sets, now) if sets else None


# ---- systemd timers

_SYSTEMD_TIME_RE = re.compile(
    r"[A-Z][a-z]{2} (\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d):(\d\d)(?: (\S+))?")


def _systemd_time(text):
    """A Unix time from "Mon 2026-12-21 11:09:43 UTC" (local time unless UTC/GMT), else None."""
    m = _SYSTEMD_TIME_RE.match(text.strip())
    if not m:
        return None
    parts = tuple(int(x) for x in m.groups()[:6])
    if m.group(7) in ("UTC", "GMT"):
        return calendar.timegm(parts + (0, 0, 0))
    return int(time.mktime(parts + (0, 0, -1)))


def _usec(value):
    return value // 1000000 if isinstance(value, int) and value > 0 else None


def parse_list_timers(text):
    """`systemctl list-timers --all --output=json`, or its text table where the systemd version
    has no JSON for it: [{unit, activates, next, last}] with Unix times or None."""
    try:
        data = json.loads(text)
    except ValueError:
        data = None
    if isinstance(data, list):
        rows = []
        for item in data:
            if not isinstance(item, dict) or not isinstance(item.get("unit"), str):
                continue

            rows.append({"unit": item["unit"], "activates": item.get("activates") or None,
                         "next": _usec(item.get("next")), "last": _usec(item.get("last"))})
        return rows
    lines = text.splitlines()
    header = next((i for i, line in enumerate(lines) if line.startswith("NEXT")), None)
    if header is None:
        return []
    head = lines[header]
    cols = {name: head.find(name) for name in ("NEXT", "LEFT", "LAST", "PASSED", "UNIT")}
    if min(cols.values()) < 0:
        return []
    rows = []
    for line in lines[header + 1:]:
        if not line.strip():
            break
        # the unit and what it activates follow the times, wherever the columns drifted
        words = line.split()
        units = [i for i, w in enumerate(words) if w.endswith(".timer")]
        if not units:
            continue
        unit = words[units[-1]]
        activates = words[units[-1] + 1] if units[-1] + 1 < len(words) else None
        rows.append({"unit": unit, "activates": activates,
                     "next": _systemd_time(line[cols["NEXT"]:cols["LEFT"]]),
                     "last": _systemd_time(line[cols["LAST"]:cols["PASSED"]])})
    return rows


def parse_show_blocks(text):
    """`systemctl show` for several units: one {property: [values]} per unit, in order."""
    blocks, current = [], {}
    for line in text.splitlines() + [""]:
        if not line.strip():
            if current:
                blocks.append(current)
                current = {}
            continue
        key, sep, value = line.partition("=")
        if sep:
            current.setdefault(key, []).append(value)
    return blocks


_MONO_TEXT = {
    "OnBootSec": "%s after startup", "OnStartupSec": "%s after startup",
    "OnActiveSec": "%s after the timer started", "OnUnitActiveSec": "%s after each run",
    "OnUnitInactiveSec": "%s after each run ends",
}


def calendar_text(spec):
    """systemd's normalised OnCalendar ("Mon..Fri *-*-* 22:00:00") in plain words for the
    simple shapes, else None."""
    m = re.fullmatch(r"(?:([A-Za-z.,]+) )?\*-\*-(\*|\d\d) (\*|\d\d):(\*|\d\d):00", spec)
    if not m:
        return None
    weekdays, day, hour, minute = m.groups()
    cron_dow = "*"
    if weekdays:
        cron_dow = weekdays.replace("..", "-").lower()
    return _simple_text("*" if minute == "*" else str(int(minute)),
                        "*" if hour == "*" else str(int(hour)),
                        "*" if day == "*" else str(int(day)), "*", cron_dow) \
        if not (minute == "*" and hour != "*") else None


def timer_schedule(props):
    """(schedule as systemd shows it, plain words or None) from a timer's show block."""
    written, words = [], []
    for value in props.get("TimersCalendar", []):
        m = re.search(r"OnCalendar=(.*?) ;", value)
        if m:
            written.append(m.group(1))
            words.append(calendar_text(m.group(1)))
    for value in props.get("TimersMonotonic", []):
        m = re.search(r"(On[A-Za-z]+?)U?Sec=(.*?) ;", value)
        if m:
            written.append("%sSec=%s" % (m.group(1), m.group(2)))
            fmt = _MONO_TEXT.get(m.group(1) + "Sec")
            words.append(fmt % m.group(2) if fmt else None)
    if not written:
        return None, None
    text = "; ".join(words) if all(words) else None
    return "; ".join(written), text


def _exec_command(values):
    out = []
    for value in values:
        m = re.search(r"argv\[\]=(.*?) ; ", value)
        if m:
            out.append(m.group(1).strip())
    return "; ".join(out) or None


def _service_result(props):
    result = (props.get("Result") or [""])[0]
    if result == "success":
        return dict(_OK)
    if result == "exit-code":
        return {"ok": False, "text": "Exit status %s" % (props.get("ExecMainStatus") or ["?"])[0]}
    return {"ok": False, "text": result.replace("-", " ").capitalize() or "Failed"}


# ---- launchd

def _launchd_status(text):
    """{label: last exit status text} from `launchctl print <domain>` (its services block)."""
    out = {}
    inside = False
    for line in text.splitlines():
        if line == "\tservices = {":
            inside = True
            continue
        if inside and line == "\t}":
            break
        parts = line.split()
        if inside and len(parts) == 3:
            out[parts[2]] = parts[1]
    return out


_CAL_KEYS = ("Month", "Day", "Weekday", "Hour", "Minute")


def _interval_text(seconds):
    for size, word in ((86400, "day"), (3600, "hour"), (60, "minute")):
        if seconds % size == 0:
            n = seconds // size
            return "every %s" % (_plural(n, word) if n > 1 else word)
    return "every %s" % _plural(seconds, "second")


def launchd_schedule(job, now):
    """(schedule as written, plain words or None, next run or None) for a job's
    StartCalendarInterval / StartInterval; None when it has neither."""
    interval = job.get("StartInterval")
    if isinstance(interval, int) and not isinstance(interval, bool) and interval > 0:
        return "StartInterval %d" % interval, _interval_text(interval), None
    cal = job.get("StartCalendarInterval")
    if isinstance(cal, dict):
        cal = [cal]
    if not isinstance(cal, list) or not cal:
        return None
    written, words, nexts = [], [], []
    for entry in cal:
        if not isinstance(entry, dict):
            return None
        values = {}
        for key in _CAL_KEYS:
            v = entry.get(key)
            if v is None:
                continue
            if not isinstance(v, int) or isinstance(v, bool):
                return None
            values[key] = v
        written.append(", ".join("%s %d" % (k, values[k]) for k in _CAL_KEYS if k in values)
                       or "every minute")
        fields = " ".join(str(values[k]) if k in values else "*"
                          for k in ("Minute", "Hour", "Day", "Month", "Weekday"))
        sets = _cron_sets(fields)
        words.append(cron_text(fields) if sets else None)
        nexts.append(_next_match(sets, now) if sets else None)
    known = [n for n in nexts if n is not None]
    return ("; ".join(written), "; ".join(words) if all(words) else None,
            min(known) if known else None)


def _launchd_command(job):
    args = job.get("ProgramArguments")
    args = [a for a in args if isinstance(a, str)] if isinstance(args, list) else []
    program = job.get("Program") if isinstance(job.get("Program"), str) else None
    if program:
        args = [program] + args[1:]
    return " ".join(shlex.quote(a) if " " in a or not a else a for a in args) or None


def _sort_key(task):
    return (task["next"] is None, task["next"] or 0, task["name"].lower())


class Scheduled:
    """listing() -> {tasks, notes}. run, platform, uid, has_systemd, fs_root (a folder standing
    in for "/"), now, user_name and home can be replaced in tests."""

    def __init__(self, elevated, run=subprocess.run, platform=None, uid=os.getuid,
                 has_systemd=None, fs_root="", now=time.time, user_name=None, home=None):
        self._elevated = elevated
        self._run = run
        self._platform = platform or sys.platform
        self._uid = uid
        self._has_systemd = has_systemd or (lambda: os.path.isdir("/run/systemd/system"))
        self._root = fs_root
        self._now = now
        self._user_name = user_name or _own_name
        self._home = home or _own_home

    def _tool(self, args):
        """(stdout, None) or (None, the first line of what went wrong); (None, None) when the
        tool isn't there."""
        try:
            done = self._run(args, capture_output=True, text=True, timeout=SCHEDULED_TIMEOUT_S,
                             env=_TOOL_ENV, errors="replace")
        except subprocess.TimeoutExpired:
            return None, "%s didn't answer within %d s." % (args[0], SCHEDULED_TIMEOUT_S)
        except FileNotFoundError:
            return None, None
        except OSError as exc:
            return None, "%s couldn't be run: %s" % (args[0], exc.strerror or exc)
        if done.returncode != 0:
            for text in (done.stderr, done.stdout):
                for line in (text or "").splitlines():
                    if line.strip():
                        return None, line.strip()[:300]
            return None, "%s failed (exit status %d)." % (args[0], done.returncode)
        return done.stdout, None

    def _read(self, path, notes):
        """A small text file's contents, or None (a note says why, apart from a missing file)."""
        try:
            with open(self._root + path, "rb") as f:
                data = f.read(_SCHED_MAX_FILE + 1)
        except FileNotFoundError:
            return None
        except OSError as exc:
            notes.append("%s couldn't be read: %s." % (path, exc.strerror or exc))
            return None
        if len(data) > _SCHED_MAX_FILE:
            notes.append("%s is larger than 1 MiB and was skipped." % path)
            return None
        return data.decode("utf-8", "replace")

    def _names(self, folder):
        try:
            names = sorted(os.listdir(self._root + folder))
        except OSError:
            return []
        return [n for n in names[:_SCHED_MAX_ENTRIES] if not n.startswith(".")]

    # ---- cron

    def _cron_task(self, row, file, key, user, off=None):
        command = row["command"]
        first = command.split(None, 1)[0] if command.split() else command
        return {"id": "cron:%s:%d" % (key, row["line"]), "source": "cron", "name": first,
                "schedule": row["schedule"], "schedule_text": cron_text(row["schedule"]),
                "next": None if off else cron_next(row["schedule"], self._now()),
                "last": None, "last_result": None, "command": command, "user": user,
                "file": file, "enabled": not off, "off_reason": off}

    def _cron_file(self, path, system, user, notes, off=None):
        text = self._read(path, notes)
        if text is None:
            return []
        return [self._cron_task(r, path, path, r["user"] if system else user, off)
                for r in parse_crontab(text, system)]

    def _own_crontab(self, notes):
        user = self._user_name()
        out, err = self._tool(["crontab", "-l"])
        if out is None:
            if err and "no crontab" not in err.lower():
                notes.append("Your crontab couldn't be read: %s" % err)
            return []
        return [self._cron_task(r, None, "crontab-" + user, user) for r in parse_crontab(out)]

    def _skipped_name(self, name, where):
        """Why cron ("cron.d") or run-parts ("run-parts") never runs a file of this name, or
        None."""
        if os.path.exists(self._root + "/etc/debian_version"):
            skip = not _DEBIAN_NAME_RE.fullmatch(name)
            return _SKIPPED[(where, True)] if skip else None
        pattern = _CRONIE_CROND_SKIP_RE if where == "cron.d" else _CRONIE_RUN_PARTS_SKIP_RE
        return _SKIPPED[(where, False)] if pattern.search(name) else None

    def _linux_cron(self, notes):
        tasks = self._cron_file("/etc/crontab", True, None, notes)
        for name in self._names("/etc/cron.d"):
            off = self._skipped_name(name, "cron.d")
            tasks += self._cron_file("/etc/cron.d/" + name, True, None, notes, off)
        for folder, words in _CRON_DIRS:
            for name in self._names("/etc/" + folder):
                path = "/etc/%s/%s" % (folder, name)
                off = self._skipped_name(name, "run-parts")
                if not off and not _executable_file(self._root + path):
                    off = _NOT_EXECUTABLE
                tasks.append({"id": "cron:" + path, "source": "cron", "name": name,
                              "schedule": folder, "schedule_text": words, "next": None,
                              "last": None, "last_result": None, "command": path,
                              "user": "root", "file": path, "enabled": not off,
                              "off_reason": off})
        spools = [d for d in ("/var/spool/cron/crontabs", "/var/spool/cron")
                  if os.path.isdir(self._root + d)]
        if self._elevated():
            for spool in spools[:1]:
                for name in self._names(spool):
                    if os.path.isfile(self._root + spool + "/" + name):
                        tasks += self._cron_file(spool + "/" + name, False, name, notes)
        elif spools:  # without root, listing() adds your own crontab
            notes.append("Other accounts' crontabs need SimpleAdmin to run as root; "
                         "only yours is listed.")
        return tasks

    # ---- systemd

    def _timers(self, notes):
        out, err = self._tool(["systemctl", "list-timers", "--all", "--no-pager",
                               "--output=json"])
        if out is None:
            if err:
                notes.append("The systemd timers couldn't be listed: %s" % err)
            return []
        rows = [r for r in parse_list_timers(out) if r["unit"].endswith(".timer")]
        if not rows:
            return []
        units = [r["unit"] for r in rows]
        services = [r["activates"] for r in rows if r["activates"]]
        timer_out, _ = self._tool(["systemctl", "show", "-p", "Id", "-p", "ActiveState", "-p",
                                   "FragmentPath", "-p", "TimersCalendar", "-p",
                                   "TimersMonotonic", "--"] + units)
        service_out, _ = self._tool(["systemctl", "show", "-p", "Id", "-p", "Result", "-p",
                                     "ExecMainStatus", "-p", "User", "-p", "ExecStart",
                                     "--"] + services) if services else ("", None)
        timer_props = {b["Id"][0]: b for b in parse_show_blocks(timer_out or "") if "Id" in b}
        service_props = {b["Id"][0]: b for b in parse_show_blocks(service_out or "")
                         if "Id" in b}
        tasks = []
        for r in rows:
            tp = timer_props.get(r["unit"], {})
            sp = service_props.get(r["activates"], {}) if r["activates"] else {}
            schedule, text = timer_schedule(tp)
            active = (tp.get("ActiveState") or [""])[0] == "active" if tp else None
            fragment = (tp.get("FragmentPath") or [""])[0] or None
            tasks.append({
                "id": "systemd-timer:" + r["unit"], "source": "systemd-timer",
                "name": r["unit"][:-len(".timer")], "schedule": schedule or "",
                "schedule_text": text, "next": r["next"], "last": r["last"],
                "last_result": _service_result(sp) if r["last"] and sp else None,
                "command": _exec_command(sp.get("ExecStart", [])),
                "user": ((sp.get("User") or [""])[0] or "root") if sp else None,
                "file": fragment,
                "enabled": active,
                "off_reason": "The timer isn't active." if active is False else None,
            })
        return tasks

    # ---- launchd

    def _launchd(self, notes):
        uid = self._uid()
        status = {}
        for domain in ("system", "gui/%d" % uid):
            out, _ = self._tool(["launchctl", "print", domain])
            status[domain] = _launchd_status(out) if out is not None else None
        home = (self._home() or "").rstrip("/")
        if not home.startswith("/"):
            home = None  # no home folder known (no passwd entry, no $HOME): no agents of yours
        folders = [("/Library/LaunchDaemons", "system"), ("/Library/LaunchAgents", "gui")]
        if home:
            folders.append((home + "/Library/LaunchAgents", "gui"))
        folders += [("/System/Library/LaunchDaemons", "system"),
                    ("/System/Library/LaunchAgents", "gui")]
        tasks = []
        for folder, kind in folders:
            for name in self._names(folder):
                if not name.endswith(".plist"):
                    continue
                path = "%s/%s" % (folder, name)
                task = self._launchd_task(path, kind, folder, home, status, uid, notes)
                if task:
                    tasks.append(task)
        return tasks

    def _launchd_task(self, path, kind, folder, home, status, uid, notes):
        try:
            with open(self._root + path, "rb") as f:
                data = f.read(_SCHED_MAX_FILE + 1)
            if len(data) > _SCHED_MAX_FILE:
                return None
            job = plistlib.loads(data)
        except OSError:
            return None
        except Exception:  # noqa: BLE001  (plistlib raises several kinds for a bad file)
            # Apple ships the odd malformed one that launchd reads anyway: no note for those
            if not path.startswith("/System/"):
                notes.append("%s isn't a readable property list." % path)
            return None
        if not isinstance(job, dict) or not isinstance(job.get("Label"), str):
            return None
        sched = launchd_schedule(job, self._now())
        if not sched:
            return None
        label = job["Label"]
        if kind == "system":
            user = job.get("UserName") if isinstance(job.get("UserName"), str) else "root"
        else:
            user = self._user_name() if home and folder.startswith(home + "/") else None
        domain = status.get("system" if kind == "system" else "gui/%d" % uid)
        result, enabled = None, None
        if domain is not None:
            enabled = label in domain
            code = domain.get(label)
            if code is not None and code.lstrip("-").isdigit():
                result = dict(_OK) if int(code) == 0 else {"ok": False,
                                                           "text": "Exit status %s" % code}
        return {"id": "launchd:" + path, "source": "launchd", "name": label,
                "schedule": sched[0], "schedule_text": sched[1], "next": sched[2],
                "last": None, "last_result": result, "command": _launchd_command(job),
                "user": user, "file": path, "enabled": enabled,
                "off_reason": "launchd hasn't loaded it." if enabled is False else None}

    # ---- the listing

    @staticmethod
    def _source(what, read, notes):
        """One source's tasks; one that breaks becomes a note, not a failed listing."""
        try:
            return read(notes)
        except Exception as exc:  # noqa: BLE001  (any surprise from a tool or a file)
            why = str(exc)[:200] or type(exc).__name__
            notes.append("The %s couldn't be read: %s" % (what, why))
            return []

    def listing(self):
        notes, tasks = [], []
        if self._platform == "darwin":
            tasks = (self._source("launchd jobs", self._launchd, notes)
                     + self._source("crontab", self._own_crontab, notes))
        elif self._platform.startswith("linux"):
            if self._has_systemd():
                tasks += self._source("systemd timers", self._timers, notes)
            tasks += self._source("cron tasks", self._linux_cron, notes)
            if not self._elevated():
                tasks += self._source("crontab", self._own_crontab, notes)
        tasks.sort(key=_sort_key)
        return {"tasks": tasks, "notes": notes}
