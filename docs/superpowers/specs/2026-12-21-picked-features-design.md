# Picked features: design (round after 1.0 polish)

Date: 2026-12-21. Source: the owner picked items 3, 7, 8, 10, 11, 12, 16, 17, 18, 19, 21, 22 and 23
from section 7 of `PRODUCT_RESEARCH_AND_FEATURE_ROADMAP.md` (the competitor research, not
committed). The owner works on a standing "no questions" instruction, so every decision below
that the owner did not state is marked **(my call)** and can be overruled.

## Intent

SimpleAdmin already covers about as much as Webmin, Cockpit and 1Panel do. Competitors are ahead on
depth: what is listening on the network, the details of one process, finding and handling many
files, scheduled tasks, hardware health, and controls that make a web login with root powers
feel safer (read-only mode, seeing who is signed in, a verifiable download). This round adds that
depth without giving up the model: one file, no runtime dependencies, run on demand, LAN only,
every security layer kept.

## Goals, non-goals, anti-goals

- Goals: the twelve features below on the Python server (macOS and Linux), each with
  empty/loading/error states, responsive from 375 px, keyboard and screen-reader usable, and
  covered by unit, contract and UI tests.
- Non-goals: everything in the main design's non-goals still holds (one password, no roles, no
  multi-host, no daemon, no boot enable/disable, no package management). Zip download and
  extraction (item 4) were not picked, so multi-select has no "download as zip".
- Anti-goals: a new feature that runs a shell with user text, follows a symlink out of
  `FILE_ROOT`, crosses into another user's data without root, or keeps working after
  `READ_ONLY` says no.
- Windows (item 23): designed here, built after the Windows server is merged (it needs the
  Windows machine). Until then the new routes are Python-only and the contract tests skip `ps`
  for them, extending the documented exception (files, users, security). (my call)

## Approaches considered

1. **Extend the existing sections** (chosen). Ports and process details live in Processes,
   scheduled tasks in Services, hardware and temperatures on the Dashboard, sessions in the
   sidebar footer. The tab bar already needs 440 px for ten sections; an eleventh and twelfth
   would push the phone layout over. It also keeps each FEATURES switch meaningful.
2. New sections for Network, Scheduled tasks and Hardware. Clearer menu, but three more tabs, three
   more FEATURES keys, and duplicated process/service plumbing.
3. One "More" section collecting everything. Hides the features, and its FEATURES switch would mean
   nothing.

## Build order (one worktree per group, merged after review)

A. Security: read-only mode (8), active sessions (12), release checksums (7).
B. Processes: ports and connections (3), process details and tree (22).
C. Files: search (17), multi-select (18), permissions editor (21).
D. Terminal: preferences and saved commands (11).
E. Hardware: temperatures and fans (16), disk and hardware information (19).
F. Scheduled tasks, read-only (10).

---

## A1. Read-only mode (item 8)

- Config: `READ_ONLY = False` under `# ---- Signing in ----`, optional like the other late
  settings (older config blocks get False). Comment: "True = every section can be viewed, nothing
  can be changed, and the terminal is off."
- Server: one check in `_route`, after the session and Origin checks and before the handler: a
  POST is refused with `403 read_only` ("SimpleAdmin runs in read-only mode (READ_ONLY in its
  settings).") unless it is one of: `/api/login`, `/api/logout`, `/api/keepalive`, `/api/stop`,
  `/api/sessions/end`, `/api/updates/check`. `WS /ws/terminal` is refused the same way before the
  upgrade. (my call: the updates check only refreshes the package tools' lists, the same thing
  reading them needs; stopping SimpleAdmin and ending sessions reduce access, never widen it.)
- An allow-list of POST paths, not a deny-list, so a route added later is refused by default.
  (my call)
- `/api/system` gains `read_only: bool`. The UI shows a banner under the header ("Read-only mode:
  you can look but not change anything.") and `rights.js` treats every change control as locked
  with that reason, through the existing `aria-disabled` rule. The Terminal section shows its
  empty state with the same reason.
- `FEATURES` is unchanged: read-only is orthogonal to which sections exist.
- Tests: unit test that every POST route outside the allow-list answers `read_only`, generated
  from the route table so a new route can't slip past; contract test; UI test for the banner and a
  locked button.
- Built: the error code is `read_only_mode`, not `read_only`, because Files already answers
  `403 read_only` for a read-only disk and the two must not be confused. (my call)
- Built: the refusal comes before the `feature_off` and users checks and is not activity; the
  WebSockets get an allow-list too (`/ws/stats`, `/ws/logs`), so a new stream is refused by
  default. (my call)
- Built: the page locks the guarded buttons (Users, Power, Updates installs), the Files toolbar
  (Upload, New folder, New file), the Services actions and the editor's Save (its text becomes
  read-only), and hides Processes' **Start a command**. Other change paths (the Files right-click
  menu and keys, drag and drop, a process's End) are left to the server's `403`, whose message the
  page shows. (my call: Files and Processes are being reworked by other groups in this round.)

