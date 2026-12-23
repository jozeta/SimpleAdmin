# SimpleAdmin

A web admin interface for one computer or server, in **one file you copy to the machine and run**.
Start it when you need it, open the address it prints from a phone, tablet or laptop on the same
local network, and stop it when you're done. It needs no installation, packages or service.

- **macOS and Linux:** `simpleadmin.py` (Python 3.9 or newer, standard library only)
- **Windows:** `simpleadmin.ps1` (the built-in Windows PowerShell 5.1, or PowerShell 7)

**Version:** 1.0.1 · **Status:** every section works on **macOS, Linux and Windows**. The [roadmap](#roadmap) shows what
exists so far.

## What's new

### 1.0.1: security fixes

Fixes from a full security review of the Windows server, and of the same weaknesses on macOS and
Linux. Upgrading is recommended. The main ones:

- A device on your network that never signs in can no longer keep you out by holding every
  connection open: without a session, a connection gets one answer and is closed.
- SimpleAdmin also holds the IPv6 side of its port, so another user on the computer can't answer
  `https://localhost:8443` with a fake login page.
- The editor saves only over the very file it opened, folder listings are bounded (and say so),
  and Logs' overview can't be made to use huge amounts of memory.
- Lock with End sessions keeps ending the user's programs until none is left, and stops what
  could start them again first.
- Windows: `STATE_DIR` must be a folder only you and administrators can change, Files checks on
  every request that `FILE_ROOT` is still the same folder (it can't be a link, a `subst` or a
  mapped drive), a file another program holds never makes Files wait, and the temporary
  firewall rule lets in only SimpleAdmin and the networks `ALLOWED_NETWORKS` admits.

Every change is in [CHANGELOG.md](CHANGELOG.md).

### 1.0.0: Windows, released

The first release with both files: `simpleadmin.py` for macOS and Linux and `simpleadmin.ps1` for
Windows, each with its checksum in `SHA256SUMS`. Changes since 0.9.0, all on Windows:

- `LOG_FILE` is opened once at start and refused when a junction or link anywhere in its path leads
  elsewhere, so a local user can't redirect an administrator's log. A log file made as
  administrator belongs to you, so later runs without administrator rights keep writing to it.
- Files and Processes understand a folder named by its short (8.3) name, such as
  `C:\Users\RUNNER~1`, inside `FILE_ROOT`.
- At start it says when a network is a domain network (an office PC), where its temporary firewall
  rule doesn't apply, as it already did for networks set to Public.

### 0.9.0: the Windows server

`dist/simpleadmin.ps1` now has every section on Windows, in the built-in Windows PowerShell 5.1
(or PowerShell 7), with nothing to install: the dashboard with hardware and temperatures, Files and
the editor, Processes, a PowerShell terminal, Services and Task Scheduler, the Event Log, Users,
the Security checks, Windows Update and winget, and Power. It has the same sign-in rules as
macOS and Linux: a password is required, the login back-off, at most 24 connections per address,
and sessions that time out.

### 0.8.0: the first release for macOS and Linux

Everything in [Features](#features) works on macOS and Linux: the live dashboard with hardware and
temperatures, files and the editor, processes with their tree, details and ports, a real
terminal with saved commands, services and scheduled tasks, logs with an overview and live
follow, users and groups, security checks, updates, power, sessions and a read-only mode.

Changes since 0.7.3, from a full security review before this release:

- **Set a password first.** SimpleAdmin no longer starts with an empty `PASSWORD`; it stops with a
  message. The new setting `ALLOW_EMPTY_PASSWORD` (default `False`) brings back the old behaviour.
- **Files:** a change never goes through a link, even one a local user swaps in after you opened
  the folder; links are shown as links; saving writes through a private temp file; running as
  root, a copy leaves out hard-linked files.
- **Copy and paste:** text pasted into the Terminal has control characters removed, so it can't
  run a command before you press Enter; Processes, Logs, Services and Files show and copy control
  characters written out (`\x1b`).
- **Sign-in and connections:** at most 24 connections from one address (12 before sign-in, each
  answered once and then closed), and a login back-off that
  caps guesses from many addresses; a recent sign-in survives a typo. During a sustained flood an
  owner without a recent sign-in may have to wait it out, or restart SimpleAdmin to clear it.
- **Updates, Logs, Processes and Users:** Homebrew runs only when no other account can change it;
  Arch's `checkupdates` uses a private folder; huge log entries and command lines are shortened;
  a Unicode line separator in a full name can no longer hide an account.

Every earlier version is in [CHANGELOG.md](CHANGELOG.md).


## Who it's for

SimpleAdmin is for anyone who looks after a machine (a home server, a lab box, a family PC, a
small office server) and sometimes wants to manage it from another device without setting up a full
admin panel such as Cockpit, Webmin or Windows Admin Center. Those tools are installed services and
work on one operating system. SimpleAdmin is one file that runs only while you need it, on macOS and
Linux today and on Windows with the same page once the Windows server is released.

## Features

Everything below works on macOS and Linux. The Windows server has the same sections (PowerShell as
the terminal's shell, Windows services and scheduled tasks) and a list of the installed apps; it is
not released yet.

| Area | What you can do |
|---|---|
| Dashboard | Live CPU, memory and GPU graphs, the fullest disk, plus uptime, hostname, OS and IP addresses, and two lines saying whether SimpleAdmin is reachable from your local network and from the internet. Hardware (processor, memory, machine, disks with type, mounts and health) and, on Linux and Windows, temperatures and fans. GPU usage shows where the system reports it without administrator rights (macOS, AMD and NVIDIA on Linux) |
| Files | Browse, upload (drag and drop), download, new file and folder, rename, cut, copy, paste, move, delete and properties from a right-click menu; search by name or contents; select several to copy, move or delete; change permissions, owner and group; inside `FILE_ROOT` |
| Editor | Open and save text files (UTF-8, up to 1 MB) in the browser, with line numbers, syntax colours, "Line X of N, column C" and a check for changes made elsewhere |
| Processes | Every process with name, PID, user, CPU and memory, sortable and searchable and refreshed every 3 s, as a list or a tree; the ports in use and the program behind each; a process's details (parent, children, working folder, open files, connections); end or force-end a process after a confirmation; start a command |
| Terminal | A real terminal (bash/zsh, or PowerShell on Windows) with colours and full-screen programs, your own font size and cursor, and saved commands to paste |
| Services | Every service with its state; start, stop or restart one; the scheduled tasks (systemd timers, cron and launchd jobs) with their next and last run, read-only |
| Logs | Search the system log (journald, the macOS unified log, syslog or the Windows Event Log) and SimpleAdmin's own record of who did what: text, whole word or regular expression, levels, a time range, source, PID, user and terms to leave out; matches and up to five highlight terms marked; every field of an entry and the minutes around it; an overview timeline with counts by level and the busiest sources; ready-made searches for logins, sudo, account changes, crashes and the firewall; any file in /var/log, rotated `.gz` files too (on Windows any log of the Event Log); export as CSV or JSON |
| Updates | See pending OS and package updates and apply all or some of them |
| Power | Restart or shut down the machine |
| Security | Read-only checks of the firewall, disk encryption, automatic updates and other basic protections, and of SimpleAdmin's own settings, each with what to change |
| Users | List users and groups; create, reset a password, lock or unlock, change groups, delete (needs root, or administrator on Windows) |

The UI is built on the Låda Glass design system. It has dark and light themes, works on phones,
tablets and desktops, and respects reduced-motion settings.

## Installation

There is nothing to install. Download `simpleadmin.py` (macOS and Linux) or `simpleadmin.ps1`
(Windows), and `SHA256SUMS` to check it, from the
latest [release](https://github.com/jozeta/SimpleAdmin/releases), or take it from `dist/` in this
repository, and copy it to the machine.

On a fresh Mac,
the first run of `python3` asks to install Apple's Command Line Tools; that is the only exception
to "nothing to install".

### Verify your download

`SHA256SUMS` (attached to each release, and in `dist/`) holds the SHA-256 checksum of the files. Check your copy **before** you edit
its settings: setting the password changes the file, so an edited copy never matches.

macOS / Linux, with `SHA256SUMS` in the same folder:

```sh
shasum -a 256 -c SHA256SUMS --ignore-missing   # simpleadmin.py: OK
```

(`sha256sum -c SHA256SUMS --ignore-missing` does the same on Linux.)

Windows, in PowerShell:

```powershell
(Get-FileHash .\simpleadmin.ps1 -Algorithm SHA256).Hash.ToLower()
Select-String simpleadmin.ps1 .\SHA256SUMS   # the two hashes must be the same
```

SimpleAdmin prints no checksum when it starts: by then its settings have been edited, so it
would never match.

### Supported systems

- Linux with Python 3.9+: current Debian, Ubuntu 22.04+, Fedora, RHEL/Rocky 9, Arch, openSUSE
- macOS with the Command Line Tools (Python 3.9+)
- Windows: Windows 10 1809+ / Windows Server 2019+, with Windows PowerShell
  5.1 or PowerShell 7

## Running it

First set `PASSWORD` in the settings at the top of the file (see [Configuration](#configuration)):
SimpleAdmin won't start with an empty password unless you set `ALLOW_EMPTY_PASSWORD`.

macOS / Linux:

```sh
python3 simpleadmin.py          # or: sudo python3 simpleadmin.py, for admin features
```

Windows (in PowerShell; "Run as administrator" for admin features):

```powershell
Unblock-File .\simpleadmin.ps1   # once, for a downloaded copy
powershell -ExecutionPolicy Bypass -File .\simpleadmin.ps1
```

It prints the address to open (for example `https://192.168.1.20:8443`) and the certificate
fingerprint. Stop it with Ctrl+C, with the Stop button in the UI, or let the idle timeout stop it.

## Configuration

All settings are at the top of the file, in a clearly marked block grouped into signing in,
network, sections in the menu, refresh, files and terminal, and advanced. Edit them in any text
editor and start SimpleAdmin again. A setting with a wrong value stops it at start with a message
that names the setting.

| Setting | Default | What it does |
|---|---|---|
| `PASSWORD` | `""` (empty) | The login password, in plain text. You choose it; there are no rules. Set one: with an empty password SimpleAdmin stops at start with a message, unless `ALLOW_EMPTY_PASSWORD` is on. |
| `ALLOW_EMPTY_PASSWORD` | `False` | `True` = start even when `PASSWORD` is empty. Then anyone on the allowed networks can log in without a password; a warning is printed at start and the Security section flags it. Leave it `False` |
| `SESSION_TIMEOUT_MINUTES` | `30` | Log a browser out after this long without activity; it must log in again. Activity is anything you do that reaches SimpleAdmin (opening sections, actions, saving, typing in the terminal or editor); graphs and lists that refresh by themselves don't count. Two minutes before, the page counts down with **Stay logged in**. `0` = stay logged in until the server stops; at most 10080 (a week) |
| `READ_ONLY` | `False` | `True` = every section can be viewed, nothing can be changed, and the terminal is off. The server refuses every change (signing in and out, ending sessions, checking for updates and stopping SimpleAdmin still work; a check refreshes the package tools' lists, e.g. `apt-get update` when run as root) and the page locks the buttons and says why |
| `PORT` | `8443` | The port to listen on (1–65535) |
| `BIND` | `"0.0.0.0"` | The address to listen on |
| `HTTPS` | `true` | Serve over HTTPS with a self-signed certificate made on first run. If it can't make one, it refuses to start rather than falling back to HTTP. |
| `FILE_ROOT` | macOS/Linux: `/` (the whole disk); Windows: `%SystemDrive%\` (normally `C:\`) | Where the file browser starts; it can't go above this folder. `"~"` or empty = your home folder. On Windows it must be a folder on a local disk reached without junctions or links (not a `subst` or mapped network drive) |
| `IDLE_TIMEOUT_MINUTES` | `30` | Stop the whole server after this long with no activity from anyone; `0` means never. Two minutes before, the page counts down with "Keep running" |
| `DASHBOARD_REFRESH_SECONDS` | `2` | How often the dashboard graphs get new figures (1–60 s); the graphs always show the last 5 minutes |
| `PROCESSES_REFRESH_SECONDS` | `3` | How often the Processes list refreshes by itself (1–60 s) |
| `MAX_TERMINALS` | `8` | How many terminals may be open at once (1–64) |
| `LOG_FILE` | `""` | Also write the console log (start, refused connections, actions and who did them) to this file, with date and time; empty = console only. Never written through a link, and kept readable by its owner only. On Windows it must be on a local disk, reached without junctions or links (not a mapped network drive) |
| `ALLOWED_NETWORKS` | `["private"]` | Who may connect: `private` means this machine and private LAN addresses; or list CIDRs |
| `SHELL` | `""` | The terminal's shell; empty means your login shell, or PowerShell on Windows |
| `FEATURES` | all on | One switch per menu section (`dashboard`, `files`, `editor`, `processes`, `terminal`, `services`, `logs`, `users`, `security`, `updates`, `power`). `False` removes the section from the menu and switches off everything behind it (`logs` also covers reading files in `/var/log`, whatever `files` is set to) |
| `EXTRA_HOSTS` | `[]` | Extra host names or IP addresses it answers to and puts in its certificate, such as a router DNS name (`server.home.arpa`) or a Tailscale name. Exact names only: no wildcards, ports or `https://`. List only names you control. |
| `STATE_DIR` | `~/.simpleadmin` or `%LOCALAPPDATA%\SimpleAdmin` | Where the generated certificate is kept, the Terminal's saved commands (`terminal-commands.json`, readable by its owner only), and on Linux the expiry each locked account had before (`account-locks.json`). On Windows it must be a folder only this account and administrators can change: a new one is made that way, and SimpleAdmin won't start with one other accounts can change or one reached through a junction |

## How to

- **Get in from your phone:** start SimpleAdmin, open the printed address on the phone, accept the
  certificate warning once (compare the fingerprint with the console), and log in.
- **Use admin features:** shutdown, restart, other users' processes, most services and updates need
  admin or root. Start SimpleAdmin with `sudo` or as administrator; the UI shows whether it runs
  elevated and explains when an action needs it.
- **Let someone look without changing anything:** set `READ_ONLY = True` in the settings and
  start SimpleAdmin again. A banner says **Read-only mode**, buttons that change something are
  greyed with a lock and explain why when clicked, and the Terminal is off. The server refuses
  every change even if the page is bypassed. Signing in and out, **Sessions**, checking for updates
  and **Stop SimpleAdmin** still work.
- **See who is signed in, and sign them out:** choose **Sessions** at the bottom of the menu. It
  lists every browser signed in to SimpleAdmin, with its address, browser and system ("Safari on
  iPhone"), and when it signed in and was last active (24-hour time); **This browser** marks
  yours. **Sign out** ends one other browser's session at once (its open terminals close and it
  must log in again); **Sign out all others** ends every one but yours. Both ask first. Use
  **Log out** for your own.
- **Reach it through the Windows firewall:** run it as
  administrator. It then adds a temporary
  firewall rule for its port and removes it when it stops or its console window is closed. The
  rule lets in only SimpleAdmin's PowerShell and only the networks `ALLOWED_NETWORKS` admits, and is
  for networks set to Private only: SimpleAdmin says at start when one is set to Public (Windows
  Settings > Network & internet).
- **Find something in the logs:** open **Logs**. It shows critical, error and warning entries of
  the last 15 minutes (24 hours on Windows), newest first. Type in the search box (Text finds the words anywhere, Word
  only whole words, Regex a regular expression; **Match case** for exact case), pick levels, a time
  range (or Custom, typed as `YYYY-MM-DD HH:MM`, 24-hour) and **Search**. **More filters** narrows
  to a program, PID or user, leaves out noisy terms, and **Highlight** marks up to five terms (an
  IP address, a user name) in their own colours without filtering. Click an entry for all its
  fields, **Copy**, **Filter to this source** or **Show surrounding entries** (two minutes either
  side, every level). **Load older** goes further back; a search that took over 20 seconds says how
  far back it got and offers **Search further back**. **CSV** and **JSON** export the loaded
  entries; **UTC** switches the times. Choose the **SimpleAdmin** source for who logged in, failed
  to, and what was changed from where. Run as administrator / root to see every entry.
- **See when things happened:** above the entries, the overview counts every match in the whole
  range (not only the loaded page): a timeline of columns by level, the count per level and the
  ten busiest sources. Hover or tab to a column for its counts, click it (or press Enter) to zoom
  in to that stretch, click a source to search only that one; **Show as a table** lists the same
  numbers. Very busy logs (Info on macOS can be millions of entries an hour) are counted from
  the newest back for at most 20 seconds or 200 000 entries; the rest of the range is marked
  **Not counted**.
- **See which updates are waiting:** open **Updates**. SimpleAdmin asks each package tool it
  finds (apt, dnf, pacman, zypper, Apple's Software Update and Homebrew; Windows Update and winget) and lists what each
  has waiting, with the installed and the new version, security updates and updates that
  restart the computer marked. The first check starts by itself; **Check again** asks again.
  Run as root, apt refreshes its lists first; Homebrew is only checked when SimpleAdmin runs as
  your own user. The **Security** page shows the same result as its **Updates** item.
- **Install updates:** on **Updates**, tick the ones you want in a tool's card and choose
  **Install selected**, or **Install all**; both ask first. Every tool but Homebrew needs
  SimpleAdmin to run as root (`sudo`); Homebrew needs it to run as your own user. pacman
  installs only all at once (a partial upgrade isn't supported on Arch). The tool's output
  appears as it comes. The install keeps running if you close the page or the browser, and the
  page picks it up again when you come back; restarting, shutting down and **Stop SimpleAdmin**
  wait until it's done, and so does the idle timeout, for 4 hours at most. There is no cancel: stopping a package tool halfway can
  break the system. apt keeps your changed configuration files rather than asking. Nothing is
  accepted for you: an update that asks for a licence (zypper) or a password (macOS updates on
  Apple silicon can) fails; install it with the tool itself. Afterwards SimpleAdmin checks again
  by itself.
  On Windows the tools are Windows Update (run SimpleAdmin as administrator to install) and
  winget; an app's installer that needs an administrator asks on the computer's own screen unless
  SimpleAdmin runs as administrator. **Windows Update history** shows what was installed,
  and **Installed apps** lists the computer's apps (without those from Microsoft Store).
- **Restart or shut down the computer:** open **Power** (SimpleAdmin must run as root, with
  `sudo`). Each action asks first and names the computer, so the right machine goes down. The page
  shows the command it runs (`systemctl reboot` / `poweroff`, or `shutdown -r` / `-h now`). It
  is refused while an update is being installed. SimpleAdmin isn't a service, so it doesn't
  start again after a restart: start it on the computer again to use it.
- **Watch a log live:** set up the search as usual (text, levels, source or file, filters) and
  press **Follow**. New entries that match appear at the top as they are written, up to 2000.
  **Pause** holds new ones back (the bar counts them) so you can read or open one; **Resume**
  shows them. **Stop**, or a new search, ends it; what came stays listed, and CSV/JSON save it.
  The time range doesn't apply while following, and compressed (`.gz`) files can't be followed.
- **Share or keep a search:** the page address holds the whole search (text, mode, levels, time,
  source or file, filters, leave-out and highlight terms) and changes with each search. **Copy
  link** copies it; opening it (after logging in) fills in the same search and runs it. A preset
  time ("Last hour") stays relative, a custom range stays fixed.
- **Search a file in /var/log:** choose **File in /var/log…** under Source and pick a file
  (two folders deep, rotated `.gz` files too). Search, levels and filters work as usual. Plain
  files have no levels, so each line's is guessed from its words (error, failed, warning, …).
  Lines without a time stamp are shown in file order, marked with a dash, and kept whatever the
  time range. Binary files can't be searched.
- **Use a ready-made search:** pick one from **Ready-made…** next to Time: logins, sudo, account
  changes, service failures or crashes, out of memory and the firewall (Linux and macOS each have
  their own), or logins, file changes, actions and refused connections in SimpleAdmin's record. It
  fills in a regular expression, the levels and the last 24 hours, and searches; edit any of it
  and search again.
- **Use the terminal:** open **Terminal** for your login shell (or `SHELL` from the settings), in
  your home folder, as the account SimpleAdmin runs as. Colours, `top`, `vim` and `less` work, and
  it follows the size of the window. The shell keeps running while you look at other sections; it
  ends when you reload or close the page, log out or stop SimpleAdmin. Copy with the selection
  (Cmd+C, or Ctrl+Shift+C on Windows and Linux), paste as usual. On a phone, a row under the
  terminal has Esc, Tab, Ctrl (tap it, then a key: Ctrl, then C stops a program) and the arrows.
  Typing counts as activity for the idle timeout; output doesn't. A link a program prints opens
  in a new tab after a dialog that shows where it really goes (web addresses only).
- **Change the terminal's font size and cursor:** click the gear button above the terminal. Font
  size goes from 10 to 24 (default 13), the cursor is a block, a bar or an underline. The choice
  is kept in this browser only, so a phone and a computer can each have their own.
- **Save commands you type often:** above the terminal, **Commands** → **Edit commands…**. Give
  each one a name and the command (up to 50 commands, names up to 60 characters, commands up to
  2000, on one line), move them up or down, remove them, and **Save**. They are kept on the server
  (`STATE_DIR/terminal-commands.json`), so every browser sees them. Pick one from the
  **Commands** menu to paste it into the shell: it is not run, so read it and press Enter
  yourself. If another browser changed the list while you edited it, SimpleAdmin says so instead
  of overwriting it; load the current list and make your change again.
- **See and end processes:** open **Processes**. The busiest processes come first; click a column
  heading to sort by it (again to reverse), and type in the search field to find a process by
  name, command line, user or PID. The list refreshes every 3 seconds; **Pause** holds it still.
  Click a name for its full command line. **End** asks a process to stop (it can save and tidy
  up); **Force end** stops it at once. Both ask first. Ending another user's process needs
  SimpleAdmin to run as administrator or root. **Start a command** runs one program, such as
  `rsync -a /src /dst`, in your home folder: it is split into words like a shell would, but runs
  without one, so pipes, `;` and `$variables` don't work, and its output isn't shown (use the
  Terminal for that).
- **See which program uses a port:** open **Processes** and switch to **Ports**. Each TCP and UDP
  port in use shows its address, the remote end of a connection, its state, the program and the
  user; **Listening only** (on at first) hides connections, and the filter field finds a port,
  address, program or user. Click a program for its details, or **End** it. Without
  administrator or root rights other users' programs aren't shown (Linux shows the port with its
  user but no program), and the page says so. The page address remembers the view
  (`#/processes?view=ports`).
- **Look into one process:** click its name. Besides CPU, memory and the command line, the details
  show when it started, its threads, its parent and children (click one to open it), its working
  folder (the folder button opens it in Files when it is inside `FILE_ROOT`), its open files (the
  first 200, with a count) and its network connections. Another user's open files need
  administrator or root rights. Tick **Tree** above the list to see each process under the one
  that started it.
- **Start, stop or restart a service:** open **Services**. Each service shows whether it is
  running (with its PID), stopped or failed; **Show** narrows the list to one state, and the search
  field finds a service by name or description. On macOS Apple's own services are hidden unless
  **Show Apple's services** is ticked, and the list has the computer's system services and your
  own (LaunchAgents). **Start**, **Stop** and **Restart** each ask first. Click
  a name for where the service is defined, its program and its last exit status. On Linux every
  change, and on macOS a system service, needs SimpleAdmin to run as administrator or root
  (greyed with a lock otherwise). Whether a service starts at boot is shown but not changed here.
- **See what runs on a schedule:** open **Services** and choose **Scheduled** (the page address,
  `#/services?view=scheduled`, opens it straight away). Linux lists systemd timers and cron
  (`/etc/crontab`, `/etc/cron.d`, the scripts in `cron.daily` and its siblings, and every account's
  crontab when SimpleAdmin runs as root, otherwise only yours); macOS lists launchd jobs with a
  calendar or an interval and your crontab, with Apple's own hidden unless **Show Apple's tasks**
  is ticked. Each task shows its schedule in plain words when it is a simple one ("every day at
  03:15", "every 5 minutes", "every Monday to Friday at 22:00") and as written otherwise, its next
  and last run (when known), the last result and where it comes from; **Off** means launchd hasn't
  loaded it or the timer isn't active. Click a name for the command, the account it runs as and
  the file it is defined in; **Go to file** opens that file in Files when it is inside
  `FILE_ROOT`. Nothing here runs, changes or removes a task.
- **Work with files:** open **Files**. It shows `FILE_ROOT` (the whole disk, `/` on macOS and Linux and `C:` on Windows, unless set) and
  can't go above it; links that point outside it are shown but can't be opened. A link says where
  it points ("Link to /etc/hosts"); a link to a folder opens the folder, a link to a file offers
  **Show the file it points to** and is never edited or saved through. Hidden files (names
  starting with a dot, and on Windows those marked as hidden) appear only when **Show hidden files** is ticked; the browser remembers it. Click a folder to
  open it and the path at the top to go back. **Upload** takes several files at once, or drop files
  onto the list; each shows its progress and a Cancel button, and a file that is already there
  is replaced only after you say so. **New file** makes an empty file and opens it in the editor.
  Right-click an item (press and hold on a phone or tablet, Shift+F10 from the keyboard) for Open,
  Edit, Download, Cut, Copy, Rename, Move to…, Copy to…, Properties and Delete; right-click the
  empty space under the list for New file, New folder, Upload, Paste and Refresh. After Cut or
  Copy, a **Paste** button appears at the top: open a folder and press it. Pasting where the name
  is taken asks **Keep both** (the new one is called "… copy") or Cancel; nothing is ever replaced.
  A copy in the same folder is named "… copy" straight away. On a focused item, F2 renames,
  Delete deletes and Ctrl/Cmd+C, X and V copy, cut and paste. **Properties** shows the size (a
  folder's items and total size), times, permissions and owner. Deleting a folder deletes
  everything in it, after a confirmation that says so. Moving to another disk isn't possible:
  copy, then delete. Times use a 24-hour clock.
  - *Search:* type in **Search in this folder** and press Enter. It looks through the open folder
    and every folder below it (32 levels down) for names that contain what you typed, in any case;
    with `*` (any run of characters) or `?` (one character) the whole name must match, so `*.log`
    finds every log file. Tick **Search contents too** to also find text files (up to 2 MB) that
    hold the text; each shows its first matching line. Results show where each item is, its size
    and date; click one to open it (a folder opens, a text file opens in the editor, anything else
    is shown in its folder), or right-click it for **Show in folder**. A search never follows links.
    It goes onto another disk mounted below the folder only when that is a local disk (ext4, XFS,
    btrfs, ZFS, F2FS, APFS, HFS+; on Linux btrfs subvolumes and ZFS snapshots count as their disk);
    network disks, `/proc` and `/sys`, USB sticks on FAT, exFAT or NTFS, and Docker's, Podman's
    and snap's folders are left out, and the results say how many folders that was. It shows at most 500 results and
    stops after 20 seconds, and says so. Hidden items are left out unless **Show hidden files** is
    ticked. **Cancel**, a new search, opening a folder or leaving Files stops the one running, on
    the server too; at most four browsers can search at the same time. Escape, emptying the field
    or **Back to the folder** goes back to the list.
  - *Select several:* tick the box at the start of a row (with a mouse it shows when you point at
    a row; on a touch screen it is always there). Shift-click ticks everything from the last
    ticked row, Ctrl/Cmd+A in the list ticks all, Escape clears. With items ticked, a bar at the
    top shows how many and offers **Copy to…**, **Move to…**, **Delete** and **Clear**. Items are
    handled one at a time, with "Deleting 3 of 12…" as it goes; anything that couldn't be done is
    listed with the reason and stays ticked. Delete asks first and names the first five items.
    Nothing is ever replaced: an item whose name is taken where it goes is listed as failed.
  - *Change permissions (macOS and Linux; on Windows Properties shows the owner and attributes, and
    nothing is changed there):* open **Properties** of a file or folder. Tick read, write and execute
    for the owner, the group and others; the value shows as you go (`0755 · rwxr-xr-x`), and
    **Apply permissions** saves it. Setuid, setgid and sticky are shown and kept as they are. The
    **Owner** and **Group** fields and **Change owner** need SimpleAdmin started with sudo (greyed
    with a lock otherwise). For a folder, **Also change everything inside** changes what it holds
    too, after asking ("Change 1,204 items inside docs too?"): folders inside get exactly the
    permissions you chose, files get the read and write ones and keep execute only where they
    already had some (so text files don't become programs). **Change owner** changes only the
    field you edited, so a new group leaves every owner inside as it was. Links inside are never
    followed or changed, other disks mounted inside are left alone, and the answer says how many
    items were skipped. Changing a system file or folder
    (such as anything in `/etc` or `/usr`, or `/home` itself) asks first. Running as root, a file
    with other names (hard links) is left alone, because it could be a system file linked into
    someone's folder; the message says how many were. A copy made as root leaves such files out
    the same way and says how many.
  - *Edit a text file:* click it (files up to 1 MB). Python, JavaScript and TypeScript, JSON,
    shell scripts, PowerShell, YAML, TOML, INI and other config files (`.conf`, `.cfg`, `.env`,
    systemd units), Markdown, HTML and XML, CSS and SQL are shown in colour; a script without an
    extension is recognised by its `#!` line. Files over 200 KB are shown without colours. The
    line under the text says where the cursor is ("Line 12 of 340, column 4"). **Save** or Ctrl/Cmd+S saves; closing with
    unsaved changes, also with Esc, asks first. If the file changed on disk since you opened it,
    you choose **Overwrite**, **Reload** (losing your changes) or **Cancel**. A file that isn't
    UTF-8 text offers a download instead. Windows line endings (CRLF) are kept. A file that is
    write-protected can't be saved over, unless SimpleAdmin runs as root; running as root, a saved
    file keeps its owner and group.
  - Turn the section off with `FEATURES["files"] = False`, or only the editor with
    `FEATURES["editor"] = False`.
- **Check this computer's protections:** open **Security**. Each card says **OK**, **Needs
  attention** or **Can't tell**, what was found, and how to change it; the ones needing attention
  come first. Nothing is changed from this page. Some Linux checks (ufw, nftables) need root and
  say "Can't tell" otherwise; empty passwords are only checked as root. **Check again** runs them anew (the answer is reused for 10 s). Turn
  the section off with `FEATURES["security"] = False`.
- **Manage users and groups:** open **Users**. Without administrator rights a banner says so and
  every change is greyed with a lock icon; start SimpleAdmin with `sudo` (or as root), on Windows
  as administrator, to use them.
  - *Create:* **New user**, then a name (lowercase letters, digits, `_` and `-`, at most 32), an
    optional full name (it can't start with `-`) and a password; pick groups if you like (other users' personal groups
    aren't offered). Joining an administrator group asks first, and so does, on Linux, a group
    that amounts to root: `docker`, `lxd`, `disk`, `shadow`, `libvirt` or `root`.
  - *Groups:* open a user (the whole row is clickable) and tick or untick groups. The primary group
    is shown as fixed and can't be removed here.
  - *Reset password:* 1 to 256 characters, no control characters (such as tab), at most 512 bytes
    of UTF-8, because the macOS password prompt can't carry more faithfully. This does not apply
    to SimpleAdmin's own login `PASSWORD`, which has no rules. Passwords need HTTPS unless the
    request comes from the same computer.
  - *Lock or unlock:* locking can also end the user's open sessions; if that part fails, the
    account is still locked and a warning says the sessions stay open. On Linux, locking only
    expires the account (`usermod -e 1`), which stops password and SSH-key logins alike; the
    password itself is never touched. The end date the account had before (if any) is kept in
    `STATE_DIR/account-locks.json` and given back on unlock; if that date has passed meanwhile,
    unlock clears it and says so, and an account with no record unlocks to no end date. Ending the sessions turns off lingering (services that run without a login), and unlock turns it back on for a user who had it. Locking
    an account that has already expired changes nothing. An account is shown as locked when it
    has expired. An account whose password is only
    `!` or `*` (an SSH-key-only account, such as `ubuntu` on a cloud server) is not locked.
    On a Mac, locking disables the user (`pwpolicy disableuser`).
  - *Delete:* type the name to confirm and choose to keep or delete the home folder (the API keeps
    it unless told otherwise).
  - *Safeguards:* you can't lock or delete the account SimpleAdmin runs as (or the `sudo` user who
    started it); you can't lock, delete or remove from the admin group the last enabled
    administrator (SSH-key-only administrators count as enabled); on a Mac, password resets are refused for users with a secure token
    (FileVault), and new users can't unlock FileVault at startup. Accounts whose names fall
    outside `^[a-z_][a-z0-9_-]{0,31}$` (such as a macOS name with a dot or capitals) are listed
    read-only.
  - *On Windows* these are the computer's own accounts. A name may have capitals and dots (letters a
    to z, digits, `_`, `.` and `-`, at most 20); accounts with other names, such as one with a space,
    are listed read-only. Every new user joins Users, and its password doesn't expire. Joining
    Backup Operators, Hyper-V Administrators or `docker-users` also asks first. Locking disables
    the account. The home folder of someone who is signed in can't be deleted: lock the account
    and end its sessions first. The password of an account that signs in with a Microsoft account
    is changed at account.microsoft.com. A domain controller isn't supported.
  - Every change prints one line in the console, such as `User alice created (from 192.168.1.20)`.
  - Turn it off with `FEATURES["users"] = False`.
- **Open it by another name:** SimpleAdmin answers only to names it knows (this computer's name,
  `<name>.local`, its addresses), so a router DNS name or a Tailscale name gets "Bad request". Add the
  name to `EXTRA_HOSTS`, e.g. `EXTRA_HOSTS = ["server.home.arpa"]`, and restart. It is added to the
  certificate too, so the browser asks to accept it once more. The console lists it as "Also answers
  at …". `ALLOWED_NETWORKS` still decides who may connect.
- **Check the hardware and disk health:** the dashboard's **Hardware** card shows the processor
  (with cores and threads), memory, the machine's maker and model, and every physical disk with
  its type (SSD, NVMe SSD, hard disk), size, mount points and health: **Healthy**, **Failing: back
  it up now**, or a line saying why it can't be told. Disk health comes from `smartctl`
  (smartmontools 7 or newer) when SimpleAdmin runs as root; for safety only a copy owned by root in
  a system folder (`/usr/sbin`, `/usr/bin`, `/usr/local/sbin`, …) is run, never Homebrew's. On macOS
  the disk's own verdict from `diskutil` shows without root. On Windows, Windows' own verdict and
  an NVMe disk's temperature and hours show without administrator rights. The card is read once a minute at
  most; **Refresh** reads it again now.
- **Watch temperatures and fans** (Linux and Windows): the **Temperatures** card shows the most worrying sensor
  with **Normal**, **High** (over the sensor's own high mark) or **Critical** (over its critical
  mark) in words, and **All readings** opens every sensor and fan. It updates every 10 seconds,
  and is hidden when the machine has no sensors. macOS doesn't let a program read its sensors
  without administrator tools, so the dashboard says so in one line instead. On Windows it has
  graphics cards, NVMe disks and thermal zones; Windows has no built-in way to read most
  processors' temperature.
- **Check who can reach it:** the dashboard's system card has two lines, each with an icon and words.
  *Local network* says "Reachable at *address*" (or "Reachable on your network"), or "Not reachable from
  other devices" when SimpleAdmin listens on loopback only, `ALLOWED_NETWORKS` admits only this
  computer, or none of the addresses SimpleAdmin listens on is inside an allowed network. The lines
  are worked out from the socket SimpleAdmin actually listens on, not from how `BIND` is spelled:
  `BIND = "0.0.0.0"` (or empty) listens on IPv4 only (it holds the port's IPv6 side, unanswered,
  so no other program can use it), `"::"` (or `"::0"`, `"0::0"`) on IPv4 and
  IPv6, a specific address or host name on that one address. They look at every address on every
  network interface (read once when SimpleAdmin starts), so a second network card counts too; if
  those can't be read, they assume the worst and say "Reachable".
  *Internet* is one of:
  - *Blocked by your settings*: good. `ALLOWED_NETWORKS` lets in only the `private` ranges (the
    default), or SimpleAdmin listens on this computer alone (`BIND` set to loopback).
  - *Reachable: this computer has a public address*: a warning, because `ALLOWED_NETWORKS` admits
    public addresses, and this computer has a public address (or a `100.64.0.0/10` one) that
    SimpleAdmin listens on and the list admits. Anyone who can reach that address and port gets as
    far as the login. To close it, set `ALLOWED_NETWORKS = ["private"]` and restart; the line then
    moves to Blocked. Setting `BIND` to one local network address also takes the public address
    out: SimpleAdmin then listens on that address only, and the line moves to "Only through a port
    forward".
  - *Only through a port forward on your router*: neutral. `ALLOWED_NETWORKS` admits public
    addresses, but this computer has only a private one, so it is reachable from outside only if
    your router forwards the port. Remove the forward, or set `ALLOWED_NETWORKS = ["private"]`
    (which moves it to Blocked), to close it.

  A note on `100.64.0.0/10` (for example Tailscale): it counts as public, because on carrier-grade
  NAT other customers of your ISP share that range. Listing it in `ALLOWED_NETWORKS` is never
  "Blocked": if this computer has an address in that range, the line reads "Reachable", otherwise
  "Only through a port forward".

  This looks at direct connections only. Tunnels, reverse proxies and port forwards that rewrite
  addresses aren't visible to it, so "Blocked" doesn't prove nobody can get in that way. Nothing is
  sent to any outside server to work this out.
- **Keep it running while you watch:** open graphs and log follow don't count as activity. Two
  minutes before the idle timeout, the UI shows a countdown with a "Keep running" button.

## Security

Anyone who logs in controls the machine with the rights of the user who started SimpleAdmin. It is
built for the local network only. It refuses connections from outside private address ranges, uses
HTTPS by default, slows down repeated failed logins, and asks for confirmation before destructive
actions. Don't expose it to the internet. See [SECURITY.md](SECURITY.md) for how to report a
problem.

## Roadmap

Done:

1. **0.2 Foundation:** config block, network allow-list, HTTPS, login, idle timeout, dashboard
2. **0.3 Files and processes**, including the editor
3. **0.4 Terminal**
4. **0.5 Services and logs**
5. **0.6 Updates and power**
6. **0.7 Users and groups**, security checks, hardware, sessions, read-only mode, and polish
   (accessibility, small screens, screenshots)

7. **0.8** The first release for macOS and Linux
8. **0.9 and 1.0** The Windows server, with every section, released together with macOS and Linux

Possible later (not decided): **Remote screen**, the computer's desktop in the browser through the
remote-desktop server it already has (VNC on macOS and Linux first, Windows Remote Desktop later).
See `docs/superpowers/specs/2026-12-21-remote-screen-idea.md`.

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/login-dark-1280.png" alt="Login screen, dark theme, on a computer"><br>Login on a computer (dark theme)</td>
    <td width="50%"><img src="docs/screenshots/dashboard-light-1280.png" alt="Dashboard with CPU, memory and GPU graphs, light theme, on a computer"><br>Live dashboard on a computer (light theme)</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/dashboard-dark-375.png" alt="Dashboard on a phone, dark theme"><br>Dashboard on a phone (dark theme)</td>
    <td width="50%"><img src="docs/screenshots/login-light-375.png" alt="Login screen on a phone, light theme"><br>Login on a phone (light theme)</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/hardware-dark-1280.png" alt="Hardware card with the CPU, memory, machine and two disks with their health, beside the Temperatures card with every reading, dark theme"><br>Hardware and temperatures on the dashboard (dark theme)</td>
    <td width="50%"><img src="docs/screenshots/sessions-dark-1280.png" alt="Sessions dialog listing this browser and a phone, with Sign out, dark theme"><br>Every signed-in browser, and signing one out (dark theme)</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/files-dark-1280.png" alt="Files section listing folders and files with icons, dark theme"><br>Files, with icons by file type (dark theme)</td>
    <td width="50%"><img src="docs/screenshots/editor-light-1280.png" alt="Text editor with a coloured YAML file and line numbers, light theme"><br>The editor, with colours and line numbers (light theme)</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/files-search-dark-1280.png" alt="Files search for backup, with matching names and two lines found inside files, dark theme"><br>Files: search names and contents (dark theme)</td>
    <td width="50%"><img src="docs/screenshots/files-perms-light-1280.png" alt="Properties of a file with the permissions editor: read, write and execute boxes and the octal value, light theme"><br>Properties with the permissions editor (light theme)</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/files-select-dark-1280.png" alt="Three files ticked, with a bar to copy, move or delete them all, dark theme"><br>Files: tick several and act on all of them (dark theme)</td>
    <td width="50%"><img src="docs/screenshots/read-only-light-1280.png" alt="Files in read-only mode: a banner says so and the change buttons are locked, light theme"><br>Read-only mode: look, but change nothing (light theme)</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/processes-light-1280.png" alt="Processes sorted by CPU, with End buttons, light theme"><br>Processes, sorted by CPU (light theme)</td>
    <td width="50%"><img src="docs/screenshots/terminal-dark-1280.png" alt="Terminal running a shell, dark theme"><br>A real terminal in the browser (dark theme)</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/processes-tree-dark-1280.png" alt="Processes as a tree, each one under the process that started it, dark theme"><br>Processes as a tree (dark theme)</td>
    <td width="50%"><img src="docs/screenshots/process-details-light-1280.png" alt="Process details: CPU and memory, command line, parent, working folder and open files, light theme"><br>A process's details and open files (light theme)</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/processes-ports-light-1280.png" alt="Ports in use, listening and connected, with the program and user behind each, light theme"><br>Processes: the ports in use (light theme)</td>
    <td width="50%"><img src="docs/screenshots/terminal-commands-light-1280.png" alt="Terminal with the saved commands menu open, light theme"><br>Saved commands in the terminal (light theme)</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/services-dark-1280.png" alt="Services with their state, one failed, and Start, Stop and Restart buttons, dark theme"><br>Services: start, stop and restart (dark theme)</td>
    <td width="50%"><img src="docs/screenshots/logs-light-1280.png" alt="Logs search with the overview chart, levels, top sources and matching entries, light theme"><br>Logs: search, overview and the entries (light theme)</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/services-scheduled-dark-1280.png" alt="Scheduled tasks: systemd timers and cron jobs with when they run next, their last result, and one that is off, dark theme"><br>Services: scheduled tasks (dark theme)</td>
    <td width="50%"></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/security-light-1280.png" alt="Security checks, two needing attention and the rest OK, light theme"><br>Security checks (light theme)</td>
    <td width="50%"><img src="docs/screenshots/updates-dark-1280.png" alt="Updates waiting, two selected, with the last install's output, dark theme"><br>Updates: install all or the ones you pick (dark theme)</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/power-dark-1280.png" alt="Power section with Restart and Shut down, dark theme"><br>Power: restart and shut down (dark theme)</td>
    <td width="50%"><img src="docs/screenshots/users-light-1280.png" alt="Users section with the account list, light theme, on a computer"><br>Users on a computer (light theme)</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/logs-dark-375.png" alt="Logs search on a phone, dark theme"><br>Logs on a phone (dark theme)</td>
    <td width="50%"><img src="docs/screenshots/updates-light-375.png" alt="Updates on a phone, light theme"><br>Updates on a phone (light theme)</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/users-dark-375.png" alt="Users section on a phone, dark theme"><br>Users on a phone (dark theme)</td>
    <td width="50%"><img src="docs/screenshots/users-dark-1280.png" alt="Users section with the account list, dark theme, on a computer"><br>Users on a computer (dark theme)</td>
  </tr>
</table>

## Development

The two single files are built from shared sources: `src/ui/` (the web app), `src/py/`,
`src/ps/` and `src/cs/`. `build.py` embeds the UI into both and writes `dist/`. See
[CLAUDE.md](CLAUDE.md) for the layout and commands, and the
[design document](docs/superpowers/specs/2026-12-17-simpleadmin-design.md) for the full design.

## License

MIT. See [LICENSE](LICENSE). The terminal uses [xterm.js](https://xtermjs.org) 6.0.0 and its fit
add-on (MIT, `vendor/xterm-6.0.0/LICENSE`), embedded in the file and served by SimpleAdmin itself.
