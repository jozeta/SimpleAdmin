# Reachability indicator and admin-rights rule (short design)

Status: approved 2026-12-18.

## Intent

Two requests from the owner:

1. The dashboard shows whether SimpleAdmin can be reached from the local network and from the internet.
2. Functions that can't work under the account SimpleAdmin runs as are greyed out. Using one shows an error that says it's a permissions problem.

Why: SimpleAdmin is remote code execution by design. The owner should see at a glance who could reach it. Admin-only actions should never fail silently or look as if they might work.

## Approaches

- **Reachability, local check only (chosen).** The server works out the answer from its own settings and network addresses. Nothing is sent to an outside service. This keeps the "no third-party requests" rule.
- Reachability via an outside test (rejected). A button would ask an outside service to connect back. The answer would be definite, but it sends the IP address and port to a third party.
- **Rights, one rule for the whole app (chosen)** rather than a decision per screen, so every section behaves the same.

## Design

### Reachability (dashboard, system card)

`/api/system` gains `reach: {lan, internet}`. Both backends work it out from `BIND`, `ALLOWED_NETWORKS`, `PORT` and the machine's interface addresses:

- **Local network**
  - `lan: {reachable: true, url: "https://192.168.0.195:8443"}` when bound to a non-loopback address.
  - Otherwise `{reachable: false}`, shown as "Not reachable from other devices".
- **Internet**, the first case that applies:
  1. `blocked`: `ALLOWED_NETWORKS` admits no public addresses (the default). Shown as "Blocked by your settings" (good).
  2. `exposed`: the machine has a public interface address and the allow-list admits public addresses. Shown as "Reachable: this computer has a public address" (warning).
  3. `port_forward_only`: private addresses only, and the allow-list admits public addresses. Shown as "Only through a port forward on your router" (neutral).
- Each line pairs an icon with text, never colour alone.
- The value is worked out at start-up and refreshed with `/api/system`.

### Admin-rights rule (all sections)

- An action that needs administrator or root rights, while SimpleAdmin runs without them:
  - is shown greyed with a lock icon, using `aria-disabled`, so it stays focusable
  - on activation shows an error toast: "This needs administrator rights. Start SimpleAdmin as administrator (Windows) or with sudo (macOS/Linux)."
- A section where nothing works without rights also shows a banner at the top.
- The server still answers `403 not_elevated`; the UI rule only explains it before the user tries.
- The Users section already follows this (ruling R12). Services, updates and power adopt it when they're built. The main spec's UI rules gain this rule.

## Left to the builder

- Which interface addresses count as public: not RFC 1918, not loopback, not link-local, not CGNAT 100.64/10, not ULA fc00::/7.
- The exact icon set.
