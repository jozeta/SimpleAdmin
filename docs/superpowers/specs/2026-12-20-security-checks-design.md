# Security checks section (short design)

Written 2026-12-20 while the owner was away, on their instruction to carry on without questions.
Every decision below marked **(my call)** is unreviewed: check those first.

## Why

Option 10 from the 2026-12-18 list: "a security-checks page, status only". SimpleAdmin already
shows whether *it* is reachable; the owner also wants to see at a glance whether the computer's own
basic protections are on, without opening System Settings, a terminal or several tools.

## Goals

- One **Security** section listing a handful of checks, each with a state (**On**, **Needs
  attention**, **Can't tell**), one line saying what was found, and one line saying how to change it.
- Read-only. Nothing is changed from this page (status only, as asked).
- Works as a standard user; checks that need root say "Can't tell" and why, never fail silently.

## Non-goals

- Fixing anything, toggling settings, or a score. **(my call: no score; a number invites false
  comfort and hides which check matters)**
- Compliance frameworks (CIS, etc.), vulnerability scanning, antivirus scanning.
- Windows checks in this round: the Windows server isn't on main. Its checks (Defender, firewall
  profiles, BitLocker, Windows Update, UAC, SMBv1) follow in the next Windows round with the same API.

## Checks (my call on the list: a few that matter on a home Mac or Linux box, readable without root
## where possible)

SimpleAdmin itself (both platforms), from settings and what the server already knows:
- **HTTPS** on.
- **Password** set (an empty password is allowed, by the owner's decision, but flagged).
- **Who can connect**: `ALLOWED_NETWORKS` only private networks, and the dashboard's reachability
  result (exposed → attention).

macOS:
- **Firewall** on — `/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate`.
- **FileVault** on — `fdesetup status`.
- **Gatekeeper** on — `spctl --status`.
- **System Integrity Protection** on — `csrutil status`.
- **Automatic updates** — `defaults read /Library/Preferences/com.apple.SoftwareUpdate`:
  `AutomaticDownload`, `CriticalUpdateInstall` (security responses), `AutomaticallyInstallMacOSUpdates`.

Linux (each probe tolerant of the tool missing; missing → "Can't tell"):
- **Firewall** — `ufw status` / `firewall-cmd --state` / `nft list ruleset` (root usually needed →
  "Can't tell: run as root to check").
- **Disk encryption** — `lsblk -rno TYPE,MOUNTPOINT`: a `crypt` device under `/` → on.
- **Automatic security updates** — Debian/Ubuntu `/etc/apt/apt.conf.d/20auto-upgrades`
  (`Unattended-Upgrade "1"`); Fedora/RHEL `dnf-automatic.timer` or `dnf5-automatic.timer` enabled
  (`systemctl is-enabled`).
- **SSH password login** — only if sshd is installed: `sshd -T` needs root, so read
  `/etc/ssh/sshd_config` and `sshd_config.d/*.conf` for `PasswordAuthentication` / `PermitRootLogin`
  (first value wins, as sshd does). **(my call: report it, since SimpleAdmin's users are often on a
  home server reachable by SSH)**
- **Mandatory access control** — AppArmor (`/sys/module/apparmor/parameters/enabled`) or SELinux
  (`/sys/fs/selinux/enforce`).

## API

`GET /api/security` → `{"checks": [{"id", "title", "state": "ok"|"attention"|"unknown",
"detail", "how"}]}`; behind the `FEATURES` switch `"security"` (default True; a config without the
key counts as on, like every other feature). Checks run on request with a short per-tool timeout
(3 s) and the whole answer is reused for 10 s **(my call; 30 s at first, shortened so "Check again" feels live)**, so opening the page repeatedly doesn't
spawn tools each time. Commands as argument lists, never a shell; tool output is parsed, never echoed
raw into `detail` beyond a short, printable excerpt.

## UI

New sidebar section **Security** (icon `shield`, between Users and Updates). A list of cards, the
ones needing attention first **(my call)**, each with a status icon + word (never colour alone),
the detail line and the how-to line; a **Check again** button; loading, empty, error states with
`.lg-state`. All text with `textContent`.

## Approaches

- Status list, computed on request (chosen): simple, always current, nothing kept on disk.
- Background checks pushed over the stats WebSocket: live, but more moving parts for data that
  changes rarely.
- A dashboard card instead of a section: less room for how-to lines; the owner asked for a page.

## Left to the builder

Exact wording of each detail/how line, the order of checks, parsing details.
