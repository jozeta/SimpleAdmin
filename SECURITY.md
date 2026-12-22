# Security Policy

## Reporting a vulnerability

Please **do not open a public issue** for security problems.

If this project is hosted on GitHub, report it privately through the repository's **Security** tab
→ **Report a vulnerability**. Include what you found, how to reproduce it, and the impact you expect.

This is a personal project maintained in spare time. You can expect an acknowledgement within a
week, and fixes as soon as practical.

## Supported versions

Only the latest version on the `main` branch receives security fixes.

## Threat model

SimpleAdmin is **remote code execution by design**: whoever gets past the login controls the computer
with the rights of the account that started SimpleAdmin (root or Administrator when started that way).
The design limits who can reach the login, protects the session, and keeps each action narrow.

### Assets

- The computer itself: files, processes, a real terminal, services, logs, accounts, updates and
  power, all with the starting account's rights.
- The login password (plain text in the config block of the file, by the owner's choice) and the
  session token (256 random bits, memory only).
- The TLS private key: macOS/Linux keep it in `STATE_DIR` (folder `0700`); Windows keeps it,
  non-exportable, in the current user's certificate store.
- `STATE_DIR/account-locks.json` (Linux): the expiry each locked account had before, `0600`.
- `STATE_DIR/terminal-commands.json` (macOS/Linux): the Terminal's saved commands, `0600`. They
  are pasted into the shell only when someone picks one, never run by SimpleAdmin, and can't
  carry a line break, so a changed file can't press Enter for you.

### Untrusted input

- Every network connection: TCP from any address, the TLS handshake, HTTP request lines, headers and
  bodies, JSON, WebSocket frames, and the `Host` and `Origin` headers.
- Everything the UI shows from the computer: file names and contents, process names and arguments,
  user and group names, log lines, service descriptions, package names and versions. A local user
  can craft most of these (anyone who can write to the system log can write a log line), and a
  package repository the computer uses can choose its package names.
- Output of the system tools SimpleAdmin runs (`ifconfig`, `ip`, `dscl`, `passwd -S`, `journalctl`,
  `log`, `systemctl`, `launchctl`, `apt`, `brew`, `softwareupdate`, WMI, …) and the settings files
  the Security checks read (`/etc/passwd`, `sshd_config`, display manager files), parsed
  defensively and never passed to a shell.
- Not untrusted, but worth knowing: the config block is ordinary code at the top of the file and runs
  when SimpleAdmin starts. Whoever can edit `simpleadmin.py` or `simpleadmin.ps1` can run code as the
  account that starts it, so keep the file writable only by its owner (especially before `sudo`).

### Trust boundaries

1. **Network → server**: the allow-list (`ALLOWED_NETWORKS`) is checked first, before TLS or any
   parsing; refused connections are closed and logged.
2. **Browser → API**: a valid session cookie (`HttpOnly; Secure; SameSite=Strict`), a matching
   `Origin`, the `X-SimpleAdmin: 1` header on every state-changing request, and a `Host` on the
   allow-list (this computer's names and addresses, plus `EXTRA_HOSTS`) against DNS rebinding.
3. **Server → system**: commands run as argument lists, never through an interpolated shell (only the
   terminal is a shell); paths are resolved and confined to `FILE_ROOT`; account names and passwords
   are validated before any tool sees them.
   `FILE_ROOT` defaults to the whole disk: `/` on macOS and Linux, the system drive
   (`%SystemDrive%\`, normally `C:\`) on Windows, on the owner's decision (2026-12-20). Files can
   then reach everything the account running SimpleAdmin can; run as root or administrator, that is
   the whole system, including `/etc`, `C:\Windows` and other users' folders. Set `FILE_ROOT` to a
   smaller folder (`"~"` for the home folder) to narrow it. Only the root's own name (`/`, `C:`)
   is sent to the browser, never a full path.
   Processes: "Start a command" runs a program as SimpleAdmin's account, split into words and run
   without a shell, so `;`, `|` and `$x` in the line are plain text. It is still as powerful as
   the terminal (`sh -c '…'` runs a shell on purpose), so it is off whenever `FEATURES["terminal"]`
   is off, as well as with `FEATURES["processes"]`.
   Ending a process checks its start time just before the signal, so a reused PID is never hit,
   and refuses PID 1, SimpleAdmin itself and its parent.
   Terminal: `WS /ws/terminal` is a real shell as SimpleAdmin's account, the one place where a
   shell interprets what is typed, by design. It sits behind every layer above (session, `Origin`
   at the handshake, `FEATURES["terminal"]`), closes when the session ends, and its shell ends
   with the page. At most 8 are open at once. Output reaches the page only through xterm.js,
   which draws text, never markup; a link in it opens only after a confirmation that shows where
   it really goes.
   Files search walks below one folder through descriptors, never through a link or onto another
   disk, reads only regular text files up to 2 MiB for a content search, and stops at 500 results
   or 20 s; `*` and `?` are matched by a linear two-pointer matcher, never a regular expression,
   so a pattern can't make one name check run for ever.
   Permissions and owner (chmod, chown): changed through a descriptor of the entry, never through
   a link (refused at the top, skipped inside). Owner changes are root only. Running as root, a
   regular file with other names (hard links, `st_nlink > 1`, checked on the descriptor that is
   changed) is refused (`409 hard_link`) or, inside a folder, skipped and counted: a user could
   have linked a system file such as `/etc/shadow` into their own folder. Without root there is no
   such rule, since the kernel only lets an account change its own files. A copy made as root
   leaves such files out the same way (`409 hard_link` at the top). Every change needs its
   folder's real path: a path through a link, or a folder a local user swaps for a link meanwhile,
   is refused (`409 through_link`): the folder is opened from the root one part at a time without
   following a link. The editor never saves
   through a link (`400 is_link`), and a link is shown as one, with where it points. A file being
   replaced is rewritten through a temp file created `0600` that gets the old file's owner and mode
   before any content, and a download or editor read opens the file relative to its checked
   folder (Linux: `O_PATH` first), so a device swapped in is never opened.
   Services: start, stop and restart take a unit or job id that must be in the current listing
   before any tool runs.
   Logs: searches are read-only; a regular expression that could run for ever (a repeat inside a
   repeat) is refused, every search stops after 20 s, and lines from people who aren't logged in
   are kept apart in SimpleAdmin's own record so they can't push the real events out.
   Security: the checks only read; a file or tool that can't be read gives "Can't tell", never
   "OK".
   Updates: an install takes ids from the last check's listing of one tool (none starting with
   `-`), as one job at a time, with no input and in its own session, so it keeps going if the page
   or SimpleAdmin goes away (stopping `apt` halfway can break the system). Homebrew is never run
   as root, nor when another account or group could change the program, any folder or link on
   the way to it, or the Homebrew code and settings it reads (`Library/Homebrew/brew.sh` and its
   folders, `Library/Taps`, `etc/homebrew/brew.env`): that would run their code. Root,
   administrators and, on Linux, the user's private group may; that group only when accounts
   are local: `/etc/nsswitch.conf` names only `files` or `files systemd` for passwd and group
   (and initgroups when set), one line each (with systemd, the full account lists, userdb
   included, must agree too); every line of `/etc/passwd` and `/etc/group` can be read (no NIS
   `+`/`-` lines, numbers ASCII digits up to 4294967294); the group is the user's primary group
   there, with exactly one `/etc/group` line, named after them, no other member, nobody else's
   primary group; and the system's own lookup agrees. Directory (LDAP, sssd, NIS) accounts, a
   missing file or any error get the strict rule. Links are followed one at a time and each is
   checked; this is checked again right before an install. Nothing is
   accepted on the owner's behalf (licences, passwords). Restart, shut down and Stop wait for an
   install, and an install waits for a restart or shutdown that has been asked for.
   Power: restart and shut down run a second after the answer, as root only, behind a confirmation
   that names the computer.
   Hardware: read-only. `smartctl` (disk health) runs only when SimpleAdmin runs as root, as an
   argument list with a 10 s timeout, and only a copy found in fixed system folders (never `PATH`)
   whose real path is a regular file owned by root that group and others can't change, in folders
   up to `/` that are all the same (a sticky world-writable folder like `/tmp` doesn't count).
   Homebrew's copy belongs to a normal account, so it is never run as root: whoever could replace
   it would get root. The disk name passed to it comes from `/sys/block` or `diskutil`, checked
   against a strict pattern.
4. **Server → browser**: a strict CSP with Trusted Types and no inline script; the UI renders every
   value from the computer with `textContent`.

### Top risks

1. **A weak or empty password** on a reachable machine. Anyone who can reach the login owns the
   computer. Mitigations: the network allow-list, per-address and global login back-off (an address
   that keeps guessing gets about 9 guesses in its first 15 minutes, then about 1 per 15 minutes;
   past 60 failures in 15 minutes addresses with fewer than 2 failures share one try every 20 s, and
   past 120 every address does (those past 2 failures from a second allowance of their own, so they
   can't take the tries of addresses without 2 failures in the last 15 minutes, such as the owner
   after a typo), so no 15 minutes hold more than 217 failed attempts however many addresses are
   used, apart from up to 2 after each sign-in; a recent sign-in, within the hour, survives one
   typo; during a sustained flood an owner without a recent sign-in competes with the attacker's
   addresses without 2 failures in the last 15 minutes for the shared tries and may be shut out
   while it lasts, and restarting SimpleAdmin, which keeps this state in memory only, clears it; on
   a shared IPv6 /64 or NAT address the owner's sign-in also resets the address's own count (its
   earlier failures still count toward the global limits; the sign-in itself uses no shared try) and
   lets up to 2 failures from it skip the global rules, which a neighbour behind it can use), no
   start with an empty password unless `ALLOW_EMPTY_PASSWORD` is set (and then a start-up warning
   and a Security check), and the dashboard's reachability lines.
2. **Exposure beyond the LAN.** An allow-list that admits public addresses, a router port forward, a
   tunnel (cloudflared, ngrok) or a reverse proxy. The dashboard warns about direct exposure it can
   see; tunnels, reverse proxies and port forwards that rewrite the client address are invisible to
   it, so "Blocked by your settings" doesn't rule them out. On Windows, a firewall prompt answered
   with Allow can open the port for `powershell.exe` permanently.
3. **Session theft.** Browsers send cookies by host name, not by port, so the session cookie also
   goes to any other HTTPS service on the same host name or address. A malicious or compromised
   service on another port of the same machine could read it. Don't run untrusted web services on the
   machine SimpleAdmin manages, or use a host name only SimpleAdmin uses (`EXTRA_HOSTS`). The idle
   timeout and a restart end every session.
4. **Cross-site and rebinding attacks** from a page the admin visits: blocked by `SameSite=Strict`,
   the `Origin` and `X-SimpleAdmin` checks, and the `Host` allow-list. `EXTRA_HOSTS` must list only
   names the owner controls.
5. **Injection through data shown or passed on**: hostile file, process or user names rendered as
   text, never HTML; arguments passed as lists, never through a shell; account names and passwords
   checked (no control characters, no leading `-`).
6. **The self-signed certificate.** The first visit needs the browser warning accepted; check the
   fingerprint printed in the console. A certificate that changed without a reason (new names,
   addresses or `EXTRA_HOSTS`) deserves a second look.
7. **What an update brings.** Installing updates as root runs the packages' own install scripts
   from the repositories the computer is set up with, exactly as running the tool by hand would.
   SimpleAdmin adds no trust and checks nothing beyond what the tool checks (signatures and so
   on). A repository you don't trust shouldn't be configured, with or without SimpleAdmin.
8. **An install that hangs.** There is no cancel and no time limit. While it runs, Restart, Shut
   down and Stop SimpleAdmin wait; the idle timeout waits for 4 hours at most, so a hung tool
   can't keep SimpleAdmin reachable for ever. Ctrl+C at the console stops SimpleAdmin at any time,
   and the install goes on without it.
9. **A tampered download.** SimpleAdmin runs as whoever starts it, often root, so a changed copy
   of the file owns the computer. `dist/SHA256SUMS` (also attached to each release) holds the
   SHA-256 checksum of both files; check a downloaded copy against it before editing its
   settings (README, "Verify your download"). A checksum from the same place as the file only
   catches damage and a swapped mirror, not a compromised repository.
