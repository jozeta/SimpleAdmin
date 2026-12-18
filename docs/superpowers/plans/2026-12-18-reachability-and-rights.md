# Reachability Indicator and Admin-Rights Rule Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The dashboard shows whether SimpleAdmin can be reached from the local network and from the internet. Every action that needs administrator rights follows one shared rule: greyed out, with a lock and an explanation.

**Architecture:** A pure function `reachability(settings, ips)` in the stats part works out the answer from the settings and the cached local addresses; it is never answered by an outside service. `/api/system` carries it as `reach`. The dashboard's system card shows two status lines. The Users section's guard logic moves into a shared `src/ui/js/rights.js` that every future section uses.

**Tech Stack:** Python ≥ 3.9 standard library (`ipaddress`), plain JS modules, Låda Glass 2.6.0, unittest, Playwright.

**Spec:** `docs/superpowers/specs/2026-12-18-reachability-and-rights-design.md` (approved 2026-12-18), within `docs/superpowers/specs/2026-12-17-simpleadmin-design.md`.

## Global Constraints

- Standard library only; no network request to any outside host to decide reachability.
- Untrusted data rendered with `textContent` only; no `innerHTML`; CSP and Trusted Types unchanged.
- Each status line pairs an icon with words, never colour alone. Responsive from 375 px, 44 px targets, dark and light.
- Copy, verbatim:
  - LAN: "Reachable at <url>" / "Reachable on your network" (no address known) / "Not reachable from other devices"
  - Internet: "Blocked by your settings" (good) / "Reachable: this computer has a public address" (warning) / "Only through a port forward on your router" (neutral)
  - Rights toast: "This needs administrator rights. Start SimpleAdmin as administrator (Windows) or with sudo (macOS/Linux)."
