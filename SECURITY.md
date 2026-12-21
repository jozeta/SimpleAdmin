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

- The computer itself: files, processes, services, accounts, updates and power, and later a real
  terminal, all with the starting account's rights.
- The login password (plain text in the config block of the file, by the owner's choice) and the
  session token (256 random bits, memory only).
- The TLS private key: macOS/Linux keep it in `STATE_DIR` (folder `0700`); Windows keeps it,
  non-exportable, in the current user's certificate store.
- `STATE_DIR/account-locks.json` (Linux): the expiry each locked account had before, `0600`.

### Untrusted input

- Every network connection: TCP from any address, the TLS handshake, HTTP request lines, headers and
  bodies, JSON, WebSocket frames, and the `Host` and `Origin` headers.
- Everything the UI shows from the computer: file names and contents, process names and arguments,
  user and group names, log lines, service descriptions. A local user can craft any of these.
- Output of the system tools SimpleAdmin runs (`ifconfig`, `ip`, `dscl`, `passwd -S`, WMI, …), parsed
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
   which draws text, never markup.
4. **Server → browser**: a strict CSP with Trusted Types and no inline script; the UI renders every
   value from the computer with `textContent`.

### Top risks

1. **A weak or empty password** on a reachable machine. Anyone who can reach the login owns the
   computer. Mitigations: the network allow-list, per-address and global login back-off, a start-up
   warning for an empty password, and the dashboard's reachability lines.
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
