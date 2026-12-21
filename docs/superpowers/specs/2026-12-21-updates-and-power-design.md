# Updates and Power (0.6): design

Milestone 0.6 of `2026-12-17-simpleadmin-design.md`: list pending updates and apply all or
selected ones with live output (8), and restart or shut down the machine behind a confirmation
(9). Python server (macOS and Linux) first; the Windows backend follows with the Windows server,
as for the other sections (contract tests skip for `ps` until then). Every call below is mine,
made while the user was away; they are marked so they can be checked.

## Power

- `GET /api/power` → `{elevated, actions: ["restart", "shutdown"], how, busy}`: `how` names the
  command that would run (shown on the page), `busy` the reason it can't now (an update is being
  installed), else `null`.
- `POST /api/power {action: "restart" | "shutdown"}` (session + origin + header; `power` on;
  elevated) → `202 {action}`; the command runs about 1 s later, after the answer has gone out.
  `403 not_elevated` with the "run as administrator / root" text when not root; `409 busy` while
  an update is being installed (my call: a restart halfway through `apt` can break the system);
  `400 bad_request` for another action.
- Commands, as argument lists: Linux `systemctl reboot` / `systemctl poweroff` where systemd runs,
  else `shutdown -r now` / `shutdown -h now`; macOS `shutdown -r now` / `shutdown -h now`.
- SimpleAdmin's record gets "Restart requested (from <ip>)" / "Shutdown requested (from <ip>)".
- The page (my call): the computer's name and uptime, then one card per action with what it does
  and the command. Each asks for confirmation with the computer's name in the dialog
  ("Restart box?"), because the person may have several tabs open on several machines. After it,
  the page says it's going down and that **SimpleAdmin doesn't start again by itself** (it isn't a
  service): to use it after a restart, start it again on the computer. Not elevated: the buttons
  use the shared rights rule (greyed with a lock; a click explains).

## Updates

- Sources (whichever exist): Linux apt, dnf, pacman, zypper; macOS `softwareupdate` and Homebrew.
- Checking can take a minute (`softwareupdate -l` asks Apple), so it runs in the background (my
  call): `GET /api/updates` answers at once with the last result and starts a check when there
  has been none; `POST /api/updates/check` starts a new one (with the package lists refreshed
  where that is safe: `apt-get update` as root, `brew update` as the user; dnf and zypper refresh
  by themselves; pacman never `-Sy` alone, which makes partial upgrades, so `checkupdates` when
  installed, else the local database).
  Answer: `{checking, checked_at, elevated, sources: [{id, name, updates: [{id, name, current,
  available, restart}], can_select, needs_root, note, error}], job}`.
- Installing is a job on the server (my call): `POST /api/updates/install {source, ids}` (`ids`
  empty = all of that source) → `202 {job}`; one job at a time (`409 busy`). It keeps running if
  the page is closed or the browser goes away, since stopping `apt` or `softwareupdate` halfway
  can break the system; the page reattaches. `ids` must be in the last listing (`400` otherwise).
  pacman installs only all (`-Syu`), never a selection (`can_select: false`).
- `WS /ws/updates` streams the job: `{type: "job", job}` (state, source, ids, started, ended,
  code), then `{type: "output", lines}` as the tool prints, and a final `job` when it ends. A page
  that opens it later gets the job and its output so far (the newest 5000 lines are kept).
- Commands, as argument lists, never a shell: `apt-get install --only-upgrade -y <names>` (all:
  `apt-get upgrade -y`) with `DEBIAN_FRONTEND=noninteractive`; `dnf upgrade -y [names]`;
  `pacman -Syu --noconfirm`; `zypper --non-interactive update [names]`; `softwareupdate -i
  <labels>` / `-i -a`; `brew upgrade [names]`. Root is needed for all but Homebrew; Homebrew
  refuses root, so as root it is listed with a note and not installed (my call).
- While a job runs the server doesn't stop for the idle timeout, and `POST /api/stop` answers
  `409 busy` (my call; Ctrl+C still stops it).
- The page: one card per source with its updates (checkboxes where a selection is allowed),
  **Install selected** / **Install all** behind a confirmation, and the live output below with the
  job's state; **Check again** at the top with when it last checked.

## Built so far

- Power (built): as above, plus a request that stays pending until its command fails or about
  10 minutes after it ran (a deadline checked when asked, not a timer), BusyBox's
  `reboot`/`poweroff` when there's no `shutdown`, and `501 not_supported` when there's neither.
- Updates step 1 (built), my calls changed from the plan above: `GET /api/updates` never starts
  a check (a look at the page or at Security must not run `brew update` or ask Apple by
  itself, and the tests must never run the real tools); the pages ask for one with
  `POST /api/updates/check` when `checked_at` is null. The Security section gets an `updates`
  item from the same result (asked for by the user on 2026-12-21). `restart_needed` means
  installed updates wait for a restart; an update that will restart has `restart: true`.
  Security updates are marked where the tool says so in its listing (apt's `-security` suites,
  Software Update titles); dnf and zypper don't, without another call (later).

- Updates step 2 (built), my calls changed from the plan above: the output is followed by
  polling `GET /api/updates/job?since=N&auto=1` every second rather than over `WS /ws/updates`
  (simpler, a page that comes back picks it up the same way, and it isn't activity); the job
  writes to a file already removed from its folder instead of a pipe, so the install survives
  SimpleAdmin stopping; no cancel and no time limit; a check asked for during an install
  doesn't start (one starts by itself when the install ends); apt keeps changed configuration
  files (`--force-confdef --force-confold`). `softwareupdate` runs without `--agree-to-license`
  or `-R`: an update that needs either says so in its output (a later step could add them).

## Order

Power first (small, its own branch), then Updates (parsers with fixture outputs, the check, the
job, the stream, the page).