## A2. Active sessions (item 12)

- `Sessions` keeps, per token: a separate random id (`secrets.token_urlsafe(9)`, never the
  token), the client IP, a short browser label from the User-Agent (browser and OS only, e.g.
  "Safari on iPhone"; my call: the raw header is untrusted and long), sign-in time and last
  activity (wall clock for display, monotonic for timeouts).
- `GET /api/sessions` → `{"sessions": [{"id", "ip", "browser", "since", "last_active",
  "current"}]}` sorted newest activity first. Times as ISO 8601 UTC; the UI shows 24-hour local
  time.
- `POST /api/sessions/end` with `{"id": "..."}`, `{"others": true}` or `{"all": true}`. Ending a
  session also cuts its terminals and log follows (`cut_terminals`). Ending your own (`all`) logs
  you out (204 with the cookie cleared). Unknown id → `404 not_found`. Logged with who and from
  where.
- Not tied to a FEATURES key: always available to a signed-in browser. Allowed in read-only mode.
- UI: a "Sessions" button in the sidebar footer next to Log out opens a modal listing them
  ("This browser" marked), with "Sign out" per row, "Sign out all others" and a confirmation for
  each. (my call: there is no settings page, and the footer already holds account actions.)
- Built: `POST /api/sessions/end` takes exactly one key. Ending by id answers `200 {ended: 1}`,
  `others` `200 {ended: n}`; `204` with the cookie cleared whenever the asker's own session is
  among those ended (`all`, or its own id). (my call)
- Built: the browser label is made only of fixed names (Edge, Opera, Firefox, Chrome, Safari on
  iPhone, iPad, Android, ChromeOS, Windows, macOS, Linux), "Unknown browser" otherwise; the session
  id is compared in constant time. (my call)
- Built: the dialog has no Sign out on this browser's own row (Log out does that) and doesn't
  offer `all`; the route still takes it. (my call)

## A3. Release checksums (item 7)

- `build.py` writes `dist/SHA256SUMS` (`sha256sum` format: hash, two spaces, file name) for the two
  dist files; `--check` fails if it is stale.
- README: a "Verify your download" how-to (`shasum -a 256 -c SHA256SUMS` on macOS/Linux,
  `Get-FileHash` on Windows), to run **before** editing the settings block, because editing the
  password changes the hash. CHANGELOG and SECURITY.md (supply-chain risk) mention it.
- No hash printed at start-up. (my call: the edited file never matches, so a printed hash would
  teach people to ignore it.)
- Built: `.gitattributes` marks `dist/*` `-text`, so a checkout with line-ending conversion
  (Windows) still matches `SHA256SUMS`; the README uses `--ignore-missing` so one file can be
  checked alone. (my call)

## B1. Ports and connections (item 3)

- `GET /api/processes/ports` (feature `processes`, `auto=1` allowed as a page refresh) →
  `{"ports": [{"proto": "tcp|udp", "family": 4|6, "local": "addr", "local_port": n,
  "remote": "addr|null", "remote_port": n|null, "state": "listen|established|...",
  "pid": n|null, "name": "...|null", "user": "...|null"}], "complete": bool}`.