- Non-public address ranges: `PRIVATE_NETWORKS` (10/8, 172.16/12, 192.168/16, 127/8, ::1, 169.254/16, fe80::/10, fc00::/7) plus 100.64.0.0/10 (CGNAT).
- `dist/` is rebuilt by `build.py` and committed with the change; never edited by hand.
- Windows: `docs/api.md` documents `reach`. The Windows server implements it when it is built (it doesn't exist yet).

## Review Focus

1. `ALLOWED_NETWORKS = ["0.0.0.0/0"]` or `["::/0"]` (open to everyone) must not read as "Blocked by your settings".
2. A home machine with a global IPv6 address (common) and the default allow-list must read "Blocked by your settings", not "Reachable".
3. A CGNAT address (100.64.x.x) is not public.
4. `BIND` set to one specific LAN address: the URL shows that address, not another interface's.
5. An allow-list that admits only this computer (e.g. `["127.0.0.1/32"]`) with `BIND = "0.0.0.0"`: the LAN line must not claim "Reachable".

---

### Task 1: `reachability()` and `/api/system.reach`

**Files:**
- Modify: `src/py/40-stats.py` (new function next to `system_info`; `system_info` adds `"reach"`)
- Modify: `docs/api.md` (`/api/system` gains `reach`)
- Test: `tests/py/test_stats.py` (class `ReachabilityTests`), `tests/contract/test_api.py` (`reach` key shape)

**Interfaces:**
- Produces: `reachability(settings, ips: List[str]) -> dict`, which returns
  `{"lan": {"reachable": bool, "url": Optional[str]}, "internet": "blocked" | "exposed" | "port_forward_only"}`.
  `system_info()` sets `body["reach"] = reachability(settings, ips)` from the same `ips` it reports.

- [ ] **Step 1: Write the failing tests.** Build the settings with the existing helper in `test_stats.py`/`test_settings.py` (or `Settings(...)` directly); pass `ips` explicitly.

```python
class ReachabilityTests(unittest.TestCase):
    def test_default_private_allow_list_blocks_internet(self):   # ["private"], ips ["192.168.0.195"]
        r = reachability(cfg(bind="0.0.0.0"), ["192.168.0.195"])
        assert r == {"lan": {"reachable": True, "url": "https://192.168.0.195:8443"}, "internet": "blocked"}
    def test_global_ipv6_with_private_allow_list_is_blocked(self):  # Review Focus 2
        assert reachability(cfg(), ["192.168.0.195", "2a01:4f8::1"])["internet"] == "blocked"
    def test_open_allow_list_with_public_address_is_exposed(self):  # Review Focus 1
        assert reachability(cfg(nets=["0.0.0.0/0"]), ["203.0.113.7"])["internet"] == "exposed"
        assert reachability(cfg(nets=["::/0"]), ["2a01:4f8::1"])["internet"] == "exposed"
    def test_open_allow_list_without_public_address_needs_port_forward(self):
        assert reachability(cfg(nets=["0.0.0.0/0"]), ["192.168.0.195"])["internet"] == "port_forward_only"
    def test_cgnat_is_not_public(self):                               # Review Focus 3
        assert reachability(cfg(nets=["0.0.0.0/0"]), ["100.64.3.4"])["internet"] == "port_forward_only"
    def test_loopback_bind_is_only_this_computer(self):
        r = reachability(cfg(bind="127.0.0.1"), ["192.168.0.195"])
        assert r == {"lan": {"reachable": False, "url": None}, "internet": "blocked"}
    def test_specific_bind_address_is_the_url(self):                  # Review Focus 4
        r = reachability(cfg(bind="10.0.0.5"), ["192.168.0.195", "10.0.0.5"])
        assert r["lan"]["url"] == "https://10.0.0.5:8443"
    def test_loopback_only_allow_list_is_not_lan_reachable(self):     # Review Focus 5
        r = reachability(cfg(bind="0.0.0.0", nets=["127.0.0.1/32"]), ["192.168.0.195"])
        assert r["lan"]["reachable"] is False and r["internet"] == "blocked"
    def test_no_known_address_has_no_url(self):
        assert reachability(cfg(), [])["lan"] == {"reachable": True, "url": None}
    def test_ipv6_url_is_bracketed_and_http_when_https_off(self):
        assert reachability(cfg(https=False), ["fd00::5"])["lan"]["url"] == "http://[fd00::5]:8443"
```

Contract (`tests/contract/test_api.py`): `GET /api/system` has `reach.lan.reachable` (bool), `reach.lan.url` (str or null) and `reach.internet` in the three values.

- [ ] **Step 2: Run, expect failures.** `python3 build.py && python3 -m unittest tests.py.test_stats` gives an ImportError/NameError for `reachability`.

- [ ] **Step 3: Implement `reachability(settings, ips)` in `src/py/40-stats.py`.** The rules, in order:
  - **Loopback bind:** `bind` in ("127.0.0.1", "::1", "localhost") gives LAN unreachable with no URL, and internet `"blocked"`.
  - **Allow-list admits a LAN address:** some `allowed_networks` entry is not a subnet of 127/8 or ::1/128.
    - If not, LAN is unreachable and internet is `"blocked"`.
  - **LAN URL:** the bind address if it's a specific non-wildcard address; otherwise the first IPv4 in `ips`, then the first non-link-local IPv6.
    - Scheme `https` if `settings.https`, else `http`. IPv6 addresses go in `[...]`. Use `settings.port`.
    - With no candidate address, the URL is `None`.
  - **Allow-list admits a public address:** an `allowed_networks` entry is not a subnet (`subnet_of`, same version only) of any non-public range: `PRIVATE_NETWORKS` plus `100.64.0.0/10`.
    - If no entry admits public addresses, internet is `"blocked"`.
  - **Internet when public addresses are admitted:** `"exposed"` if any address in `ips` is public, meaning outside every non-public range and with `is_global` true. Otherwise `"port_forward_only"`.

- [ ] **Step 4: Wire it into the server.** `system_info` adds `"reach"` from the same `ips` it reports. Document it in `docs/api.md` under `/api/system`: the shape and the three internet values, and that the server works it out from its own settings and addresses with no outside request.

- [ ] **Step 5: Run.** `python3 build.py && python3 -m unittest discover -s tests -t .` and `SA_SERVER=py python3 -m unittest tests.contract.test_api` give OK. `.venv/bin/ruff check .` is clean. `python3 build.py --check` passes.

- [ ] **Step 6: Commit** `src/py/40-stats.py`, the tests, `docs/api.md` and the rebuilt `dist/`, with the message "Report local-network and internet reachability in /api/system".

### Task 2: The two status lines on the dashboard

**Files:**
- Modify: `src/ui/js/dashboard.js` (the system card), `src/ui/app.css`; icons in `src/ui/icons/` if the house set lacks them (24 px, stroke 1.7)
- Test: `tests/ui/dashboard.spec.js`; `tests/ui/screenshots.spec.js` (re-shoot the dashboard)

**Interfaces:**
- Consumes: `system.reach` from Task 1. A missing `reach` (an older server) hides both lines.

- [ ] **Step 1: Write the failing Playwright tests.** Stub `/api/system` with the existing `rewrite` helper.
  - `shows the local address when reachable`: the "Local network" line reads "Reachable at https://192.168.0.195:8443".
  - `only from this computer`: with `lan.reachable` false, the line reads "Not reachable from other devices".
  - `reachable on your network without an address`: with `url` null, the line reads "Reachable on your network".
  - `internet blocked / exposed / port forward`: the "Internet" line shows each verbatim copy. Each state carries a status class (good, warning, neutral) and a visible icon, so meaning never rests on colour alone.
  - `missing reach hides the lines`.
  - `no sideways scroll at 375 px` with the longest URL (an IPv6 address): the line wraps.

- [ ] **Step 2: Run, expect failures.** `npx playwright test tests/ui/dashboard.spec.js`.

- [ ] **Step 3: Implement.** Add two `dt`/`dd` rows to the system card's `lg-kv` list: "Local network" and "Internet".
  - Each `dd` holds an icon and the text, set with `textContent`.
  - Use Låda Glass's status/badge styling if it has one (read `vendor/lada-glass/2.6.0/`). Otherwise add `.sa-reach-good`, `.sa-reach-warn` and `.sa-reach-neutral` using the existing status tokens.

- [ ] **Step 4: Run.** The dashboard spec passes, the full `npx playwright test` passes, `npx eslint src/ui` is clean and `python3 build.py --check` passes. Re-shoot with `SA_SHOTS=1`, read the dashboard PNGs and fix anything that looks off.

- [ ] **Step 5: Commit** the UI, tests, screenshots and rebuilt `dist/`, with the message "Show local-network and internet reachability on the dashboard".

### Task 3: One admin-rights rule for every section

**Files:**
- Create: `src/ui/js/rights.js`
- Modify: `src/ui/js/users.js` (use it; delete its private guard code), `docs/superpowers/specs/2026-12-17-simpleadmin-design.md` (UI rules), `README.md`, `CHANGELOG.md` (Unreleased), `CLAUDE.md` (UI rule line)
- Test: `tests/ui/users.spec.js` must stay green unchanged. A rename of an internal selector is the only allowed edit.

**Interfaces:**
- Produces: `NEEDS_ADMIN` (the verbatim toast text) and `createGuards({ elevated: () => boolean, loaded?: () => boolean, onNotLoaded?: () => void }) -> { guard(btn, run, block?), sync() }`.
  - `guard` greys `btn` with `aria-disabled="true"` and a lock icon while `!elevated()`. Activating it then shows the `NEEDS_ADMIN` toast with `type: "bad"` and does nothing else.
  - `block(): string | null` gives a per-button reason (e.g. the current user). That reason is toasted instead.
  - `sync()` re-applies the state after the rights or the data change.
- Consumes: Låda Glass `toast`. The lock icon comes from the existing icon helper.

- [ ] **Step 1: Run the users spec as the baseline.** `npx playwright test tests/ui/users.spec.js` passes (19+ tests).
- [ ] **Step 2: Move the guard logic into `rights.js`.** It stays the same behaviour, including the not-loaded case ("Users couldn't be loaded. Try Retry." stays in `users.js`, passed through `onNotLoaded`). `users.js` imports it.
- [ ] **Step 3: Run.** The users spec is unchanged and green, the full Playwright run is green, `npx eslint src/ui` is clean, and `python3 build.py` then `python3 build.py --check` pass.
- [ ] **Step 4: Docs.**
  - The main spec's UI rules gain the admin-rights rule from the design ("greyed with a lock via aria-disabled; activating explains; a section where nothing works without rights shows a banner; the server still answers 403 not_elevated").
  - CLAUDE.md's UI rule line names `rights.js`.
  - CHANGELOG Unreleased gets entries for reachability and for the shared rule.
  - README: the dashboard description mentions the two lines, and the How-to says what each internet state means and how to change it (`ALLOWED_NETWORKS`, `BIND`).
- [ ] **Step 5: Commit** with the message "Share the admin-rights rule across sections; document reachability".
