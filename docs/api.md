# SimpleAdmin API contract

Both servers (`dist/simpleadmin.py` and `dist/simpleadmin.ps1`) implement exactly this API. The
black-box suite in `tests/contract/` is the acceptance gate for both:

```sh
SA_SERVER=py python3 -m unittest tests.contract.test_api -v
SA_SERVER=ps python3 -m unittest tests.contract.test_api -v   # needs PowerShell (SA_PWSH=1 for pwsh)
```

## General

- All JSON is UTF-8. Errors are `{"error": "<code>", "message": "<plain words>"}`.
- The session cookie is `sa_session`, with `HttpOnly; SameSite=Strict; Path=/`, plus `Secure` when
  HTTPS is on. The session lives in memory only.
- Requests that change state (every `POST`) need a valid session (except login), an `Origin` of
  `<scheme>://<an allowed host>:<PORT>` (see "Allowed hosts"), and `X-SimpleAdmin: 1`. Failures give
  `401 not_logged_in` or `403 bad_origin`.
- **Activity rule:** every authenticated HTTP request resets the idle timer. WebSocket traffic never
  does (terminal input will, in 0.4).

## Allowed hosts

Every request, HTTP or a WebSocket handshake, is checked right after the network allow-list and
before routing: the `Host` header must name this server and carry its port. This stops DNS
rebinding, where a foreign name resolves to the server's address.

- Allowed names, compared case-insensitively with one trailing dot dropped: `localhost`,
  `127.0.0.1`, `[::1]`, the machine's hostname, `<hostname>.local` (on macOS the short name before
  the first dot plus `.local`), every LAN address the server found at start-up, and the `BIND`
  address when it is a specific one. They are the names in the certificate and are worked out
  once at start-up.
- The port must equal `PORT` (it may be left out only when `PORT` is the scheme's default).
- A missing or other `Host` gets `403 {"error": "bad_host", ...}` under `/api/` and a plain-text 403
  elsewhere, and the connection is closed.
- `Origin`, where required, must be `<scheme>://` plus a host that passes the same check.

## Connection limits

- At most 64 connections are open at once; a new connection beyond that is closed at once.
- The TLS handshake plus the request line and headers must arrive within 15 s of the connection
  (or, on a kept-alive connection, of the previous response); otherwise the connection is closed.
  Each read also times out after 10 s.
- JSON request bodies are capped at 64 KiB (`413 too_large`); malformed JSON gives
  `400 bad_request`.

## Security headers

On every response: `Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self';
img-src 'self' data:; font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self';
frame-ancestors 'none'; object-src 'none'; require-trusted-types-for 'script'` (one line),
`X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`. Responses under `/api/*` also send
`Cache-Control: no-store`.

## Endpoints

| Method and path | Auth | Result |
| --- | --- | --- |
| `GET /` and `GET /assets/<path>` | none | The embedded bundle, with the security headers. |
| `GET /api/session` | none | `{authenticated, version}` |
| `POST /api/login` `{password}` | origin + header | `200 {ok:true}` and sets the cookie; `401 wrong_password`; `429 too_many_attempts {retry_after}` |
| `POST /api/logout` | session | `204` |
| `GET /api/system` | session | `{hostname, os, os_version, uptime_s, ips[], elevated, version, idle_timeout_s, features{}}` |
| `GET /api/stats` | session | `{ts, cpu_pct, mem:{total, used}, disks:[{mount, total, used}], idle_remaining_s}` |
| `POST /api/keepalive` | session | `204` |
| `POST /api/stop` | session | `202`; the process exits within 3 s, even with WebSockets open |
| `WS /ws/stats` | session + `Origin` at the handshake | A stats object (as `/api/stats`) every 2 s; closed with code 1008 within 1 s of the session ending (logout) |

`POST /api/login` also needs the `Origin` and `X-SimpleAdmin: 1` checks: without the header, or with a
foreign `Origin`, it gives `403 bad_origin` even with the right password (login is only exempt from
the session requirement).

`/api/system` fields: `idle_timeout_s` is `IDLE_TIMEOUT_MINUTES * 60` (default 1800; 0 = never) and
`features` is the `FEATURES` setting (keys `dashboard`, `files`, `editor`, `processes`, `terminal`,
`services`, `logs`, `updates`, `power`, each a boolean).

`GET /api/*` without a session gives `401 not_logged_in`. A WebSocket handshake without a session or
with a foreign `Origin` is refused before the upgrade: `401` without a session, `403` for a foreign
`Origin`.

## Login back-off

The server calls the limiter before it compares the password, so parallel requests cannot beat it.

- The first 5 attempts from an address are allowed, right or wrong (`401 wrong_password` for a wrong
  one).
- The 6th wrong attempt in a row gets `429 too_many_attempts` with `retry_after` (seconds, > 0; 30 at
  first, doubling up to 900). While waiting, even the right password gets `429`.
- A successful login resets the count for that address.
- Global fallback: more than 30 failures across all addresses within 15 minutes makes every attempt
  wait at least 60 s.

## Network allow-list

A connection from an address outside `ALLOWED_NETWORKS` is closed before any HTTP is read or written,
and the console logs it (see below).

## Console output

Both servers print these exact lines; the harness parses them.

- `Listening on https://<address>:<port>` (`http://` when HTTPS is off). One line per address: the
  LAN IPs when `BIND` is `0.0.0.0` or `::`, otherwise just the `BIND` address.
- `Certificate fingerprint (SHA-256): AA:BB:...` (uppercase hex pairs joined by colons; only with
  HTTPS). It is the SHA-256 of the DER certificate the server presents.
- `Ctrl+C to stop`
- Warnings start with `Warning: `. The empty password gives
  `Warning: PASSWORD is empty. Anyone on the allowed networks can log in.`
- `Refused connection from <ip> (not in ALLOWED_NETWORKS)`, at most once per address per 60 s. The
  next line for that address ends with ` (<N> more)`, the number of refusals not printed.
- Fatal errors are `Error: <message>`, with exit code 1 and no traceback. Port in use is exactly:
  `Error: Port <port> is already in use. Change PORT in the settings at the top of this file.`
  If HTTPS is on but no certificate can be made, the error says how to set `HTTPS = False`
  (`$HTTPS = $false` on Windows) and the server does not start.
- On stop: `SimpleAdmin stopped.`

## Idle timeout

`IDLE_TIMEOUT_MINUTES` (0 = never) counts from the last authenticated HTTP request, or from the
moment the server starts listening if there has been none. When it runs out
the server stops, printing `SimpleAdmin stopped.`. `idle_remaining_s` in `/api/stats` is the time
left; reading `/api/stats` is itself an authenticated request and resets the timer, while
`WS /ws/stats` pushes do not.
