# SimpleAdmin API contract

Both servers (`dist/simpleadmin.py` and `dist/simpleadmin.ps1`) implement exactly this API. The
black-box suite in `tests/contract/` is the acceptance gate for both:

```sh
SA_SERVER=py python3 -m unittest tests.contract.test_api -v
SA_SERVER=ps python3 -m unittest tests.contract.test_api -v   # needs PowerShell (SA_PWSH=1 for pwsh)
```

## General

- All JSON is UTF-8. Errors are `{"error": "<code>", "message": "<plain words>"}`.
- The session cookie is `sa_session`, with `HttpOnly; SameSite=Strict; Path=/`, plus `Secure` when
  HTTPS is on. The session lives in memory only.
- Requests that change state (every `POST`) need a valid session (except login), an `Origin` equal
  to `<scheme>://` plus this request's own `Host` header (see "Allowed hosts"), and
  `X-SimpleAdmin: 1`. Failures give `401 not_logged_in` or `403 bad_origin`.
- **Activity rule:** only authenticated requests under `/api/` other than `GET /api/session` reset
  the idle timer (a successful `POST /api/login` counts), and only once they pass every check: a
  request refused with `401`, `403 bad_origin` or `403 feature_off` does not count. `GET /api/session` (the UI's background
  probe), the page and its assets (`/`, `/assets/*`) and all WebSocket traffic, handshakes included,
  never do (terminal input will, in 0.4).
- While the server stops, a request under `/api/` that still arrives (on a kept-alive connection)
  gets `503 {"error": "stopping", ...}` and the connection is closed, before any other check; never
  `401`, so the page shows that SimpleAdmin stopped rather than that the session ended (the page
  shows its Stopped screen for any request answered this way).
- Other error codes: an unknown path under `/api/` gives `404 not_found`; a known path with the
  wrong method gives `405 method_not_allowed`; other unknown paths give a plain-text 404.
- **Features:** an endpoint that belongs to a feature turned off in `FEATURES` gives
  `403 {"error": "feature_off", ...}` (after the session and `Origin` checks), and a WebSocket
  handshake to it is refused with `403` before the upgrade. In this version `GET /api/stats`,
  `GET /api/hardware` and `WS /ws/stats` belong to `dashboard`, `WS /ws/terminal` to `terminal`, `WS /ws/logs` to
  `logs`, and `/api/users` and
  everything under `/api/users/` belong to `users`.
- **Read-only mode** (`READ_ONLY = True`):
  after the session and `Origin` checks, every `POST` is refused with
  `403 {"error": "read_only_mode", "message": "SimpleAdmin runs in read-only mode (READ_ONLY in its settings)."}`
  except these seven, an allow-list so that a route added later is refused by default:
  `/api/login`, `/api/logout`, `/api/keepalive`, `/api/stop`, `/api/sessions/end`,
  `/api/updates/check` and `/api/files/search/cancel` (signing in or out, staying or stopping,
  ending sessions, refreshing the package tools' lists, which reading the waiting updates needs,
  and stopping a running file search, which only stops work). `WS /ws/terminal` is refused the
  same way before the upgrade; `WS /ws/stats` and `WS /ws/logs` work. Every `GET` works. The
  refusal comes before the `feature_off` and users checks and before the body is read, and it is
  not activity. (A file change on a read-only disk is `403 read_only`, a different code.)

## Allowed hosts

Every request, HTTP or a WebSocket handshake, is checked right after the network allow-list and
before routing: the `Host` header must name this server and carry its port. This stops DNS
rebinding, where a foreign name resolves to the server's address.

- Exactly one `Host` header. More than one gives `400 bad_request` (plain-text 400 outside
  `/api/`) and the connection is closed.
- An IP literal is accepted whatever the address: IPv4, or bracketed IPv6 with an optional zone
  (`[fe80::1%25en0]`). An address cannot be rebound, and this way a multi-homed machine, a VPN or an
  address the server didn't detect still works.
- A name must be one of `localhost`, the machine's hostname or `<hostname>.local` (on macOS the
  short name before the first dot plus `.local`), compared case-insensitively with one trailing dot
  dropped. These are the names in the certificate, worked out once at start-up.
