# SimpleAdmin: design

Date: 2026-12-17 · Status: ready for approval

## Intent

A web admin interface for a single computer or server, delivered as **one file you copy to the
machine and run**. The person running it starts it when they need it, uses it from a browser on
another device on the same local network, and stops it afterwards. No installation, no packages, no
service: the script itself is the whole app, and its settings (password, port, paths) are edited at
the top of that file.

What makes it different from the prior art (Cockpit, Webmin, Ajenti, Windows Admin Center,
single-purpose Python/PowerShell scripts): none of them combine *one file*, *no installs*, *Windows +
macOS + Linux*, *the full feature set below* and *a polished UI*. The others are either installed
services for one OS, or bare scripts with little or no login.

## Goals

- One file per platform: `simpleadmin.py` (macOS and Linux, Python 3 standard library only) and
  `simpleadmin.ps1` (Windows, built-in Windows PowerShell 5.1, no modules).
- On-demand use: start, use from another device on the LAN, stop (Ctrl+C, a Stop button in the UI, or
  an idle timeout).
- Features (v1.0):
  1. **Dashboard:** live CPU, RAM and GPU graphs (last few minutes; GPU per
     `2026-12-17-gpu-card-design.md`), the fullest disk, plus uptime, hostname, OS,
     IP addresses.
  2. **Files:** browse, upload (drag and drop, several files), download, new folder, rename, delete.
  3. **Editor:** open and save text files in the browser.
  4. **Processes:** sortable and searchable list (name, PID, user, CPU, memory), end a process,
     start a command.
  5. **Terminal:** a real terminal (PTY on macOS/Linux, ConPTY on Windows) with colours, resizing
     and full-screen programs (`top`, `vim`).
  6. **Services:** list with state, start, stop and restart (systemd, launchd, Windows services).
  7. **Logs:** read-only system logs with a text filter, time range and live "follow"
     (journald or `/var/log`, macOS unified log, Windows Event Log).
  8. **Updates:** list pending OS and package updates, apply all or selected ones, with live
     output.
  9. **Power:** restart and shut down the machine, each behind a confirmation.
  10. **Users:** list users and groups; create, change groups, reset a password, lock or unlock,
      delete (macOS and Linux first; see `2026-12-18-users-and-groups-design.md`).
- A clean, modern UI with micro-animations and custom icons, in the Låda Glass family look; dark
  and light themes; responsive from 375 px phones to desktops.

## Non-goals

- Several user accounts or roles: one password, and whoever has it has full access.
- Managing several machines from one screen.
- Internet exposure: it is built for the local network.
- Running as a background service or starting with the machine.
- Full package management (searching for, installing or removing packages): updates only.
- Enabling or disabling services at boot; editing service definitions.
- Binary or large-file editing.

## Anti-goals (it would be a failure even if it works)

- It needs an install step on a machine (a pip package, a PowerShell module, a runtime download).
  The one known exception is accepted: a fresh Mac asks once to install Apple's Command Line Tools
  to get `python3`.
- It is reachable from outside the local network by accident.
- The password or terminal traffic can be read by others on the same network when HTTPS is on.
- The two scripts behave differently for the same action, or their UIs drift apart.
- Any request to a third-party server: every asset is embedded in the file.

## Constraints

