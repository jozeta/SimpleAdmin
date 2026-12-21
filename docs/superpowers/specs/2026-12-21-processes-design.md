# Processes

Date: 2026-12-21. Milestone 0.3, second half. Requirement from the main design
(`2026-12-17-simpleadmin-design.md`, feature 4): a sortable and searchable process list (name, PID,
user, CPU, memory), end a process, start a command. The owner asked for the plan to be carried out
without questions (2026-12-20); every choice below not in the main design is marked (my call).

## Goals

- A list of every process the account can see: name, PID, user, CPU %, memory (bytes and % of RAM),
  and the full command line on demand.
- Sort by any column (CPU by default, highest first), search by name, command, user or PID.
- Refreshes every 3 s while the page is open and the tab visible; **Pause** stops it (my call).
- End a process: **End** (SIGTERM) after a confirmation that names it, and **Force end** (SIGKILL)
  in the same confirmation (my call: one dialog, two buttons, Force styled as danger).
- Start a command: a field takes a command line, split like a shell would (quotes, backslashes) but
  run as an argument list, never through a shell; it runs detached in the home folder with no
  input and its output discarded, and the answer gives its PID. The dialog says to use the
  Terminal for commands whose output matters (my call).
- Without administrator rights, ending another user's process is greyed with the lock by the shared
  rights rule; the server answers `403 not_elevated` anyway.

## Non-goals

- No process tree, no per-thread view, no renice, no open-files list (later, if asked).
- Windows: the Windows server gets the same routes when its system actions are built; until then the
  contract tests skip for `ps`, as for files and users (the documented exception, my call).

## Safety

- `pid` must be a positive integer. PID 1, PID 0, SimpleAdmin's own PID and its parent are refused
  (`400 protected`): ending them would take the machine or the admin page down (my call).
- PID reuse: the list gives each process a `start` token (Linux: start time in clock ticks from
  `/proc/<pid>/stat`; macOS: `ps -o lstart=`). `end` must send it back, and the server checks it
  just before signalling: a different process with the same PID gives `409 changed`.
- `start` refuses an empty command and anything over 4 KiB; the program is looked up on `PATH`
  (`shutil.which`) and a missing one is `404 not_found` before anything runs.
- Both actions count as activity; the automatic refresh (`GET /api/processes?auto=1`) doesn't, so
  an open Processes page doesn't keep an idle server running.

## API

- `GET /api/processes[?auto=1]` → `{me, elevated, total_mem, processes: [{pid, ppid, name, user,
  cpu_pct, mem, command, start}]}`. CPU on Linux is measured between two reads of `/proc` (the
  previous request's, or 0.25 s apart on the first); on macOS it is `ps`'s `%cpu`.
- `POST /api/processes/end {pid, start, force}` → `204`; `404 not_found` (gone), `409 changed`
  (PID reused), `403 not_elevated` / `403 permission_denied`, `400 protected`.
- `POST /api/processes/start {command}` → `201 {pid}`; `400 bad_command` (empty, too long,
  unbalanced quotes), `404 not_found` (no such program), `403 permission_denied`.

## UI

- A table on wide screens; on phones (under 600 px) each process is a card with name, PID, user,
  CPU and memory and its End button (my call: no sideways scrolling).
- Sort by clicking a column header (`aria-sort`); a search field filters as you type; the count
  ("312 processes, 12 shown").
- Clicking a row's name shows its full command line and parent PID in a dialog.
- States: loading, error with Try again, empty search result, and a toast for every action.

## Approaches

1. **Poll a JSON list (chosen, my call).** Simple, works with the existing request checks, and
   `auto=1` keeps it out of the idle clock.
2. A WebSocket stream like `/ws/stats`: lower overhead, but a second stream with its own lifecycle
   for a list that changes every few seconds anyway.
3. psutil: ruled out (no runtime dependencies).