- The port must equal `PORT` (it may be left out only when `PORT` is the scheme's default).
- A missing or other `Host` gets `403 {"error": "bad_host", ...}` under `/api/` and, elsewhere, a
  plain-text 403 that says: `This address isn't allowed. Open one of the addresses SimpleAdmin
  printed when it started.` The connection is closed.
- `Origin`, where required, must equal `<scheme>://` plus this request's own `Host` (compared after
  the same normalisation, with a left-out port read as the scheme's default), and that `Host` must
  pass the check above. A page on another address therefore cannot present an IP-literal `Origin`
  for this server.

## Connection limits

- At most 64 connections are open at once, and at most 24 from one address (IPv6: from one /64
  network; all of `fe80::/10` counts as one address); a new connection beyond either is closed at
  once.
- A connection counts as not signed in until one of its requests carries a valid session cookie.
  Such connections may take at most 40 of the 64 places, and at most 12 from one address, so
  devices that never sign in can't take the places of a signed-in browser. An address with a live
  session may go past the 40 (still within its own 12 and 24), so a full pool doesn't keep a
  signed-in browser from opening new connections.
- A response to a request without a valid session (assets, `GET /api/session`, `POST /api/login`,
  every `401`) carries `Connection: close` and ends the connection; a browser signs in and goes on
  over a new connection.
- With an IPv4 `BIND`, the IPv6 side of the port is held too (`[::]` for `0.0.0.0`, `[::1]` for a
  loopback address): bound but not listening, so connections there are refused and no other
  program can serve the port over IPv6. If another program has it, SimpleAdmin refuses to start
  (`Port <port> is already in use for IPv6 ...`); without IPv6 on the computer it goes on.
- The TLS handshake plus the request line and headers must arrive within 15 s of the connection
  (or, on a kept-alive connection, of the previous response); otherwise the connection is closed.
  Each read also times out after 10 s.
- JSON request bodies are capped at 64 KiB (`413 too_large`); malformed JSON gives
  `400 bad_request`. A body must arrive within 15 s of the end of the headers; otherwise the
  connection is closed.
- A response to a request whose declared body (`Content-Length` above 0, or any
  `Transfer-Encoding`) the server did not read, such as a `401`, `403`, `404` or `405`, or
  `POST /api/logout` or `/api/keepalive` with a body, carries `Connection: close` and ends the
  connection, so the body is never read as the next request.

## Security headers

On every response: `Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self';
img-src 'self' data:; font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self';
frame-ancestors 'none'; object-src 'none'; require-trusted-types-for 'script'` (one line),
`X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`. Responses under `/api/*` also send
`Cache-Control: no-store`.

## Endpoints

| Method and path | Auth | Result |
| --- | --- | --- |
| `GET /` and `GET /assets/<path>` | none | The embedded bundle, with the security headers. |
| `GET /api/session` | none | `{authenticated, version}` |
| `POST /api/login` `{password}` | origin + header | `200 {ok:true}` and sets the cookie; `401 wrong_password`; `429 too_many_attempts {retry_after}` with a `Retry-After` header (same seconds) |
| `POST /api/logout` | session | `204` |
| `GET /api/system` | session | `{hostname, os, os_version, uptime_s, ips[], reach{}, elevated, version, idle_timeout_s, session_timeout_s, refresh{dashboard_s, processes_s}, read_only, features{}}` |
| `GET /api/stats` | session; `dashboard` on | `{ts, cpu_pct, mem:{total, used}, disks:[{mount, total, used}], sensors, gpu_pct, idle_remaining_s}`; `sensors`: see "Hardware" |
| `GET /api/hardware[?refresh=1]` | session; `dashboard` on | `{cpu, memory_total, machine, disks, read_at}` (see "Hardware"); Python server only for now |
| `POST /api/keepalive` | session | `204` |
| `POST /api/stop` | session | `202`; the process exits within 3 s, even with WebSockets open; `409 busy` while updates are being installed |
| `GET /api/sessions` | session | `{sessions: [{id, ip, browser, since, last_active, current}]}` (see "Sessions") |
| `POST /api/sessions/end` `{id}` \| `{others: true}` \| `{all: true}` | session + origin + header | `200 {ended}`; `204` with the cookie cleared when this browser's own session is among them; `404 not_found`; `400 bad_request` |
| `GET /api/users` | session; `users` on | `{elevated, filevault, users[], groups[]}` (see "Users and groups") |
| `POST /api/users` `{name, full_name, password, groups[]}` | session + origin + header; `users` on; elevated | `201 {user}` |
| `POST /api/users/<name>/groups` `{add[], remove[]}` | as above | `200 {user}` |
| `POST /api/users/<name>/password` `{password}` | as above | `204` |
| `POST /api/users/<name>/lock` `{locked, end_sessions}` | as above | `204`, or `200 {warning}` when the change worked only in part (see "Lock and unlock") |
| `POST /api/users/<name>/delete` `{keep_home}` | as above | `204` |
| `GET /api/files?path=` | session; `files` on | `{path, root_name, fold_case, truncated, entries:[{name, type, size, mtime, link, link_to, hidden}]}` (see "Files") |
| `GET /api/files/download?path=` | as above | `200` the file's bytes, `application/octet-stream`, `Content-Disposition: attachment` |
| `POST /api/files/upload?path=&name=&overwrite=1` raw body | session + origin + header; `files` on | `201`; `409 exists` without `overwrite=1`; `409 is_folder`; `507 no_space`; `411 length_required` |
| `POST /api/files/mkdir` `{path, name}` | as above | `201`; `409 exists` |
| `POST /api/files/rename` `{path, name}` | as above | `204`; `409 exists` |
| `POST /api/files/delete` `{path}` | as above | `204` (a folder with everything in it; a link, never its target) |
| `POST /api/files/new` `{path, name}` | as above | `201` an empty file; `409 exists` |
| `POST /api/files/move` `{from, to, name?}` | as above | `204`; `409 exists`; `400 into_itself`; `400 other_disk` |
| `POST /api/files/copy` `{from, to, name?}` | as above | `201 {hard_links}`; `409 hard_link`; `409 exists`; `400 into_itself`; `400 too_deep`; `400 too_many`; `409 busy`; `507 no_space` |
| `GET /api/files/info?path=` | session; `files` on | `{name, path, type, size, items, partial, mtime, ctime, created, mode, mode_octal, owner, group, attributes, link_inside, system}` |
| `GET /api/files/search?path=&q=&content=0\|1&id=` | session; `files` on | `{results:[{path, kind, size, mtime, line, snippet, link, link_to, hidden}], truncated, reason, skipped}`; `429 busy` (see "Search") |
| `POST /api/files/search/cancel` `{id}` | session + origin + header; `files` on; allowed in read-only mode | `204`: this session's running search with that `id` stops |
| `POST /api/files/chmod` `{path, mode, recursive}` | session + origin + header; `files` on | `200 {changed, skipped, hard_links}`; `400 bad_mode`; `400 special_bits`; `400 is_link`; `409 hard_link`; `400 too_many` |
| `POST /api/files/chown` `{path, owner, group, recursive}` | as above; root only | `200 {changed, skipped, hard_links}`; `403 not_elevated`; `400 unknown_user`; `400 unknown_group`; `400 is_link`; `409 hard_link` |
| `GET /api/files/text?path=` | session; `files` and `editor` on | `{text, mtime_ns, size, file_id}`; `413 too_large` over 1 MiB; `415 not_text` |
| `POST /api/files/text` `{path, text, expect}` | session + origin + header; `files` and `editor` on | `200 {mtime_ns, size, file_id}`; `409 changed`; `409 through_link`; `400 is_link`; `413 too_large` |
| `GET /api/processes[?auto=1]` | session; `processes` on | `{me, elevated, total_mem, processes:[{pid, ppid, name, user, cpu_pct, mem, command, start, path, files_path}]}` (see "Processes"); `auto=1` is not activity |
| `POST /api/processes/end` `{pid, start, force}` | session + origin + header; `processes` on | `204`; `400 protected`; `404 not_found`; `409 changed`; `403 not_elevated` / `permission_denied` |
| `GET /api/processes/ports[?auto=1]` | session; `processes` on | `{ports:[{proto, family, local, local_port, remote, remote_port, state, pid, name, user}], complete}` (see "Ports and connections"); `auto=1` is not activity |
| `GET /api/processes/info?pid=N&start=S` | session; `processes` on | `{pid, ppid, parent, children[], command, cwd, cwd_files_path, started, user, threads, files[], files_total, files_note}` (see "Process details"); `400 bad_request`; `404 not_found`; `409 changed` |
| `POST /api/processes/start` `{command}` | session + origin + header; `processes` and `terminal` on | `201 {pid}`; `400 bad_command`; `404 not_found`; `403 permission_denied` |
| `GET /api/services` | session; `services` on | `{supported, manager, elevated, services:[{id, name, description, state, detail, pid, boot, scope, needs_admin}]}` (see "Services") |
| `GET /api/services/info?id=` | as above | `{id, name, path, program, pid, last_exit, boot, keepalive}`; `404 not_found` |
| `GET /api/terminal/commands` | session; `terminal` on | `{version, commands:[{name, command}]}` (see "Saved commands") |
| `POST /api/terminal/commands` `{version, commands}` | session + origin + header; `terminal` on | `200 {version, commands}`; `400 bad_request`; `409 stale`; `500 save_failed` |
| `GET /api/services/scheduled` | as above | `{tasks:[{id, source, name, schedule, schedule_text, next, last, last_result, command, user, file, files_path, enabled, off_reason}], notes:[]}` (see "Scheduled tasks"); read-only |
| `GET /api/power` | session; `power` on | `{elevated, actions, how, busy}` (see "Power") |
| `POST /api/power` `{action}` | session + origin + header; `power` on; elevated | `202 {action}`; `400 bad_request`; `403 not_elevated`; `409 busy`; `501 not_supported` |
| `POST /api/services/action` `{id, action}` | session + origin + header; `services` on | `200 {service}`; `400 bad_request`; `404 not_found`; `403 not_elevated`; `409 masked` (start or restart of a masked unit); `502 failed {message}`; `501 not_supported` |
| `GET /api/security[?auto=1]` | session; `security` on | `{checks:[{id, title, state, detail, how}], checked_at, updates?}` (see "Security checks") |
| `GET /api/updates[?auto=1]` | session; `updates` on | `{checking, checked_at, elevated, sources, restart_needed, job}` (see "Updates"); `auto=1` is not activity |
| `POST /api/updates/check` | session + origin + header; `updates` on | `202` and the same answer: a check starts unless one runs, or an install (one follows it) |
| `POST /api/updates/install` `{source, ids}` | session + origin + header; `updates` on; elevated except Homebrew | `202 {job}`; `400 bad_request`, `unknown_source`, `unknown_update`, `select_not_supported`; `403 not_elevated`; `409 busy`, `not_checked` |
| `GET /api/updates/job?since=N[&auto=1]` | session; `updates` on | `{job, lines: [{seq, text}], next, dropped}`: the install's output after line `N`; `auto=1` is not activity |
| `WS /ws/terminal?cols=C&rows=R` | session + `Origin` at the handshake; `terminal` on | The account's shell in a pseudo-terminal (see "Terminal"); `400 bad_request` for a size outside 1–1000, `503 busy` when 8 are open, `500 no_shell` if the shell can't start |
| `WS /ws/logs?<query>` | session + `Origin` at the handshake; `logs` on | New log entries as they come (see "Logs", following) |
| `WS /ws/stats` | session + `Origin` at the handshake; `dashboard` on | A stats object (as `/api/stats`) every 2 s; closed with code 1008 within 1 s of the session ending (logout) |

`gpu_pct` is the busiest GPU's busy percentage (0–100), or `null` when this machine's GPU usage
can't be read without administrator rights (no GPU, a virtual machine, Intel graphics on Linux).
Sources: macOS `ioreg` (IOAccelerator "Device Utilization %"); Linux
`/sys/class/drm/card*/device/gpu_busy_percent`, then `/usr/bin/nvidia-smi` if present; Windows the
`GPU Engine` performance counters, summed per adapter. Every working source is read and the busiest
GPU wins (a laptop's integrated and discrete GPUs both count). A GPU the kernel has put to sleep
(`power/runtime_status` is `suspended`) counts as 0 and isn't read, so the dashboard never wakes
it; a discrete GPU that is already awake may stay awake while a dashboard is open, because reading
it counts as use. The GPU is read on its own thread
about every 2 s while a dashboard is open, never inside a request, and not at all when none is
open; a source that fails or finds nothing is skipped for a minute.

`POST /api/login` also needs the `Origin` and `X-SimpleAdmin: 1` checks: without the header, or with a
foreign `Origin`, it gives `403 bad_origin` even with the right password (login is only exempt from
the session requirement).

`/api/system` fields: `reach` is `{lan: {reachable, url}, internet}`. It is computed from the actual
listening socket, not from the `BIND` text: its family, its bound address (an IPv4-mapped address
counts as IPv4) and whether an IPv6 socket is dual-stack. Every IPv6 unspecified spelling of `BIND`
(`::`, `::0`, `0::0`) is bound dual-stack; a host name is judged by the address it resolved to. The
address set is every address on every interface, read once at start-up (macOS: `ifconfig -a`;
Linux: `ip -o addr show`, else `/proc/net/if_inet6` plus `ifconfig -a`; Windows: the network
interfaces' unicast addresses); it is used only here, not
for `ips` or the certificate names. The served addresses are the bound address when it is specific;
otherwise the non-loopback addresses of the set (IPv4-mapped ones unwrapped) of the served families:
IPv4 for an IPv4 socket (or `::ffff:0.0.0.0`), IPv6 for an IPv6-only socket, both for a dual-stack
one. `lan.reachable` is `true` when a served address (link-local ones skipped for a wildcard bind)
lies inside an allowed, non-loopback network, or when the bind is a wildcard and the set holds no
such usable address of a served family (then `url` is `null`). It is `false`, with `url` `null`, when
the bound address is loopback, when `ALLOWED_NETWORKS` admits only loopback, or when no served
address is inside an allowed network. `lan.url` is such an address (IPv4 first, and among those one
listed in `ips` first; IPv6 in brackets; never an IPv4-mapped form), with `https` or `http` per
`HTTPS` and `PORT`. `internet` is `"blocked"` when the bound address is loopback or every allowed
network lies within the `private` ranges (allowed networks inside `::ffff:0:0/96` are ignored: the
allow-list check unwraps IPv4-mapped clients, so they never match). Otherwise it is `"exposed"` when
a served address is reachable from outside (outside the private ranges, not multicast, reserved or
unspecified; `100.64.0.0/10` counts, because other customers of the same ISP share it) and inside an
allowed network of its version that is not within the private ranges; otherwise
`"port_forward_only"`. An allow-list that admits `100.64.0.0/10` is therefore not "blocked". When the
interface addresses can't be read, the answer gives the benefit of the doubt: `lan.reachable` is
`true` (with a `url` only if an `ips` address of a served family is inside an allowed network) and
`internet` is `"exposed"` whenever the allow-list admits a non-private network, never
`"port_forward_only"`; the loopback and `"blocked"` cases are unchanged. The IPv6 outbound address
used for `ips` is not put in the certificate names. The server works this out from its own socket,
settings and addresses; it sends no request to any outside host. It sees direct connections only: a
tunnel (cloudflared, ngrok), a reverse proxy, or a router port forward that rewrites the client
address can expose SimpleAdmin without it showing here. `idle_timeout_s` is `IDLE_TIMEOUT_MINUTES * 60` (default 1800; 0 = never).
`IDLE_TIMEOUT_MINUTES` accepts fractions, so `idle_timeout_s` is a number that need not be a whole
one (it is sent as an integer when it is whole). `refresh` is `DASHBOARD_REFRESH_SECONDS` (how
often `WS /ws/stats` pushes a frame, default 2) and `PROCESSES_REFRESH_SECONDS` (how often the
Processes page asks `GET /api/processes?auto=1`, default 3), each 1 to 60. `features`
is the `FEATURES` setting (keys `dashboard`, `files`, `editor`, `processes`, `terminal`,
`services`, `logs`, `updates`, `power`, `users`, each a boolean); the Windows server reports every
section it doesn't have yet as `false`, whatever the setting. `read_only` is the
`READ_ONLY` setting (see "General").

`GET /api/*` without a session gives `401 not_logged_in`. A WebSocket handshake without a session or
with a foreign `Origin` is refused before the upgrade: `401` without a session, `403` for a foreign
`Origin`.

## Hardware

**Temperatures and fans** (`sensors` in every `/api/stats` and `/ws/stats` frame):
`{"temps": [{"label", "c", "high", "crit"}], "fans": [{"label", "rpm"}]}`, or `null` when this
machine has nothing to read. `c`, `high` and `crit` are degrees Celsius with one decimal; `high`
and `crit` are the sensor's own limits, `null` when it gives none. Read at most every 10 s and
reused in between (a failed read keeps the last good value for up to 3 reads in a row, then
`null`), on a thread of their own (never inside the stats sample), which stops after
30 s without a stats request; the request that starts it waits at most 1 s for the first reading.

- Linux: every `/sys/class/hwmon/hwmon*` chip: `temp<N>_input` (millidegrees) with `temp<N>_label`,
  `temp<N>_max` → `high` and `temp<N>_crit` → `crit`; `fan<N>_input` (rpm) with `fan<N>_label`. The
  label is the chip's `name` plus the sensor's label, or plus its number when a chip has several
  unlabelled ones. Readings outside −40…150 °C are left out (unset or broken sensors), and limits
  of 0 or 200 °C and over. `drivetemp` chips (disk temperatures) are skipped: each reading sends
  the disk a command and keeps a hard disk from spinning down; disk temperatures are in
  `/api/hardware` instead. When hwmon has no temperatures, `/sys/class/thermal/thermal_zone*`
  (`type`, `temp`, and the `hot` and `critical` trip points as `high` and `crit`).
- macOS: always `null`: its sensors need root and `powermetrics`, which is slow and differs by chip.
- Windows, without administrator rights: each graphics card's temperature, highest allowed
  temperature (`crit`) and fan (`D3DKMTQueryAdapterInfo`, Task Manager's source), each NVMe disk's
  temperature with its own limits, and the thermal zones Windows counts (mostly laptops). Windows
  has no built-in way to read the processor's temperature on most desktops.

**`GET /api/hardware[?refresh=1]`**:

```json
{"cpu": {"model": "Apple M2", "cores": 8, "threads": 8},
 "memory_total": 17179869184,
 "machine": {"vendor": "Apple", "model": "MacBook Air (Mac14,2)"},
 "disks": [{"name": "disk0", "model": "APPLE SSD AP0512Z", "size": 500277792768, "type": "ssd",
            "removable": false, "mounts": ["/"],
            "smart": {"health": "passed", "temperature_c": 43, "power_on_hours": 287},
            "smart_note": null}],
 "read_at": 1797897308.5}
```

- Any field the system doesn't give is `null` (`machine` as a whole when neither vendor nor model
  is known). `size` and `memory_total` are bytes; `read_at` is when this answer was collected
  (seconds since 1970).
- Collected at most once a minute and reused; `refresh=1` collects again, but only when the last
  collection is at least 10 s old (otherwise the cached answer). One collection runs at a time; a
  request that comes in while one runs waits for it and gets its answer, so requests never queue
  up collections. A collection that fails is not cached; every request that waited for it gets
  the same error, and only a request that comes in afterwards starts a new one.
- `type` is `ssd`, `hdd`, `nvme` or `unknown`. `mounts` are the disk's mount points as the
  dashboard lists them.
- Linux: `/proc/cpuinfo` (`model name`, else `Hardware`; cores from distinct `physical id` +
  `core id` pairs, else the thread count; threads from the live CPU count), `MemTotal` from
  `/proc/meminfo` (procfs files read whole, up to 4 MiB), `/sys/class/dmi/id` (`sys_vendor`,
  `product_name`, and on Lenovo `product_version` in front when it differs; placeholders such
  as "To Be Filled By O.E.M." are dropped), else `/proc/device-tree/model`. Disks are
  `/sys/block/*` without loop, RAM, zram, device-mapper, md, nbd and empty drives: `size`
  (512-byte sectors), `removable`, `queue/rotational` and `device/model`; `nvme*` names are `nvme`.
  Mounts come from `/proc/mounts`, with LVM and LUKS volumes traced to the disks under them. A disk
  that can't be read (unplugged meanwhile, a garbled `diskutil` answer) is left out; it never
  fails the whole answer.
- macOS: `sysctl -n machdep.cpu.brand_string hw.physicalcpu hw.logicalcpu hw.memsize`,
  `system_profiler SPHardwareDataType -json` once (15 s timeout; the serial number is never kept),
  `diskutil list -plist` and `diskutil info -plist <disk>` (10 s timeouts) for the physical whole
  disks (virtual APFS containers and disk images are skipped), with the mounts of the APFS volumes
  stored on them. A "Not Supported" SMART answer for a drive that lists SMART keys (diskutil was
  busy) is asked again once. diskutil's own SMART verdict (`Verified` → `passed`, `Failing` → `failed`) and,
  where the drive reports them, its temperature and power-on hours fill `smart` without root.
- Windows: `Win32_Processor`, `Win32_ComputerSystem` (a home-built computer is named by
  `Win32_BaseBoard`; on Lenovo the readable name comes from `Win32_ComputerSystemProduct`) and
  `MSFT_PhysicalDisk` for the physical disks, without empty readers and disk images. `name` is
  "Disk 0", `mounts` are drives (`C:\`). `smart.health` is Windows' own verdict (`Healthy` →
  `passed`; `Warning` and `Unhealthy` → `failed`), and `failed` when an NVMe disk's health log
  warns; the log also gives its temperature and hours, without administrator rights. Other
  solid-state disks give those only to an administrator, and a hard disk isn't asked (it would
  wake). The disks of a storage pool have no `mounts`.
- Linux and macOS: `smart` from `smartctl -j -n standby -H -A /dev/<name>` (an argument list, 10 s timeout) only when SimpleAdmin
  runs as root and a trusted `smartctl` is found in `/usr/sbin`, `/usr/bin`, `/sbin`, `/bin`,
  `/usr/local/sbin` or `/usr/local/bin` (never `PATH`, never Homebrew's folders): its real path is a
  regular, executable file owned by root that group and others can't change, and every folder up
  to `/` is owned by root and not writable by group or others. Its exit code is a bit mask, so the
  JSON is read whatever it is. `-n standby` leaves a sleeping disk asleep: smartctl then exits
  with 2 and "Device is in STANDBY (or SLEEP) mode", and `smart_note` is "Asleep; health not
  read." `health` is `smart_status.passed`; `temperature_c` is
  `temperature.current`; `power_on_hours` is `power_on_time.hours`.
- `smart_note` says why `smart` is `null`: "Install smartmontools and run as root to see disk
  health." (or just one of the two when the other is met), "smartctl was found but isn't owned by
  root, so it isn't run as root." (only untrusted copies were found), "Disk health needs
  smartmontools 7 or newer.", "This disk doesn't report its health.", "Asleep; health not read.",
  "Reading this disk's health didn't finish in time." or "Reading this disk's health failed."

## Users and groups

On Windows these are the computer's own (local) accounts; on a domain controller, whose accounts
are the whole domain's, every users route answers `501 not_supported`.

`GET /api/users` works without administrator rights (listing is read-only). If the system
tools can't list the accounts it answers `502 system_refused` with their message:

- `elevated`: the server runs as root.
- `filevault`: FileVault is on (macOS; `false` elsewhere).
- `users[]`: `{name, full_name, id, groups[], locked, admin, system, current}`. `locked` is `null`
  when it can't be read without rights. On Linux, `locked` means the account has expired (shadow
  expiry set, not negative and not in the future, read as root from `getent shadow`), which is
  what Lock sets; an expiry of `-1` means never. A password hash of `!` or `*` alone (an
  SSH-key-only account) is not locked, and such an account counts as an enabled administrator. `current` marks the account the server runs as (under
  `sudo`, also the user who ran `sudo`).
- `groups[]`: `{name, id, members[], admin, system, primary[]}`. `primary` lists the users whose
  primary group this is; they can't be removed from it.

`<name>` in a path must match `^[a-z_][a-z0-9_-]{0,31}$` (Windows:
`^[A-Za-z0-9_][A-Za-z0-9_.-]{0,19}$`, upper and lower case being the same name) and be an existing user; any other path
under `/api/users/` gives `404 not_found`, and a `GET` on an action path `405`. Names outside that
rule are listed but have no actions.

Order of checks for every users route: network allow-list, `Host`, session (`401`), `Origin` and
`X-SimpleAdmin` for a `POST` (`403 bad_origin`), the `users` feature (`403 feature_off`, `GET` and
`POST`), then for a `POST` administrator rights (`403 not_elevated`, before anything about the
body is read or checked), then, for the routes that carry a password (create and password), HTTPS
(`403 needs_https`), then the body. Only a request that passes these resets the idle timer.

Body rules (`400 bad_request` otherwise): `name`, `full_name` and `password` are strings;
`groups`, `add` and `remove` are lists of strings naming existing groups; `locked`, `end_sessions`
and `keep_home` are JSON booleans (`end_sessions` defaults to `false`, `keep_home` to `true` so
a delete without it keeps the home folder, `full_name` to `""`, the lists to `[]`). Strings must be encodable as UTF-8.

- Password: 1–256 characters, no control characters, at most 512 bytes in UTF-8. With
  `HTTPS = False` a password is only accepted from this machine (loopback).
- Full name: at most 64 characters, no control characters, no `:` and no `,`, and it must not
  start with `-`.
- Passwords never appear in a response, an error message or the console. Each change prints one
  console line, for example `User alice created (from 192.168.1.20)`, then `deleted`,
  `password reset`, `locked`, `unlocked` or `groups changed` in the same form. Changes are made one
  at a time.

Lock and unlock:

- On Linux, Lock sets only the account expiry (`usermod -e 1`); the password hash is never
  touched. The expiry the account had before is kept, exactly, in
  `STATE_DIR/account-locks.json` (mode 0600, user name → previous shadow expiry field, `""` for
  none; no hashes). Lock refuses (`502 system_refused`) when the current expiry can't be read,
  and does nothing to an account that has already expired (an existing record stays). Unlock
  gives a recorded future date back (`usermod -e <YYYY-MM-DD>`); with no record it clears the
  expiry; with a recorded date that has passed meanwhile it clears the expiry and answers
  `200 {"warning": "<name>'s earlier end date (<YYYY-MM-DD>) has passed, so the account now has
  no end date."}`, logging the normal `User <name> unlocked (from …)`. On a Mac, Lock is
  `pwpolicy disableuser` and Unlock `enableuser`.
- With `end_sessions: true`, the user's sessions are signed out and their programs ended round
  after round (a program may start another meanwhile) until none is left, for about 5 seconds at
  most. First the system supervisors that could start the user's programs again are stopped:
  on Linux `loginctl disable-linger` (not lingering is no failure) then `loginctl
  terminate-user`, which also stops the user's systemd manager (a user who lingered, that is
  whose file `/var/lib/systemd/linger/<name>` was there, is recorded in `account-locks.json` as
  `"linger:<name>": "yes"`, and Unlock runs `loginctl enable-linger <name>` again; if that
  fails, the record stays for the next unlock and the answer is `200 {"warning": "<name> is
  unlocked, but their services that run without a login (lingering) couldn't be turned back
  on."}`, after the end-date warning when both apply); on macOS `launchctl bootout
  gui/<uid>` and `user/<uid>` (nothing loaded is no failure). On Linux, after `terminate-user`
  worked, its programs get up to 5 seconds to close by themselves (logind asks them to, so they
  can save their work). On macOS and Linux each round then stops (`SIGSTOP`) all of the user's
  programs, so none can start another, and kills them. On macOS it looks once more 11 seconds later, longer than launchd waits before starting an agent again, so an agent bootout didn't remove is still caught. A lock that worked but whose open
  sessions couldn't be ended, or where any program of the user is still running at the end
  (also one started again with a new process ID), answers
  `200 {"warning": "<name> is locked, but their open sessions couldn't be ended."}` instead of
  `204`; the console line is the normal `User <name> locked (from …)`.

A create that fails part-way (for example, a group can't be joined) deletes the account it
made. The home folder goes too only when this create made it: one that was already there (such
as a folder kept from an earlier delete), or any doubt, keeps it.

**On Windows:**

- `id` is the last number of the account's or group's SID. `primary` is always empty. `admin` is
  membership of Administrators (by its SID: names are in Windows' language). `system` marks Guest,
  DefaultAccount and WDAGUtilityAccount, and the groups Windows made except Remote Desktop Users.
  Members that aren't this computer's accounts are listed as Windows names them (`CORP\Admins`).
- `current` is the account SimpleAdmin runs as, and the one signed in where it was started.
- A new user always joins Users too, without which it can't sign in, and its password doesn't
  expire. A name can't end with a period or be one Windows keeps for devices (`con`, `com1`).
- Lock disables the account. Ending sessions signs the user out and ends what they run elsewhere
  (over SSH, a task, or in someone else's session). Unlock also ends the wait after too many wrong passwords.
- The home folder is the user's profile. Deleting it is refused while they are signed in
  (`409 signed_in`); when the account went but the folder couldn't, the answer is
  `200 {"warning": …}`.
- The built-in Administrator counts for `last_admin` when it is enabled. Administrators from elsewhere
  (a domain) don't.
- Changes are made with Windows' account functions inside SimpleAdmin's own process.

Error codes of these routes (all `{error, message}`):

| Code | Status | Meaning |
| --- | --- | --- |
| `not_elevated` | 403 | The server isn't running as administrator / root. |
| `feature_off` | 403 | `users` is off in `FEATURES`. |
| `needs_https` | 403 | A password was sent over plain HTTP from another machine. |
| `bad_request` | 400 | Invalid name, full name, password, group or body field. |
| `no_such_user` | 404 | `<name>` is not an existing user. |
| `exists` | 409 | A user or group with that name already exists. |
| `is_current_user` | 409 | Locking or deleting the account the server runs as (or, under `sudo`, the user who ran it). |
| `last_admin` | 409 | It would leave no enabled administrator. |
| `has_secure_token` | 409 | macOS: the user can unlock FileVault, so the password can't be reset here. |
| `microsoft_account` | 409 | Windows: the account signs in with a Microsoft account, so its password isn't this computer's to change. |
| `signed_in` | 409 | Windows: deleting the home folder of someone who is signed in. |
| `system_refused` | 502 | The system tool failed; `message` carries its own (password-free) text. |
| `not_supported` | 501 | No users backend on this system (Windows: a domain controller). |

## Files

Implemented by both servers; "On Windows" below says what differs there. Every `path` is relative to `FILE_ROOT`, with `/` between parts; `""` is `FILE_ROOT`
itself. A leading `/`, an empty, `.` or `..` part, or a NUL gives `400 bad_path`; a query name given
twice gives `400 bad_request`. A path that leads outside `FILE_ROOT`, also through a link, gives
`403 outside_root`. For reading (list, download, the editor's read, search's start) a link inside
the root works as its target; a link that points outside (or nowhere) is listed with `type` `link`
and can only be renamed or deleted (deleting it never touches its target). A change (save, upload,
new, mkdir, rename, move, copy, delete, chmod, chown, info) needs its folder's real path, as the
listing's `path` gives it: a path that goes through a link (one sent as such, or a folder a local
user swapped for a link since it was listed) is refused with `409 through_link` before anything is done,
so the change can't be moved from that user's folder onto a system one. Names (`name`) are one part: not `.` or `..`, no `/` or NUL, at most 255 bytes,
otherwise `400 bad_name`. A missing entry gives `404 not_found`; no permission gives
`403 permission_denied` with what couldn't be done.

`root_name` is the root's own name for display: `/` for the whole disk on macOS and Linux, the
drive (`C:`) on Windows, otherwise the root folder's last part; never its full path. `fold_case` is `true` when the disk treats names that differ only in case as one (macOS by
default), so a client can spot a clash before uploading. `entries` lists folders first, then by name (case-insensitive); `type` is `dir`, `file`, `link` or
`other`, `size` is bytes (0 except for files), `mtime` Unix seconds (it can be outside what a
browser date holds: the web app then shows the time as unknown). `link` is `true` when the entry
itself is a symlink, whatever its `type` (a link inside the root has its target's `type`, so a
folder link opens); `link_to` is then the target's path relative to the root, or `null` when it
points outside or nowhere (and for anything that isn't a link). `hidden` is `true` for a name that
starts with `.` (on Windows also for one with the hidden attribute): the web app leaves it out until
**Show hidden files** is ticked. Search results carry the same `link` and `link_to`, and `hidden` when
the entry or a folder between it and the search's start is hidden. `path` in the answer is the folder's real path relative to the root (a link
inside the root is resolved). A listing holds at most 50 000 entries and reads for at most 10 s;
`truncated` is `true` when it stopped there, so the folder holds more than is listed (the web app
says so). Links found after 5 s of one listing, or once following them has taken that long, are
listed unresolved (`type` `link`, `link_to` `null`), so a folder full of long link chains can't
hold the server.

Every change is made through a descriptor of the folder it touches, opened without following a
link: from the root's descriptor (checked with macOS `F_GETPATH`, Linux `/proc/self/fd`) one folder
at a time, each opened relative to the last without following a link, so a folder swapped for a
link after the path check can't send a write or delete anywhere else (`409 through_link`, or
`403 outside_root` when the link leads out of the root). No path is compared by its spelling, so a
folder's other names (macOS firmlinks such as `/System/Volumes/Data/private/etc`) work. Folders on
the way are opened for search only (Linux `O_PATH`, macOS `O_SEARCH`), so they needn't be
listable. A download or the editor's read opens the file relative to its folder's descriptor
reached that way, never by its full path (on Linux first with `O_PATH`, reopened only once it is
known to be a regular file), never by path. A macOS Python built with an SDK older than macOS 13
(such as python.org's 3.9) has no `os.O_SEARCH`; SimpleAdmin then uses the kernel's value
(`O_EXEC | O_DIRECTORY`, `0x40100000`) once it has opened `/` with it as a folder. Only where
that fails too are the folders on the way opened for reading, so a folder that can be entered but
not listed (such as a `0711` home folder) is refused with `403 permission_denied` and a message
saying so; root is not affected. Where the root's descriptor path can't be read the request fails with
`500 cannot_verify` rather than going ahead.

System files: on Linux a file on a pseudo filesystem (`proc`, `sysfs` and the like, told by its
device in `/proc/self/mountinfo`) makes up its size, so download and the editor read it (and any file that reports size 0) to its end
without waiting, up to 16 MiB for a download and 1 MiB for the editor (`413 too_large` beyond),
and send its real length. One that would wait for data, can't be read, or whose reading would take
data away from the system (`/proc/kmsg`, `tracefs`, `debugfs` and similar) gives `400 not_a_file`;
so does copying anything on a pseudo filesystem.

Upload: the body is the file's bytes (`Content-Length` required, chunked refused). It is written to
a temporary `.sa-<hex>.tmp` in the same folder (created with `O_EXCL | O_NOFOLLOW`), synced, then
put in place: without `overwrite=1` with a hard link that fails if the name exists (no race),
with it by an atomic rename. A replaced file keeps its permissions. Free space is checked first
(`507 no_space`). A body that stops early (`400 cut_short`) or stalls for 30 s leaves nothing behind
and closes the connection. Each chunk received (and, for a download, each chunk sent) counts as
activity for the idle timeout, and a download whose reader takes over 30 s for one chunk is cut off.
The server answers an existing name (`409`) before reading the body, so a client should check the
listing first: the web app asks "Replace?" before it sends anything.

Replacing a file (an upload with `overwrite=1`, or a save) keeps its permission bits but never
setuid, setgid or sticky; running as root it also keeps the owner and group. A file the server's
account can't write (such as one made read-only) is refused with `403 permission_denied`, even when
the folder is writable (root is not refused). Hard links to the old file keep the old content (the
name gets a new file); ACLs and extended attributes are not carried over. Rename refuses a name that
exists unless it is the same entry (a change of case on a case-insensitive disk). Where the disk
can't make hard links (exFAT, some network shares) the "don't replace" check and the rename are a
check followed by the act, so an entry created in between by someone else can be replaced; it stays
inside the same folder. A download or text read refuses anything that isn't a regular file before
opening it (opening some devices already does something). Deleting a folder stops at 64 levels deep
(`400 too_deep`). An operating-system error that isn't one of the above answers with a JSON error
(`409 not_empty`, `403 read_only`, `507 no_space`, else `500 io_error`), never a closed connection.

Names are UTF-8. On Linux a name that isn't valid UTF-8 is listed, and downloads with its bytes
kept in `filename*`, but the web app can't send it back in a path, so it can't be opened, renamed or
deleted from the web app.

Text (the editor): UTF-8 without NUL, at most 1 MiB (`MAX_TEXT_BYTES`). `mtime_ns` is a string of
digits, so a browser keeps every digit (as a JSON number it would round above 2^53). Saving sends
`expect` `{mtime_ns, size, file_id}` from the last read or save; if the file on disk differs the answer is
`409 changed` and nothing is written. `file_id` is an opaque string naming the file itself (its disk
and inode, on Windows its volume and file ID), so another file put at the name with the same size and
time is refused too; an `expect` without it is checked by time and size only. The web app shows a file with CRLF line endings with LF and
saves it with CRLF again. `expect: null` saves anyway (a new file, or "Overwrite").
Saving keeps the file's permissions and replaces the file atomically. It never writes through a
link (`400 is_link`): a link a local user planted could point at a system file. Open the file it
points to (the listing's `link_to`) and save that. A save or upload that replaces a file writes a
temp file created private (`0600`) that gets the old file's owner and permissions before any
content is written, so the content is never readable by more accounts than the old file's was. The save body may be up to `6 × 1 MiB + 64 KiB` (worst-case JSON
escaping) and has 60 s to arrive; other JSON bodies stay at 64 KiB and 15 s.

New file, move, copy and properties: `new` creates an empty file (never through a link, never
over anything). `move` and `copy` take the entry `from` into the folder `to`, as `name` (default: its
own name); neither ever replaces (`409 exists`), and a folder can't go into itself or anything inside
it (`400 into_itself`, decided by the folders' identity, never by how the path is spelled, so
`Docs` and `docs` on a disk that ignores case are one folder). Moving within the same folder under the same name does nothing; moving to
another disk is refused (`400 other_disk`) rather than copied and deleted. A copy is built under a
temporary `.sa-<hex>.tmp` name in the destination and renamed into place at the end, so a failed copy
leaves nothing behind; links inside are copied as links (never followed), devices, FIFOs and sockets
are skipped, permission bits are kept without setuid, setgid or sticky, and the modified time is
kept. Running as root, a file with other names (hard links, `st_nlink > 1`) may be a system file
linked into a user's folder: copying it is refused at the top (`409 hard_link`) and, inside a
folder, it is left out and counted. The answer is `201 {hard_links}`: how many were left out. Folders are 0700 while the copy is built and get their own permissions at the end, so a failed
copy of read-only folders can still be removed. Free space, depth (64 levels) and size (at most
100 000 items, counted in at most 30 s; else `400 too_many`) are checked first. Only one copy runs
at a time (`409 busy`), so two can't both pass the free-space check. Each file copied counts as
activity for the idle timeout. A file or link is moved by a hard link to the new name (which fails
if the name exists, with no race) and then removing the old name; a folder, or anything on a disk
without hard links, is moved by a check followed by a rename, so an entry created at that name in
between can be replaced (as with rename). Putting a copied folder in place is also a check followed
by the act. A link keeps its target text when moved or copied, so a relative link can point
somewhere else afterwards (SimpleAdmin still never follows a link out of `FILE_ROOT`). `info` gives a link's own `type` `link`;
`link_inside` is its target relative to the root, or `null` when it points outside (the target is
then never revealed, nor its length: `size` is 0). For a folder, `size` (bytes of regular files) and `items` (every entry, at any
depth, links not followed) stop at 100 000 entries or 3 s with `partial: true`. `mode` is like
`rwxr-xr-x`, `mode_octal` like `0755`; `owner` and `group` are names, or the number when unknown;
`created` is `null` where the disk doesn't record it. `system` is `true` for a path the web app asks
about before changing its permissions or owner: one in `/bin`, `/sbin`, `/usr`, `/lib*`, `/boot`,
`/etc`, `/dev`, `/proc`, `/sys`, `/run`, `/System`, `/Library`, `/private/etc`, `/var/db`,
`/private/var/db` or `/var/lib`, one of the top folders `/`, `/home`, `/Users`, `/var`, `/private`,
`/private/var`, `/opt`, `/root`, `/srv`, `/tmp`, `/private/tmp`, `/mnt`, `/media`, `/Volumes`,
`/Applications`, `/snap` themselves (not what they hold), or anything on a pseudo filesystem.

Search: `GET /api/files/search` looks below the folder `path` for entries whose name matches `q`:
case-insensitive (Unicode NFC, case folded); with `*` (any run) or `?` (one character) the pattern
must match the whole name (matched in linear time, never as a regular expression), otherwise `q` is
any part of the name. `q` is 1–200 characters on one line, not only spaces (`400 bad_request`);
`content` is `0` (default) or `1`. With `content=1` it also reports regular files up to 2 MiB that
look like text (no NUL in the first 8 KiB) holding `q` as plain text, case-insensitive: `line` is
the first matching line's number (from 1) and `snippet` that line, trimmed, at most 200 characters
around the match; both are `null` for a name match. `kind` is `dir`, `file`, `link` or `other` as in
a listing, `size` 0 except for files. The walk goes through descriptors, never follows a link,
skips folders it can't read, and goes at most 32 folders down. Other disks: a folder on another
device that the mount table (`/proc/self/mountinfo` on Linux, `mount` on macOS) lists is entered
only when its type is local, `ext2`, `ext3`, `ext4`, `xfs`, `btrfs`, `zfs`, `f2fs`, `apfs` or
`hfs`; every other listed disk (network, FUSE, overlay, squashfs, tmpfs, `/proc`, `/sys`,
removable media on FAT, exFAT or NTFS) is left out. On Linux, whose table lists every mount, a
device the table doesn't list isn't a mount but part of its parent's disk (a btrfs subvolume, a
ZFS snapshot folder) and is treated like the parent; on macOS, whose table holds only the local
disks, a device it doesn't list is left out. When the mount table can't be read or is empty, no
other device is entered at all. Folders whose real
path is or is under `/var/lib/docker`, `/var/lib/containers`, `/var/snap` or `/snap` are left out
on any disk, unless the search starts inside one of them. `skipped` counts every folder left out.
On macOS only mount points of a local type are looked at, so a dead network mount can't hang the
search. Contents are read on the starting disk (unless it is a pseudo filesystem, where only
names are matched), on disks entered by type, and (on Linux) on unlisted devices whose parent's
contents are read; never elsewhere. Results come folder by folder, each
folder's entries by name before its subfolders. At most 100 000 entries of one folder are read (the
clock is checked as they are). It stops at 500 results or with a folder read only in part
(`truncated: true, reason: "limit"`), after 20 s (`reason: "time"`), or when the same session
starts another search or cancels it (`reason: "cancelled"`, to a page that has stopped
listening); otherwise
`truncated` is `false` and `reason` `null`. One session runs one search at a time (a new one stops
the last) and at most 4 sessions search at once; a fifth gets `429 busy`. `id` (optional, up to
64 letters, digits, `-` and `_`) names the search, so `POST /api/files/search/cancel {id}` stops
exactly that one: a late cancel never stops a newer search. The web app cancels when it stops
waiting (Cancel, opening a folder, leaving Files). Hidden entries are
included (the web app filters them as the listing does).

Permissions and owner: `chmod` sets the permission bits of `path` from `mode`, 3 or 4 octal digits
(`400 bad_mode`). Setuid, setgid and sticky are never changed here: the mode's special bits must
equal the entry's own (`400 special_bits`). `chown` (root only, `403 not_elevated`) gives it to
`owner` and/or `group`: names, or numbers as `chown` takes them; `""` keeps that one, and at least
one is needed (`400 unknown_user` / `400 unknown_group` for a name that doesn't exist). The system
may clear setuid and setgid on a chown, as `chown` does. Only files and folders can be changed
(`400 not_a_file`); a link is refused (`400 is_link`), never followed, and the top folder can't be
changed (`400 bad_path`). `recursive: true` (a JSON boolean; default `false`) on a folder also
changes everything in it, contents before the folder itself, so a mode that takes away the way in
still reaches everything; each item keeps its own special bits. For `chmod` the item itself and
every folder inside get the mode exactly; a file inside gets its read and write bits, and its
execute bits only if it already had an execute bit (like `chmod`'s `X`). Links, devices, FIFOs,
sockets and anything on another disk mounted inside are skipped, as is what can't be changed
(another account's file, a read error, an entry swapped for a link meanwhile) and what lies over
64 levels down; the walk goes on and the counts come back. Without root, a folder that can't be
opened is changed by name first (which may open it), and counts as one skipped if it still can't
be; as root nothing is ever changed by name, so such a folder is skipped. A tree
of over 100 000 items (counted in at most 30 s) is refused first (`400 too_many`). Running as root,
a regular file with other names (hard links, `st_nlink > 1`) may be a system file linked into a
user's folder: it is refused at the top (`409 hard_link`) and skipped inside, counted in both
`skipped` and `hard_links`. Every change goes through a descriptor of the entry (Linux `O_PATH`,
else an open without following links), so what is checked is what is changed; where it can't be
opened (macOS, a file its owner can't read) the change is made by name without following links.
The answer counts what `changed` and what was `skipped`. Each change prints one console line, such
as `Changed permissions of docs/a.txt to 0640`. Both are refused in read-only
mode.

On Windows:

- A path part can't hold `\` or `:` (`400 bad_path`), so a path never names a disk or an extra
  stream. A new name also can't hold `* ? " < > |` or a control character, end with a dot or a
  space, be a name Windows keeps for devices (`CON`, `NUL`, `COM1.txt`…) or be over 255 characters
  (`400 bad_name`). Paths longer than 260 characters work.
- Links are symlinks and junctions. SimpleAdmin reads where a link leads itself and follows it only
  inside the root: one that names a server is never opened, so it can't make Windows sign in there.
  A disk mounted in a folder counts as a link that points outside (set `FILE_ROOT` to it to use
  it); a search counts it in `skipped`. App aliases and WSL's sockets and devices are `other`.
- Each folder is opened relative to its parent's handle with `NtCreateFile` and `OBJ_DONT_REPARSE`,
  which refuses any link, also one an open folder is turned into meanwhile. Taking a free name is one
  step (no check followed by the act), also for folders and for rename.
- `FILE_ROOT` is learnt once, at start (or when first found), never through a link: a root that is
  a link (other than a disk mounted in that folder) or whose final path differs from the configured
  one (a link in a folder above it) is refused with `403 outside_root`; set `FILE_ROOT` to the
  folder the link points to. What is learnt is its final path and which folder it is (volume and
  file ID). Every request opens it again without following a link at its end and checks both, so a root (or a folder above it) swapped for a link, or for another folder, is refused with
  `403 outside_root` and nothing is done. A link more than 256 folders deep is never followed. A
  file another program holds with an oplock is never waited for: a content search passes over it,
  and anything else tries again for half a second, then answers `409 in_use`. A search still running a minute after it started no longer counts against the 4 at once.
- A file another program holds gives `409 in_use`. So does replacing one that is open in a program
  that doesn't share it. A read-only file is never replaced (`403 permission_denied`), also as
  administrator, but is deleted when asked.
- A save or an upload that replaces a file keeps its access rights (set before anything is written,
  and taken from the file that was checked against `expect`, opened once), attributes and creation
  time; its owner becomes the account SimpleAdmin runs as. A save also keeps
  its extra streams, such as the mark that it was downloaded. An encrypted (EFS) file stays
  encrypted, saved or copied, or nothing is written (`409 encrypted`). A copy gets the access rights of the folder it lands in, as in File Explorer,
  and keeps the modified time, attributes and extra streams (the mark that a file was downloaded).
  A link that only an administrator may make stops the copy with `403 permission_denied`.
- `mode`, `mode_octal` and `group` are `null`; `owner` is like `PC\alex` (`null` when it can't be
  read), and `attributes` lists `read_only`, `hidden` and `system` (it is `null` on macOS and
  Linux). `chmod` and `chown` give `501 not_supported`: permissions are only shown. `system` is
  `true` in the Windows and Program Files folders.
- An upload, a download or a copy stops, leaving nothing behind, when its session ends.
- A download, the editor and a copy fetch a file that is kept in the cloud; a search doesn't, and
  matches only its name.

`FEATURES["files"]` off refuses all of these with `403 feature_off`; `FEATURES["editor"]` off refuses
only `/api/files/text`.

## Processes

`me` is the account SimpleAdmin
runs as and `elevated` whether it has administrator rights. Each process: `name` (Linux: the kernel's
short name; macOS: the program's file name), `user`, `cpu_pct` (percent of one core, so a busy
multi-threaded program can pass 100; Linux measures it between this listing and the last one, or
over 0.25 s on the first; macOS takes `ps`'s figure), `mem` (resident bytes), `command` (the
command line, at most its first 4096 bytes: a longer one ends in ` …`; a Linux kernel thread's is
its name in brackets) and `start`, a token of when it
started (Linux: clock ticks after boot; macOS: `ps`'s `lstart`).

`path` is the full path of the process's program (macOS: `proc_pidpath`, else `ps`'s `comm`
when it is a full path; Linux: the `/proc/<pid>/exe` link, readable for another user's process
only as root; `null` when not known or the program was deleted). `files_path` is that path,
resolved, relative to `FILE_ROOT` as Files names it (`usr/bin/sleep`), or `null` when it is
outside `FILE_ROOT`, unknown, or `FEATURES["files"]` is off: the page's **Go to file** uses it.

End: `pid` a whole number, `start` the token from the list, `force` `false` for SIGTERM or `true`
for SIGKILL. The token is checked just before the signal: a PID that now belongs to another process
gives `409 changed`. PID 0 and 1, SimpleAdmin itself and its parent give `400 protected`. Another
user's process without administrator rights gives `403 not_elevated`.

Start: `command` is one line of at most 4096 characters, split as a POSIX shell splits words (quotes
and backslashes) and run as an argument list, never through a shell: `;`, `|`, `>` and `$x` are
plain text (though `sh -c '…'` runs a shell on purpose: starting a command needs `terminal` on as
well as `processes`). A program with a `/` in its name is taken from the home folder when relative
(`./x`, `~/x`), and a bare name is looked up on `PATH` without its relative entries (`404
not_found` if missing). It runs in the
home folder as SimpleAdmin's account, in a new session, with no input and its output discarded.

`GET /api/processes?auto=1` is the page's own refresh: it doesn't count as activity for the idle
timeout, so an open Processes page doesn't keep an idle server running.

Windows: the list comes from Windows' own process list, without the idle process. `name` is the
program's file name, `mem` the working set, `cpu_pct` measured as on Linux, `start` the creation
time in 100 ns units since 1601. `ppid` is `0` when the parent has ended (Windows may have given its
number to another process). Without administrator rights another account's process has `user` and
`path` `null` and its name in brackets as `command`. `files_path` and `cwd_files_path` are `null`
until Files is built.
- End: with `force` `false` the program's visible windows are asked to close, as its Close button
  does. A program without one can't be asked: `409 needs_force`, and nothing is ended. `force`
  `true` ends it at once. `protected` covers PID 0 and 4, SimpleAdmin and its parent, processes Windows
  marks as critical and its own sign-in and service processes (`winlogon.exe`, `lsass.exe`, …).
- Start: the text is passed on as Windows programs read it, never through a shell. Its first word is
  the program: a full path, a path from the home folder, or a name on `PATH`, with `.com` or `.exe`
  added. Anything else, such as a batch file, gives `400 bad_command`: start what runs it (`cmd /c`,
  `powershell -File`). It runs without a window for its console and inherits no open handles.
- `/api/system` has `start_commands`: whether `POST /api/processes/start` is allowed. The page uses
  it because `features.terminal` is `false` until the Terminal is built; other servers leave it out.

### Ports and connections

`GET /api/processes/ports` lists the TCP and UDP sockets that have a port, listening ones first.
Each row: `proto` (`tcp` or `udp`), `family` (4 or 6), `local` and `local_port` (`0.0.0.0` or `::`
for every address), `remote` and `remote_port` (`null` when not connected), `state` (TCP:
`listen`, `established`, `syn_sent`, `syn_recv`, `fin_wait1`, `fin_wait2`, `time_wait`, `close`,
`close_wait`, `last_ack`, `closing`; UDP: `listen` when bound and not connected, else
`established`), and the owning process's `pid`, `name` and `user`. A UDP socket bound to no port
is left out.

Linux reads `/proc/net/{tcp,tcp6,udp,udp6}` and finds each socket's process through
`/proc/<pid>/fd`; `user` comes from the socket itself, so it is known even when the process isn't.
macOS runs `lsof -nP -iTCP -iUDP -F pcLnPTt`. Without administrator rights another user's process's
open files can't be read: on Linux its sockets have `pid` and `name` `null`, on macOS they aren't
listed at all. `complete` is whether SimpleAdmin runs as administrator / root, so the page can say
so. Windows (`GetExtendedTcpTable`, `GetExtendedUdpTable`) gives every socket's process to anyone, so
`complete` is always `true` there (`user` may be `null`), and a UDP socket is always `listen`.
`auto=1` is the page's refresh and doesn't count as activity.

### Process details

`GET /api/processes/info?pid=N&start=S` gives one process's details. `start` is the token from the
list: a PID that now belongs to another process gives `409 changed`, one that has ended `404
not_found`, a `pid` that isn't a whole number or a missing `start` `400 bad_request`.

- `ppid`, and `parent` `{pid, name}` (`null` when there is none or it can't be read), `children`
  `[{pid, name}]` in PID order.
- `command`: the command line, at most its first 256 KB (a longer one ends in ` …`); `user`; `threads` (or `null`); `started`: when it started, in
  seconds since 1970 (UTC).
- `cwd`: its working folder, or `null` when it can't be read. `cwd_files_path`: that folder relative
  to `FILE_ROOT` as Files names it, or `null` when outside `FILE_ROOT`, in another root (a Linux
  container), or `FEATURES["files"]` is off.
- `files`: its open file descriptors `[{fd, path}]` in number order, the first 200; `files_total`
  how many there are. Sockets and pipes appear as the system names them (`socket:[123]`, an
  address, `->0x…`). When they can't be read, `files` is `[]`, `files_total` and `cwd` are `null`,
  and `files_note` says why ("Run as root to see this program's open files."); else `files_note`
  is `null`.

Linux reads `/proc/<pid>/{stat,status,cmdline,cwd,fd}`; macOS runs `ps` and `lsof -nP -p PID -F
fn` (numbered descriptors only, like Linux). Windows reads the working folder from the process's
own memory and lists the files and folders among its handles (`fd` is the handle; pipes, sockets and
devices are left out); a program that takes over 3 s to go through gets a `files_note` instead.

## Services

Implemented by both servers. `manager` is `systemd` (Linux with
`/run/systemd/system`), `launchd` (macOS), `windows` or `null`, and then `supported` is `false` and the list is
empty.

- systemd: every loaded `.service` unit (`systemctl list-units --type=service --all`), and every
  installed one systemd has unloaded (from `list-unit-files`, `stopped` with `detail` `not loaded`;
  masked units, aliases, templates, instances (`name@x`) and units others pull in (`static` and the
  like) left out, and so are systemd's own instances (`systemd-cryptsetup@…`, `systemd-fsck@…`, `systemd-coredump@…`,
  …) even when loaded and even while one runs, apart from containers (`systemd-nspawn@…`), virtual
  machines (`systemd-vmspawn@…`) and journal namespaces (to stop a stuck one, use the Terminal); a
  masked unit stays listed only while it runs, with `detail` `masked`, so it can be stopped: it
  can't be started or restarted, and the page offers Stop only).
  Units that power off, reboot, suspend, switch to rescue or emergency mode or open the debug
  shell are never listed, so they can't be started from here. That list goes by name and is best
  effort; the page asks before every start, stop and restart, naming the service. `id` is the unit name, `name` the same without `.service`, `boot` its unit-file state (`enabled`,
  `disabled`, `static`, …, or `null`), `scope` `system`, and `needs_admin` is always `true`.
- launchd: the jobs of the `system` domain and of `gui/<uid>` for SimpleAdmin's own account, apart
  from running apps (`application.*` labels). `id` is `<domain>/<label>`, `name` the label,
  `description` empty, `boot` `null`; `scope` is `system` (`needs_admin` `true`) or `user`
  (`false`).
- windows: every Windows service (`Win32_Service`). `id` and `name` are the service's name,
  `description` its display name, `boot` `enabled` (automatic), `manual` or `disabled`, `scope`
  `system`, `needs_admin` always `true`. A stopped service whose last exit code isn't 0 is `failed`
  with `exit code N` in `detail` (one that hasn't started since the computer did is `stopped`); a
  paused one is `running` with `detail` `paused`. `info`'s `path` is its registry key. A disabled
  service can't be started or restarted: `409 masked`. Stop and restart are refused with
  `502 failed`, naming them, while other running services depend on it (Windows would stop those
  too). An action waits up to 50 s for each state, and actions run one at a time.
- `state` is `running` (with `pid` on launchd and Windows), `stopped`, `failed` (systemd `failed`; launchd a
  non-zero last exit status, in `detail`), `starting`, `stopping`, or `done` (a systemd one-shot
  that has run, `active`/`exited`). systemd's sub-state is in `detail`.

An `id` sent to `info` or `action` must be one the current listing has: anything else is `404
not_found`, so no other text reaches a tool. `action` is `start`, `stop` or `restart`: systemd
`systemctl --no-ask-password <action> -- <unit>`; launchd `launchctl kickstart`, `launchctl kill
SIGTERM` and `launchctl kickstart -k`. Every tool runs as an argument list, never through a shell,
with a 30 s timeout for reading and 100 s for an action (longer than systemd's default 90 s stop
timeout); a tool that fails gives `502 failed` with its first line of output. An action that worked
is reported as done even if reading the listing again afterwards fails. A service with `needs_admin`
without administrator rights gives `403 not_elevated` and runs nothing. `info`'s `keepalive` is
launchd's KeepAlive (`null` on systemd), which starts a stopped job again by itself. Each action
is logged on the console, `Service <id> stopped (from <ip>)`, and so is one that failed, with why.

### Scheduled tasks

Implemented by both servers. Read-only: nothing here starts, changes or removes a task. `GET /api/services/scheduled` →
`{tasks, notes}`, soonest `next` first, tasks without one last, then by name.

- Linux, `source` `systemd-timer`: `systemctl list-timers --all --output=json` (its text table on a
  systemd without JSON for it) and one `systemctl show` for the timers and one for the services they
  start. `schedule` is the timer's `OnCalendar` as systemd normalises it and its `On…Sec` settings,
  joined with `; `; `command` the service's `ExecStart` argument lists; `user` its `User=` or
  `root`; `file` the timer's unit file; `enabled` whether the timer is active; `last_result` the
  service's `Result` once the timer has run.
- Linux, `source` `cron`: `/etc/crontab` and `/etc/cron.d/*` (with their user column), the scripts
  in `/etc/cron.{hourly,daily,weekly,monthly}/` (names only: `schedule` is the folder's name,
  `schedule_text` "every day" and the like), and the user crontabs in `/var/spool/cron/crontabs/*`
  (or `/var/spool/cron/*`) as root; without root only `crontab -l` for SimpleAdmin's own account,
  and a note says so. Files cron or run-parts never run are listed with `enabled` `false` and
  `off_reason` saying why. Names: where `/etc/debian_version` exists (Debian, Ubuntu), a name in
  `/etc/cron.d` or `cron.*` with anything but letters, digits, `-` and `_` (`*.dpkg-old`, any
  dot), in both places. Elsewhere (cronie: Fedora, RHEL, Arch, Alpine), in `/etc/cron.d` names
  starting with `#` or ending in `~`, `.rpmsave`, `.rpmorig` or `.rpmnew` (crond's rule), and in `cron.*` names ending
  in `~`, `,`, `,v`, `.rpmsave`, `.rpmorig`, `.rpmnew`, `.swp` or `.cfsaved` (cronie's run-parts);
  hidden names are skipped everywhere and not listed. `off_reason` names the rule. And a `cron.*`
  script that isn't a regular file (a link to one counts) with an execute bit for anyone, since
  run-parts runs as root. `name` is the command's first word; `last` and `last_result` are `null`.
- macOS, `source` `launchd`: the property lists with `StartCalendarInterval` or `StartInterval` in
  `/Library/LaunchDaemons`, `/Library/LaunchAgents`, the user's `~/Library/LaunchAgents`, and
  Apple's in `/System/Library/LaunchDaemons` and `/System/Library/LaunchAgents` (labels starting
  `com.apple.`, which the page hides unless **Show Apple's tasks** is ticked). `schedule` is the
  plist's keys as written (`Hour 3, Minute 15`, `StartInterval 3600`); `user` is `UserName` or
  `root` for a daemon, you for your own agent, `null` for an agent in `/Library/LaunchAgents`
  (each signed-in user's); `enabled` whether launchd has it loaded (in `launchctl print system`
  or `gui/<uid>`) and `last_result` its last exit status there (`null` before its first run).
  `last` is `null`: launchd doesn't say. Plus `crontab -l` as on Linux.
- Windows, `source` `task-scheduler`: every task Task Scheduler shows this account, hidden ones too
  (a note says when administrator rights would show more). `name` is the task's path; the page hides
  those under `Microsoft\Windows` unless **Show Windows' own tasks** is ticked. `schedule` is the
  triggers as defined, joined with `; `, and `schedule_text` covers the simple time triggers and
  events such as start-up and sign-in. `next`, `last` and `last_result` are Windows' own; `command`
  the programs it runs, or `COM handler {…}`; `file` is `null`.
- `schedule_text` is the schedule in plain words for the simple cases only (a fixed minute and
  hour, `*/n`, weekday lists and ranges, a day of the month, `@daily` and friends, and the same
  shapes of `OnCalendar` and `StartCalendarInterval`), else `null` and the page shows `schedule`
  as written. `next` (Unix seconds) is computed for those simple cron schedules and for every
  `StartCalendarInterval`, in the computer's local time; systemd gives its own; otherwise `null`.
- `last_result` is `null` or `{ok, text}` (`"Succeeded"`, `"Exit status 1"`, …). `files_path` is
  `file` relative to `FILE_ROOT` (for Files), or `null` when it is outside it or there is no file.
  `id` is unique within the answer and only used by the page to keep its place.
- `enabled` `false` comes with `off_reason`, a sentence for the page ("launchd hasn't loaded
  it.", "The timer isn't active.", the cron reasons above); otherwise `off_reason` is `null`.
- `notes` say what couldn't be read (a crontab, a timer listing, a malformed plist outside
  `/System`) or what needs root. Each source (systemd timers, cron files, launchd jobs, your own
  crontab) that fails, whatever the reason, becomes a note and the others are still listed; an
  account without a passwd entry (a container run with `--user`) goes by its user ID, and without
  an absolute `$HOME` either, no folder is read as yours (`~/Library/LaunchAgents` is left out). Files over
  1 MiB are skipped.

## Logs

Read-only. On Windows the log is the Event Log: see "On Windows" at the end.

`GET /api/logs?source=&last=&since=&until=&levels=&q=&mode=&case=&exclude=&unit=&pid=&user=&limit=&skip=&before=`
→ `{source, kind, since, until, reached, entries:[{id, time, level, source, pid, user, uid, unit, message,
fields}], more, next, partial, partial_reason, elevated, notes:[]}`.

- `source`: `system` (default), `simpleadmin` or `file`. `kind` says what was read: `journald`
  (`journalctl -o json -r`), `unified` (macOS `log show --style ndjson`), `file`
  (`/var/log/syslog`, else `/var/log/messages`, read from the end), `simpleadmin`, `logfile`
  (`source=file`), or `null` when there is no system log (no entries, and a note).
- `source=file&file=<path>` searches one file from `GET /api/logs/files` (the path as listed,
  relative to `/var/log`; anything else is 400, a path not in the current listing 404, a link
  anywhere on the way 404, a file the account can't read 403, a binary file 415 `not_text`). The
  answer adds `file`. Plain files are read from the end and page by byte position (`before`);
  `.gz` files are decompressed forwards (at most 256 MB of text, else a note) in passes of the
  newest 50 000 lines (at most 32 MB, the first 16 KB of each line) and page by line number; a
  `.gz` cut short or damaged is read up to that point, with a note. A line is read up to 64 KB
  (the rest skipped). NUL bytes at the start of a file or line (left by logrotate's
  copytruncate) are skipped. Lines that start with a syslog or another common
  time stamp (`2026-10-30 13:31:34+01`, `Mon Dec 21 00:30:13.277`) get their time, and a source
  and PID when `name[pid]:` follows (a syslog line is only read as one when `program:` follows
  the host, so in other logs the first word stays in the message); a time stamp out of range
  counts as no time; other lines have `time: null`, come in file order, pass any
  time range, and add a note. Files have no levels: each line's level is guessed from its words
  (panic, fatal, critical → critical; error, failed, denied, refused → error; warn → warning;
  debug, trace → debug; else info).
- `GET /api/logs/files` → `{root, files:[{path, size, mtime, gz}]}`: the readable regular files
  in `/var/log` and its folders two deep, a folder's own files before those in its folders (so
  the cap of 500 leaves out deep rotated files first), in name order, no link followed below
  `/var/log` (which may itself be a link), and journald's binary `journal/` folder left out.
- `simpleadmin` is SimpleAdmin's own console lines since it started, the newest 5000 in memory
  (refused connections, failed or refused logins and internal errors on requests without a
  session, which come from people who aren't logged in, are kept apart, the newest 1000, so they never push the other lines out. Each wording
  counts up to 1024 addresses of its own; an IPv6 /64 network gets 4 addresses named apart, then
  is counted as one, named by the network; when a table is full, new addresses get one line a
  minute that says so and how many were held back):
  start, refused connections, logins (`Logged in`, `Login failed: wrong password`, `Login refused:
  too many attempts`, each with the address; a refused connection, a failed or refused login or
  an internal error on a request without a session is one line per address a minute, the next
  one counting the rest), `Logged out`, file changes
  (`Saved`, `Created file`, `Created folder`, `Renamed`, `Moved`, `Copied`, `Uploaded`, `Deleted`),
  process and service actions, terminals opened and closed, user changes, warnings and errors.
- `since` and `until` are Unix seconds (fractions allowed); `until` defaults to now and `since` to
  15 minutes before it. `last` (seconds, up to 400 days) instead means the last that many seconds
  on the server's clock (the page sends it for its ready-made ranges, so a device whose clock is
  behind still sees the newest entries); not together with `since` or `until`. Both are held to
  the range from 1970 (`0`) to a day after the server's now, so a far-off time searches up to that
  edge. The answer's `since` and `until` are the range used: send them back for older pages.
- `levels`: a comma-separated set of `critical`, `error`, `warning`, `info`, `debug` (default
  `critical,error,warning`). journald priorities 0–2 are critical, 3 error, 4 warning, 5–6 info, 7
  debug; macOS Fault is critical, Error error, Default and Info info, Debug debug (macOS has no
  warning level); syslog file lines are info; SimpleAdmin's lines are error (`Error…`, or one
  saying something couldn't be done or failed), warning (`Warning…`, `Refused…`, failed or refused
  logins) or info.
- `q` (at most 300 characters) is found in the message or the source name; `mode` `text`
  (substring, the default), `word` (whole word) or `regex` (Python `re`); `case=1` matches case
  exactly. A regular expression looks at the first 4 KB of each message, and one that repeats,
  without limit, something that itself repeats (`(a+)+`, `(\w+\s?)+`) is refused: it can run
  for ever. It runs in a separate Python process on batches of 64 entries, which is stopped
  when a batch takes over 1 s an entry or 2 s in all (`400 bad_request`, "took too long"), so no
  pattern can hold up the server. After a stop at 20 s, `next` starts at the newest entry not
  yet checked, and never repeats the page it came from: when it would (stuck), `next` is `null`
  while `partial` and `more` stay true. `reached` is how far back reading got when it stopped
  early (`null` otherwise). Syslog files are only roughly in time order, so their pages go by position:
  their `next` also has `before`, a byte offset, and the next page reads only the lines that
  start before it (send it back with `until` and `skip`). A file read is only complete once it
  has passed a minute before `since`, as its lines can be that far out of order. A regex batch under way at 20 s finishes first, so a
  search can take up to about 24 s. `exclude` is up to 10 terms, one per line, that leave an entry out (substring, any
  case). `unit` (source or unit name, exact, any case), `pid` and `user` (name, or the number
  in `uid`) narrow further. `q`, `unit`, `user` and `exclude` can't hold control characters
  (other than the newlines between `exclude` terms). On macOS, text mode and `pid` also go into the `log show` predicate, as quoted literals
  and a number; no text from the request reaches any tool otherwise, and nothing runs through a
  shell.
- Newest first. `limit` is 1–2000 (default 500); `more` says older matches exist and `next`
  `{until, skip}` asks for them: send it back as `until` and `skip` with the same filters (`skip`
  passes over the first matches stamped exactly `until`, so entries sharing a time are neither
  lost nor repeated). Reading stops after 20 s with `partial: true`, `partial_reason: "time"`,
  and a `next` that goes on from how far back the log was read (even when nothing matched yet).
  macOS reads backwards in windows of 1 minute, doubling while each read takes under 2 s, up to 6
  hours; a window that prints more than 50,000 lines is read again at half the size, and windows
  then grow no larger. At most 2 system-log searches run at once; up to 4 more wait for one to end, and any
  further one, or one still waiting after 30 s, gets `503 busy`.
- Each `message` and field is cut at 16 KB and 2000 characters (ending ` [cut]`); `fields` holds up
  to 40 more name/value pairs (journald fields, or macOS subsystem, category, paths, IDs).
  An entry the log tool writes as more than 1 MB (journald, `log show`) is read up to 1 MB and
  shown shortened, marked `cut: true`: its `message` is `Entry too large to show (N KB); first
  part: …`, with the fields that could be read before the cut (time, level, source; PID and user
  only from the fields the log itself sets, never `SYSLOG_PID`; a field given twice is not read),
  and `unread`, the names among `pid`, `user`, `source` and `unit` that weren't. A level that isn't
  one usable value is the most severe one asked for. A time that can't be read is the time of the
  entry before it in the tool's output (for the first, the one after it; with neither, the range's
  or `log show` window's end), kept within the range, with `time_unread: true`. It comes after the
  real entries at that time, so a page's `skip` takes those first; it may show again on the next
  page, but is never skipped unseen. Filters can't hide one: it passes the
  search text, and a PID, user or name filter on a field in `unread`.
  `notes` says how many there were.
- Not running as administrator / root: `elevated` is `false` and `notes` says some entries are
  hidden (journald shows only the account's own) or shown as `<private>` (macOS).
- `400 bad_request` for a malformed value, with why (for a regular expression, Python's reason);
  `502 failed` when the log can't be read (also when `journalctl` or `log` fails without printing
  anything, with what it said); `403 feature_off` with `FEATURES["logs"]` off. journalctl runs
  with `--all`, so long messages arrive whole (up to the 16 KB cut).

`GET /api/logs/summary?` with the same query (`limit`, `skip` and `before` are ignored) →
`{source, kind, since, until, bucket_s, buckets:[{t, counts:{level: n}}], levels:{level: n},
sources:[{name, n}], total, untimed, partial, partial_reason, reached, elevated, notes}` (and
`file` for a file): every matching
entry in the range counted, by time (`buckets` from the first bucket boundary at or before
`since`, each `bucket_s` long; `untimed` lines, without a time, are in `total`, `levels` and
`sources` but not in `buckets`: 1 s, 5 s, 15 s, 1 min, 5 min, 15 min, 30 min, 1 h, 3 h, 6 h,
1 day or 7 days, the smallest giving at most 60 buckets), by level, and by source (the top 10).
Counting stops after 20 s (`partial_reason: "time"`) or 200 000 entries (`"count"`), with
`reached` how far back it got. Bucket sizes past 7 days are whole days, so any range gives at
most 60. Counting has its own two slots, so it never holds up `/api/logs`, and a newer summary of
the system log from the same page stops the older one, which then answers `partial` with
`partial_reason: "stopped"`. The page is the login plus an optional `view` (1–32 letters and
digits) the page picks once, so two tabs don't stop each other's counts. Same
errors as `/api/logs`.

**Following.** `WS /ws/logs?` with the same query as `/api/logs` (the time range, `limit`,
`skip` and `before` are ignored) sends the new entries that match, from the moment it opens:

- First `{type: "start", source, kind, elevated, notes}` (and `file` for a file), as a search's.
- Then `{type: "entries", entries, dropped}` every 0.5 s while there are any: at most 200
  entries, oldest first. Entries that match faster than that wait, up to 2000; past that the
  oldest are left out and `dropped` counts them.
- The system log is followed with `journalctl -f` (journald), `log stream` (macOS) or by reading
  the syslog file on as it grows; a file in `/var/log` by reading on (a file renamed away when
  logs rotate is read to its end, then the new file of that name from its start; a file cut
  shorter is read again from its start; `.gz` files can't be followed); SimpleAdmin's record by
  line number. The time range doesn't apply: every new entry counts, whatever its time stamp.
- A problem with the query, or the log, comes in the stream: `{type: "error", error, message}`,
  then the socket closes with code 4000 + the status `/api/logs` would give (`4400 bad_request`,
  `4404 not_found` or `no_log`, `4503 busy` when 4 logs are followed already, `4502 failed`).
  When the tool stops (`journalctl` or `log` ends), `{type: "error", error: "failed", message}`
  with what it said, and code 1011. A stream line over 64 KB is skipped and counted in
  `dropped` (lines up to 1 MB arrive whole). A binary file is refused as a search refuses it
  (`4415 not_text`). With a regular expression, entries wait for it apart from the matches (up
  to 20 000 or 32 MB, then counted in `dropped`), so ones that don't match never push matches
  out; if the expression fails (too slow), what waited is counted and following ends. When the
  tool stops, the entries still waiting are sent before the error, for up to 2 s (the rest
  counted in `dropped`). With only `warning`
  asked for on macOS (which has no such level) nothing comes.
  Logging out closes it with 1008 within about a second (a few with a regular expression,
  which may take up to 2 s on a batch); stopping the
  server with 1001. The page's messages are ignored (Pause is the page's). It isn't activity.

**On Windows** the same routes read the Event Log (`kind: "eventlog"`):

- `source=system` is the System, Application, Setup and Security logs together, sorted by time.
  Security (sign-ins, among others) can only be read as administrator; without, a note says so.
- `source=file&file=<name>` is one log, by the name `GET /api/logs/files` gives it (404 for a name
  that isn't there, 403 `forbidden` for one that needs an administrator). The list has the logs
  with something in them that can be read, `root: "Event Log"`, `gz` false, and leaves out
  developers' traces (`/Analytic`, `/Debug`). Every entry has a time, so `before` isn't used and
  `untimed` is 0.
- An entry's `source` is the program that wrote it, `unit` the log it is in, `uid` the account's
  SID as text, and `user` its name (`COMPUTER\name`; the filter also takes the name alone, or the
  SID, in any case). `message` starts with the event's number (`7036: ...`), so `^7036: ` finds it
  in any language; the text itself is in Windows' language. `fields` has `EventID`, `Record`,
  `Log`, `Computer` and the event's own data.
- Levels are the event's own; one without a level is `info`, except a failed audit (a failed
  sign-in, say), which is `warning`.
- A regular expression is .NET's, looks at the first 4096 characters, and may take 1 s an entry.
- Following gets each event as Windows writes it.

## Power

`GET /api/power` → `{elevated, actions: ["restart", "shutdown"], how: {restart, shutdown},
busy}`: `how` is the command each action runs (`null` when this computer has none of the
tools), `busy` why none can run now (a restart or shutdown already asked for, or an update
being installed), else `null`.

`POST /api/power {action: "restart" | "shutdown"}` → `202 {action}`, and the command runs about
1 s later, after the answer: Linux `systemctl reboot` / `systemctl poweroff` where systemd runs,
else `shutdown -r now` / `shutdown -h now`, else BusyBox's `reboot` / `poweroff`; macOS
`shutdown -r now` / `shutdown -h now`; Windows `shutdown.exe /r /f /t 0` / `/s /f /t 0` (`/f` closes
programs with unsaved work, as the page says). SimpleAdmin waits for the command before it stops (Stop
or the idle timeout inside that second doesn't lose it).

SimpleAdmin's record gets "Restart requested (from <ip>)" or "Shutdown requested (from <ip>)".
If the command fails, an `Error:` line with what it said, and the action can be asked for
again. If it said yes or didn't answer within 30 s (the job may be queued all the same), the
request stays pending for about 10 minutes; if the computer is still running then (a cancelled
or blocked job), the next look at Power writes a `Warning:` line with the time since it was
asked for, and it can be asked for again.

`400 bad_request` for another action; `501 not_supported` when there is no command; `403
not_elevated` when not running as administrator / root; `409 busy` while an update is being
installed or a request is pending. SimpleAdmin isn't a service, so it doesn't start again after a restart.

## Terminal

Implemented by both servers. `WS /ws/terminal` starts `SHELL` from the settings, or the
account's login shell (`/bin/sh` if it has none), as a login shell in a new pseudo-terminal of
`cols` × `rows` (default 80 × 24), in the home folder, with `TERM=xterm-256color`,
`COLORTERM=truecolor` and a UTF-8 locale. On Windows it is `SHELL` (a path, or a program in `PATH`)
or Windows PowerShell, in a pseudo-console (ConPTY; `501 not_supported` before Windows 10 version
1809), in the user's folder, with the environment a new window gets rather than SimpleAdmin's own.

- Client → server: **binary** frames are input bytes (each one is activity for the idle timeout,
  except the terminal's own answers to queries in the output, such as a cursor-position report);
  **text** frames are JSON control messages. `{"type": "resize", "cols": C, "rows": R}` (whole
  numbers 1–1000) resizes the terminal; a `type` this version doesn't know is ignored; anything
  malformed closes the socket with 1003. Input the shell doesn't read waits, up to 1 MiB (then
  1009).
- Server → client: **binary** frames are output bytes (never activity); when the shell exits, a text
  frame `{"type": "exit", "code": N}` (its exit status, or minus the signal that ended it), then
  close 1000.
- Logout closes the socket with 1008 within a second, stopping the server with 1001; a socket
  stuck sending to a slow client is cut a second later. Closing the socket ends the shell: SIGHUP
  to it and to the program in the foreground, SIGKILL after 2 s to either if still there, and
  stopping waits for that. Programs the user detached (`nohup`, `disown`, a background job) keep
  running, as after closing an SSH session. On Windows the console is closed, which ends the
  programs in it, and a shell still there after 2 s is ended by force; programs with a window of
  their own keep running. Its `code` is never negative.
- At most 8 terminals are open at once (`503 busy` before the upgrade).

### Saved commands

Implemented by both servers. The Terminal's saved commands, one list for everyone who signs in, kept in
`STATE_DIR/terminal-commands.json` (mode 0600, the folder 0700; on Windows the file is
for the account alone, read only when it is that account's file with one name, and otherwise
counts as an empty list; written to a temporary file and
renamed over the old one, never through a link). Feature `terminal`; the `POST` is refused in
read-only mode like every change.

- `GET /api/terminal/commands` → `{"version": N, "commands": [{"name": "...", "command": "..."}]}`.
  `version` is 0 and the list empty until the first save; a file that can't be read or isn't
  valid reads as that too (the next save replaces it).
- `POST /api/terminal/commands` `{"version": N, "commands": [...]}` replaces the whole list. `N`
  is the version the page read: any other is `409 stale` and nothing changes. The answer is the
  saved list with `version` N + 1.
- Rules (`400 bad_request`, saying which command): at most 50 commands; `name` 1–60 characters and
  `command` 1–2000 characters (counted as Unicode code points), neither only spaces; no control
  characters (C0, DEL, C1) except tab, so no line breaks. Each command has exactly the keys
  `name` and `command`. The body may be up to about 700 KB.
- `500 save_failed` when `STATE_DIR` can't be written, naming the folder.
- The page pastes a command into the shell through the terminal's paste (bracketed paste when
  the shell has turned it on) and never adds Enter.

## Security checks

Read-only. `state` is `ok`, `attention` or `unknown` (a tool is missing, needs root, or gave output
that couldn't be read). Only a tool's standard output is parsed, never its error messages. `detail` is one printable line of at most 300 characters; `how` says how
to change it, or is empty. `checked_at` is a Unix time in seconds. The answer is reused for 10 s,
and only one run happens at a time. Every tool runs as an argument list with a 3 s timeout.

The list, in this order (a check that doesn't apply is left out):

| id | macOS | Linux |
| --- | --- | --- |
| `https`, `password`, `network` | SimpleAdmin's own settings and the `reach` result | same |
| `firewall` | `socketfilterfw --getglobalstate` | firewalld (`systemctl is-active firewalld.service`) or ufw (`ufw status`, root only); on if either is active |
| `disk_encryption` | `fdesetup status` | `findmnt -nvo SOURCE /` + `lsblk -s`: a `crypt` layer under `/` |
| `gatekeeper`, `sip` | `spctl --status`, `csrutil status` | — |
| `auto_updates` | `defaults read /Library/Preferences/com.apple.SoftwareUpdate` (`AutomaticCheckEnabled`, `AutomaticDownload`, `CriticalUpdateInstall`; missing keys are macOS's defaults) | apt: `APT::Periodic::Unattended-Upgrade` from every `apt.conf.d` file (last wins) + `unattended-upgrade`; dnf: `dnf-automatic-install.timer`, or `dnf-automatic`/`dnf5-automatic` timer with `apply_updates = yes` |
| `ssh` | — | `/etc/ssh/sshd_config` (with `Include`; a `Match` in an included file ends only that file), only when it exists; passwords count as accepted through `PasswordAuthentication` or keyboard-interactive with `UsePAM yes`; an unreadable file gives `unknown` |
| `mac` | — | AppArmor or SELinux enforcing |
| `auto_login`, `guest` | `defaults read /Library/Preferences/com.apple.loginwindow` `autoLoginUser` / `GuestEnabled` (a missing key is off) | — |
| `stealth` | `socketfilterfw --getstealthmode`; `attention` while the firewall is off (stealth mode works only with it on) | — |
| `sharing` | `launchctl print system` (no root needed): `com.openssh.sshd`, `com.apple.screensharing`, `com.apple.smbd` in its services are on | — |
| `uid0` | — | `/etc/passwd`, read whole (over 1 MiB: `unknown`): accounts other than root whose user ID is the number 0 (`00`, `+0` count) |
| `empty_passwords` | — | `/etc/shadow`, read whole (over 1 MiB: `unknown`), as root only (left out otherwise) |
| `auto_login` | (see above) | GDM (`custom.conf`, Debian's `daemon.conf`) `[daemon] AutomaticLoginEnable` or `TimedLoginEnable`; LightDM `autologin-user` or `autologin-guest` per seat (`[Seat:*]`/`[SeatDefaults]` is the default each `[Seat:name]` inherits), from `/usr/share`, `/usr/local/share`, `/etc/xdg` and `/etc/lightdm` drop-ins then `lightdm.conf`; SDDM `[Autologin] User`, every file of its drop-in folders then `sddm.conf` (last wins); each file read whole; a file or folder that exists but can't be read makes it `unknown`; left out with no display manager |
| `kernel` | — | `/proc/sys/kernel/randomize_va_space` (2), `kptr_restrict` (not 0), `dmesg_restrict` (not 0) |
| `time_sync` | — | `timedatectl show -p NTPSynchronized` (left out without timedatectl) |
| `updates` | the last updates check (see "Updates"), fresh on every look; only while `updates` is on | same |

With `updates` on, the answer also has `updates: {checking, checked_at}` so the page can ask for
a check when there has been none (`checked_at` null) and look again while one runs. A look at
the checks never starts one.

**On Windows**, after `https`, `password` and `network`, all read without administrator rights (but see `disk_encryption`):

| id | reads |
| --- | --- |
| `firewall` | whether Windows Firewall is on for domain, private and public networks (`HNetCfg.FwPolicy2`) |
| `antivirus` | another program Windows' security center lists as on, else Microsoft Defender's status: real-time protection off, or definitions over 7 days old, need attention |
| `disk_encryption` | how Explorer sees the system drive (BitLocker, device encryption); where Explorer doesn't say, as on Windows Home, `Win32_EncryptableVolume`, which only administrators may read: without those rights `unknown`, and `how` says so |
| `auto_updates` | turned off by a policy, the service disabled, or paused |
| `uac` | User Account Control off, or never asking |
| `smb1` | the SMB 1 client or server on |
| `secure_boot` | left out on a computer without it |
| `auto_login`, `guest` | Winlogon's `AutoAdminLogon`; the guest account, by its number |
| `sharing` | Remote Desktop, OpenSSH Server and Windows Remote Management |
| `updates` | as above |

## Updates

Nothing starts a check but
`POST /api/updates/check` (the pages ask for one when there has been none); it runs in the
background, one at a time, and `GET /api/updates` gives the last result:
`{checking, checked_at (Unix seconds, null: never), elevated, restart_needed, job, sources:
[{id, name, note, error, skipped, can_select, needs_root, updates: [{id, name, current,
available, restart, security}]}]}`. While a check runs, `sources` holds the ones done so far. A `skipped` source
wasn't asked (its `note` says why): it doesn't count as up to date, and the Security item
names it in its detail without lowering the state: both reasons (Homebrew as root, Homebrew
owned by another account) are fixed, and nothing this run of SimpleAdmin can do would clear
them. The pages look again every
3 s while a check runs, with `?auto=1` on `GET /api/updates` and `GET /api/security`, which
doesn't count as activity. Opening Updates or Security for the first time, or **Check again**
on either, starts a check; as root on Debian or Ubuntu that runs `apt-get update`, and
Homebrew's check runs `brew update`, which updates Homebrew itself (not the packages).

| source | lists with | refreshes first |
| --- | --- | --- |
| `softwareupdate` (macOS) | `softwareupdate -l` (`Action: restart` → `restart`) | — |
| `brew` (macOS, Linux) | `brew outdated --json=v2` as the user, pinned left out | `brew update`; the first `brew` that only this user, root or an administrator can change (every folder and link on the way to the program, the program, Homebrew's `Library`, `Library/Homebrew` and `Library/Homebrew/brew.sh` beside its `bin` folder, and, when there (else the nearest folder above that is), `Library/Taps` and the prefix's `etc/homebrew/brew.env` (the prefix of both the path as given and the real one); links followed one at a time by SimpleAdmin; each owned by this user or root, writable by group only for an administrators' group or, on Linux, the user's private group, only when accounts are local (`/etc/nsswitch.conf` has exactly one `passwd` and one `group` line, and at most one `initgroups` line, each naming only `files` or `files systemd` in that order, `[...]` actions aside; with `systemd` listed, the system's full account lists, userdb included, must also show no other account with that primary group and one group with that number, the user's, with no other member) and the local files themselves show it: every line of `/etc/passwd` and `/etc/group` readable (no NIS `+`/`-` lines, no short lines, user and group numbers ASCII digits from 0 to 4294967294), the user's one line in `/etc/passwd` has that group as primary; `/etc/group` has exactly one line with that number, named after the user, with no other member (a missing members field is none); no other `/etc/passwd` line has it as primary; and the system's lookup (`getgrgid`) gives the same name and no other member. LDAP, sssd, NIS or compat accounts, a missing file or any error get the strict rule (an error in the check never stops the other sources), never by others); `skipped` as root (Homebrew refuses) or when no `brew` passes (it would run another user's code) |
| `apt` | `apt list --upgradable` (`-security` suite → `security`) | `apt-get update` as root; otherwise `note` says the lists weren't refreshed |
| `dnf` | `dnf -q check-update` (exit 100: updates) | dnf refreshes by itself |
| `pacman` | `checkupdates` (pacman-contrib; exit 2: none, 1: failed), with `CHECKUPDATES_DB` a new private folder (0700) removed afterwards, else `pacman -Qu` with a `note` | — |
| `zypper` | `zypper --non-interactive --quiet list-updates` (exit 100–104 and 106 are information; 105, a signal, is a failure) | — |

A refresh that fails, hangs or can't start is a `note` and the listing still runs; a failed
listing is that source's `error` (the tool's first line,
or a timeout after 300 s). `restart_needed` is true when installed updates wait for a restart
(`/var/run/reboot-required`); an update that will restart the computer has `restart: true`.

### Installing

`POST /api/updates/install {source, ids}` installs `ids` (update ids from the last check's
listing of that source) or, with `ids` empty, all of its updates. It is one job at a time on
the server; the answer is `202 {job}` with `job: {id, source, name, ids, state: "running" |
"done" | "failed", started, ended, code}` (Unix seconds; `code` the tool's exit code, `null`
when it couldn't start). Refused: `409 not_checked` before a check (or when Homebrew no longer
passes the ownership rule below since it), `409 busy` while a job or a
check runs, `400 unknown_source` for a source that isn't in the last check, was skipped or
failed, `400 unknown_update` for an id not in its listing (or starting with `-`), `400
select_not_supported` for a selection from pacman (`can_select: false`: a partial upgrade isn't
supported on Arch), `403 not_elevated` without root for every source but Homebrew
(`needs_root: false`).

| source | all | selected |
| --- | --- | --- |
| `softwareupdate` | `softwareupdate -i -a` | `softwareupdate -i <labels>` |
| `brew` | `brew upgrade` | `brew upgrade <names>` |
| `apt` | `apt-get upgrade -y` | `apt-get install --only-upgrade -y <names>` |
| `dnf` | `dnf upgrade -y` | `dnf upgrade -y <names>` |
| `pacman` | `pacman -Syu --noconfirm` | — |
| `zypper` | `zypper --non-interactive update` | `zypper --non-interactive update <names>` |

apt runs with `DEBIAN_FRONTEND=noninteractive` and `-o Dpkg::Options::=--force-confdef -o
Dpkg::Options::=--force-confold` (a changed configuration file is kept, never asked about).
Every command is an argument list with no input, in its own session, writing to a file that is
already deleted from its folder rather than to a pipe: Ctrl+C at SimpleAdmin's console doesn't
reach it, and if SimpleAdmin stops anyway the install goes on (its output is then lost). There
is no cancel and no time limit: stopping a package tool halfway can break the system. Nothing
is accepted on the user's behalf: no `--auto-agree-with-licenses` for zypper, no
`--agree-to-license` or password for `softwareupdate` (macOS updates on Apple silicon can ask
for the owner's password). An update that asks fails, and the confirmation says so.

`GET /api/updates/job?since=N` gives the job and its output lines after line `N` (`next` is
the number of the newest line; the newest 5000 are kept, `dropped` counts lines after `N` no
longer kept; escape sequences are removed, a carriage return ends a line, and a line longer
than 2000 characters comes in pieces; the page shows the newest 5000 too). The page asks
every second with `auto=1` while the job runs. When it ends, a check starts by itself.
SimpleAdmin's record gets "Installing updates from <name>: <ids or all> (from <ip>)" and then
"Updates from <name> installed." or "Error: installing updates from <name> failed (exit code
N).". While a job runs, `GET /api/power` reports it as `busy` and `POST /api/power` answers
`409 busy`, `POST /api/stop` answers `409 busy`, and the idle timeout waits, for 4 hours at
most (a tool that hangs mustn't keep SimpleAdmin on the network for ever); it starts again when
the job ends. While a restart or shutdown is pending, an install answers `409 busy`. Each side
claims first and then asks the other, so of two asked for at once at least one is refused.

**On Windows** the sources are two, each check and install in a hidden Windows PowerShell of its
own:

- `windowsupdate` (Windows Update, `Microsoft.Update.Session`; `needs_root: true` to install):
  what is waiting and not hidden. Optional updates (drivers, previews) are left out and counted in
  `note`. `id` is the update's own, `current` and `available` are `null` (the name says it),
  `security` is true for an update with a severity, a security update or Defender's definitions,
  `restart` for one that may need a restart. Installing downloads and installs one at a time and
  goes on past one that fails; one with licence terms to accept is left out, which counts as a
  failure. Nothing is installed while Windows wants a restart first, and the computer is never
  restarted by it.
- `winget` (Apps, `winget upgrade --source winget`; `needs_root: false`), when this account has
  it: apps with a newer version in winget's own catalogue, those with an unknown version left out.
  Installing runs `winget upgrade --id <id> --exact --silent`, one app after another, or
  `winget upgrade --all --silent`; no agreement is accepted. As administrator only the winget in
  Windows' protected `WindowsApps` folder is used, never the account's own link; without it the
  source is `skipped`.

`restart_needed` is true when Windows Update or component servicing waits for a restart.
`GET /api/updates/history` (Windows only) → `{entries: [{time, name, action: "install" |
"uninstall", result: "installed" | "installed_with_errors" | "failed" | "stopped" | "installing",
code}]}`: what Windows Update did, the newest 100, `code` an error number as text or `null`.

`GET /api/updates/apps` (Windows only) → `{apps: [{name, version, publisher, installed, size,
scope}]}`: the installed apps by name, read from the registry's uninstall keys (without Store
apps). `installed` is `YYYY-MM-DD`, `size` bytes; what an app doesn't say is `null`. `scope` is
`computer`, or `user` for an app only the account SimpleAdmin runs as has.

## Login back-off

The server calls the limiter before it compares the password, so parallel requests cannot beat it.

- The first 5 attempts from an address are allowed, right or wrong (`401 wrong_password` for a wrong
  one).
- The 6th wrong attempt in a row gets `429 too_many_attempts` with `retry_after` (whole seconds,
  > 0; 30 at first, doubling up to 900) and the same value in a `Retry-After` header. While waiting,
  even the right password gets `429`.
- A successful login resets the count for that address.
- Per address, then: 4 free failures, then waits of 30 s doubling to 900 s, so an address that keeps
  guessing gets about 9 guesses in its first 15 minutes and then about 1 per 15 minutes.
- Global fallback, past 60 failures across all addresses within the last 15 minutes: an address with
  fewer than 2 failures of its own (such as one that hasn't tried yet, or someone after one typo)
  may try only with a try from one shared allowance: one every 20 s, at most 3 saved up; otherwise
  `retry_after` is the time to the next one (at most 20 s). An address with 2 or more failures
  doesn't use the shared allowance and has only its own back-off.
- Hard limit, past 120 failures within 15 minutes: every address needs a shared try, whatever its
  own count (its own back-off still comes first). Addresses with 2 or more failures draw from a
  second allowance of their own (the same one every 20 s, at most 3 saved), so addresses that have
  already failed can't take the tries of addresses without 2 failures in the last 15 minutes, such
  as the owner after one typo. So no 15 minutes ever hold more than 217 failed attempts (121 before
  the hard limit applies, then at most 2 × (3 + 45) shared tries), however many addresses are used,
  apart from the up to 2 an address may add after each of its own sign-ins (next point; on a shared
  IPv6 /64 or NAT address a neighbour can use those).
- An address that signed in within the hour skips both global rules (not its own back-off) until its
  second failure since: one typo is forgiven. A sign-in resets the address's own count but its
  earlier failures stay in the 15 minutes the limits count, so it makes no room under them; the
  sign-in itself is not counted and uses no shared try (its token goes back), and a neighbour's
  failure on the same address in the meantime stays counted.
- During a sustained flood past the hard limit, an owner without a recent sign-in, with no or one
  failure, competes for the shared tries only with the attacker's addresses without 2 failures in
  the last 15 minutes, and may get none for as long as those keep coming. The back-off state is in
  memory only: restarting SimpleAdmin clears it, which is the way back in.

## Network allow-list

A connection from an address outside `ALLOWED_NETWORKS` is closed before any HTTP is read or written,
and the console logs it (see below).

## Console output

Both servers print these exact lines; the harness parses them.

- `Listening on https://<address>:<port>` (`http://` when HTTPS is off). One line per address: the
  LAN IPs when `BIND` is `0.0.0.0` or `::`, otherwise just the `BIND` address.
- `Certificate fingerprint (SHA-256): AA:BB:...` (uppercase hex pairs joined by colons; only with
  HTTPS). It is the SHA-256 of the DER certificate the server presents.
- `Ctrl+C to stop`
- Warnings start with `Warning: `. An empty `PASSWORD` stops the server at start (`Error: PASSWORD
  is empty, ...`, naming `ALLOW_EMPTY_PASSWORD = True`); with `ALLOW_EMPTY_PASSWORD` on it starts
  and prints `Warning: PASSWORD is empty. Anyone on the allowed networks can log in.`
- An internal error on a request without a valid session prints
  `Warning: internal error on a request from someone not logged in (from <ip>)`, at most once per
  address per 60 s (like a refused connection); with a session the line names the request and the
  error.
- `Refused connection from <ip> (not in ALLOWED_NETWORKS)`, at most once per address per 60 s. The
  next line for that address ends with ` (<N> more)`, the number of refusals not printed.
- Fatal errors are `Error: <message>`, with exit code 1 and no traceback. Port in use is exactly:
  `Error: Port <port> is already in use. Change PORT in the settings at the top of this file.`
  If HTTPS is on but no certificate can be made, the error says how to set `HTTPS = False`
  (`$HTTPS = $false` on Windows) and the server does not start.
- On stop: `SimpleAdmin stopped.`

## Idle timeout

`IDLE_TIMEOUT_MINUTES` (0 = never; fractions allowed) counts from the last request that is activity
under the rule in "General" (an authenticated `/api/` request other than `GET /api/session`), or
from the moment the server starts listening if there has been none. When it runs out the server
stops, printing `SimpleAdmin stopped.`. `idle_remaining_s` in `/api/stats` is the time left, or
`null` when the timeout is 0. Reading `/api/stats` is itself activity and resets the timer;
polling `GET /api/session`, `GET /api/processes?auto=1`, `GET /api/updates?auto=1`,
`GET /api/updates/job?auto=1`,
`GET /api/security?auto=1`, loading the page or assets, and
`WS /ws/stats` and `WS /ws/logs` pushes do not. In `WS /ws/terminal`, input from the page is activity and output from
the shell isn't, so a running `top` doesn't keep an idle server running but typing does. Nor are
the page terminal's own answers to queries in the output (cursor position, status, device
attributes, modes, window size, focus, colours, settings): printed text could otherwise keep the
server up.

## Session timeout

`SESSION_TIMEOUT_MINUTES` (default 30; 0 = never; fractions allowed; at most 10080) ends one
browser's session after that long without activity from it, by the same rule as the idle timeout:
its own authenticated requests (not `GET /api/processes?auto=1`), upload, download and copy
progress, and typing in its terminal. The page's editor sends `POST /api/keepalive` at most once a
minute while you type, since typing there sends nothing else. `session_timeout_s` in `/api/system`
is the setting in seconds (0 = never), and `session_remaining_s` in each `/api/stats` and
`WS /ws/stats` frame is the time this browser's session has left (`null` when sessions don't time
out), so the page shows a 2-minute countdown with "Stay logged in" when the session runs out
before the server does. If the session ends while the editor has unsaved changes, the editor stays
open with the changes, says the session ended and offers "Log in again", so the text can be copied
first. The rest of the page is cleared at once, and after 10 minutes the login form comes anyway. Afterwards every `/api/` request gives `401 not_logged_in`, `GET /api/session`
says `authenticated: false`, and its open WebSockets close with `1008`, so the page shows the login
form with "Your session ended. Log in again to continue." An ended session never comes back.

## Sessions

Every signed-in browser has a session. `GET /api/sessions` lists the live ones, the most recently active first:
`id` is a random 12-character text that names the session (never its cookie token), `ip` the
address it signed in from, `browser` a short fixed label made from its `User-Agent` (such as
`Safari on iPhone`, `Firefox on Linux` or `Unknown browser`; the header itself is never sent back),
`since` the sign-in time and `last_active` the time of its last activity (both ISO 8601 UTC to the
second, `2026-12-21T09:41:07Z`), and `current` is `true` for the session asking.

`POST /api/sessions/end` takes exactly one of `{"id": "<id>"}`, `{"others": true}` (every session
but this one) or `{"all": true}`; anything else is `400 bad_request`, an id that isn't live is
`404 not_found`. An ended session is gone at once: its requests get `401 not_logged_in`, its
terminals are cut (as at logout) and its `WS /ws/stats` and `WS /ws/logs` close with `1008`. The
answer is `200 {"ended": <count>}`, or `204` with the cookie cleared when the asking browser's own
session was ended (`all`, or its own id). The console logs it with who asked (`Signed out the
session of Firefox on Linux from 192.168.1.7 (by 192.168.1.5)`). It belongs to no `FEATURES` key
and works in read-only mode.

## Log file

With `LOG_FILE` set, every console line (start, connections refused by the network allow-list,
actions and who asked for them) is also appended to that file with the local date and time in 24-hour form (`2026-12-21 09:41:07
Service nginx.service stopped (from 192.168.0.12)`). The file is created readable by its owner
only, and an existing one is made so. It is never opened through a symbolic link and must be a
regular file (a FIFO or device fails at once) with a single name (no hard links) owned by the account SimpleAdmin runs as, so a link planted in a shared folder such as
`/tmp` can't send the log elsewhere. If it can't be written, the console says so once and writing
to it stops.
