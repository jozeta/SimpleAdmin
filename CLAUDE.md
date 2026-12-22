# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

SimpleAdmin is a web admin interface for one computer or server, shipped as **one self-contained
file per platform** that the user copies to the machine and runs on demand:

- `dist/simpleadmin.py`: macOS and Linux, Python ≥ 3.9, **standard library only**
- `dist/simpleadmin.ps1`: Windows, built-in Windows PowerShell 5.1 (also runs in PowerShell 7), **no modules**

It serves a web UI to other devices on the local network: dashboard (CPU/RAM/GPU graphs, fullest disk), files
and a text editor, processes, a real terminal, services, logs, updates (view and apply only) and
power. The full design, with goals, non-goals and every decision, is in
`docs/superpowers/specs/2026-12-17-simpleadmin-design.md`. Read it before changing behaviour.

Status: on the Python server (macOS and Linux), the dashboard (0.2), Files with the editor and
Processes (0.3), the Terminal (0.4), Services and Logs step 1 (search) (0.5) are built, and Users
and Security ahead of schedule (0.7), and Logs steps 2 (overview, ready-made searches, files in /var/log) and 3
(follow over `WS /ws/logs`, the search in the page address), per
`docs/superpowers/specs/2026-12-21-logs-design.md`, and 0.6 (Power, and Updates: listing and
installing, per `docs/superpowers/specs/2026-12-21-updates-and-power-design.md`). 1.0 polish (steady tests, threat model, screenshots of every section, a responsive and an
accessibility review) is done on the Python server; tagging 1.0 waits for the Windows server. The Windows server (C# core in `src/cs`, PowerShell host in `src/ps`) is merged
as a preview (0.9.0): it runs sign-in, the dashboard, Files with the editor, Processes, the Terminal, Services, Logs, Updates, Power, Users, the Security checks and the hardware card: every section. Milestones: 0.2 foundation and
dashboard → 0.3 files and processes → 0.4 terminal → 0.5 services and logs → 0.6 updates and power →
1.0 polish.

## Commands

```sh
python3 build.py                     # embed src/ui + vendor + VERSION into dist/ (--check for CI)
python3 dist/simpleadmin.py          # run the macOS/Linux build
```

```powershell
powershell -ExecutionPolicy Bypass -File .\dist\simpleadmin.ps1   # run the Windows build
```

Tests:

```sh
python3 -m unittest discover -s tests -t .           # unit tests (build, Python backend parts)
SA_SERVER=py python3 -m unittest tests.contract.test_api   # API contract suite against dist/simpleadmin.py
sudo SA_USERS_LIVE=1 python3 -m unittest tests.live.test_users_live   # creates a real sa-test-* user; needs root, skips otherwise; never run by Claude
npx playwright test                                  # UI tests (dev dependency only)
npx eslint src/ui                                    # ESLint with no-unsanitized
.venv/bin/ruff check .                               # Python lint
```

```powershell
$env:SA_USERS_LIVE='1'; Invoke-Pester tests/live/Users.Live.Tests.ps1     # the same on Windows, as administrator; never run by Claude
Invoke-Pester tests/ps -Output Detailed                                   # Pester 5; run in a new process (compiled types stay loaded)
Invoke-ScriptAnalyzer -Recurse -Path src/ps -Settings PSScriptAnalyzerSettings.psd1
$env:SA_SERVER='ps'; python -m unittest tests.contract.test_api          # contract suite on Windows ($env:SA_PWSH='1' for pwsh)
```

- Run Pester under both `powershell` (5.1, C# 5 compiler) and `pwsh`.

- CI (`.github/workflows/ci.yml`): lint, `build.py --check` and unit tests on Ubuntu and macOS with
  Python 3.9 and 3.13; the contract suite (`SA_SERVER=py`) on Ubuntu and macOS; ESLint and Playwright
  on Ubuntu. `security.yml`: Semgrep, gitleaks, npm audit, dependency review.
  Windows: Pester 5, PSScriptAnalyzer and the contract suite against `dist/simpleadmin.ps1`, in
  Windows PowerShell 5.1 and PowerShell 7.
- GitHub's Windows machines run as administrator: a test that relies on being refused (power, users)
  must skip when `ELEVATED` (`tests/contract/test_api.py`), or it does the thing for real.
- `python3 build.py --check` fails if `dist/` is out of date.

## Layout

```
src/ui/            the one web app (index.html, JS modules, CSS, icons), plain JS, no framework
src/templates/     head.py / head.ps1: shebang, param block and the config block
src/py/NN-*.py     macOS/Linux backend, in numbered parts joined in order by build.py
                   (45-accounts, 46-accounts-linux, 47-accounts-macos: users and groups;
                   48-checks: the Security section's read-only checks; 49-hardware: temperatures
                   and fans for the stats (10 s cache) and /api/hardware (60 s cache; smartctl
                   only as root and only a root-owned copy in root-owned system folders); 52-files: Files and the
                   editor, every change through a checked folder descriptor (also search,
                   chmod and chown: never through a link; as root never a hard-linked file); 54-processes: the
                   process list, ending and starting, never through a shell; 55-updates:
                   the waiting updates per package tool, checked in the background only when
                   asked (POST /api/updates/check), and installed as one job at a time whose
                   output goes to an unlinked file, so it survives the page and SimpleAdmin;
                   56-terminal: the
                   shell in a pseudo-terminal for WS /ws/terminal, and the saved commands
                   (STATE_DIR/terminal-commands.json, whole-list replace with a version); 57-power: restart and shut
                   down, run a second after the answer; 58-services: systemd units
                   and launchd jobs, ids checked against the listing before any tool runs;
                   58b-scheduled: Services' Scheduled view, read-only: systemd timers, cron and
                   launchd jobs with a schedule, cron in plain words for the simple cases;
                   59-logs: journald, the macOS unified log, syslog files and SimpleAdmin's own
                   record, searched newest first with a 20 s cap, and counted for the overview)
src/ps/NN-*.ps1    Windows backend: settings, start-up and what is best read in PowerShell
                   (40-stats, 50-services, 55-updates (runs in a hidden Windows PowerShell of its
                   own), 57-apps, 60-security, 65-hardware); each file lists the functions its
                   pooled runspaces need
src/cs/NN-*.cs     Windows core, compiled at start via Add-Type: 10-27 network, TLS, sessions and log;
                   28 processes; 29 power; 30 HTTP and routes; 31 terminal (ConPTY); 33-35 files;
                   36-38 logs; 39 updates; 41 security; 42 hardware and temperatures; 43-44 users
vendor/            lada-glass/2.6.0/, xterm-6.0.0/ (patched for the CSP: see its PATCHES.md)
                   (self-hosted, never a CDN)
build.py           stdlib-only build that writes dist/ (with dist/SHA256SUMS)
dist/              the two shipped files, committed, regenerated by build.py, never edited by hand
docs/api.md        the API contract both backends implement
tests/
```

## Rules specific to this project

- **Never edit `dist/` by hand.** Change `src/` and run `build.py`. Commit the rebuilt `dist/` in
  the same commit.
- **No runtime dependencies, ever.** Nothing outside the Python standard library, and nothing
  beyond what ships with Windows PowerShell 5.1 (Add-Type with C# is fine). Dev and test tools
  (Pester, Playwright, ruff, ESLint) are fine because users never need them.
- **Both backends implement the same API** (`docs/api.md`). A change to one needs the same change to
  the other, and the contract suite must pass for both.
- **Config block** at the top of each dist file: `PASSWORD` (plain text, no strength rules, on the
  user's decision; empty refuses to start), `ALLOW_EMPTY_PASSWORD` False (True = start with an
  empty password, with the warning; optional, decided 2026-12-22), `PORT` 8443, `BIND`, `HTTPS` true, `FILE_ROOT` `/` (Windows `%SystemDrive%\`), `IDLE_TIMEOUT_MINUTES` 30,
  `ALLOWED_NETWORKS` private, `SHELL`, `FEATURES`, `EXTRA_HOSTS` empty,
  `STATE_DIR`, `SESSION_TIMEOUT_MINUTES` 30, `READ_ONLY` False,
  `DASHBOARD_REFRESH_SECONDS` 2, `PROCESSES_REFRESH_SECONDS` 3, `MAX_TERMINALS` 8, `LOG_FILE` empty
  (the last six are optional: older config files without them get the defaults). `READ_ONLY` is enforced by an allow-list of POST routes in
  `_route` (`READ_ONLY_POSTS`): a new POST route is refused in read-only mode unless added there.
  The block is grouped under `# ---- Signing in ----` style headings. Keep it in sync with the
  README's Configuration table.
- **Security model** (this is remote code execution by design; keep every layer):
  - allow-list of private networks, checked first
  - self-signed HTTPS that refuses to start rather than fall back to HTTP
  - constant-time password check with a per-IP back-off
  - in-memory session cookie (`HttpOnly; Secure; SameSite=Strict`), plus `Origin` and an
    `X-SimpleAdmin` header on state-changing requests
  - strict CSP with Trusted Types and no inline scripts
  - paths resolved and confined to `FILE_ROOT`
  - commands run as argument lists, never through an interpolated shell (only the terminal is a shell)
  - a confirmation step before destructive actions
- **Privileges:** run as whoever starts it. Admin-only actions show a clear "run as administrator /
  root" message, never a silent failure.
- **Idle timeout:** user actions and terminal input count as activity; background streams (stats,
  log follow) don't. Show a 2-minute countdown with "Keep running".
- **UI:** admin-only actions use the shared rule in `src/ui/js/rights.js` (greyed with a lock via `aria-disabled`, a click explains; the server still answers 403). Låda Glass family look (`vendor/lada-glass/`), dark and light themes, responsive from 375 px,
  `prefers-reduced-motion` respected, and empty/loading/error/success states on every screen. Render
  untrusted data with `textContent` only.

## Working agreements

- This repo follows the app standards in `~/Desktop/code/tools/standards/STANDARDS.md` (rule IDs,
  severities). `claude-check --repo .` checks it; decisions and reasoned waivers go in `.claude-standards`
  (`pwa=no` is recorded there).
- Plan before building: agree on goals, scope and tech choices first, then implement in small,
  tested steps (failing test first).
- Never commit secrets. `.env` files are gitignored; commit only `.env.example` with placeholders.
  The generated TLS certificate lives in `STATE_DIR`, never in the repo.
- Untrusted data (network, files, URLs, storage, user input) is rendered with `textContent` or a
  sanitizer, never `innerHTML`; no `eval`; no third-party requests (self-host libraries in `vendor/`).
- Keep CI (`.github/workflows/ci.yml`) green; record user-visible changes under "Unreleased" in
  `CHANGELOG.md`.
- The version lives in `VERSION` (0.9.0) and is embedded into both dist files by `build.py`. The UI
  footer/About shows it. Bump it on every push that changes the app (patch: fixes, minor: features
  and milestones, major: breaking changes), and in the same commit move "Unreleased" under the new
  version and update the README's version and "What's new".
- The README stays detailed: what it is, installation, configuration and settings, how-tos, and
  screenshots in a grid with a caption under each.
- The repo will be public on GitHub (MIT). There is no remote yet. Don't push or create repos unless asked.
