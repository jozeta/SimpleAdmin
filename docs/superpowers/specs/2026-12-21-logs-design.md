# Logs: design

Status: step 1 being built (2026-12-21). Replaces the "Logs" part of
`2026-12-21-services-and-logs-design.md`, which was the first draft.

## Why

The user asked for a log section that is "comprehensive, support search and highlight features
and other good features to support a engineer in locating errors and security enginers to locate
security issues in a incident or similare". Two readers, then:

- an engineer chasing an error: what failed, when, in which program, and what happened just
  before it;
- a security engineer working an incident: who logged in, from where, what was changed, and the
  same thread (an IP, a user name) followed through a noisy log.

## Goals

- Find entries fast in large logs (the macOS unified log writes about 17 000 error entries a
  minute on a quiet Mac, and far more at every level).
- Search that an engineer trusts: plain text, whole word or regular expression, with a case
  switch and terms to exclude.
- Make the interesting part stand out: every match marked, plus extra highlight terms in their own
  colours that mark without filtering.
- From one entry, everything about it and the minutes around it.
- Evidence that leaves the page: export what was found, copy one entry.
- SimpleAdmin's own record of who did what from which address, because SimpleAdmin itself is
  remote access to the computer.

## Non-goals

- Writing, deleting or rotating logs. Logs is read-only.
- A log store or index of our own: SimpleAdmin reads the system's logs where they are, on demand.
- Shipping logs elsewhere (SIEM forwarding), alerting, or rules that run in the background.
- Parsing every application's log format.

## Anti-goals

- A search that silently misses entries. When reading stops early (time cap, result cap, no
  rights) the page says so.
- Anything that runs a shell or puts user text into a command line unescaped.

## Steps

1. **Search and read** (this branch): sources (system log, SimpleAdmin's record), search modes,
   level, time range, more filters, highlighting, newest first with Load older, entry details with
   surrounding entries, export and copy, local time or UTC.
2. **Investigate**: a timeline of matches over the range (click to zoom), counts by level and top
   sources (click to filter), ready-made searches for security work per OS (logins, sudo/su,
   account changes, service crashes, kernel and out-of-memory, firewall), and files in `/var/log`
   (including rotated and `.gz`) as a source.
3. **Live and share**: follow new entries (`WS /ws/logs`, batched every 500 ms, at most 200 a
   batch) with Pause, and the whole search in the page address.

## Step 1 in detail

### Sources

- `system`: the computer's main log.
  - Linux with journald: `journalctl -o json -r --no-pager --since=@<s> --until=@<u>
    -p 0..<lowest level asked for>` (plus `_PID=<n>` when a PID is given), read newest first and
    stopped as soon as enough matches are found.
  - macOS: `/usr/bin/log show --style ndjson --start @<s> --end @<u>` with `--info`/`--debug` only
    when those levels are asked for and a predicate built from the level (and, in text mode, the
    search text against message, process and subsystem, quoted and escaped, and the PID). `log
    show` reads oldest first, so SimpleAdmin reads backwards in windows: 60 s first, doubling up
    to 1 hour while windows come back empty, until enough matches or the start of the range.
  - Linux without journald: `/var/log/syslog`, else `/var/log/messages`, read backwards in
    blocks. Lines are `Mon DD HH:MM:SS host prog[pid]: message` (year inferred: this year, or last
    year when that would be in the future) or start with an RFC 3339 time. Their level is not
    known, so it shows as `info` (my call).
- `simpleadmin`: SimpleAdmin's own console lines since it started, kept in memory (the newest
  5000, my call): start, refused connections, logins (succeeded, wrong password, too many
  attempts), logouts, file changes (save, new, folder, rename, move, copy, upload, delete), process
  and service actions, terminal open and close, user changes, warnings and errors. Each says who
  asked (the address). The same lines go to the console and `LOG_FILE` as before.

### Levels