- **Runtimes:** Python ≥ 3.9 (the version Apple's Command Line Tools ship), stdlib only. Windows
  PowerShell 5.1 (Windows 10 1809+ / Server 2019+, for ConPTY); should also run in PowerShell 7 on
  Windows. PowerShell is not used on macOS/Linux.
- **Password:** stored in plain text in the config block, as the user wants to edit it there. No
  rules on length or strength: it is the user's call. If it is empty SimpleAdmin refuses to start
  unless `ALLOW_EMPTY_PASSWORD` is true; then the console prints a warning (decided 2026-12-22).
- **Privileges:** runs as whoever starts it. Actions that need admin/root (shutdown, restart,
  other users' processes, most services, updates) show a clear "run as administrator/root to use
  this" message instead of failing silently. The UI shows whether it runs elevated.
- **App standards** (`~/Desktop/code/tools/standards/STANDARDS.md`): strict CSP (SEC-CSP-1/2), no
  third-party loads (SEC-3P-1), untrusted data rendered with `textContent` (SEC-DOM-1), no `eval`,
  threat model in SECURITY.md (SEC-THREAT-1), version shown in the app, responsive and accessible
  (DES-RESP-1, DES-A11Y-1), empty/loading/error/success states (DES-STATES-1), reduced motion
  (DES-MOTION-1).

- **Supported systems (decided):** Python ≥ 3.9, so current Debian, Ubuntu 22.04+, Fedora, RHEL/Rocky 9,
  Arch, openSUSE, and macOS with the Command Line Tools. Older systems (Ubuntu 20.04, RHEL 8) are
  out of scope.
- **Public repo (decided):** the repo will be public on GitHub (MIT licence, SECURITY.md). Users get
  the two files from `dist/` or from GitHub Releases.
- **No PWA (decided):** it only works while the script runs on the target machine
  (`pwa=no` in `.claude-standards`).

## Approaches considered

1. **Source folders plus a build step (chosen).** `src/ui/` holds the web app once; `src/server.py`
   and `src/server.ps1` hold the two backends; `build.py` embeds the UI (and the version) into each
   and writes `dist/simpleadmin.py` and `dist/simpleadmin.ps1`. Both backends implement one written
   API, checked by one shared contract test suite. Costs a build step and more setup, but the UI
   exists once and the two backends can't silently drift.
2. **Two hand-maintained files.** No build, but the UI (thousands of lines) exists twice and every
   UI change has to be made in both. Rejected: drift.
3. **One file for all platforms (PowerShell everywhere).** One codebase, but macOS and Linux never
   ship PowerShell, so it breaks "no installs". Rejected.

The user chose approach 1. For macOS, Python was chosen over Perl (ships today, but Apple has said
it will remove scripting runtimes) and PowerShell (needs an install).

## Design

### Repo layout

```
src/
  ui/            index.html, app.js (+ modules), app.css, icons/  (the one web app)
  py/NN-*.py     macOS/Linux backend (stdlib only), numbered parts joined in order by build.py
  ps/NN-*.ps1    Windows backend
  cs/NN-*.cs     C# for the Windows backend, compiled at run time with Add-Type (see below)
vendor/
  lada-glass/2.6.0/   Låda Glass, copied from tools/design
  xterm-<version>/    xterm.js + fit add-on (terminal emulator in the browser)
build.py         stdlib only; embeds ui + vendor + VERSION into the server templates
dist/
  simpleadmin.py      the files users copy (committed, see below)
  simpleadmin.ps1
docs/api.md      the API contract both backends implement
tests/           unit tests per backend, the shared contract suite, UI tests
VERSION
```

`dist/` is committed so a user can download one file straight from the repo; CI rebuilds and fails
if `dist/` is out of date.

### The config block

The first lines of each dist file, clearly marked, with a comment on every setting:

| Setting | Default | Meaning |
|---|---|---|
| `PASSWORD` | `""` | Login password, plain text; empty refuses to start |
| `ALLOW_EMPTY_PASSWORD` | `false` | Start with an empty password anyway (with a warning), decided 2026-12-22 |
| `PORT` | `8443` | Port to listen on |
| `BIND` | `"0.0.0.0"` | Address to listen on |
| `HTTPS` | `true` | Self-signed HTTPS (see below) |
| `FILE_ROOT` | `/` (Windows: `%SystemDrive%\`), decided 2026-12-20; empty = the home folder | Where the file browser starts and is confined to |
| `IDLE_TIMEOUT_MINUTES` | `30` | Stop the server after this long with no activity; `0` = never |
| `ALLOWED_NETWORKS` | `["private"]` | Who may connect: `private` = loopback, RFC 1918, link-local, IPv6 ULA; or explicit CIDRs |
| `SHELL` | `""` | Terminal shell; empty = the user's login shell / `powershell.exe` |
| `FEATURES` | all on | Turn off individual features, e.g. the terminal or power |
| `STATE_DIR` | `~/.simpleadmin` / `%LOCALAPPDATA%\SimpleAdmin` | Where the generated certificate is kept |

### Security model

This is remote code execution by design: anyone past the login owns the machine with the starting
user's rights. The design limits who can reach the login and protects the session.

- **Network:** requests from addresses outside `ALLOWED_NETWORKS` are refused before anything else
  (connection closed, logged to the console).
- **HTTPS:** on by default with a self-signed certificate created on first run and kept in
  `STATE_DIR`. macOS/Linux create it with the system `openssl` (or LibreSSL). Windows creates it with
  `New-SelfSignedCertificate` in the current user's store and serves TLS through `SslStream`, so no
  `netsh` binding or admin rights are needed. The console prints the certificate fingerprint so the
  browser warning can be checked. If a certificate can't be made, it **refuses to start** and says
  how to set `HTTPS = false`; it never silently falls back to HTTP.
- **Firewall:** Windows Defender Firewall blocks inbound connections to a new listener. When
  started as administrator, SimpleAdmin adds a temporary inbound rule for its port (private
  profile only, named `SimpleAdmin (temporary)`) and removes it on stop. Without admin rights it
  prints, at start and in the UI, that other devices may be blocked and how to fix it (run as
  administrator once). macOS may show its application-firewall prompt for `python3` on the
  machine's own screen; the README explains it. Linux firewalls (ufw, firewalld) are only
  documented.
- **Login:** password compared in constant time. After 5 failed attempts from one address, that
  address waits (back-off doubling from 30 s). The session is a random 256-bit token in an
  `HttpOnly; Secure; SameSite=Strict` cookie, held in memory only (a restart logs everyone out).
- **Requests:** every state-changing request needs the session cookie, a matching `Origin`, and a
  custom header (`X-SimpleAdmin: 1`), which blocks cross-site requests. WebSockets check `Origin` and
  the session.
- **Headers:** strict CSP (`default-src 'none'`, scripts, styles, images, fonts and connections only
  from `'self'`, `object-src 'none'`, `base-uri 'none'`, `frame-ancestors 'none'`, Trusted Types),
  `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`. The UI's assets are served as
  separate paths from the embedded bundle (not inline), so the CSP needs no `'unsafe-inline'`.
- **Files:** every path is resolved (symlinks followed) and must stay inside `FILE_ROOT`. Downloads
  are sent as attachments. The UI renders file names and contents only as text.
- **Commands:** process start, service actions and updates run with argument lists, never through a
  shell with interpolated strings. Only the terminal is a shell.
- **Destructive actions** (delete, end process, stop service, apply updates, restart, shut down)
  need a confirmation step in the UI.
- SECURITY.md gets a threat model (assets, untrusted input, trust boundaries, top risks) along these
  lines.

### Backends

Both backends expose the same API (`docs/api.md`): JSON over HTTPS for actions and lists, plus
WebSockets for streams (terminal, live stats, log follow, update output). Uploads and downloads
stream, so large files don't load into memory.

- **Python (`server.py`):** `http.server.ThreadingHTTPServer` with `ssl`; a small hand-written
  WebSocket implementation (RFC 6455, text and binary frames, ping/pong). Terminal via `pty.fork` /
  `os.openpty` with `TIOCSWINSZ` for resizing. Stats from `/proc` on Linux; from `sysctl`,
  `vm_stat` and `ps` on macOS; disk from `shutil.disk_usage` per mount.
- **Windows (`server.ps1` + `server_core.cs`):** the network-facing core (TCP listener, TLS,
  HTTP parsing, WebSockets, threads, ConPTY) is C#, embedded in the `.ps1` and compiled at start
  with `Add-Type`, which is part of Windows PowerShell and needs no install. This avoids
  `HttpListener`'s one-request-at-a-time loops and its admin-only HTTPS binding, and ConPTY needs
  P/Invoke anyway. System actions (processes, services, logs, updates, stats) are written in
  PowerShell and called from the core.

Per-OS sources for the system features:

| Feature | Linux | macOS | Windows |
|---|---|---|---|
| Services | `systemctl` (systemd only; otherwise "not supported here") | `launchctl` | `Get-Service` / `Start-Service` etc. |
| Logs | `journalctl -o json` (`-f` to follow); `/var/log` text files if no journald | `log show` / `log stream --style ndjson` | `Get-WinEvent` (System, Application, Security if allowed) |
| Updates | apt, dnf, pacman, zypper (whichever exists) | `softwareupdate`; Homebrew if installed (run as the user) | Windows Update via the `Microsoft.Update.Session` COM API; winget if installed |
| Power | `shutdown -r now` / `-h now` (or `systemctl`) | `shutdown -r now` / `-h now` | `Restart-Computer` / `Stop-Computer` |

### Launching on Windows

Client Windows blocks unsigned downloaded scripts. The README and the console give one documented
start line, `powershell -ExecutionPolicy Bypass -File .\simpleadmin.ps1`, and mention `Unblock-File`
for downloaded copies. No code signing in v1. Because the script compiles C# with P/Invoke at run
time, milestone 0.2 checks early, on a Windows machine with Defender on, that it isn't flagged; if
it is, the Windows core design is revisited before more is built on it.

### Idle timeout

Activity means user actions (any API request the user triggers) and keystrokes in an open terminal.
Live stats, log follow and other background streams do not count, so a forgotten tab doesn't keep
the server alive. Two minutes before the timeout the UI shows a countdown with a "Keep running"
button. When it stops, the UI shows that the server has stopped.

### UI

- One-page app in plain JavaScript modules (no framework, no build tool beyond `build.py`). A
  sidebar (bottom bar on phones) with Dashboard, Files, Processes, Terminal, Services, Logs,
  Updates, Power; the editor opens from Files.
- Låda Glass 2.5.0 for tokens, components, states (`.lg-state`) and icons; new icons drawn in the
  same style where the set lacks one (e.g. power, cpu, memory, disk, service). Graphs are
  hand-drawn SVG/canvas (the `dataviz` skill guides them), no chart library.
- Micro-animations: page transitions, live graph easing, list insert/remove, button feedback,
  all off under `prefers-reduced-motion`.
- Every screen has empty, loading, error and success states; errors say what happened and what to
  do (e.g. "Needs administrator rights. Restart SimpleAdmin as administrator to stop this
  service.").
- Admin-rights rule, the same in every section (`src/ui/js/rights.js`): an action that needs
  administrator rights is greyed with a lock icon via `aria-disabled` (so it stays focusable);
  activating it explains in a toast ("This needs administrator rights. Start SimpleAdmin as
  administrator (Windows) or with sudo (macOS/Linux).") and does nothing else. A section where
  nothing works without rights shows a banner. The server still answers `403 not_elevated`.
- Footer/About shows the version (from `VERSION`, embedded at build), the hostname and whether it
  runs elevated, plus a "Stop SimpleAdmin" button.
- Editor: plain-text editing with line numbers, for files up to 1 MB that decode as UTF-8; it warns
  before saving over a file that changed on disk since it was opened (mtime + size check).

### Testing

- **Python unit tests:** `unittest` (stdlib), for parsers, path confinement, auth, WebSocket
  framing, network allow-listing.
- **PowerShell unit tests:** Pester 5 (dev and CI only; never needed by users).
- **Contract suite:** one Python suite that starts a dist script on a random port with a test
  config and runs the API against it. CI runs it on Ubuntu, macOS and Windows.
- **UI tests:** Playwright against a running server (dev dependency, CI only), plus
  screenshots for the README.
- **Lint:** ruff (Python), PSScriptAnalyzer (PowerShell), ESLint with `no-unsanitized` (JS).
- **Package managers:** output parsers for apt, dnf, pacman, zypper, softwareupdate, Homebrew and
  winget are tested on recorded fixtures; real end-to-end runs in CI on Ubuntu (apt), a Fedora
  container (dnf), macOS and Windows.
- **Build check:** CI runs `build.py` and fails if `dist/` changed.

### Milestones

Each one ends usable, tested and released as a minor version:

1. **0.2 Foundation:** repo layout, build, both servers start, config block, network allow-list,
   HTTPS, login, idle timeout, Stop button, dashboard with live graphs, version in the UI.
2. **0.3 Files and processes:** file browser, upload/download, editor; process list, end, start.
3. **0.4 Terminal:** PTY (macOS/Linux) and ConPTY (Windows) with xterm.js.
4. **0.5 Services and logs.**
5. **0.6 Updates and power.**
6. **0.7 Users and groups** (brought forward and built on macOS and Linux right after 0.2; the
   Windows half follows with the Windows server).
7. **1.0:** polish, accessibility and responsive review, threat model review, README screenshots.

## Left to the builder

- The exact API shapes in `docs/api.md`, and the WebSocket message format.
- How the UI bundle is embedded (e.g. base64 or a raw string literal per file) and served.
- Exact parsing of each package manager's and log tool's output.
- How the contract suite injects a test config (e.g. rewriting the config block in a temp copy).
- Back-off numbers, poll intervals and graph history length, within the spirit above.

## Calls made without the user (check these)

- Default port 8443, HTTPS on by default, and refusing to start rather than falling back to HTTP.
- Windows networking core written in C# compiled at run time with `Add-Type`, PowerShell for system
  actions.
- `FILE_ROOT` defaults to the whole disk (`/` on macOS and Linux, `%SystemDrive%\` on Windows, on
  the owner's decision 2026-12-20; see SECURITY.md) and confines the file browser (the terminal is not
  confined).
- `FEATURES` toggles in the config, all on by default.
- `dist/` committed to the repo, and the two files attached to each GitHub Release.
- All four Linux package managers supported; apt and dnf tested end to end, pacman and zypper on fixtures.
- Services: start/stop/restart only. Logs: read-only. Editor: UTF-8 text up to 1 MB.
- Python ≥ 3.9, Windows 10 1809+ / Server 2019+.
- Temporary Windows firewall rule when run as admin; guidance otherwise.
- Documented `-ExecutionPolicy Bypass` start line, no code signing; an early Defender check in 0.2.
- Idle timeout counts user actions and terminal input, not background streams; 2-minute warning.
