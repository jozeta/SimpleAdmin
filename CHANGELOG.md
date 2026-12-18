# Changelog

All notable changes to SimpleAdmin are listed here, newest first.

## Unreleased

- Windows server: `simpleadmin.ps1` now runs. Its network core is C# compiled at start with `Add-Type` (no install, no admin rights, no `netsh`): HTTPS through `SslStream` (TLS 1.2, and 1.3 on Windows 11 / Server 2022), the same routes, login back-off, Host and Origin checks, connection limits, stats WebSocket and idle timeout as the macOS/Linux server, and the API contract suite passes against it on Windows PowerShell 5.1 and PowerShell 7. The dashboard reads CPU, memory and disks from WMI, and GPU usage from the GPU Engine performance counters. The users routes answer `501 not_supported` until the Windows users backend is built.
- Windows certificate: self-signed (ECDSA P-256, 825 days) in the current user's certificate store, reused while it is valid and covers this computer's names; a replaced or expired SimpleAdmin certificate is removed.
- Windows firewall: started as administrator, SimpleAdmin adds a temporary inbound rule for its port (private networks only, `SimpleAdmin (temporary)`) and removes it on stop; otherwise it prints how to let other devices in.
- Windows: a password with characters such as `å` works even when Notepad saved the file as UTF-8 without a byte order mark, and Windows PowerShell started from inside PowerShell 7 still finds its certificate store.
- Windows: Defender with real-time protection doesn't flag the script (checked with a downloaded, unblocked copy on Windows 11).
- The repository keeps LF line endings (`.gitattributes`), so a Windows checkout builds the same `dist/` files.

## 0.2.0 (2026-12-18)

- Users section in the web app: the accounts as a table (cards on phones) with search and a "Show system accounts" switch; a drawer per user for groups (the primary group is fixed), reset password, lock or unlock (with "Also end their open sessions now") and delete (type the name, keep or delete the home folder); a "New user" form with a password show/hide and Generate button. Without administrator rights a banner explains and every change is greyed with a lock and says why when used. The phone bottom bar now scrolls inside itself, because nine sections need more than 375 px.
- Users and groups API (macOS and Linux): `GET /api/users` lists users and groups; `POST /api/users` and `/api/users/<name>/{groups,password,lock,delete}` change them. Changes need root (`403 not_elevated`), passwords need HTTPS unless from this machine, and `FEATURES["users"]` turns it all off.
- Users safeguards: you can't lock or delete the account SimpleAdmin runs as (or the `sudo` user), nor lock, delete or demote the last enabled administrator; on a Mac, password resets are refused for users with a secure token (FileVault). Passwords set here are 1 to 256 characters with no control characters and at most 512 bytes (SimpleAdmin's own login password keeps no rules). Accounts with names outside `^[a-z_][a-z0-9_-]{0,31}$` are listed read-only, and a user's primary group is fixed. Every change prints one console line such as `User alice created (from 192.168.1.20)`.
- Users on Linux: locked now means the account has expired (read as root in one `getent shadow`), which is what Lock sets. SSH-key-only accounts (password `!` or `*`, such as `ubuntu` on cloud servers) are no longer shown as locked and count as enabled administrators, so the last real administrator can't be removed.
- Users: a delete without `keep_home` keeps the home folder; a failed listing answers with its own error (such as `502 system_refused`) instead of a generic 500; the current-user refusal names the account SimpleAdmin runs as. On a Mac, a create counts as done when the account exists afterwards, and a password reset that exits 0 fails on any failure line except sysadminctl's known-benign keychain and grace-period notices. On Linux, joining `docker`, `lxd`, `disk`, `shadow`, `libvirt` or `root` asks for the same "full control" confirmation as an administrator group, and the new-user form no longer offers other users' personal groups.
- Users on Linux: Lock now only expires the account (`usermod -e 1`) and never touches the password, so an administrator's own `passwd -l` survives a lock and unlock. The expiry the account had before is kept in `STATE_DIR/account-locks.json` (mode 0600) and given back on unlock (an end date that passed meanwhile is cleared, with a warning). Lock refuses when the current expiry can't be read, and leaves an already-expired account as it is. An expiry of `-1` (never) no longer reads as locked.
- Users: a lock whose open sessions couldn't be ended now reports the lock as done, with a warning (`200 {warning}`), instead of as a failure; the list reloads after every change, failed ones too. Full names can't start with `-`. A failed create removes the account it left half made (never one that was there before) and removes its home folder only when that create made it: a folder that was there before (such as one kept from an earlier delete) stays. A UID with no passwd entry (common in containers) no longer breaks the users list.
- Live test for the users backend (`tests/live/test_users_live.py`): skipped unless run as root with `SA_USERS_LIVE=1`; creates and removes one `sa-test-*` user and group. The Windows users backend waits for the Windows server (waiver in `.claude-standards`).
- Design for version 1.0 agreed: see docs/superpowers/specs/2026-12-17-simpleadmin-design.md.
- Build pipeline: `build.py` assembles `dist/simpleadmin.py` and `dist/simpleadmin.ps1` from `src/` and the vendored Låda Glass 2.5.0; `--check` for CI.
- Web app: login screen, sidebar (bottom bar on phones) with every section, and a live dashboard with CPU, memory and disk tiles and 5-minute graphs, a system card, an idle countdown with "Keep running", and a "Stop SimpleAdmin" button. Dark and light themes follow the system.
- Turning the dashboard off in `FEATURES` now works: the app opens on the first section left (or says that every section is off) and the server refuses `/api/stats` and `/ws/stats` with `403 feature_off`.
- `PORT` must be between 1 and 65535 (0 used to pick a random port the console didn't show).
- Dashboard: the Disks graph is replaced by a GPU graph (busiest GPU, % busy over 5 minutes) with an empty state where GPU usage can't be read; the Fullest disk tile stays. The stats frame gains `gpu_pct`.
- The CPU, memory and GPU graphs keep a fixed 0–100 % scale, so a small blip on a quiet machine stays small (Låda Glass 2.6.0).
- Hardening: a request body must arrive within 15 s, an unread request body closes the connection instead of being read as the next request, and a refused request no longer resets the idle timer.

## 0.1.0 (2026-12-17)

- Project created.