- Linux: parse `/proc/net/{tcp,tcp6,udp,udp6}` (hex addresses, little-endian per 32-bit word),
  map socket inodes to PIDs by reading `/proc/<pid>/fd` links. Without root, sockets of other
  users' processes have no owner: `pid` null and `complete: false`. macOS: `lsof -nP -iTCP -iUDP
  -F pcLnPTt` (ships with macOS), parsed field by field; without root it only sees own processes,
  so `complete: false`. No `netstat`/`ss` parsing. (my call: /proc is exact and always there.)
- UI: Processes gets a two-way switch "Programs | Ports" (the URL hash remembers it). Ports view:
  a table with protocol, local address:port, remote, state, program (a link that opens its details,
  B2), user; filter box; "Listening only" checkbox on by default. When `complete` is false a note
  says "Run as root to see which program owns every port." Ending a process from here reuses the
  existing end confirmation.
- Built as: UDP has no states, so a UDP socket bound to a port and not connected is `listen` (so
  "Listening only" shows it) and a connected one `established`; a socket bound to no port (lsof's
  `*:*`, port 0 in /proc) is left out. (my call) `complete` is simply "runs as root": on Linux
  `user` still comes from /proc/net for an ownerless socket, on macOS other users' sockets are not
  listed at all. (my call) TCP states use /proc's names in lower case (`fin_wait1`, `syn_recv`,
  `close`); lsof's are mapped to them. (my call) The Ports view also loads the process list each
  refresh, so a port's program opens its details and End has the start time; a port whose process
  isn't in that list shows its name and PID without a link. (my call)

## B2. Process details and tree (item 22)

- `GET /api/processes/info?pid=N&start=S` (start time guards PID reuse, as ending does) →
  `{"pid", "ppid", "parent": {"pid", "name"}|null, "children": [{"pid","name"}],
  "command", "cwd"|null, "started", "user", "threads"|null, "files": [{"fd", "path"}],
  "files_total": n, "files_note": null|"..."}`; files capped at 200. Linux: `/proc/<pid>/{cwd,
  fd, status}`; macOS: `lsof -nP -p PID -F fn` and `ps`. Not allowed → the fields are null and
  `files_note` says "Run as root to see this program's open files."
- The existing process modal (live CPU/RAM, "Go to…") gains sections: Command line (copy button),
  Parent (link), Children (links), Working folder ("Go to…" into Files when inside `FILE_ROOT`),
  Open files (first 200, with a count), Connections (rows of B1 for this PID).
- Tree: a "Tree" checkbox above the list shows processes indented under their parent (sorting
  then applies among siblings). (my call: a toggle, not a separate view.)
- Built as: `pid` in the query is digits, `start` required (`400 bad_request` otherwise), `404
  not_found` / `409 changed` as for ending. `started` is seconds since 1970 (Linux: `btime` plus
  the start ticks; macOS: `lstart`), shown in 24-hour local time. (my call) `files` holds
  numbered descriptors only on both systems (macOS's `txt`/`mem` entries left out), as `{fd: n,
  path}` in number order; when they can't be read `files` is `[]`, `files_total` and `cwd` are
  `null`. (my call) An extra field `cwd_files_path` (the working folder relative to `FILE_ROOT`,
  null outside it, in another root on Linux, or with Files off) drives the folder button; Go to
  opens Files at the folder's parent with the folder marked, like Go to file. (my call) On macOS
  SimpleAdmin's own `ps`/`lsof` runs are not listed as its children. (my call) Tree: a process
  whose parent isn't shown (search, or not listed) starts its own tree; the indent stops growing
  after 4 levels (8 before the accessibility fixes below); the Tree box is not kept in the address. (my call)

## C1. File search (item 17)

- `GET /api/files/search?path=REL&q=TEXT&content=0|1` → `{"results": [{"path", "kind", "size",
  "mtime", "line": n|null, "snippet": "..."|null}], "truncated": bool, "reason": null|"limit"|
  "time"}`.
- Walk below `path` with the same folder-descriptor checks as listing: never follows symlinks,
  never leaves `FILE_ROOT`, does not cross onto another filesystem (my call: skips /proc, /sys and
  network mounts when searching from "/"), depth ≤ 32, at most 500 results, stops after 20 s.
- Name match: case-insensitive; `*` and `?` work as wildcards, otherwise a substring. Content
  match (opt-in): only regular files up to 2 MiB that look like text (no NUL in the first 8 KiB),
  first matching line, snippet ≤ 200 chars.
- UI: the Files toolbar gets a search field ("Search in this folder"); Enter runs it, results
  replace the listing with path, size, date and snippet, each opening the file or folder; a
  "Search contents too" checkbox; Escape or clearing returns to the folder. Loading state with a
  Cancel (aborts the fetch).

- Built (my calls): `q` is 1–200 characters on one line; names are compared NFC and case-folded;
  the content search treats `*` and `?` as plain text; results come folder by folder (a folder's
  entries before its subfolders) so nearer items come first; hidden entries are returned and the
  page leaves them out unless **Show hidden files** is ticked, saying how many; folders that can't
  be read are skipped silently; contents are never read when the search starts on a pseudo
  filesystem. A result opens like a row (folder, editor) and anything else is shown in its folder;
  right-click on a result offers **Show in folder** and **Back to the folder**. A quiet refresh
  (an upload finishing) keeps the results on screen.

- After review (my calls): the search goes onto other local disks (btrfs subvolumes, ZFS
  datasets, USB disks) and skips only system and network filesystems by type (mount table),
  answering `skipped` with how many folders were left out; it reads at most 100 000 entries of one
  folder, checking the clock as it reads; one search per session (a new one stops the last,
  `reason: "cancelled"`) and at most 4 sessions searching at once (`429 busy`).

- After the second review (my calls, replacing the "skip only system and network disks" rule):
  the search fails closed. It crosses onto another device only when the mount table gives it a
  type in LOCAL_FS (`ext2`, `ext3`, `ext4`, `xfs`, `btrfs`, `zfs`, `f2fs`, `apfs`, `hfs`) and its
  mount point is outside `/var/lib/docker`, `/var/lib/containers`, `/var/snap` and `/snap`;
  everything else, removable media on FAT/exFAT/NTFS and any disk of unknown type (a btrfs
  subvolume that isn't mounted, an unreadable mount table) included, is left out and counted in
  `skipped`. Contents are read only on the start disk (unless pseudo) and on disks entered that
  way. On macOS only local-type mount points are stat'ed (a stat on a dead network or autofs
  mount hangs). The page cancels its search on the server when it stops waiting:
  `POST /api/files/search/cancel {id}`, allowed in read-only mode, matched by the id the page
  gave the search so a late cancel never stops a newer one.

- After the third review (my calls, refining the rule above): a device the mount table doesn't
  list (while the table was read) isn't a mount but a subvolume or snapshot of the parent's disk
  (btrfs, ZFS `.zfs/snapshot`), so it inherits the parent's status, contents included; an
  unreadable table (or, on macOS, a failing or empty `mount`) still means never crossing. Listed
  devices follow LOCAL_FS. The container/snap rule checks the real path being entered (any disk),
  not a mount point, so a local disk with a bind mount under `/var/lib/docker` is still entered
  where it really is; a search that starts inside one of those trees may walk it (otherwise
  searching `/var/lib/docker` itself would find nothing below its top).

- After the fourth review (my calls): the unlisted-device rule holds only on Linux, where
  mountinfo lists every mount. On macOS the table holds only local mounts (non-local ones are
  never stat'ed), so an unlisted device is an SMB share, autofs or a FAT/exFAT stick: it is left
  out and counted in `skipped`. A readable mountinfo that parses to no entries counts as
  unreadable (None), so nothing is crossed.

## C2. Multi-select (item 18)

- Each row gets a checkbox (44 px hit area; always visible on touch, on hover/focus or once
  anything is selected on a mouse). Shift-click selects a range, Ctrl/Cmd-A in the list selects
  all, Escape clears.
- With a selection, a bar replaces the toolbar: "N selected", Copy to…, Move to…, Delete, Clear.
  Actions run one item at a time through the existing endpoints (my call: no batch endpoint; each
  item gets the same checks, and a partial failure is reported per item), with progress
  ("Deleting 3 of 12…") and a summary listing failures with their messages.
- Delete confirmation names the count and the first five names.
- Built (my calls): the bar takes the place of New file/New folder/Upload in the page header; an
  item whose name is taken at the destination fails with the server's `exists` message (no
  per-item "Keep both" question), copies into their own folder get "… copy" names; items that
  failed stay selected for another try; the selection is forgotten when another folder opens;
  Delete (or ⌘⌫) on the keyboard with items selected deletes the selection; checkboxes stay
  usable in read-only mode (the actions are locked).

## C3. Permissions editor (item 21)

- Properties gets an editable Permissions block: read/write/execute checkboxes for owner, group
  and others with the octal value live; setuid, setgid and sticky shown and kept unchanged (my
  call: changing them is rare and dangerous from a browser). Owner and group fields, editable when
  SimpleAdmin runs as root (the rights rule otherwise).
- `POST /api/files/chmod {"path", "mode": "0755", "recursive": false}`: mode 3–4 octal digits,
  special bits must equal the current ones. `POST /api/files/chown {"path", "owner", "group",
  "recursive": false}`: root only (`403 not_elevated`), names resolved with `pwd`/`grp`.
- Both through folder descriptors; symlinks are never changed or followed (skipped in recursion
  and refused at the top). Recursive walks reuse the depth and count limits of copy and report
  how many items changed and how many were skipped.
- Hard links (my call, after review): running as root, a regular file with `st_nlink > 1` is
  refused at the top (`409 hard_link`) and skipped inside a recursive change (counted in
  `skipped` and in `hard_links`, so the page can say how many were left as they were): it may be
  a system file a user linked into their folder. Checked on the descriptor that is changed
  (Linux `O_PATH`, else an open without following links). Without root, no such rule.
- Wildcards are matched by a linear two-pointer matcher (repeated `*` collapsed), never a regular
  expression, so one name check can't outlast the 20 s limit. (my call, after review)
- Recursive is behind a confirmation ("Change 1,204 items inside …?").
- Built (my calls): the confirmation is shown inside the Properties dialog, not a second dialog;
  the item count comes from Properties' own count (with "at least" when partial). "System file"
  is defined here, since editing has no such check: a path in `/bin`, `/sbin`, `/usr`, `/lib*`,
  `/boot`, `/etc`, `/dev`, `/proc`, `/sys`, `/run`, `/System`, `/Library`, `/private/etc`,
  `/var/db`, `/private/var/db`, `/var/lib`, a top folder such as `/`, `/home`, `/Users`, `/var`,
  `/opt` itself, or anything on a pseudo filesystem (`/api/files/info` `system`). `chown` takes
  numbers too, `""` keeps the owner or group, and it doesn't restore setuid/setgid the system
  clears (as `chown` doesn't). Devices, FIFOs and sockets are refused at the top and skipped
  inside; the top folder (`FILE_ROOT`) can't be changed; a folder that can't be opened even after
  its own change counts as one skipped; recursive changes go contents-first so a mode that takes
  away the way in still reaches everything, and each item keeps its own special bits. Changing a path SimpleAdmin
  flags as a system file asks for confirmation as editing does.

- After review (my calls): a recursive `chmod` gives the top item and folders inside the mode
  exactly, files inside its read/write bits and its execute bits only where they had one (like
  `chmod`'s `X`); `chown` from the page sends only the field that was changed (`""` keeps the
  other), both when nothing changed but everything inside is included; any error on an item
  inside is counted as skipped and the walk goes on; other disks mounted inside are skipped; as
  root nothing is ever changed by name (a folder that won't open is skipped); the confirmation
  takes every value when it is asked and is withdrawn as soon as a box or field changes.

## D. Terminal preferences and saved commands (item 11)

- Font size 10–24 (default 13) and cursor style, per browser in `localStorage` (my call: a phone
  and a desktop want different sizes).
- Saved commands on the server, `STATE_DIR/terminal-commands.json` (owner-only file, as the
  certificate): at most 50, name ≤ 60 chars, command ≤ 2000 chars, no control characters except
  tab. `GET /api/terminal/commands`, `POST /api/terminal/commands` (full list replace, with a
  version number to refuse a stale write). Feature `terminal`; refused in read-only mode.
- UI: a "Commands" menu button above the terminal: click pastes the command into the shell
  through xterm's paste (bracketed paste, **no Enter**: the user runs it); "Edit commands…" opens
  a list editor. A gear button opens font size and cursor style.
- As built (each (my call)): one list for everyone who signs in, as the file is one per
  `STATE_DIR`. Lengths are counted in Unicode code points; a name or command of only spaces is
  refused; the page trims the name and sends the command as typed; duplicate names are allowed.
  A damaged or unreadable file reads as an empty list at version 0 and the next save replaces it;
  a link in its place is never followed (opened with `O_NOFOLLOW`, replaced by rename). A folder
  that can't be written answers `500 save_failed`. The editor loads the list again when it opens;
  on `409 stale` it says so and offers **Load the current list**, which drops the edits. The
  editor reorders with up/down buttons (no drag), and the Commands menu shows each command under
  its name. While no shell is running the commands in the menu are greyed with "Start a shell to
  paste a command." Preferences live under the `localStorage` key `sa-terminal-prefs`; a stored
  value out of range falls back to the default. The code is in `src/ui/js/term-tools.js`.

## E1. Temperatures and fans (item 16)

- Linux: `/sys/class/hwmon/hwmon*/{name, temp*_input, temp*_label, temp*_max, temp*_crit,
  fan*_input, fan*_label}`; `/sys/class/thermal/thermal_zone*` when hwmon has nothing. macOS: none
  without root or extra tools; the card says so. (my call: `powermetrics` needs root, is slow and
  differs by chip.)
- `/api/stats` and `/ws/stats` gain `sensors: {"temps": [{"label", "c", "high", "crit"}],
  "fans": [{"label", "rpm"}]} | null`, read at most every 10 s (cached) to keep the 2 s sample
  cheap.
- Dashboard: a "Temperatures" card showing the hottest reading with its label and status colour
  (over `high` = warning, over `crit` = critical, with a text label, never colour alone), and a
  list of all readings and fans on expand. Hidden when `sensors` is null and the platform has
  none, with a one-line note on macOS.
- Built (my calls): labels are the hwmon chip's `name` plus the sensor's label (or its number when
  a chip has several unlabelled ones); readings outside −40…150 °C and limits of 0 or ≥ 200 °C are
  dropped as unset; thermal zones use their `hot` and `critical` trip points. The card shows the
  most worrying reading (critical, then high, then the hottest) with Normal / High / Critical as a
  word and an icon; fans show "Spinning" / "Stopped". `sensors` is `null` when nothing is found.
  After review: the sensors are read on their own thread (like the GPU reader; it stops after 30 s
  without stats; a failing read keeps the last good value for at most 3 reads in a row (~30 s),
  then `null` so a stale "Normal" is never shown for long, and a thread that ends any other way
  is started again by the next stats request), never inside the stats sample, and `drivetemp` chips are skipped (my call: disk
  temperatures come from SMART on the Hardware card, and polling drivetemp sends the disk a
  command that keeps a hard disk from spinning down).

## E2. Disk and hardware information (item 19)

- `GET /api/hardware` (feature `dashboard`) → `{"cpu": {"model", "cores", "threads"},
  "memory_total", "machine": {"vendor", "model"}|null, "disks": [{"name", "model", "size",
  "type": "ssd|hdd|nvme|unknown", "removable", "mounts": [...], "smart": {"health":
  "passed|failed", "temperature_c", "power_on_hours"}|null, "smart_note": null|"..."}]}`.
- Linux: `/proc/cpuinfo`, `/sys/block/*/{size, removable, queue/rotational, device/model}`,
  `/sys/class/dmi/id/{sys_vendor, product_name}`. macOS: `sysctl` and `diskutil list -plist` /
  `diskutil info -plist` (plistlib), `system_profiler SPHardwareDataType -json` once, cached.
- SMART only when `smartctl` is on PATH **and** SimpleAdmin runs as root: `smartctl -j -H -A
  /dev/X` as an argument list, 10 s timeout, version ≥ 7 for JSON. Otherwise `smart_note`: "Install
  smartmontools and run as root to see disk health." (my call: detected, never required.)
- Cached for 60 s; a "Refresh" button bypasses the cache.
- UI: a "Hardware" card on the Dashboard (CPU model, memory, disks with type, size, mounts and
  SMART health with a text label) under the system information.
- Built (my calls): smartctl is looked for only in fixed system folders (`/usr/sbin`, `/usr/bin`,
  `/sbin`, `/bin`, `/usr/local/sbin`, `/usr/local/bin`), never `PATH` or Homebrew's folders, and
  only a copy whose real path is root-owned and not group/world-writable, in folders up to `/` that
  are all the same, is run as root; otherwise `smart_note` says "smartctl was found but isn't owned
  by root, so it isn't run as root." (a security review finding: a user-owned smartctl run as root
  is a privilege escalation). The note names only what is missing ("Run SimpleAdmin as root…" or
  "Install smartmontools…") when one of the two is met. On macOS diskutil's own SMART verdict
  (`Verified` / `Failing`, with temperature and power-on hours when the drive reports them) fills
  `smart` without root; asked while another program reads the drive, diskutil may answer "Not
  Supported" for a drive that lists SMART keys, so that answer is asked again once. Physical whole
  disks only (APFS containers, known from `diskutil list`, are not asked about; disk images skipped);
  mounts limited to the dashboard's list. `read_at` added to the body for a "Read at HH:MM" line.
  The serial number is never read into the answer. On Lenovo only, DMI `product_version` goes in
  front of `product_name` when it differs (Lenovo keeps the readable name there; elsewhere it is a
  revision like "1.0"); DMI placeholders are dropped; `/proc/device-tree/model` is the fallback
  (Raspberry Pi). After review: smartctl runs with `-n standby`, so a sleeping disk is never woken
  ("Asleep; health not read."); procfs files are read whole (up to 4 MiB) and threads come from
  the live CPU count; one disk that can't be read is left out instead of failing the answer;
  `?refresh=1` collects again at most every 10 s, and requests during a collection share it.
- Built (my call), found while building E: a request that reaches SimpleAdmin while it stops gets
  `503 stopping` instead of `401` (a kept-alive connection outlives the listener). The page treats
  it in one place (`api.js` `onStopping`): it shows the Stopped screen, or first keeps an editor
  with unsaved text open (its banner says SimpleAdmin has stopped, "Done" or 10 minutes go on),
  and the request that got the answer never settles, so no section shows an error, toast or
  retry for it. Before the shell is up (loading `/api/system`) it fails with code `stopping`,
  which shows Stopped like a network failure.

## F. Scheduled tasks, read-only (item 10)

- `GET /api/services/scheduled` (feature `services`) → `{"tasks": [{"id", "source":
  "systemd-timer|cron|launchd", "name", "schedule" (as written), "schedule_text" (plain words
  when simple, e.g. "every day at 03:00"), "next"|null, "last"|null, "last_result"|null, "command",
  "user"|null, "file"|null}], "notes": [...]}`.
- Linux: `systemctl list-timers --all --no-pager` (parsed as text; `--output=json` when the
  systemd version supports it) plus `systemctl show` for the unit each runs; cron from
  `/etc/crontab`, `/etc/cron.d/*`, `/etc/cron.{hourly,daily,weekly,monthly}/` (names only), and
  user crontabs from `/var/spool/cron/crontabs/*` or `/var/spool/cron/*` when root, else
  `crontab -l` for the running user. macOS: launchd plists with `StartCalendarInterval` or
  `StartInterval` in `/Library/LaunchDaemons`, `/Library/LaunchAgents` and the user's
  `~/Library/LaunchAgents` (Apple's `/System/...` jobs behind a "Show Apple's" checkbox, as in
  Services), plus `crontab -l`.
- Cron expressions are explained in plain words only for the simple cases (fixed minute/hour,
  `*/n`, weekday lists, `@daily` and friends); anything else shows as written. Next run for cron
  is computed for those simple cases only. (my call: a full cron engine is out of proportion.)
- UI: Services gets a "Services | Scheduled" switch, like Processes; a table with name, schedule,
  next run, last run and result, and source; a row opens a details modal with the command and the
  file it comes from ("Go to…" opens the file in Files). No "run now" in this round.
- Built: each task also has `files_path` (the file relative to `FILE_ROOT`, as Processes has) and
  `enabled` (launchd: loaded in its domain; systemd: the timer is active; cron: always true), shown
  as **Off**. `last_result` is `null` or `{ok, text}`. (my call)
- Built: one `systemctl list-timers --output=json` call, parsed as the text table when the systemd
  version prints text instead, and one `systemctl show` each for all timers and all their
  services, not one per unit. (my call)
- Built: launchd's last result is the last exit status from `launchctl print system` and
  `gui/<uid>` (the same two calls Services makes); launchd has no last run time, so `last` is
  `null` there, and for cron. A plist's `StartCalendarInterval` entries get plain words and a next
  run like cron (each entry is cron with fixed values); `StartInterval` gets words only.
  (my call)
- Built: `/etc/cron.{hourly,…}` scripts show `schedule` as the folder's name ("cron.daily") and
  "every day" and the like, with no next run (anacron or run-parts decide the minute). (my call)
- Built: the list comes soonest next run first; malformed plists outside `/System` give a note,
  Apple's own (macOS ships one) don't; files over 1 MiB are skipped. The view switch is labelled
  "View", since the Services filter already uses "Show". (my call)
- Built after review: files cron or run-parts never run (on Debian and Ubuntu a name outside
  `[A-Za-z0-9_-]+`; elsewhere, crond's patterns for `/etc/cron.d` (a leading `.` or `#`, a
  trailing `~`, `.rpmsave`, `.rpmorig`, `.rpmnew`, checked against cronie's `src/database.c`
  `not_a_crontab` on 2026-12-22) and cronie's run-parts patterns for `cron.*` (where `#…#` does
  run), each with its own reason; a `cron.*` script
  with no execute bit for anyone) are listed as **Off** with `off_reason`, not hidden; every off task carries an `off_reason`. Each source fails into a note on its own, and an
  account without a passwd entry goes by its user ID and `$HOME`. (my call)

