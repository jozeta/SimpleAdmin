# Users and Groups Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Users section that lists local users and groups and lets an administrator create users, change group membership, reset passwords, lock and unlock (optionally ending open sessions) and delete users, on macOS and Linux.

**Architecture:** A platform-neutral `Accounts` service (validation, safeguards, roll-back) sits in front of one backend per OS (`LinuxBackend`, `MacBackend`) that runs the system's account tools through an injectable `Runner`, so every command is unit-tested as an exact argument list. The server exposes it under `/api/users`; the web app gets a Users section built on Låda Glass drawers, confirm dialogs, combobox and toasts. Windows answers nothing yet (its server is not built); a recorded waiver covers the gap.

**Tech Stack:** Python ≥ 3.9 standard library (`subprocess`, `pty`, `os`, `pwd`/`grp` only as fallbacks), plain JS modules, Låda Glass 2.6.0, unittest, the contract harness, Playwright.

**Spec:** `docs/superpowers/specs/2026-12-18-users-and-groups-design.md` (extends `docs/superpowers/specs/2026-12-17-simpleadmin-design.md`)

## Global Constraints

- Standard library only; never edit `dist/` by hand (`python3 build.py`, commit the rebuilt files with the change).
- System tools run as argument lists with absolute paths (resolve once from `/usr/sbin`, `/usr/bin`, `/sbin`, `/bin`), never through a shell.
- A password never appears in an argument list, a log line, the console, an error message or a response.
- User name: POSIX `^[a-z_][a-z0-9_-]{0,31}$`. Full name: at most 64 characters, no control characters, no `:` and (my call, GECOS sub-field separator) no `,`. Password: 1–256 characters, no newline or NUL.
- Admin groups: Linux `sudo`, `wheel`, `admin`; macOS `admin`. `root` doesn't count toward `last_admin`.
- "Current user" = the effective user and, under sudo, `SUDO_USER`.
- Error codes, exactly: `not_elevated` (403), `feature_off` (403), `needs_https` (403), `bad_request` (400), `no_such_user` (404), `exists` (409), `is_current_user` (409), `last_admin` (409), `has_secure_token` (409), `system_refused` (502, with the tool's message, password-free).
- Feature key `users` in `FEATURES`, default `True`; the section is hidden and `/api/users*` answers `403 feature_off` when it is `False`.
- Console line per change, e.g. `User alice created (from 192.168.1.20)`; never a password.
- UI renders every name with `textContent`; every screen has loading, empty, error and success states; responsive from 375 px; touch targets ≥ 44 px.

## Review Focus

- A create that half-succeeds (user made, then the password or a group add fails) must roll back by deleting the new user and report the failure, never leave an account with no password. → Task 2 `test_create_rolls_back_on_password_failure`, `test_create_rolls_back_on_group_failure`.
- A new user name that already exists as a group (Linux `useradd` makes a same-named group and fails if one exists; e.g. `admin`) must give `409 exists`, not a raw tool error. → Task 2 `test_create_refuses_name_of_existing_group`.
- An action on a user deleted elsewhere since the page loaded must give `404 no_such_user`, and the page must refresh its list. → Task 2 `test_unknown_user_is_404`; Task 6 `stale user refreshes the list`.
- A missing tool (a minimal container without `gpasswd`, a macOS without `pwpolicy`) must give `system_refused` naming the tool, never a traceback. → Task 3 `test_missing_tool_is_system_refused`.
- Ending sessions for a user with none open is not an error. → Task 3 `test_end_sessions_with_none_is_ok`, Task 4 likewise.

---

### Task 1: The `users` feature key, validation and account records

**Files:**
- Create: `src/py/45-accounts.py`
- Modify: `src/py/10-settings.py` (`FEATURE_NAMES`), `src/templates/head.py`, `src/templates/head.ps1` (FEATURES gains `"users": True` / `users = $true`), `README.md` (Configuration table, FEATURES row)
- Test: `tests/py/test_accounts.py`, `tests/py/test_settings.py`

**Interfaces:**
- Produces: `User` (dataclass: `name: str, full_name: str, id: int, groups: List[str], locked: Optional[bool], admin: bool, system: bool, current: bool`, `to_json() -> dict`), `Group` (`name, id, members: List[str], admin: bool, system: bool`, `to_json()`), `AccountError(Exception)` with `status: int, code: str, message: str`, `validate_name(s) -> str`, `validate_full_name(s) -> str`, `validate_password(s) -> str` (each raises `AccountError(400, "bad_request", …)`), `ADMIN_GROUPS: Dict[str, Tuple[str, ...]]` keyed `"linux"`, `"darwin"`, `current_user_names() -> Set[str]`.

- [ ] Tests: `test_settings_has_users_feature` (default True; `FEATURES={"users": False}` loads); `test_validate_name` (accepts `alice`, `_svc`, `a-b_1`; refuses `Alice`, `1abc`, `a b`, 33 chars, `""`, `"root;rm"`); `test_validate_full_name` (accepts `Åsa Öberg`; refuses 65 chars, `a:b`, `a,b`, `"a\nb"`); `test_validate_password` (accepts 1 and 256 chars and `"pa ss:wörd"`; refuses `""`, 257 chars, `"a\nb"`, `"a\x00b"`); `test_error_messages_never_echo_password` (the `AccountError` from a bad password doesn't contain it); `test_current_user_names_includes_sudo_user` (env `SUDO_USER=alice`, euid name root → `{"root", "alice"}`).
- [ ] Run `python3 -m unittest tests.py.test_accounts tests.py.test_settings`; expect failures (no module part yet).
- [ ] Implement in `src/py/45-accounts.py` and the settings/template changes; `python3 build.py`.
- [ ] Run the two test modules plus `tests/test_build.py`; expect OK. Commit with the rebuilt `dist/`.

### Task 2: The `Accounts` service: safeguards and roll-back

**Files:**
- Modify: `src/py/45-accounts.py`
- Test: `tests/py/test_accounts.py`

**Interfaces:**
- Consumes: Task 1.
- Produces: the backend protocol every OS implements — `list_users() -> List[User]`, `list_groups() -> List[Group]`, `create_user(name, full_name, password) -> None`, `delete_user(name, keep_home: bool)`, `add_to_group(name, group)`, `remove_from_group(name, group)`, `set_password(name, password)`, `lock(name)`, `unlock(name)`, `end_sessions(name)`, `has_secure_token(name) -> bool` (False off macOS), `filevault_on() -> bool` (False off macOS); all raise `AccountError(502, "system_refused", …)` on tool failure. And `Accounts(backend)` with `snapshot() -> dict` (`{"users": […], "groups": […]}` as JSON-ready), `create(name, full_name, password, groups)`, `change_groups(name, add, remove)`, `reset_password(name, password)`, `set_locked(name, locked, end_sessions: bool)`, `delete(name, keep_home)`.

- [ ] Tests with a `FakeBackend` (in the test file) recording calls: `test_unknown_user_is_404`; `test_unknown_group_is_400`; `test_create_refuses_existing_user` and `test_create_refuses_name_of_existing_group` (409 `exists`); `test_create_calls_in_order` (create_user, then add_to_group per group); `test_create_rolls_back_on_password_failure` and `test_create_rolls_back_on_group_failure` (delete_user(name, keep_home=False) called, original error re-raised); `test_current_user_cannot_be_locked_or_deleted` (409 `is_current_user`); `test_last_admin_cannot_be_locked_deleted_or_removed` (two admins → allowed; one enabled admin + one locked → 409 `last_admin`; `root` in `sudo` doesn't count); `test_reset_refused_for_secure_token_holder` (409 `has_secure_token`); `test_lock_ends_sessions_only_when_asked`; `test_unlock_never_ends_sessions`.
- [ ] Run; expect failures. Implement `Accounts`. Run; expect OK. Rebuild, commit.

### Task 3: Linux backend

**Files:**
- Create: `src/py/46-accounts-linux.py`
- Test: `tests/py/test_accounts_linux.py`, fixtures `tests/py/fixtures/getent_passwd.txt`, `getent_group.txt`, `passwd_S.txt`, `login_defs.txt`

**Interfaces:**
- Consumes: Task 2's protocol.
- Produces: `Runner` (callable `run(argv: List[str], input: Optional[str] = None, timeout: float = 30) -> Tuple[int, str, str]`; the default uses `subprocess.run` with an env of `LC_ALL=C`), `find_tool(name) -> Optional[str]`, `LinuxBackend(runner=Runner())`, parsers `parse_getent_passwd(text, uid_min)`, `parse_getent_group(text)`, `parse_passwd_status(text) -> Optional[bool]`, `read_uid_min(text) -> int` (default 1000).

- [ ] Tests with a `FakeRunner` that records argv and input and returns canned output: exact argument lists for every action, per the spec's table — `useradd -m -c <full> <name>`; `chpasswd` with input `"<name>:<password>\n"`; `gpasswd -a`/`-d <name> <group>`; `usermod -L -e 1 <name>` / `usermod -U -e "" <name>`; `loginctl terminate-user <name>`, and when `loginctl` is missing or fails, `pkill -KILL -u <name>`; `userdel [-r] <name>`. `test_password_never_in_argv` (every recorded argv over a full create + reset + lock walk is free of the password). Parsers against the fixtures (system accounts by `UID_MIN`, nologin shells, groups and members, admin flags, locked from `passwd -S` = `L`/`LK`; `None` when not root). `test_missing_tool_is_system_refused` (`find_tool` returns None → `AccountError` 502 naming the tool). `test_end_sessions_with_none_is_ok` (`pkill` exit code 1, meaning "no processes", is success). `test_tool_failure_message_has_no_password`.
- [ ] Run; expect failures. Implement. Run; expect OK. Rebuild, commit.

### Task 4: macOS backend

**Files:**
- Create: `src/py/47-accounts-macos.py`
- Test: `tests/py/test_accounts_macos.py`, fixtures `tests/py/fixtures/dscl_users.txt`, `dscl_groups.txt`, `dscl_read_user.txt`, `securetoken_status.txt`

**Interfaces:**
- Consumes: Tasks 2–3 (`Runner`, `find_tool`).
- Produces: `run_with_prompt(argv, answer: str, timeout=30) -> Tuple[int, str]` (spawns argv on a `pty`, writes `answer + "\n"` to each password prompt it sees, returns exit code and output with the answer removed), `MacBackend(runner=Runner(), prompt_runner=run_with_prompt)`, parsers `parse_dscl_list(text) -> List[Tuple[str, int]]`, `parse_dscl_groups(text) -> Dict[str, List[str]]`.

- [ ] Tests: exact argv for `sysadminctl -addUser <name> -fullName <full> -password -` (answer = password), `sysadminctl -resetPasswordFor <name> -newPassword -`, `dseditgroup -o edit -a|-d <name> -t user <group>`, `pwpolicy -u <name> disableuser|enableuser`, `sysadminctl -deleteUser <name> [-keepHome]`, `pkill -KILL -u <name>`; `has_secure_token` from `sysadminctl -secureTokenStatus <name>` output (fixture: "ENABLED"/"DISABLED"); `filevault_on` from `fdesetup isactive` (exit 0 = on, 1 = off, works without root); system accounts (`_` prefix or UID < 500); `test_password_never_in_argv`; `test_run_with_prompt_answers_a_real_prompt` (a real `pty` run of `sys.executable -c "import getpass; print('got', getpass.getpass('Password:') == 'pw1')"` returns 0 and output containing `got True`, and the output never contains `pw1`); `test_end_sessions_with_none_is_ok`.
- [ ] Run; expect failures. Implement. Run; expect OK. Rebuild, commit.
- [ ] Builder checks left by the spec, on this Mac (non-destructive, no user created): `sysadminctl` usage text for the prompt wording; `which pwpolicy`. Record what was found in the task report; the live suite (Task 7) proves the rest.

### Task 5: Server API

**Files:**
- Modify: `src/py/60-server.py`, `docs/api.md`
- Test: `tests/py/test_server_helpers.py`, `tests/contract/test_api.py`

**Interfaces:**
- Consumes: `Accounts`, the backends.
- Produces: routes `GET /api/users`; `POST /api/users` `{name, full_name, password, groups}` → 201 `{user}`; `POST /api/users/<name>/groups` `{add, remove}` → 200 `{user}`; `POST /api/users/<name>/password` `{password}` → 204; `POST /api/users/<name>/lock` `{locked, end_sessions}` → 204; `POST /api/users/<name>/delete` `{keep_home}` → 204. `GET /api/users` answers `{elevated, filevault, users, groups}`. `make_accounts() -> Accounts` picks the backend by `sys.platform`.

- [ ] Unit tests: `test_users_route_matches_actions` (pattern `^/api/users/([a-z_][a-z0-9_-]{0,31})/(groups|password|lock|delete)$`; anything else → 404); `test_password_needs_https_unless_loopback` (`needs_https(https=False, client="192.168.1.5")` True; loopback or HTTPS False); `test_change_logs_one_console_line_without_password`.
- [ ] Contract tests (run unprivileged everywhere): `test_users_list_shape` (keys and types; `elevated` false; at least the current user present); `test_users_changes_need_elevation` (each POST → 403 `not_elevated`); `test_users_feature_off` (`FEATURES={"users": False}` → 403 `feature_off` on GET and POST); `test_users_bad_input_is_400_before_elevation` is **not** wanted — elevation is checked first so an unprivileged client learns nothing; assert 403 instead; `test_users_need_origin_and_header` (POST without `X-SimpleAdmin` → 403 `bad_origin`). Skip the class for `SA_SERVER=ps` with the reason "Windows users backend not built yet (waiver in .claude-standards)".
- [ ] Run; expect failures. Implement: the pattern route (still behind session, Origin/header, feature, idle rules), `403 not_elevated` when `os.geteuid() != 0`, `needs_https`, the error mapping (`AccountError` → its status/code/message), the console line. Update `docs/api.md` with the table and codes from the spec. Run unit + contract suites twice; expect OK. Rebuild, commit.

### Task 6: The Users section in the web app

**Files:**
- Create: `src/ui/js/users.js`, `src/ui/icons/users.svg`
- Modify: `src/ui/js/shell.js` (section `{ id: "users", label: "Users", icon: "users", feature: "users" }` after Logs), `src/ui/js/api.js` (helpers), `src/ui/app.css`, `src/ui/index.html` if a module list needs it
- Test: `tests/ui/users.spec.js` (API stubbed with `page.route`)

**Interfaces:**
- Consumes: Task 5's API.
- Produces: `mountUsers(page, {api, system})`.

- [ ] Playwright tests: `lists users and hides system accounts until toggled`; `table at 1280 px, cards at 375 px, no sideways scroll`; `not elevated shows the banner and disables actions` (banner text "Run SimpleAdmin as administrator / root to manage users"); `create user sends name, full name, password and groups, then shows the success toast` (and the request body is the only place the password appears: not in the DOM after success); `adding to an admin group asks for the extra confirmation` ("This gives <name> full control of this computer."); `delete needs the user name typed`; `lock offers "Also end their open sessions now", ticked`; `409 last_admin shows its message`; `stale user refreshes the list` (404 `no_such_user` → list reloaded, toast); `on a Mac with FileVault on, the new-user form says the new user can't unlock FileVault at startup`; `empty state when only system accounts` ("Only system accounts here. Create the first user."); `feature off hides the section`.
- [ ] Run; expect failures. Implement with Låda Glass `drawer`, `confirm`, `combobox`, `toast`, `.lg-state`; names via `textContent` only; password field with show/hide and Generate (crypto.getRandomValues, 16 characters). Draw the users icon in the house style (24 px, stroke 1.7). Run Playwright and `npx eslint src/ui`; expect pass. `SA_SHOTS=1` screenshots for the README (users list, light and dark, 1280 and 375). Rebuild, commit.

### Task 7: Live suite, docs and the Windows waiver

**Files:**
- Create: `tests/live/__init__.py`, `tests/live/test_users_live.py`
- Modify: `README.md` (Users how-to, screenshot grid, FEATURES row), `CHANGELOG.md` (Unreleased), `CLAUDE.md` (status, layout `45-47`, live-suite command), `docs/superpowers/specs/2026-12-17-simpleadmin-design.md` (milestone 0.7 brought forward, Users in the feature list), `.claude-standards` (waiver: "Windows users backend: not built until the Windows server exists; contract tests skip for ps; ends when Windows lands (decided 2026-12-18)")

- [ ] `tests/live/test_users_live.py`: skipped unless `SA_USERS_LIVE=1` and root. Creates `sa-test-<6 random lowercase>` with a random password, then checks through `Accounts(make backend)`: listed with its full name; add to and remove from a non-admin group made for the test (Linux `groupadd`, macOS `dseditgroup -o create`) and removed after; reset password; lock (with end sessions) shows `locked` true; unlock; delete with `keep_home=False` and the home folder is gone. `addCleanup` deletes the user and group whatever fails.
- [ ] Run unprivileged: `python3 -m unittest tests.live.test_users_live` → skipped with its reason. The live run needs root: `sudo SA_USERS_LIVE=1 python3 -m unittest tests.live.test_users_live`, asked of the user, not run by the implementer.
- [ ] Docs as listed; `python3 build.py --check`; full suite (unit, contract ×2, Playwright, ruff, eslint). Commit.
