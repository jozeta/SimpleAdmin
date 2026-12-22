# EXTRA_HOSTS Implementation Plan

> Executed inline (superpowers:executing-plans): one setting, a few tightly coupled places.

**Goal:** an `EXTRA_HOSTS` setting whose names and addresses join the Host allow-list and the
certificate.

**Spec:** `docs/superpowers/specs/2026-12-18-extra-hosts-design.md`

## Global Constraints

- Standard library only; `dist/` rebuilt by `build.py` and committed with the change.
- Names reach openssl's subjectAltName: only validated, case-folded names and parsed addresses.
- A config without `EXTRA_HOSTS` behaves as `[]`.

## Review Focus

1. `"*.example.com"`, `"host:8443"`, `"https://host"`, `"a,b"`, `"bad name"`, `"-x.com"`, `""` → refused.
2. `"Server.Home.ARPA."` → `server.home.arpa`; `"fe80::1%en0"` → refused (zone).
3. An extra IPv6 address is reachable as `[addr]` in Host.
4. Changing `EXTRA_HOSTS` makes a new certificate that covers the new name.
5. Older config files without the line still start.

### Task 1: setting, validation, allow-list, certificate, console, docs

**Files:** `src/templates/head.py`, `src/py/10-settings.py` (`Settings.extra_hosts`, validation),
`src/py/60-server.py` (`_server_names`, console lines), tests `tests/py/test_settings.py`,
`tests/py/test_server_helpers.py`, README Configuration table and how-to, CHANGELOG, CLAUDE.md
config list.

- [ ] Failing tests: validation (Review Focus 1–2, 5), `_server_names` includes the extra names and
      addresses, `allowed_hosts` admits them (3), certificate inputs include them (4).
- [ ] Implement; `python3 build.py`; unit, contract (`SA_SERVER=py`), ruff, `build.py --check`.
- [ ] Docs; commit.