## 23. Windows extras (built after the Windows merge)

When the Windows server is merged, it implements every route above with in-box cmdlets
(`Get-NetTCPConnection`/`Get-NetUDPEndpoint` for ports, `Get-ScheduledTask` +
`Get-ScheduledTaskInfo`, `Get-PhysicalDisk`/`Get-StorageReliabilityCounter`, `Get-CimInstance`
for hardware, `MSAcpi_ThermalZoneTemperature` best-effort, `icacls` is **not** used: Files
permissions on Windows stay read-only in Properties), and adds three Windows-only views:
Installed apps (read-only, from the uninstall registry keys), Microsoft Defender status as a
Security check (`Get-MpComputerStatus`), and update history (`Microsoft.Update.Session`
`QueryHistory`). The contract tests then stop skipping `ps` for these routes.

## Accessibility and responsive fixes (after 0.7.1)

An accessibility review (WCAG 2.2 AA) and a responsive review (375, 768, 1024, 1280 px) of the
0.7.0 work. Each ruling where the findings left a choice:

- Files, several items: after a batch that went through, once the confirmation has finished
  closing, the focus goes to the row now where the first of the items was (the next one after
  those deleted or moved, the first one copied), or the last row; only when the focus was left on
  the hidden selection bar or nowhere. The failure report hands the focus back to the button that
  started the batch. (my call)
