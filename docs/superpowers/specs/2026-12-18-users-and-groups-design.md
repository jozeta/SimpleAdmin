# Users and groups (design)

Date: 2026-12-18. Status: for approval. Extends `2026-12-17-simpleadmin-design.md`.

## Intent and why

The user runs a **shared server**: people join and leave, and today that means going to the
terminal for every account change. A **Users** section lets them handle the everyday account work
from the browser: see who has an account and what groups they are in, create an account for a new
person, add or remove someone from a group, reset a forgotten password, lock an account while
someone is away or has left, and delete it when they are gone for good.

This is about the **computer's local accounts**. SimpleAdmin's own login is unchanged: one
password, whoever has it has full access (that non-goal of the main design still stands).

## Goals (scope 2, chosen by the user)

- **List** local users (name, full name, groups, locked or not, administrator or not) and groups
  (name, members). System accounts are hidden by default, with a "Show system accounts" toggle.
- **Create a user:** user name, full name, password, and the groups to join (optional). A home
  folder is created.
- **Add a user to a group** and **remove a user from a group**.
- **Reset a password.**
- **Lock and unlock** an account. A locked account can't log in by any method the system
  controls (password or SSH key). The lock dialog also offers "Also end their open sessions now",
  ticked by default (the user's choice): their logins and processes are ended at once.
- **Delete a user**, choosing to keep or delete their home folder.

## Non-goals

- Creating, renaming or deleting groups; choosing shells, home paths, UIDs; expiry dates; quotas;
  SSH key management. (Scope 3, not chosen: the terminal covers the rare cases.)
- Directory accounts: Active Directory, LDAP, Microsoft accounts, macOS network accounts. Local
  accounts only.
- Renaming a user.
- Password rules beyond what the system itself enforces (consistent with SimpleAdmin's own
  password, which has none).

## Anti-goals (a failure even if it works)

- A password appears on a command line (visible in the process list), in a log, on the console,
  in an error message or in the page after it is sent.
- The admin locks themselves out: deleting or locking the account SimpleAdmin runs as, or
  removing the last enabled administrator.
- A silent failure: an action that didn't happen must say so, with the system's reason.
- The two backends differ in what the same button does.

## Constraints

- Every change needs administrator rights (root, or an elevated Windows session). Listing works
  without them; the actions then show "Run SimpleAdmin as administrator / root to manage users"
  instead of failing.
- Standard library / built-in Windows PowerShell 5.1 only; system tools run as argument lists with
  absolute paths, never through a shell.
- New feature key `users` in `FEATURES` (default `True`); when off, the section is hidden and the
  API answers `403 feature_off`.

## Approaches

1. **The system's own account tools, per OS** (chosen): `useradd`/`usermod`/`gpasswd`/`userdel`/
   `chpasswd` on Linux, `sysadminctl`/`dseditgroup`/`dscl` on macOS, the built-in LocalAccounts
   cmdlets on Windows. They keep every system database (shadow, PAM, the macOS directory, SAM) in
   step, and they are what an admin would run by hand.
2. Editing `/etc/passwd`, `/etc/shadow` and `/etc/group` directly: no. It misses macOS and
   Windows entirely, skips PAM and nscd, and a bad write can break every login on the machine.
3. A cross-platform library: none exists in the standard library or in PowerShell 5.1.

## Design

### API (both backends, documented in `docs/api.md`)

All need a session; changes need the Origin and `X-SimpleAdmin` checks and the `users` feature.
Changes answer `403 not_elevated` without administrator rights, and `409` with a reason code for a
refused safeguard.

| Request | Answer |
|---|---|
| `GET /api/users` | `{elevated, users: [{name, full_name, id, groups[], locked, admin, system, current}], groups: [{name, id, members[], admin, system}]}`; `locked` is `null` when it can't be read without rights |
| `POST /api/users` `{name, full_name, password, groups[]}` | `201`; `409 exists` |
| `POST /api/users/<name>/groups` `{add[], remove[]}` | `200` |
| `POST /api/users/<name>/password` `{password}` | `204` |
| `POST /api/users/<name>/lock` `{locked}` | `204` |
| `POST /api/users/<name>/delete` `{keep_home}` | `204` |

Errors from the system tool come back as `{error: "system_refused", message}` with the tool's own
message (passwords never included).

### Validation (before any tool runs)

- User name: POSIX `^[a-z_][a-z0-9_-]{0,31}$`; Windows `^[A-Za-z0-9_][A-Za-z0-9_.-]{0,19}$`.
  The `<name>` in a path must be an existing user from the current list.
- Full name: at most 64 characters, no control characters, no `:` (Linux GECOS field).
- Password: 1 to 256 characters, no newline or NUL (they would break `chpasswd`'s input).
- Groups: each must exist in the current list.

### Passwords never on a command line

- Linux: `chpasswd` reads `name:password` on its standard input.
- macOS, FileVault (the user's choice): SimpleAdmin never asks for a Mac admin's password. Users it
  creates get no secure token, so they can log in but can't unlock FileVault at startup; the
  create form says so on Macs with FileVault on. A password reset is refused for a user who holds
  a secure token (`409 has_secure_token`: "Reset this password in System Settings, so their
  keychain and FileVault access keep working").
- macOS: `sysadminctl ... -password -` (and `-newPassword -` for a reset) prompts for it; SimpleAdmin
  answers the prompt through a pseudo-terminal (`pty`, standard library).
- Windows: the request body becomes a `SecureString` in-process, passed to `New-LocalUser` /
  `Set-LocalUser`; never on a command line, because the cmdlets run in the same process.
- With `HTTPS = False`, the password endpoints refuse unless the browser is on the machine itself
  (loopback): `403 needs_https`, "Passwords can only be sent over HTTPS."

### Per OS

| Action | Linux | macOS | Windows |
|---|---|---|---|
| List | `getent passwd`, `getent group`; locked = account expired, from one `getent shadow` (root; Ruling R19) | `dscl . -list /Users UniqueID`, `dscl . -read /Users/<n>`, `dscl . -list /Groups GroupMembership` | `Get-LocalUser`, `Get-LocalGroup`, `Get-LocalGroupMember` |
| Create | `useradd -m -c <full> <name>`, then `chpasswd`, then group adds | `sysadminctl -addUser <name> -fullName <full> -password -` | `New-LocalUser`, then `Add-LocalGroupMember`, always including `Users` (needed to sign in); the profile folder appears at first sign-in |
| Add / remove group | `gpasswd -a` / `gpasswd -d` | `dseditgroup -o edit -a` / `-d <user> -t user <group>` | `Add-` / `Remove-LocalGroupMember` |
| Reset password | `chpasswd` | `sysadminctl -resetPasswordFor <name> -newPassword -` | `Set-LocalUser -Password` |
| Lock / unlock | `usermod -L -e 1` / `usermod -e ''`, plus `-U` only over `!`+real hash (the expiry also blocks SSH keys; Ruling R19) | `pwpolicy -u <name> disableuser` / `enableuser` | `Disable-` / `Enable-LocalUser` |
| End sessions (with lock) | `loginctl terminate-user`, else `pkill -KILL -u` | `pkill -KILL -u` (`launchctl bootout user/<uid>` for a GUI login) | `quser` / `logoff <id>` for their sessions |
| Delete | `userdel [-r]` | `sysadminctl -deleteUser <name> [-keepHome]` | `Remove-LocalUser`, plus the profile (`Win32_UserProfile`) when the home goes |
| Admin groups | `sudo`, `wheel`, `admin` | `admin` | `Administrators` |
| System accounts | UID below `UID_MIN` (`/etc/login.defs`, else 1000) | name starts with `_`, or UID below 500 | `DefaultAccount`, `WDAGUtilityAccount`, built-in `Guest` |

### Safeguards

- The account SimpleAdmin runs as (`current: true`) can't be locked or deleted:
  `409 is_current_user`. Under `sudo` that is both `root` and the person who ran it (`SUDO_USER`);
  on Windows, the signed-in user who started the elevated session. *(Builder check; my call.)*
- The last enabled member of an admin group (`sudo`/`wheel`/`admin`, or `Administrators`) can't
  be locked, deleted or removed from it: `409 last_admin`. `root` and Windows' built-in
  `Administrator` don't count toward this, because many systems keep them disabled for login.
  *(Builder check; my call.)* Changed 2026-12-22 (the user's choice): Windows' built-in
  `Administrator` counts when it is enabled, as on many servers.
- Adding someone to an admin group asks for an extra confirmation: "This gives <name> full control
  of this computer."
- Confirmation for delete (type the user name), lock, removal from an admin group and password
  reset, using the existing confirmation dialog.
- Every change prints one console line, never with a password: `User alice created (from
  192.168.1.20)`.

### UI

- A **Users** section in the sidebar (custom icon), after Services/Logs in the order.
- **List:** a table on wide screens and cards below 768 px; search by name; the "Show system
  accounts" toggle; a badge for Administrator and for Locked; "New user" button.
- **A user** opens in a drawer: their groups as chips with a remove button, "Add to group"
  (combobox of existing groups), "Reset password", "Lock" / "Unlock", "Delete user".
- **New user** is a drawer form: user name, full name, password with a show/hide toggle and a
  "Generate" button, groups (checkboxes, admin groups marked).
- Every state: loading, empty ("Only system accounts here. Create the first user."), error,
  not-elevated banner, success toast. Untrusted names render with `textContent` only.

### Testing

- Unit tests per OS with a fake command runner: the exact argument lists, that no password reaches
  an argument list, validation, safeguards, and the parsers (fixtures of real `getent`, `getent shadow`,
  `dscl` output).
- Contract tests for the API shape and the refusals (not elevated, feature off, bad names, needs
  HTTPS, last admin, current user) run everywhere.
- A live suite, only when `SA_USERS_LIVE=1` and elevated (the CI runners have passwordless sudo),
  creates a throwaway `sa-test-<random>` user, walks every action, and always deletes it.
- Pester for the Windows backend; Playwright for the UI with the API stubbed.

### Milestone and order (the user's choice)

Built **next**, as its own milestone **0.7 Users and groups** brought forward: the macOS/Linux
backend and the web page first. The Windows half follows with the Windows server (plan tasks 6–8
of 0.2); until then the Windows script answers the users endpoints with `501 not_built_yet`, and
the contract suite marks those tests as expected to skip for `SA_SERVER=ps`, recorded as a waiver
in `.claude-standards` that ends when the Windows half lands.

### Windows notes *(builder check; my calls)*

- The password must stay in process on Windows PowerShell 5.1 and PowerShell 7 alike. In PS 7 the
  LocalAccounts cmdlets run out of process, so the Windows half uses a method that works in both
  in process (the `WinNT://` ADSI provider) wherever a password is involved.
- Deleting with "delete home folder" when the user never signed in (no profile) is not an error.

## Decisions after the builder check

The user chose: build now with Windows later; no Mac admin password (token-less users, resets
refused for token holders); locking offers to end open sessions, ticked by default. My calls are
marked *(my call)* above: who counts as the current user under `sudo`, that `root` and the
built-in Administrator don't count as the last admin, new Windows users always join `Users`, and
an in-process password method for PowerShell 7.

## Left to the builder

- Exact parsing of each tool's output, and the macOS prompt text `sysadminctl` prints.
- Whether `pwpolicy disableuser` still works on the current macOS, or the `;DisabledUser;`
  AuthenticationAuthority entry is needed instead (check on the current release, keep one method).
- Whether `sysadminctl` running as root still asks for an admin password, and how to answer it.
- The icon, and table versus card details.