Five, the same for every source (my call): `critical`, `error`, `warning`, `info`, `debug`.
journald 0–2 → critical, 3 → error, 4 → warning, 5–6 → info, 7 → debug. macOS Fault → critical,
Error → error, Default and Info → info, Debug → debug (macOS has no warning level). The page
asks for critical, error and warning by default; any set can be chosen.

### Search

- `q` with `mode` `text` (substring), `word` (whole word) or `regex` (Python `re`), `case` off by
  default. It matches the message and the source name, so `sshd` finds sshd's own entries too.
- `exclude`: up to 10 terms, one per line, each a case-insensitive substring; an entry matching
  any is left out.
- More filters: `unit` (source name, exact, case-insensitive), `pid`, `user` (name or number).
- Limits: `q` at most 300 characters; a regular expression that doesn't compile is `400
  bad_request` with Python's reason. Messages are matched and returned up to 16 KB each (longer
  ones are cut, with a mark). A regular expression can still be slow on purpose; only a logged-in
  admin can send one, and reading stops at 20 s.

### Results

- Newest first, `limit` (default 500, at most 2000). `more` says there are older matches in the
  range; `next` `{until, skip}` asks for the following page: entries at or before `until`, after
  skipping the first `skip` entries stamped exactly `until` (so entries sharing a timestamp are
  neither lost nor repeated).
- `partial` with `partial_reason` (`time`: stopped at 20 s) when reading stopped early.
- Each entry: `id`, `time` (Unix seconds with microseconds), `level`, `source`, `pid`, `user`,
  `unit`, `message`, `fields` (up to 40 more name/value pairs for the details, text only, each
  value at most 2000 characters).
- `elevated`, and `notes`: plain sentences the page shows, such as "Run SimpleAdmin as
  administrator / root to see every log entry." when it isn't.

### The page

- Top row: search box with Text / Word / Regex and an Aa (match case) switch; source; time range
  (15 minutes, 1 hour, 6 hours, 24 hours, 7 days, or Custom with From and To typed as
  `YYYY-MM-DD HH:MM`, 24-hour); Search.
- Level chips (each a toggle with its icon and word), and "More filters": source name, PID, user,
  exclude terms, and up to 5 highlight terms.
- Results as rows: time (`HH:MM:SS`, with the date when the range spans more than a day), level
  badge (icon and word, never colour alone), source, message on one line (full text in the
  details). Matches are marked; highlight terms get their own colour each, with a key above the
  results. Marking builds text nodes and `<mark>` elements, never HTML from the log.
- Above the rows: "Showing N newest matches" (and "Reading stopped after 20 seconds" or "Older
  entries exist" as they apply), Export (CSV or JSON of the loaded rows) and Local time / UTC.
- Below: Load older.
- A row opens the details: every field, Copy (the entry as text), Filter to this source, and Show
  surrounding entries (2 minutes either side, every level, no search, the entry marked in the
  list). Back to results returns to the search as it was.
- Empty, loading, error and "not supported" states as in the other sections.

### API

- `GET /api/logs?source=&since=&until=&levels=&q=&mode=&case=&exclude=&unit=&pid=&user=&limit=&skip=`
  → `{source, kind, entries:[...], more, next, partial, partial_reason, elevated, notes:[]}`;
  `kind` is `journald`, `unified`, `file`, `simpleadmin` or `null` (no system log found:
  `entries` empty and a note). Defaults: `source=system`, `until` now, `since` 15 minutes before
  `until`, `levels=critical,error,warning`, `mode=text`. `400 bad_request` for anything malformed.
- Feature `logs` (FEATURES), activity like any request.
- Windows gets the same route with `Get-WinEvent` when the Windows server is merged; the contract
  tests skip for `ps` until then.

### Decisions (my calls)

- Filtering by text happens in SimpleAdmin for every source (journald's `--grep` needs a PCRE
  build), with the macOS predicate narrowing text mode first for speed.
- No separate API for the surrounding entries or export: the page asks `/api/logs` with a narrow
  range, and exports what it has loaded, saying so.
- SimpleAdmin's record is in memory only; `LOG_FILE` is how to keep it.