- Files search: one visually hidden status in the tools says "Searching …", the result count,
  "Nothing matches …" or that the search failed, and is emptied when the search ends; the visible
  count is plain text. (my call)
- Processes, Tree: a nested name's label says its level and parent ("Details of worker, PID 510,
  level 3, under web, PID 500"; the top level is 1 and keeps its old label). The indent stops at
  4 levels: 6 px a level, 14 px once the list is 900 px wide or more. (my call)
- Processes, counts: the visible count stays plain text, because the 3 s refresh would read it out
  again and again; a visually hidden status says what a search or filter left ("3 processes
  shown", "No process matches …", "No port matches …"), only after the person changed it (or once
  the list it was typed for has loaded). Services' count is a status itself (it never refreshes
  by itself) and says "no task matches …" / "no service matches …" when nothing is left. (my call)
- Process details: the long lists are no longer a live region; a visually hidden status says
  "Details loaded." (or that they couldn't be read). Go to file and End sit after the command
  line, before the lists, in the page and the Tab order. Children shows the first 20 and
  **Show all N**, which moves the focus to the first one it adds. (my call)
- Hardware **Refresh** is aria-disabled and aria-busy while it reads, keeps the focus, and presses
  meanwhile do nothing. A disk's mount points are a group named "Mounted at". (my call)
- Terminal settings: Tab past the last control closes them and moves to the control after the gear;
  Shift+Tab before the first closes them onto the gear. The Commands menu's notes (loading, can't be
  loaded, none saved, no shell) are plain muted text, not items, and the menu is described by them
  (`aria-describedby`), so a screen reader reads them when it opens. (my call)
