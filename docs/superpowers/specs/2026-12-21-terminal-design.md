# Terminal

Date: 2026-12-21. Milestone 0.4. Requirement from the main design
(`2026-12-17-simpleadmin-design.md`, feature 5): a real terminal (PTY on macOS/Linux, ConPTY on
Windows) with colours, resizing and full-screen programs, xterm.js self-hosted in `vendor/`. The
owner asked for the plan to be carried out without questions (2026-12-20); every choice below not
in the main design is marked (my call).

## Goals

- **Terminal** opens the account's login shell (or `SHELL` from the config block) in a real
  pseudo-terminal, in the home folder, as the account SimpleAdmin runs as. Colours (256 and true
  colour), cursor keys, `top`, `vim`, `less` and Ctrl+C work, and the terminal follows the size
  of the page.
- The shell lives as long as the page that opened it: switching to another section and back keeps
  it, with its scrollback (my call: users expect a terminal not to vanish when they glance at the
  Dashboard). Reloading the page, logging out, closing the tab or stopping SimpleAdmin ends it.
- When the shell exits (`exit`, Ctrl+D), the page says so with its exit code and offers
  **Start a new shell**. A lost connection says so too, with the same button.
- Keystrokes count as activity for the idle timeout; output doesn't (main design), so a running
  `top` doesn't keep an idle server alive, but typing does.
- Copy with the selection (Cmd/Ctrl+C copies when there is a selection), paste with Cmd/Ctrl+V.
- `FEATURES["terminal"] = False` turns the section and the WebSocket off (and, from 0.3, Start a
  command in Processes).

## Non-goals

- No tabs, no several shells per page, no reattaching to a shell after a reload (my call: a shell
  that outlives its page is a hidden root shell nobody watches).
- No file transfer through the terminal (Files does that), no recording.
- Windows: ConPTY comes with the Windows server; until then the contract tests skip for `ps`, as for
  files, processes and users (the documented exception).

## Protocol: `WS /ws/terminal?cols=C&rows=R`

- Same checks as `/ws/stats`: session cookie, `Origin`, the `terminal` feature, a valid upgrade.
  `cols` and `rows` are whole numbers 1–1000 (`400 bad_request` otherwise; defaults 80×24 if left
  out).
- Client → server: **binary** frames are input bytes for the shell (each one is activity);
  **text** frames are JSON control messages: `{"type": "resize", "cols": C, "rows": R}` (my call:
  binary for data keeps UTF-8 split across frames and raw bytes intact; text for control). Unknown
  control messages are ignored; a malformed one closes the socket with 1003.
- Server → client: **binary** frames are output bytes; when the shell exits, a text frame
  `{"type": "exit", "code": N}` (N the exit status, or minus the signal number), then close 1000.
- Logout closes with 1008 within a second, server stop with 1001, as for stats.
- At most 8 terminals at once (`503 busy` before the upgrade; my call: each holds a thread and a
  shell, and MAX_CONNECTIONS is 64).

## Backend (Python, `src/py/56-terminal.py`)

- `os.openpty()`; the shell starts through `subprocess.Popen` with the slave as stdin/out/err,
  `start_new_session=True`, `close_fds=True`, and a tiny `python3 -I -c` launcher that makes the
  pty the controlling terminal (`TIOCSCTTY`) and `execv`s the shell as a login shell (`argv[0]`
  `-zsh`). My call: no `pty.fork()`/`preexec_fn` in a threaded server, where forking is unsafe and
  Python 3.12 warns.
- Environment: SimpleAdmin's own, plus `TERM=xterm-256color`, `COLORTERM=truecolor`, and
  `LANG=C.UTF-8` (`en_US.UTF-8` on macOS) when no UTF-8 locale is set.
- Size: `TIOCSWINSZ` on the master at start and on resize (the kernel sends SIGWINCH).
- The loop `select`s on the socket and the master (TLS-buffered bytes are drained first). The master
  is non-blocking; input waits in a buffer (capped at 1 MiB, then the socket closes 1009) so a
  program that doesn't read its input can't stall output.
- End: SIGHUP to the shell's process group, then SIGKILL after 2 s if it is still there, and the
  exit status is collected (no zombie). The console logs `Terminal opened (from IP)` and
  `Terminal closed (from IP)`.

## UI (`src/ui/js/terminal.js`)

- xterm.js 6.0.0 and its fit add-on (MIT), in `vendor/xterm-6.0.0/` with their licence. xterm adds
  `<style>` elements and one `style` attribute, which `style-src 'self'` blocks; the vendored copy
  is patched to use constructed style sheets (`adoptedStyleSheets`) and `style.cssText` instead
  (my call: keep the CSP strict rather than add `'unsafe-inline'`). The patch is listed in
  `vendor/xterm-6.0.0/PATCHES.md` and checked by a test.
- The terminal fills the section; a slim bar above it shows the state (Connected / The shell ended
  (exit code N) / Connection lost) and **Start a new shell**. Font: the system monospace stack, 13
  px (14 on phones is too wide: 13 keeps 40+ columns at 375 px). Dark and light themes follow the
  app.
- Phones: the on-screen keyboard works through xterm's hidden textarea; a row of keys xterm can't
  get from a phone keyboard (Esc, Tab, Ctrl, arrows) sits under the terminal below 768 px (my call).
- Screen readers: xterm's screen-reader mode is on (`screenReaderMode`), so output is announced.

## Security

- The terminal is a shell as SimpleAdmin's account: the one place where commands are interpreted
  by a shell, by design (main design, security model). Every existing layer applies to the
  WebSocket: allow-list, HTTPS, session, Origin, feature switch, idle timeout.
- No output is ever written to the page as HTML: xterm draws text nodes and canvases only.
