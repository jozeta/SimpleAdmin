# Services and Logs

Date: 2026-12-21. Milestone 0.5. Requirements from the main design
(`2026-12-17-simpleadmin-design.md`, features 6 and 7): a list of services with their state, and
start, stop and restart (systemd, launchd, Windows services); read-only system logs with a text
filter, a time range and live follow (journald or `/var/log`, the macOS unified log, the Windows
Event Log). Not in scope (main design): enabling or disabling services at boot, editing service
definitions. The owner asked for the plan to be carried out without questions (2026-12-20); every
choice below not in the main design is marked (my call).

## Services

### What the list shows

- Linux (systemd only; otherwise the section says "Services need systemd, which this computer
  doesn't use"): every installed `.service` unit (`list-units --all` plus unloaded, installable ones from `list-unit-files`; never the power,
  reboot, suspend, rescue or emergency units, which are the Power section's), with
  its description, its state and whether it starts at boot (from `list-unit-files`; shown, never
  changed). System services only (my call: `systemctl --user` services are left for later).
- macOS (launchd): the system domain (`system`, LaunchDaemons) and the domain of the account
  SimpleAdmin runs as (`gui/<uid>`, LaunchAgents) (my call: other users' agents are theirs), from
  `launchctl print <domain>`. Running apps that macOS registers there (`application.*` labels) are
  left out: they aren't services (my call). Apple's own services (`com.apple.*`, some 700) are
  hidden until **Show Apple's services** is ticked (my call: the ones people manage are third-party).
- States: **Running** (with its PID), **Stopped**, **Failed** (systemd `failed`; launchd: a non-zero
  last exit status), **Starting** / **Stopping** (systemd's `activating` / `deactivating`), and
  **Done** for a one-shot systemd unit that has run (`active` / `exited`). launchd's bracketed status
  flags (`(jt)`, `(pe)`) count as stopped.
- Search by name and description; a filter for All / Running / Stopped / Failed; sorted by name. No
  automatic refresh (my call: services rarely change by themselves): **Refresh**, and a refresh
  after each action.
- Clicking a name opens its details: where it is defined (unit file or plist), the program, the
  PID, the last exit status, whether it starts at boot (systemd) or is kept alive (launchd, which
  restarts a KeepAlive job that is stopped: the Stop confirmation says so).

### Actions

- **Start** for a stopped or failed service, **Stop** and **Restart** for a running one, each
  after a confirmation that names the service (my call, after review: Start too, because starting
  a unit can do anything, such as reboot).
  - systemd: `systemctl --no-ask-password start|stop|restart -- <unit>`.
  - launchd: start = `launchctl kickstart <domain>/<label>`; stop = `launchctl kill SIGTERM
    <domain>/<label>`; restart = `launchctl kickstart -k <domain>/<label>`.
  - The id sent back must name a service in the current listing (a unit name, or `system/<label>`
    or `gui/<uid>/<label>` for SimpleAdmin's own uid): nothing from the page reaches a tool that
    the listing didn't show.
- Rights: on Linux every action needs administrator rights; on macOS system services do and the
  account's own agents don't. Without them the buttons are greyed with the lock by the rights rule
  and the server answers `403 not_elevated` without running anything.
- Each action counts as activity, is logged on the console, and runs as an argument list with a
  timeout (30 s to read, 100 s for an action: systemd waits up to 90 s for a stop), never through
  a shell. A failed action is logged too. A tool that fails gives `502 failed` with its first error
  line.
## Logs

### Reading

- One query form: a text filter (case-insensitive substring), a time range (last 15 minutes by
  default; 1 hour, 6 hours, 24 hours, 7 days), and a level (errors and worse / warnings and worse /
  everything; errors by default, my call: the macOS unified log writes some 40 000 entries a minute
  on a quiet machine).
- The newest 1000 matching entries, newest first (my call), each with time (24-hour), level,
  source (process or unit) and message; the page says when there were more than 1000 and to
  narrow the range or filter.
- Sources and how the filter reaches them:
  - Linux with journald: `journalctl -o json --since=<time> -p <level> --no-pager`, read to the
    end with the newest 1000 kept, the text filter applied by SimpleAdmin (`--grep` needs PCRE
    builds) (my call). Without journald: the text files `/var/log/syslog` or `/var/log/messages`
    read backwards (my call: no rotated or compressed files).
  - macOS: `log show --style ndjson --start <time> --predicate '<level and text>'`, with the text
    passed as a quoted predicate literal (quotes and backslashes escaped), never a shell.
  - Reading stops after 20 s with what was found and a note (my call).
- Without administrator rights, journald shows only the account's own entries on many systems; the
  page says "Run as administrator / root to see every log entry" when it isn't elevated.

### Follow

- `WS /ws/logs?level=&q=` streams new entries as they come (`journalctl -f`, `log stream`), batched
  every 500 ms, at most 200 entries per batch (the rest dropped with a count) (my call). Output is
  never activity, like the stats stream; the stream ends with the session.

## API (both backends)

- `GET /api/services` → `{supported, elevated, manager, services:[{id, name, description, state,
  detail, pid, boot, scope, needs_admin}]}`; `manager` is `systemd`, `launchd` or `null`; `scope`
  is `system` or `user`; `boot` is `enabled`, `disabled`, another unit-file state, or `null`.
- `GET /api/services/info?id=` → `{id, name, path, program, pid, last_exit, boot, keepalive}`
  (fields that don't apply are `null`); `404 not_found`.
- `POST /api/services/action` `{id, action}` with `action` one of `start`, `stop`, `restart` →
  `200 {service}` (its new listing entry); `400 bad_request`; `404 not_found`; `403 not_elevated`;
  `502 failed {message}`; `501 not_supported` without systemd.
- `GET /api/logs?since=&level=&q=` → `{entries:[{time, level, source, message}], more, partial,
  elevated}`.
- `WS /ws/logs?level=&q=` → text frames `{entries:[...], dropped}`.

Windows: the Windows server gets the same routes with `Get-Service` and `Get-WinEvent`; until then
the contract tests skip for `ps`, as for the other sections.