- Permissions: the inline question's buttons move the focus to the button that asked (Apply
  permissions or Change owner) before the question goes away. In read-only mode the boxes, and
  Also change everything inside, are aria-disabled (focusable, greyed, a lock in the grid's corner
  and before the label; a press says READ_ONLY_TEXT and changes nothing), through a new
  `lockBoxForReadOnly` in rights.js. The question's danger button gets a solid surface under its
  tint (about 5.3:1 in dark). Owner and Group are 44 px tall on touch screens. (my call)
- Narrow labels: Ports' Local address and Program, and Scheduled's Name and Result, have
  `data-label`; the address and the name lead their card, so their label is for screen readers
  only. (my call)
- Ports and Scheduled switch to cards by the width of their list, not the window (a container
  query): Ports below 900 px, Scheduled below 960 px, so a 768 px tablet and a 1024 px screen with
  the sidebar get cards, 1280 px the table. A task's name breaks only between words (or at a
  hyphen). (my call)
- A long program name ends in "…" inside its cell (the full name is its title and in its label);
  process and program names are at least 44 px wide on touch screens. (my call)
- Phone layout: toasts sit above the bottom tab bar (its height plus the safe area). While the idle
  countdown shows, other toasts stack above it at every width (idle.js keeps its height in
  `--sa-idle-h`), so neither covers the other or Keep running. (my call) The tab bar
  fades at an edge it can still scroll to (a sticky gradient shown by a `data-more` attribute,
  nothing animated). Files' hint on touch screens says "Touch and hold an item for more." (my call)

## What's left to the builder

Exact layout and wording within the Låda Glass look; parsing details per tool version; test
fixtures. Every new route is documented in `docs/api.md`, every new setting in the README's
Configuration table and both the config block and `.claude-standards` if a waiver is needed.
