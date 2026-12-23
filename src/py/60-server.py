# HTTPS server: routes from docs/api.md, the stats WebSocket, idle timeout and start/stop.
import binascii
import errno
import ipaddress
import json
import math
import os
import re
import select
import signal
import socket
import socketserver
import ssl
import stat
import subprocess
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
       "font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self'; "
       "frame-ancestors 'none'; object-src 'none'; require-trusted-types-for 'script'")
SECURITY_HEADERS = (
    ("Content-Security-Policy", CSP),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
)
COOKIE_NAME = "sa_session"
HEADER_TIMEOUT_S = 10.0
# Absolute limit for the TLS handshake plus the request line and headers (slowloris).
HEADER_DEADLINE_S = 15.0
# Absolute limit for reading a JSON request body once the headers are in.
BODY_DEADLINE_S = 15.0
MAX_JSON_BODY = 64 * 1024
# The editor's save: 1 MiB of text, each byte at most 6 once JSON-escaped (\u0001), plus room.
# a full list of saved commands, every character escaped (\uXXXX), with room for the JSON around it
MAX_COMMANDS_JSON_BODY = COMMANDS_MAX * (COMMAND_NAME_MAX + COMMAND_TEXT_MAX) * 6 + 64 * 1024
MAX_TEXT_JSON_BODY = 6 * MAX_TEXT_BYTES + 64 * 1024
TEXT_BODY_DEADLINE_S = 60.0
UPLOAD_STALL_S = 30.0  # an upload that sends nothing for this long is cut off
_FAILED = object()     # a files call that has already answered with an error
WS_POLL_S = 0.25
WS_SEND_TIMEOUT_S = 2.0
JSON_TYPE = "application/json; charset=utf-8"
FEATURE_OFF_TEXT = "This feature is turned off in the settings (FEATURES)."
BAD_HOST_TEXT = ("This address isn't allowed. Open one of the addresses SimpleAdmin printed "
                 "when it started.")

# Paths that belong to one FEATURES switch; the rest are always on.
FEATURE_PATHS = {"/api/stats": "dashboard", "/ws/stats": "dashboard", "/api/hardware": "dashboard",
                 "/api/security": "security", "/ws/terminal": "terminal", "/ws/logs": "logs",
                 "/api/terminal/commands": "terminal", "/api/power": "power"}
WS_PATHS = ("/ws/stats", "/ws/terminal", "/ws/logs")
# ?auto=1 on these: a page refreshing itself, not activity
AUTO_REFRESH_PATHS = ("/api/processes", "/api/processes/ports", "/api/updates",
                      "/api/updates/job", "/api/security")
# READ_ONLY: the only POSTs answered, an allow-list so that a route added later is refused. They
# sign in or out, keep the server running, stop it, end sessions (all reduce access), or refresh
# the package tools' lists (what reading the waiting updates needs), or stop a running file
# search (it only stops work: searching is reading).
READ_ONLY_POSTS = ("/api/login", "/api/logout", "/api/keepalive", "/api/stop",
                   "/api/sessions/end", "/api/updates/check", "/api/files/search/cancel")
READ_ONLY_WS = ("/ws/stats", "/ws/logs")  # the terminal is off
READ_ONLY_TEXT = "SimpleAdmin runs in read-only mode (READ_ONLY in its settings)."
TERMINAL_SEND_TIMEOUT_S = 30.0  # a slow phone link may take a while to take a burst of output
TERMINAL_GRACE_S = 2.0          # SIGHUP, then SIGKILL after this long
TERMINAL_CUT_S = 1.0            # logout or stop: a terminal socket still open after this is cut
TERMINAL_FRAMES_PER_TURN = 64   # frames read before the session and stop checks run again

USERS_ACTIONS = ("groups", "password", "lock", "delete")
_USERS_ACTION_RE = re.compile(
    r"^/api/users/([a-z_][a-z0-9_-]{0,31})/(%s)$" % "|".join(USERS_ACTIONS))
USERS_NOT_ELEVATED_TEXT = "Run SimpleAdmin as administrator / root to manage users."
USERS_NEEDS_HTTPS_TEXT = "Passwords can only be sent over HTTPS."
USERS_NOT_SUPPORTED_TEXT = "Managing users is not supported on this system."

_print_lock = threading.Lock()


_log_file = None


def set_log_file(path):
    """Also write every console line to this file (LOG_FILE), or stop with None."""
    global _log_file
    with _print_lock:
        _log_file = path


def _joined(folder, name):
    """A folder and a name as one path, for log lines."""
    return (folder.rstrip("/") + "/" + name) if folder else name


def _search_id(value):
    """A page's id for its search: up to 64 letters, digits, - and _."""
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{0,64}", value):
        raise _BadRequest(400, "bad_request", "id is up to 64 letters, digits, - and _.")
    return value


def say(line):
    """One console line, and the same line with the date and time in LOG_FILE if set; safe from
    any thread. A log file that can't be written is reported once and then left alone."""
    global _log_file
    with _print_lock:
        print(line, flush=True)
        activity_record.add(line)  # the Logs section's "SimpleAdmin" source
        if _log_file is None:
            return
        # Written under the lock, so a slow disk holds up other log lines for that moment. Never
        # through a link (a planted /tmp link can't send root's log into a system file), only into
        # a regular file of our own, which is kept readable by its owner only.
        try:
            # O_NONBLOCK: a FIFO planted at the path fails at once instead of waiting for a
            # reader while this lock is held (regular files ignore the flag).
            fd = os.open(str(_log_file), os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NONBLOCK
                         | getattr(os, "O_NOFOLLOW", 0), 0o600)
            try:
                st = os.fstat(fd)
                # One link only: a hard link planted in a shared folder would name a system file.
                if (not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid()
                        or st.st_nlink != 1):
                    raise OSError(errno.EPERM, "not a regular file of this account with one name")
                if st.st_mode & 0o077:
                    os.fchmod(fd, 0o600)
            except OSError:
                os.close(fd)
                raise
            with os.fdopen(fd, "a", encoding="utf-8") as f:
                f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), line))
        except OSError as exc:
            print("LOG_FILE %s can't be written (%s): writing to it stopped."
                  % (_log_file, exc.strerror or exc), flush=True)
            _log_file = None


def _number(value):
    """A whole float as an int in JSON (2, not 2.0)."""
    return int(value) if float(value).is_integer() else value


def _printable(text, limit=200):
    """Request data made safe for one console line (no control characters)."""
    return "".join(ch if ch.isprintable() else "?" for ch in str(text)[:limit])


def users_action(path):
    """(name, action) for /api/users/<name>/<action>, or None for any other path."""
    m = _USERS_ACTION_RE.fullmatch(path)
    return (m.group(1), m.group(2)) if m else None


def feature_for(path):
    """The FEATURES key that switches this path off, or None if it is always on."""
    if path == "/api/users" or path.startswith("/api/users/"):
        return "users"
    if path == "/api/files/text":
        return "editor"
    if path == "/api/files" or path.startswith("/api/files/"):
        return "files"
    if path == "/api/processes" or path.startswith("/api/processes/"):
        return "processes"
    if path == "/api/services" or path.startswith("/api/services/"):
        return "services"
    if path == "/api/logs" or path.startswith("/api/logs/"):
        return "logs"
    if path == "/api/updates" or path.startswith("/api/updates/"):
        return "updates"
    return FEATURE_PATHS.get(path)


def features_for(path):
    """Every FEATURES key that must be on for this path: the editor lives inside Files."""
    feature = feature_for(path)
    if feature is None:
        return ()
    if path == "/api/processes/start":
        return ("processes", "terminal")  # running any command is as strong as the terminal
    return ("files", "editor") if feature == "editor" else (feature,)


def needs_https(https, client):
    """True if a password must not be sent: plain HTTP from anywhere but this machine."""
    if https:
        return False
    try:
        return not normalize_ip(client).is_loopback
    except ValueError:
        return True


def make_accounts(platform=None, state_dir=None):
    """The account service for this OS, or None where there is no backend yet.
    `state_dir` is where the Linux backend keeps the expiry an account had before a lock."""
    platform = sys.platform if platform is None else platform
    if platform == "darwin":
        return Accounts(MacBackend(), platform="darwin")
    if platform.startswith("linux"):
        return Accounts(LinuxBackend(state_dir=state_dir), platform="linux")
    return None


def _body_str(body, key, default=None):
    value = body.get(key, default)
    if not isinstance(value, str):
        raise AccountError(400, "bad_request", "%s must be text." % key)
    try:
        value.encode("utf-8")  # a lone surrogate cannot be written to any system tool
    except UnicodeEncodeError:
        raise AccountError(400, "bad_request", "%s has characters that can't be used." % key) \
            from None
    return value


def _body_list(body, key):
    value = body.get(key, [])
    if not isinstance(value, list):
        raise AccountError(400, "bad_request", "%s must be a list." % key)
    for item in value:
        _body_str({key: item}, key)
    return value


def _body_bool(body, key, default=None):
    value = body.get(key, default)
    if not isinstance(value, bool):
        raise AccountError(400, "bad_request", "%s must be true or false." % key)
    return value


def apply_users_change(accounts, name, action, body, log=say, client=""):
    """Check the body's types, make one change and log one console line (never a password).

    `action` is "create" or one of the /api/users/<name>/ actions. Raises AccountError.
    Returns a warning for a change that worked only in part (a lock whose open sessions
    could not be ended, an unlock whose earlier end date had passed), otherwise None.
    """
    warning = None
    if not isinstance(body, dict):
        raise AccountError(400, "bad_request", "Send a JSON object.")
    if action == "create":
        name = _body_str(body, "name")
        full_name = _body_str(body, "full_name", "")
        password = _body_str(body, "password")
        groups = _body_list(body, "groups")
        accounts.create(name, full_name, password, groups)
        what = "created"
    elif action == "groups":
        add, remove = _body_list(body, "add"), _body_list(body, "remove")
        accounts.change_groups(name, add, remove)
        what = "groups changed"
    elif action == "password":
        accounts.reset_password(name, _body_str(body, "password"))
        what = "password reset"
    elif action == "lock":
        locked = _body_bool(body, "locked")
        end_sessions = _body_bool(body, "end_sessions", False)
        result = accounts.set_locked(name, locked, end_sessions) or {}
        what = "locked" if locked else "unlocked"
        if locked and end_sessions and result.get("sessions_ended") is False:
            warning = "%s is locked, but their open sessions couldn't be ended." % name
        elif not locked and isinstance(result.get("warning"), str):
            warning = result["warning"]
    else:
        accounts.delete(name, _body_bool(body, "keep_home", True))
        what = "deleted"
    log("User %s %s (from %s)" % (name, what, client))
    return warning


class IdleTracker:
    """Time since the last authenticated HTTP request. A timeout of 0 never expires."""

    def __init__(self, timeout_s, now=time.monotonic):
        self._timeout = float(timeout_s)
        self._now = now
        self._lock = threading.Lock()
        self._last = now()

    def touch(self):
        with self._lock:
            self._last = self._now()

    def remaining(self):
        if not self._timeout:
            return None
        with self._lock:
            return max(0.0, self._timeout - (self._now() - self._last))

    def expired(self):
        left = self.remaining()
        return left is not None and left <= 0


_HOST_NAME_RE = re.compile(r"[a-z0-9._-]+")
_PORT_RE = re.compile(r":[0-9]{1,5}")


def split_host(value):
    """Parse a Host header value into (host, port or None), normalised; None if malformed.

    Names are lower-cased with one trailing dot dropped; IPv6 addresses come back as
    "[compressed]" without a zone.
    """
    if not isinstance(value, str) or not value or value != value.strip():
        return None
    if value.startswith("["):
        end = value.find("]")
        if end < 0:
            return None
        try:
            addr = ipaddress.ip_address(value[1:end].split("%", 1)[0])
        except ValueError:
            return None
        if addr.version != 6:
            return None
        host, rest = "[%s]" % addr.compressed, value[end + 1:]
    else:
        if value.count(":") > 1:
            return None
        host, sep, port = value.partition(":")
        rest = sep + port
        host = host.lower()
        if host.endswith("."):
            host = host[:-1]
        if not _HOST_NAME_RE.fullmatch(host):
            return None
        try:
            host = str(ipaddress.IPv4Address(host))
        except ValueError:
            pass  # a name
    if not rest:
        return host, None
    if not _PORT_RE.fullmatch(rest) or int(rest[1:]) > 65535:
        return None
    return host, int(rest[1:])


def allowed_hosts(names, ips):
    """The Host names this server answers to (ruling R14), normalised like split_host."""
    out = set()
    for name in names:
        parsed = split_host(str(name))
        if parsed and parsed[1] is None:
            out.add(parsed[0])
    for ip in ips:
        try:
            addr = ipaddress.ip_address(str(ip).split("%", 1)[0])
        except ValueError:
            continue
        out.add("[%s]" % addr.compressed if addr.version == 6 else str(addr))
    return frozenset(out)


def _is_ip_literal(host):
    if host.startswith("["):
        return True
    try:
        ipaddress.IPv4Address(host)
    except ValueError:
        return False
    return True


def _with_port(parsed, scheme):
    host, port = parsed
    return host, (443 if scheme == "https" else 80) if port is None else port


def host_ok(value, allowed, port, scheme):
    """Ruling R16: an IP literal with our port is fine (it cannot be rebound); a name must be
    one of ours. The port must be PORT (or left out when PORT is the scheme's default)."""
    parsed = split_host(value)
    if parsed is None:
        return False
    host, given = _with_port(parsed, scheme)
    if given != port:
        return False
    return _is_ip_literal(host) or host in allowed


def origin_ok(origin, host_header, allowed, port, scheme):
    """Origin must be <scheme>://<this request's Host>, and that Host must be allowed, so a page
    on another address cannot pass an IP-literal Origin."""
    prefix = scheme + "://"
    if not isinstance(origin, str) or not origin.startswith(prefix):
        return False
    if not host_ok(host_header, allowed, port, scheme):
        return False
    parsed = split_host(origin[len(prefix):])
    return parsed is not None and (_with_port(parsed, scheme)
                                   == _with_port(split_host(host_header), scheme))


REFUSED_TEXT = "Refused connection from %s (not in ALLOWED_NETWORKS)"
OUTSIDE_ERROR_TEXT = OUTSIDE_ERROR_PREFIX + " (from %s)"


class RefusalLog:
    """At most one line of each wording per address per WINDOW seconds: refused connections,
    failed and refused logins. Those come from people who aren't logged in, so a burst of them
    must not flood the console, LOG_FILE or SimpleAdmin's record.

    The next line for that address says how many were not printed. Each wording has its own
    table, so refused connections from outside can't crowd out failed logins. An IPv6 network
    (a /64; all of fe80::/10 is one) gets PER_NET addresses of its own; past that, one machine
    may be taking address after address, and the network is counted as one. A full table holds
    new addresses back to one line a minute, which says so, rather than forgetting an address it
    is counting.
    """

    WINDOW = 60.0
    MAX_IPS = 1024
    PER_NET = 4
    FULL_TEXT = " (too many addresses at once: lines from new ones are held back to one a minute%s)"

    def __init__(self, now=time.monotonic):
        self._now = now
        self._lock = threading.Lock()
        self._tables = {}  # text -> {"seen": {key: [time, count]}, "nets": {net: {ip: time}},
        #                            "full": [time of the last held-back line, held back since]}

    @staticmethod
    def _net(ip):
        """(address without a scope, its network) for IPv6: its /64, or fe80::/10 for every
        link-local address (_limiter_key); else (ip, None)."""
        try:
            addr = ipaddress.ip_address(ip.split("%", 1)[0])
        except ValueError:
            return ip, None
        if addr.version == 6 and addr.ipv4_mapped is None:
            return str(addr), _limiter_key(str(addr))
        return ip, None

    def note(self, ip, text=REFUSED_TEXT):
        """The line to print for this address (text with %s for it), or None to stay quiet."""
        with self._lock:
            now = self._now()
            table = self._tables.setdefault(text, {"seen": {}, "nets": {}, "full": [None, 0],
                                                   "pruned": {"seen": None, "nets": None}})
            # Clearing out old entries walks a whole table: each at most once a minute, as it
            # runs in the accept loop for every refused connection.
            pruned = table["pruned"]

            def may_prune(name):
                if pruned[name] is not None and now - pruned[name] < self.WINDOW:
                    return False
                pruned[name] = now
                return True
            seen, nets = table["seen"], table["nets"]
            shown, key = ip, ip
            addr, net = self._net(ip)
            if net is not None and net not in nets and len(nets) >= self.MAX_IPS \
                    and may_prune("nets"):
                for n in [n for n, m in nets.items()
                          if all(now - t >= self.WINDOW for t in m.values())]:
                    del nets[n]
            if net is not None and net not in nets and len(nets) >= self.MAX_IPS:
                key = shown = net  # no room to tell its devices apart
            elif net is not None:
                members = nets.setdefault(net, {})
                for old in [a for a, t in members.items() if now - t >= self.WINDOW]:
                    del members[old]
                if addr in members or len(members) < self.PER_NET:
                    members[addr] = now
                    key = addr
                else:
                    key = shown = net
            entry = seen.get(key)
            if entry and now - entry[0] < self.WINDOW:
                entry[1] += 1
                return None
            more = entry[1] if entry else 0
            if entry is None and len(seen) >= self.MAX_IPS and may_prune("seen"):
                for stale in [k for k, e in seen.items() if now - e[0] >= self.WINDOW]:
                    del seen[stale]
                for n in [n for n, m in nets.items() if not m]:
                    del nets[n]
            if entry is None and len(seen) >= self.MAX_IPS:
                full = table["full"]
                if full[0] is not None and now - full[0] < self.WINDOW:
                    full[1] += 1
                    return None
                held, table["full"] = full[1], [now, 0]
                return text % shown + self.FULL_TEXT % ("; %d not shown" % held if held else "")
            seen[key] = [now, 0]
        line = text % shown
        return line + (" (%d more)" % more if more else "")


class Watchdog:
    """Absolute deadlines for sockets: an expired one is shut down, which unblocks its reader.

    It keeps the descriptor number, which stays the same when a socket is wrapped in TLS.
    Callers must disarm() before closing a socket, so a reused number is never touched.
    """

    def __init__(self, interval=0.5, now=time.monotonic):
        self._interval = interval
        self._now = now
        self._lock = threading.Lock()
        self._items = {}  # key -> (deadline, fd)
        self._stopped = threading.Event()
        threading.Thread(target=self._run, daemon=True).start()

    def arm(self, key, sock, seconds):
        """Start a deadline for key unless one is already running."""
        with self._lock:
            if key not in self._items:
                self._items[key] = (self._now() + seconds, sock.fileno())

    def disarm(self, key):
        with self._lock:
            self._items.pop(key, None)

    def stop(self):
        self._stopped.set()

    def _run(self):
        while not self._stopped.wait(self._interval):
            with self._lock:
                now = self._now()
                for key in [k for k, (deadline, _) in self._items.items() if deadline <= now]:
                    _, fd = self._items.pop(key)
                    try:
                        dup = socket.fromfd(fd, socket.AF_INET, socket.SOCK_STREAM)
                    except OSError:
                        continue
                    try:
                        dup.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                    finally:
                        dup.close()


class _BadRequest(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = HEADER_TIMEOUT_S

    # ---- plumbing

    def version_string(self):
        return "SimpleAdmin"

    def log_message(self, format, *args):  # noqa: A002  (the base class's name)
        pass  # no access log; errors are reported by _dispatch

    def _path(self):
        return getattr(self, "path", "").split("?", 1)[0]

    def _unread_body(self):
        """True if the request declared a body that has not been read: left on a kept-alive
        connection, it would be parsed as the next request."""
        if getattr(self, "_body_read", False):
            return False
        headers = getattr(self, "headers", None)
        if headers is None:
            return False
        return bool(headers.get("Transfer-Encoding")) or \
            (headers.get("Content-Length") or "0").strip() != "0"

    def _respond(self, status, body=b"", ctype=None, headers=()):
        if self._unread_body():
            self.close_connection = True
        if not self.close_connection and status != 101 and self._session() is None:
            # Without a session a connection gets one answer: it can't hold a place for long
            # (ConnectionSlots). A browser signs in and goes on over a new connection.
            self.close_connection = True
        self.send_response(status)
        for name, value in SECURITY_HEADERS:
            self.send_header(name, value)
        if self._path().startswith("/api/"):
            self.send_header("Cache-Control", "no-store")
        if ctype:
            self.send_header("Content-Type", ctype)
        for name, value in headers:
            self.send_header(name, value)
        if status not in (101, 204):
            self.send_header("Content-Length", str(len(body)))
        if self.close_connection and status != 101:
            self.send_header("Connection", "close")
        self.end_headers()
        if body and self.command != "HEAD":
            self.wfile.write(body)
        self._responded = True

    def _json(self, status, obj, headers=()):
        self._respond(status, json.dumps(obj).encode("utf-8"), JSON_TYPE, headers)

    def _error(self, status, code, message, headers=()):
        self._json(status, {"error": code, "message": message}, headers)

    def send_error(self, code, message=None, explain=None):
        """Replaces the stock HTML error page: nothing from the request is echoed."""
        self.close_connection = True
        phrase = self.responses.get(code, ("Error",))[0]
        if self._path().startswith("/api/"):
            self._error(code, phrase.lower().replace(" ", "_"), phrase)
        else:
            body = ("%d %s\n" % (code, phrase)).encode("utf-8")
            self._respond(code, body, "text/plain; charset=utf-8")

    def _dispatch(self, method):
        self._responded = False
        self._body_read = False
        try:
            self._route(method)
        except _BadRequest as exc:
            self.close_connection = True
            self._error(exc.status, exc.code, str(exc))
        except (OSError, ssl.SSLError):
            self.close_connection = True  # the client went away; nothing to report
        except Exception as exc:
            self.close_connection = True
            if self._session() is None:
                # Someone not logged in could cause it again and again: once a minute per
                # address, kept apart in the record (ActivityRecord.OUTSIDE).
                self._say_once(OUTSIDE_ERROR_TEXT)
            else:
                say("Warning: internal error on %s %s: %s: %s" % (
                    method, _printable(self._path()), type(exc).__name__, _printable(exc)))
            if not self._responded:
                try:
                    self._error(500, "internal", "Something went wrong on the server.")
                except OSError:
                    pass

    def handle_one_request(self):
        # The deadline covers reading the request line and headers; parse_request ends it.
        self.server.watchdog.arm(self.server.conn_key(), self.connection, HEADER_DEADLINE_S)
        super().handle_one_request()

    def parse_request(self):
        ok = super().parse_request()
        self.server.watchdog.disarm(self.server.conn_key())
        if not ok:
            return False
        if self._session() is not None:
            self.server.signed_in_slot(self.client_address)
        server = self.server
        api = self._path().startswith("/api/")
        if len(self.headers.get_all("Host") or ()) > 1:
            self.close_connection = True
            if api:
                self._error(400, "bad_request", "The request has more than one Host header.")
            else:
                self._respond(400, b"400 Bad Request\n", "text/plain; charset=utf-8")
            return False
        if not host_ok(self.headers.get("Host"), server.allowed_hosts, server.settings.port,
                       server.scheme):
            self.close_connection = True
            if api:
                self._error(403, "bad_host", BAD_HOST_TEXT)
            else:
                self._respond(403, (BAD_HOST_TEXT + "\n").encode("utf-8"),
                              "text/plain; charset=utf-8")
            return False
        return True

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    # ---- request helpers

    def _origin_ok(self):
        server = self.server
        return origin_ok(self.headers.get("Origin"), self.headers.get("Host"),
                         server.allowed_hosts, server.settings.port, server.scheme)

    def _post_checks_ok(self):
        return self._origin_ok() and self.headers.get("X-SimpleAdmin") == "1"

    def _client_ip(self):
        return self.server.client_ip_override or self.client_address[0]

    def _token(self):
        headers = getattr(self, "headers", None)
        if headers is None:  # an error answered before the headers were read
            return None
        for header in headers.get_all("Cookie") or ():
            for part in header.split(";"):
                name, sep, value = part.strip().partition("=")
                if sep and name == COOKIE_NAME and value:
                    return value
        return None

    def _activity(self):
        """User activity: keeps the server running (IDLE_TIMEOUT_MINUTES) and this browser's
        session (SESSION_TIMEOUT_MINUTES)."""
        self.server.idle.touch()
        token = self._token()
        if token:
            self.server.sessions.touch(token)

    def _session(self):
        """The valid session token, or None. Looking it up is not activity: _route counts a
        request only once it has passed every check (docs/api.md, "Activity rule")."""
        token = self._token()
        if token and self.server.sessions.valid(token):
            return token
        return None

    def _read_json(self, limit=MAX_JSON_BODY, deadline=BODY_DEADLINE_S):
        if self.headers.get("Transfer-Encoding"):
            raise _BadRequest(400, "bad_request", "Chunked request bodies are not supported.")
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            raise _BadRequest(400, "bad_request", "Invalid Content-Length.") from None
        if length < 0:
            raise _BadRequest(400, "bad_request", "Invalid Content-Length.")
        if length > limit:
            raise _BadRequest(413, "too_large", "The request body is too large.")
        key = self.server.conn_key()
        self.server.watchdog.arm(key, self.connection, deadline)
        try:
            raw = self.rfile.read(length) if length else b""
        finally:
            self.server.watchdog.disarm(key)
        self._body_read = True
        if len(raw) != length:
            raise _BadRequest(400, "bad_request", "The request body was cut short.")
        if not raw:
            return {}
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError, RecursionError):  # RecursionError: [[[[...
            raise _BadRequest(400, "bad_request", "The request body is not valid JSON.") from None

    def _cookie(self, token, max_age=None):
        parts = ["%s=%s" % (COOKIE_NAME, token), "HttpOnly", "SameSite=Strict", "Path=/"]
        if max_age is not None:
            parts.append("Max-Age=%d" % max_age)
        if self.server.scheme == "https":
            parts.append("Secure")
        return ("Set-Cookie", "; ".join(parts))

    def _stats(self, token=None):
        body = self.server.sample_stats()
        left = self.server.idle.remaining()
        body["idle_remaining_s"] = None if left is None else round(left, 1)
        mine = self.server.sessions.remaining(token or self._token())
        body["session_remaining_s"] = None if mine is None else round(mine, 1)
        return body

    # ---- routes

    def _route(self, method):
        path = self._path()
        if method == "GET" and not path.startswith("/api/") and path not in WS_PATHS:
            asset = ASSETS.get(path)
            if asset is None:
                self._respond(404, b"404 Not Found\n", "text/plain; charset=utf-8")
            else:
                self._respond(200, asset[1], asset[0])
            return
        if path.startswith("/api/") and self.server.stopping.is_set():
            # A kept-alive connection can still bring a request after the sessions are cleared:
            # "stopping", not "not logged in", so the page says it stopped.
            self.close_connection = True
            self._error(503, "stopping", "SimpleAdmin is stopping.")
            return
        routes = self._routes(path)
        handler = routes.get((method, path))
        if handler is None:
            if any(p == path for _, p in routes):
                self._error(405, "method_not_allowed", "This method is not allowed here.")
            elif path.startswith("/api/"):
                self._error(404, "not_found", "There is no such API endpoint.")
            else:
                self._respond(404, b"404 Not Found\n", "text/plain; charset=utf-8")
            return
        if path in ("/api/session", "/api/login") or path in WS_PATHS:
            handler()
            return
        token = self._session()
        if token is None:
            self._error(401, "not_logged_in", "Log in first.")
            return
        if method == "POST" and not self._post_checks_ok():
            self._error(403, "bad_origin", "The request did not come from this page.")
            return
        if method == "POST" and self.server.settings.read_only and path not in READ_ONLY_POSTS:
            self._error(403, "read_only_mode", READ_ONLY_TEXT)
            return
        if not self._feature_on(path):
            return
        if feature_for(path) == "users" and not self._users_gate(method, path):
            return
        # Only requests that pass every check count as activity, and not a page's own refresh
        # (auto=1 on these): an open page must not keep an idle server running.
        if not (path in AUTO_REFRESH_PATHS and self._query().get("auto") == "1"):
            self._activity()
        handler(token)

    def _routes(self, path):
        """The route table, (method, path) -> handler, with the users routes for this path."""
        routes = {
            ("GET", "/api/session"): self._api_session,
            ("POST", "/api/login"): self._api_login,
            ("POST", "/api/logout"): self._api_logout,
            ("GET", "/api/system"): self._api_system,
            ("GET", "/api/stats"): self._api_stats,
            ("GET", "/api/hardware"): self._api_hardware,
            ("GET", "/api/security"): self._api_security,
            ("GET", "/api/files"): self._api_files_list,
            ("GET", "/api/files/download"): self._api_files_download,
            ("GET", "/api/files/text"): self._api_files_text,
            ("POST", "/api/files/text"): self._api_files_save,
            ("POST", "/api/files/upload"): self._api_files_upload,
            ("POST", "/api/files/mkdir"): self._api_files_mkdir,
            ("POST", "/api/files/rename"): self._api_files_rename,
            ("POST", "/api/files/delete"): self._api_files_delete,
            ("POST", "/api/files/new"): self._api_files_new,
            ("POST", "/api/files/move"): self._api_files_move,
            ("POST", "/api/files/copy"): self._api_files_copy,
            ("GET", "/api/files/info"): self._api_files_info,
            ("GET", "/api/files/search"): self._api_files_search,
            ("POST", "/api/files/search/cancel"): self._api_files_search_cancel,
            ("POST", "/api/files/chmod"): self._api_files_chmod,
            ("POST", "/api/files/chown"): self._api_files_chown,
            ("GET", "/api/processes"): self._api_processes,
            ("POST", "/api/processes/end"): self._api_processes_end,
            ("POST", "/api/processes/start"): self._api_processes_start,
            ("GET", "/api/processes/ports"): self._api_processes_ports,
            ("GET", "/api/processes/info"): self._api_processes_info,
            ("GET", "/api/services"): self._api_services,
            ("GET", "/api/services/info"): self._api_services_info,
            ("GET", "/api/services/scheduled"): self._api_services_scheduled,
            ("POST", "/api/services/action"): self._api_services_action,
            ("GET", "/api/updates"): self._api_updates,
            ("POST", "/api/updates/check"): self._api_updates_check,
            ("POST", "/api/updates/install"): self._api_updates_install,
            ("GET", "/api/updates/job"): self._api_updates_job,
            ("GET", "/api/power"): self._api_power,
            ("POST", "/api/power"): self._api_power_request,
            ("GET", "/api/logs"): self._api_logs,
            ("GET", "/api/logs/summary"): self._api_logs_summary,
            ("GET", "/api/logs/files"): self._api_logs_files,
            ("POST", "/api/keepalive"): self._api_keepalive,
            ("POST", "/api/stop"): self._api_stop,
            ("GET", "/api/sessions"): self._api_sessions,
            ("POST", "/api/sessions/end"): self._api_sessions_end,
            ("GET", "/api/terminal/commands"): self._api_terminal_commands,
            ("POST", "/api/terminal/commands"): self._api_terminal_commands_save,
            ("GET", "/ws/stats"): self._ws_stats,
            ("GET", "/ws/terminal"): self._ws_terminal,
            ("GET", "/ws/logs"): self._ws_logs,
        }
        action = users_action(path)
        if path == "/api/users":
            routes[("GET", path)] = self._api_users
            routes[("POST", path)] = self._api_users_create
        elif action is not None:
            routes[("POST", path)] = self._api_users_action
        return routes

    def _users_gate(self, method, path):
        """The checks every users route passes before its body is read; False once answered."""
        accounts = self.server.get_accounts()
        if accounts is None:
            self._error(501, "not_supported", USERS_NOT_SUPPORTED_TEXT)
            return False
        if method != "POST":
            return True
        if not self.server.is_elevated():
            self._error(403, "not_elevated", USERS_NOT_ELEVATED_TEXT)
            return False
        carries_password = path == "/api/users" or path.endswith("/password")
        if carries_password and needs_https(self.server.scheme == "https",
                                            self._client_ip()):
            self._error(403, "needs_https", USERS_NEEDS_HTTPS_TEXT)
            return False
        return True

    def _feature_on(self, path):
        """False, after answering 403 feature_off, if FEATURES turns this path's feature off."""
        features = self.server.settings.features
        if all(features.get(f, True) for f in features_for(path)):
            return True
        self._error(403, "feature_off", FEATURE_OFF_TEXT)
        return False

    def _api_session(self):
        self._json(200, {"authenticated": self._session() is not None,
                         "version": __version__})

    def _api_login(self):
        if not self._post_checks_ok():
            self._error(403, "bad_origin", "The request did not come from this page.")
            return
        body = self._read_json()
        password = body.get("password") if isinstance(body, dict) else None
        if not isinstance(password, str):
            raise _BadRequest(400, "bad_request", "Send the password as {\"password\": ...}.")
        ip = self.client_address[0]
        wait, ticket = self.server.limiter.attempt_ticket(ip)
        if wait > 0:
            retry = max(1, int(math.ceil(wait)))
            self._say_once("Login refused: too many attempts (from %s)")
            self._json(429, {"error": "too_many_attempts", "retry_after": retry,
                             "message": "Too many attempts. Try again in %d seconds." % retry},
                       headers=[("Retry-After", str(retry))])
            return
        if not passwords_match(password, self.server.settings.password):
            self._say_once("Login failed: wrong password (from %s)")
            self._error(401, "wrong_password", "Wrong password.")
            return
        self.server.limiter.succeeded(ip, ticket)
        self.server.idle.touch()
        token = self.server.sessions.create(self._client_ip(),
                                            browser_label(self.headers.get("User-Agent")))
        say("Logged in (from %s)" % _printable(self._client_ip()))
        self._json(200, {"ok": True}, headers=[self._cookie(token)])

    def _say_once(self, text):
        """A line about someone not logged in, at most once a minute per address (RefusalLog)."""
        line = self.server.refusals.note(_printable(self._client_ip()), text)
        if line:
            say(line)

    def _api_logout(self, token):
        self.server.sessions.drop(token)
        self.server.cut_terminals(token)
        say("Logged out (from %s)" % _printable(self._client_ip()))
        self._respond(204, headers=[self._cookie("", max_age=0)])

    def _api_system(self, token):
        body = system_info(self.server.settings, ips=self.server.ips,
                           hostname=self.server.hostname, listener=self.server.listener,
                           addresses=self.server.addresses)
        timeout = self.server.settings.idle_timeout_s
        body["version"] = __version__
        body["idle_timeout_s"] = int(timeout) if float(timeout).is_integer() else timeout
        settings = self.server.settings
        body["session_timeout_s"] = _number(settings.session_timeout_s)
        body["refresh"] = {"dashboard_s": _number(settings.dashboard_refresh_s),
                           "processes_s": _number(settings.processes_refresh_s)}
        body["read_only"] = settings.read_only
        self._json(200, body)

    def _api_stats(self, token):
        self._json(200, self._stats())

    def _api_hardware(self, token):
        refresh = self._query().get("refresh") == "1"
        self._json(200, self.server.hardware.get(refresh=refresh))

    def _api_security(self, token):
        body = dict(self.server.security.get())
        if self.server.settings.features.get("updates", True):
            # fresh on every look: the checks are cached, the updates check runs on its own
            updates = self.server.updates.state()
            body["checks"] = list(body["checks"]) + [self.server.updates.summary_check()]
            body["updates"] = {"checking": updates["checking"],
                               "checked_at": updates["checked_at"]}
        self._json(200, body)

    def _api_updates(self, token):
        self._json(200, self.server.updates.state())

    def _api_updates_check(self, token):
        self._json(202, self.server.updates.check())

    def _api_updates_install(self, token):
        body = self._read_json()
        if not isinstance(body, dict) or not isinstance(body.get("source"), str):
            raise _BadRequest(400, "bad_request",
                              "Send {\"source\": ..., \"ids\": [...]} (ids empty for all).")
        try:
            job = self.server.updates.install(body["source"], body.get("ids", []),
                                              who=_printable(self._client_ip()))
        except UpdatesError as exc:
            self._error(exc.status, exc.code, str(exc))
            return
        self._json(202, {"job": job})

    def _api_updates_job(self, token):
        raw = self._query().get("since", "0")
        if not re.fullmatch(r"[0-9]{1,12}", raw):
            raise _BadRequest(400, "bad_request", "since is the number of the last line seen.")
        self._json(200, self.server.updates.job_since(int(raw)))

    # ---- files (52-files.py does the work; these turn requests into calls)

    def _query(self):
        """The query string as {name: value}; a repeated name is refused."""
        raw = getattr(self, "path", "").partition("?")[2]
        try:
            pairs = urllib.parse.parse_qsl(raw, keep_blank_values=True, strict_parsing=bool(raw),
                                           errors="strict")
        except (ValueError, UnicodeDecodeError):
            raise _BadRequest(400, "bad_request", "The query string is malformed.") from None
        out = {}
        for name, value in pairs:
            if name in out:
                raise _BadRequest(400, "bad_request", "%s is given twice." % _printable(name))
            out[name] = value
        return out

    def _files_call(self, fn, *args):
        try:
            return fn(*args)
        except FilesError as exc:
            self._error(exc.status, exc.code, str(exc))
            return _FAILED
        except OSError as exc:
            if self._responded:
                raise
            err = files_os_error(exc)
            self._error(err.status, err.code, str(err))
            return _FAILED

    def _body_fields(self, *names, **read):
        body = self._read_json(**read)
        if not isinstance(body, dict) or not all(isinstance(body.get(n), str) for n in names):
            raise _BadRequest(400, "bad_request", "Send %s as text." % ", ".join(names))
        return body

    def _api_files_list(self, token):
        result = self._files_call(self.server.files.listing, self._query().get("path", ""))
        if result is not _FAILED:
            self._json(200, result)

    def _api_files_download(self, token):
        opened = self._files_call(self.server.files.open_download,
                                  self._query().get("path", ""))
        if opened is _FAILED:
            return
        f, size, name = opened
        with f:
            self.send_response(200)
            for header, value in SECURITY_HEADERS:
                self.send_header(header, value)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", attachment_header(name))
            self.send_header("Content-Length", str(size))
            self.end_headers()
            self._responded = True
            left = size
            key = self.server.conn_key()
            watchdog = self.server.watchdog
            while left > 0:
                chunk = f.read(min(left, CHUNK))
                if not chunk:  # the file shrank while sending: the length can't be kept
                    self.close_connection = True
                    break
                # A reader that takes UPLOAD_STALL_S over one chunk is cut off; progress counts
                # as activity (see the upload).
                self._activity()
                watchdog.disarm(key)
                watchdog.arm(key, self.connection, UPLOAD_STALL_S)
                try:
                    self.wfile.write(chunk)
                finally:
                    watchdog.disarm(key)
                left -= len(chunk)

    def _api_files_text(self, token):
        result = self._files_call(self.server.files.read_text, self._query().get("path", ""))
        if result is not _FAILED:
            self._json(200, result)

    def _api_files_save(self, token):
        body = self._body_fields("path", "text", limit=MAX_TEXT_JSON_BODY,
                                 deadline=TEXT_BODY_DEADLINE_S)
        result = self._files_call(self.server.files.write_text, body["path"], body["text"],
                                  body.get("expect"))
        if result is not _FAILED:
            self._file_said("Saved %s", body["path"])
            self._json(200, result)

    def _api_files_mkdir(self, token):
        body = self._body_fields("path", "name")
        if self._files_call(self.server.files.mkdir, body["path"], body["name"]) is not _FAILED:
            self._file_said("Created folder %s", _joined(body["path"], body["name"]))
            self._respond(201)

    def _api_files_rename(self, token):
        body = self._body_fields("path", "name")
        if self._files_call(self.server.files.rename, body["path"], body["name"]) is not _FAILED:
            self._file_said("Renamed %s to %s", body["path"], body["name"])
            self._respond(204)

    def _api_files_delete(self, token):
        body = self._body_fields("path")
        if self._files_call(self.server.files.delete, body["path"]) is not _FAILED:
            self._file_said("Deleted %s", body["path"])
            self._respond(204)

    def _api_files_new(self, token):
        body = self._body_fields("path", "name")
        if self._files_call(self.server.files.new_file, body["path"], body["name"]) \
                is not _FAILED:
            self._file_said("Created file %s", _joined(body["path"], body["name"]))
            self._respond(201)

    def _file_said(self, text, *paths):
        """One line in the console and SimpleAdmin's record for a change in Files."""
        say((text % tuple(_printable(p, 200) for p in paths))
            + " (from %s)" % _printable(self._client_ip()))

    def _api_logs(self, token):
        self._logs_call(lambda q: (activity_record if q["source"] == "simpleadmin"
                                   else self.server.logs).search(q))

    def _api_logs_summary(self, token):
        # A page's newer count stops its older one: it only wants the newest. The owner is the
        # login and the page's own id, so two tabs don't stop each other's counts.
        view = self._query().get("view", "")
        owner = (token, view if re.fullmatch(r"[A-Za-z0-9]{1,32}", view) else "")
        self._logs_call(lambda q: activity_record.summary(q) if q["source"] == "simpleadmin"
                        else self.server.logs.summary(q, owner=owner))

    def _api_logs_files(self, token):
        self._json(200, self.server.logs.files())

    def _logs_call(self, run):
        try:
            q = parse_log_query(self._query())
            result = run(q)
        except LogsError as exc:
            self._error(exc.status, exc.code, exc.message)
            return
        except OSError as exc:
            self._error(502, "failed", "The log couldn't be read: %s." % (
                _printable(exc.strerror or exc, 200)))
            return
        self._json(200, result)

    def _process_call(self, fn, *args):
        try:
            return fn(*args)
        except ProcessError as exc:
            self._error(exc.status, exc.code, str(exc))
        except subprocess.TimeoutExpired:
            self._error(503, "busy", "The system took too long to answer. Try again.")
        return _FAILED

    def _api_processes(self, token):
        result = self._process_call(self.server.processes.listing)
        if result is not _FAILED:
            files_on = self.server.settings.features.get("files", True)
            for row in result["processes"]:
                row["files_path"] = self.server.files_path(row["path"]) if files_on else None
            self._json(200, result)

    def _api_processes_ports(self, token):
        result = self._process_call(self.server.processes.ports)
        if result is not _FAILED:
            self._json(200, result)

    def _api_processes_info(self, token):
        q = self._query()
        result = self._process_call(self.server.processes.info, q.get("pid"), q.get("start"))
        if result is not _FAILED:
            here = result.pop("cwd_here")
            files_on = self.server.settings.features.get("files", True)
            result["cwd_files_path"] = self.server.files_path(here) if files_on else None
            self._json(200, result)

    def _api_processes_end(self, token):
        body = self._read_json()
        if not isinstance(body, dict):
            raise _BadRequest(400, "bad_request", "Send pid, start and force.")
        if self._process_call(self.server.processes.end, body.get("pid"), body.get("start"),
                              body.get("force")) is not _FAILED:
            say("Process %d %s (from %s)" % (body["pid"], "force-ended" if body["force"]
                                              else "asked to end", _printable(self._client_ip())))
            self._respond(204)

    def _service_call(self, fn, *args):
        try:
            return fn(*args)
        except ServiceError as exc:
            self._error(exc.status, exc.code, exc.message)
        return _FAILED

    def _api_power(self, token):
        self._json(200, self.server.power.status())

    def _api_power_request(self, token):
        body = self._read_json()
        action = body.get("action") if isinstance(body, dict) else None
        try:
            result = self.server.power.request(action)
        except PowerError as exc:
            self._error(exc.status, exc.code, exc.message)
            return
        say("%s requested (from %s)" % ("Restart" if action == "restart" else "Shutdown",
                                        _printable(self._client_ip())))
        self._json(202, result)

    def _api_services(self, token):
        result = self._service_call(self.server.services.listing)
        if result is not _FAILED:
            self._json(200, result)

    def _api_services_info(self, token):
        result = self._service_call(self.server.services.info, self._query().get("id", ""))
        if result is not _FAILED:
            self._json(200, result)

    def _api_services_scheduled(self, token):
        body = self.server.scheduled.listing()
        for task in body["tasks"]:
            task["files_path"] = self.server.files_path(task["file"])
        self._json(200, body)

    def _api_services_action(self, token):
        body = self._read_json()
        if not isinstance(body, dict):
            raise _BadRequest(400, "bad_request", "Send id and action.")
        service_id, action = body.get("id"), body.get("action")
        try:
            result = self.server.services.action(service_id, action)
        except ServiceError as exc:
            if exc.code == "failed":  # it ran: who asked is logged either way
                say("Service %s couldn't be %s: %s (from %s)" % (
                    _printable(service_id, 120), {"start": "started", "stop": "stopped",
                                                  "restart": "restarted"}[action],
                    _printable(exc.message, 200), _printable(self._client_ip())))
            self._error(exc.status, exc.code, exc.message)
            result = _FAILED
        if result is not _FAILED:
            done = {"start": "started", "stop": "stopped", "restart": "restarted"}[action]
            say("Service %s %s (from %s)" % (_printable(service_id, 120), done,
                                              _printable(self._client_ip())))
            self._json(200, {"service": result})

    def _api_processes_start(self, token):
        body = self._read_json()
        if not isinstance(body, dict) or not isinstance(body.get("command"), str):
            raise _BadRequest(400, "bad_request", "Send command as text.")
        pid = self._process_call(self.server.processes.start, body["command"])
        if pid is not _FAILED:
            program = _printable(body["command"].split(None, 1)[0], 80)
            say("Started %s as process %d (from %s)" % (program, pid,
                                                        _printable(self._client_ip())))
            self._json(201, {"pid": pid})

    def _move_or_copy_fields(self):
        body = self._body_fields("from", "to")
        if body.get("name") is not None and not isinstance(body.get("name"), str):
            raise _BadRequest(400, "bad_request", "Send name as text, or leave it out.")
        return body["from"], body["to"], body.get("name") or None

    def _api_files_move(self, token):
        src, to, name = self._move_or_copy_fields()
        if self._files_call(self.server.files.move, src, to, name) is not _FAILED:
            self._file_said("Moved %s to %s", src, _joined(to, name) if name else to)
            self._respond(204)

    def _api_files_copy(self, token):
        src, to, name = self._move_or_copy_fields()
        # each file copied counts as activity, so a long copy isn't cut off by the idle timeout
        result = self._files_call(self.server.files.copy, src, to, name, self._activity)
        if result is not _FAILED:
            left_out = result.get("hard_links", 0)
            self._file_said("Copied %s to %s" + (" (%d hard-linked file%s left out)" % (
                left_out, "" if left_out == 1 else "s") if left_out else ""),
                src, _joined(to, name) if name else to)
            self._json(201, {"hard_links": left_out})

    def _api_files_info(self, token):
        result = self._files_call(self.server.files.info, self._query().get("path", ""))
        if result is not _FAILED:
            self._json(200, result)

    def _api_files_search(self, token):
        query = self._query()
        content = query.get("content", "0")
        if content not in ("0", "1"):
            raise _BadRequest(400, "bad_request", "content is 0 or 1.")
        search_id = _search_id(query.get("id", ""))
        # One search per session (a new one stops the last), and a few sessions at most.
        cancel = self.server.searches.start(token, search_id)
        if cancel is None:
            self._error(429, "busy", "Too many searches are running. Try again in a moment.")
            return
        try:
            result = self._files_call(self.server.files.search, query.get("path", ""),
                                      query.get("q", ""), content == "1", cancel)
        finally:
            self.server.searches.done(token, cancel)
        if result is not _FAILED:
            self._json(200, result)

    def _api_files_search_cancel(self, token):
        """The page stopped waiting for its search (Cancel, another folder, leaving Files): stop
        it on the server too. Only the search with this id, so a late cancel spares a newer one."""
        body = self._body_fields("id")
        self.server.searches.cancel(token, _search_id(body["id"]))
        self._respond(204)

    def _change_fields(self, *names):
        body = self._body_fields("path", *names)
        recursive = body.get("recursive", False)
        if not isinstance(recursive, bool):
            raise _BadRequest(400, "bad_request", "Send recursive as true or false.")
        return body, recursive

    def _api_files_chmod(self, token):
        body, recursive = self._change_fields("mode")
        result = self._files_call(self.server.files.chmod, body["path"], body["mode"], recursive)
        if result is not _FAILED:
            self._file_said("Changed permissions of %s to %s" + (" (with everything in it)"
                                                                 if recursive else ""),
                            body["path"], body["mode"])
            self._json(200, result)

    def _api_files_chown(self, token):
        if not self.server.is_elevated():
            self._error(403, "not_elevated", CHOWN_NOT_ELEVATED_TEXT)
            return
        body, recursive = self._change_fields("owner", "group")
        result = self._files_call(self.server.files.chown, body["path"], body["owner"],
                                  body["group"], recursive)
        if result is not _FAILED:
            self._file_said("Changed owner of %s to %s:%s" + (" (with everything in it)"
                                                              if recursive else ""),
                            body["path"], body["owner"], body["group"])
            self._json(200, result)

    def _api_files_upload(self, token):
        query = self._query()
        if self.headers.get("Transfer-Encoding"):
            raise _BadRequest(400, "bad_request", "Chunked uploads are not supported.")
        try:
            length = int(self.headers.get("Content-Length") or "")
        except ValueError:
            raise _BadRequest(411, "length_required", "Send a Content-Length.") from None
        if length < 0:
            raise _BadRequest(400, "bad_request", "Invalid Content-Length.")
        key = self.server.conn_key()
        watchdog = self.server.watchdog

        def read(n):
            # A stall of UPLOAD_STALL_S cuts the connection; steady progress never does, and
            # counts as activity, so a long upload isn't stopped by the idle timeout.
            self._activity()
            watchdog.disarm(key)
            watchdog.arm(key, self.connection, UPLOAD_STALL_S)
            try:
                return self.rfile.read(n)
            finally:
                watchdog.disarm(key)
        try:
            done = self._files_call(self.server.files.upload, query.get("path", ""),
                                    query.get("name", ""), length, read,
                                    query.get("overwrite") == "1")
        except (OSError, ValueError):
            self.close_connection = True
            raise
        if done is _FAILED:
            self.close_connection = True  # the body may be partly unread
            return
        self._body_read = True
        self._file_said("Uploaded %s", _joined(query.get("path", ""), query.get("name", "")))
        self._respond(201)

    def _api_users(self, token):
        accounts = self.server.get_accounts()
        try:
            body = accounts.snapshot()
        except AccountError as exc:
            self._error(exc.status, exc.code, exc.message)
            return
        self._json(200, {"elevated": self.server.is_elevated(),
                         "filevault": accounts.filevault_on(), **body})

    def _users_change(self, name, action):
        body = self._read_json()
        try:
            user, warning = self.server.change_user(name, action, body,
                                                    _printable(self._client_ip()))
        except AccountError as exc:
            self._error(exc.status, exc.code, exc.message)
            return
        if warning:
            self._json(200, {"warning": warning})
        elif action == "create":
            self._json(201, {"user": user})
        elif action == "groups":
            self._json(200, {"user": user})
        else:
            self._respond(204)

    def _api_users_create(self, token):
        self._users_change(None, "create")

    def _api_users_action(self, token):
        name, action = users_action(self._path())
        self._users_change(name, action)

    def _api_sessions(self, token):
        self._json(200, {"sessions": self.server.sessions.listing(current=token)})

    def _api_sessions_end(self, token):
        """End one session by id, every other one, or all. Each one's terminals are cut; its log
        follows and stats stream notice within a quarter of a second."""
        body = self._read_json()
        keys = set(body) if isinstance(body, dict) else set()
        ok = (keys == {"id"} and isinstance(body["id"], str) and body["id"]) or \
             (keys == {"others"} and body["others"] is True) or \
             (keys == {"all"} and body["all"] is True)
        if not ok:
            raise _BadRequest(400, "bad_request",
                              'Send {"id": ...}, {"others": true} or {"all": true}.')
        sessions = self.server.sessions
        if "id" in keys:
            row = next((r for r in sessions.listing(current=token) if r["id"] == body["id"]), None)
            found = sessions.end(body["id"])
            if found is None:
                self._error(404, "not_found", "That session has already ended.")
                return
            ended = [found]
            what = "its own session" if found == token else "the session of %s from %s" % (
                row["browser"], _printable(row["ip"])) if row else "a session"
        elif "others" in keys:
            ended = sessions.end_others(token)
            what = "%d other session%s" % (len(ended), "" if len(ended) == 1 else "s")
        else:
            ended = sessions.end_all()
            what = "every session"
        for gone in ended:
            self.server.cut_terminals(gone)
        say("Signed out %s (by %s)" % (what, _printable(self._client_ip())))
        if token in ended:
            self._respond(204, headers=[self._cookie("", max_age=0)])
        else:
            self._json(200, {"ended": len(ended)})

    def _api_keepalive(self, token):
        self._respond(204)

    def _api_stop(self, token):
        busy = self.server.updates.busy_reason()
        if busy:
            self._error(409, "busy", busy + " SimpleAdmin can stop when they're done.")
            return
        self.close_connection = True
        self._respond(202)
        self.server.request_stop()

    # ---- WebSocket

    def _ws_checks(self):
        """The session token if this upgrade request passes the checks, else None (answered)."""
        token = self._session()
        if token is None:
            self._error(401, "not_logged_in", "Log in first.")
            return None
        if not self._origin_ok():
            self._error(403, "bad_origin", "The request did not come from this page.")
            return None
        if self.server.settings.read_only and self._path() not in READ_ONLY_WS:
            self._error(403, "read_only_mode", READ_ONLY_TEXT)
            return None
        if not self._feature_on(self._path()):
            return None
        key = self.headers.get("Sec-WebSocket-Key", "")
        upgrade = self.headers.get("Upgrade", "").lower() == "websocket"
        connection = "upgrade" in self.headers.get("Connection", "").lower()
        try:
            key_ok = len(binascii.a2b_base64(key.encode("ascii"))) == 16
        except (binascii.Error, UnicodeEncodeError):
            key_ok = False
        version_ok = self.headers.get("Sec-WebSocket-Version") == "13"
        if not (upgrade and connection and key_ok and version_ok):
            self._error(400, "bad_request", "Expected a WebSocket upgrade.")
            return None
        return token

    def _ws_accept(self):
        self.close_connection = True
        key = self.headers.get("Sec-WebSocket-Key", "")
        self._respond(101, headers=[("Upgrade", "websocket"), ("Connection", "Upgrade"),
                                    ("Sec-WebSocket-Accept", ws_accept_key(key))])

    def _ws_run(self, loop, *args):
        """Run a WebSocket loop, counted so that stopping waits for it to close."""
        with self.server.ws_tracker:
            self.server.ws_count += 1
        try:
            loop(*args)
        finally:
            with self.server.ws_tracker:
                self.server.ws_count -= 1
                self.server.ws_tracker.notify_all()

    def _ws_stats(self):
        token = self._ws_checks()
        if token is None:
            return
        self._ws_accept()
        self._ws_run(self._ws_loop, self.connection, token)

    def _ws_send(self, sock, payload, opcode, timeout=WS_SEND_TIMEOUT_S):
        sock.settimeout(timeout)
        sock.sendall(encode_frame(payload, opcode))

    def _ws_close(self, sock, code):
        try:
            self._ws_send(sock, code.to_bytes(2, "big"), WS_CLOSE)
        except OSError:
            pass

    def _ws_loop(self, sock, token):
        reader = SocketReader(sock)
        next_push = 0.0
        while True:
            if self.server.stopping.is_set():
                self._ws_close(sock, 1001)
                return
            if not self.server.sessions.valid(token):
                self._ws_close(sock, 1008)  # logged out: the socket must not outlive it
                return
            now = time.monotonic()
            if now >= next_push:
                self._ws_send(sock, json.dumps(self._stats(token)).encode("utf-8"), WS_TEXT)
                next_push = now + self.server.settings.dashboard_refresh_s
            sock.settimeout(max(0.01, min(WS_POLL_S, next_push - time.monotonic())))
            try:
                opcode, payload = read_frame(reader)
            except socket.timeout:
                reader.rewind()
                continue
            except WebSocketError as exc:
                self._ws_close(sock, exc.code)
                return
            except (ConnectionError, OSError):
                return
            reader.commit()
            if opcode == WS_CLOSE:
                self._ws_close(sock, 1000)
                return
            if opcode == WS_PING:
                self._ws_send(sock, payload, WS_PONG)
            # Pongs and data frames from the client are ignored in this version.

    def _ws_logs(self):
        """New log entries as they come: {type: start} first, then {type: entries} batches
        every LOG_FOLLOW_EVERY_S while there are any. A background stream: not activity."""
        token = self._ws_checks()
        if token is None:
            return
        # The search's own problems are sent in the stream ({type: error}, then close code
        # 4000 + the HTTP status): a page can't read the status of a refused upgrade.
        self._ws_accept()
        sock = self.connection
        try:
            q = parse_log_query(self._query())
            follow = self.server.logs.follow(q, record=activity_record)
        except (LogsError, _BadRequest, OSError) as exc:
            if isinstance(exc, (LogsError, _BadRequest)):
                status, code, message = exc.status, exc.code, getattr(exc, "message", str(exc))
            else:
                status, code, message = 502, "failed", "The log couldn't be read: %s." % (
                    _printable(exc.strerror or exc, 200))
            try:
                self._ws_send(sock, json.dumps({"type": "error", "error": code,
                                                "message": message}).encode("utf-8"), WS_TEXT)
            except OSError:
                return
            self._ws_close(sock, 4000 + status)
            return
        # The tool is ended inside the counted part, so that stopping waits for it.
        self._ws_run(self._logs_session, sock, token, follow)

    def _logs_session(self, sock, token, follow):
        try:
            self._logs_loop(sock, token, follow)
        finally:
            follow.close()

    def _logs_loop(self, sock, token, follow):
        reader = SocketReader(sock)
        try:
            self._ws_send(sock, json.dumps(dict(follow.info, type="start")).encode("utf-8"),
                          WS_TEXT)
            next_push = time.monotonic() + LOG_FOLLOW_EVERY_S
            while True:
                if self.server.stopping.is_set():
                    self._ws_close(sock, 1001)
                    return
                if not self.server.sessions.valid(token):
                    self._ws_close(sock, 1008)
                    return
                now = time.monotonic()
                if now >= next_push:
                    next_push = now + LOG_FOLLOW_EVERY_S
                    batch = follow.take()  # a regular expression can take up to 2 s here
                    if not self.server.sessions.valid(token):
                        self._ws_close(sock, 1008)
                        return
                    if batch["entries"] or batch["dropped"]:
                        self._ws_send(sock, json.dumps(dict(batch, type="entries"))
                                      .encode("utf-8"), WS_TEXT)
                    if follow.failed:
                        # what came before the log stopped is sent first
                        for rest in follow.drain():
                            if self.server.stopping.is_set():
                                self._ws_close(sock, 1001)
                                return
                            if not self.server.sessions.valid(token):
                                self._ws_close(sock, 1008)
                                return
                            self._ws_send(sock, json.dumps(dict(rest, type="entries"))
                                          .encode("utf-8"), WS_TEXT)
                        self._ws_send(sock, json.dumps({"type": "error", "error": "failed",
                                                        "message": follow.failed})
                                      .encode("utf-8"), WS_TEXT)
                        self._ws_close(sock, 1011)
                        return
                sock.settimeout(max(0.01, min(WS_POLL_S, next_push - time.monotonic())))
                try:
                    opcode, payload = read_frame(reader)
                except socket.timeout:
                    reader.rewind()
                    continue
                except WebSocketError as exc:
                    self._ws_close(sock, exc.code)
                    return
                reader.commit()
                if opcode == WS_CLOSE:
                    self._ws_close(sock, 1000)
                    return
                if opcode == WS_PING:
                    self._ws_send(sock, payload, WS_PONG)
                # Anything else from the page is ignored: pausing happens in the page.
        except (ConnectionError, OSError):
            return

    def _api_terminal_commands(self, token):
        self._json(200, self.server.commands.read())

    def _api_terminal_commands_save(self, token):
        body = self._read_json(limit=MAX_COMMANDS_JSON_BODY)
        if not (isinstance(body, dict) and set(body) == {"version", "commands"}
                and type(body["version"]) is int):
            raise _BadRequest(400, "bad_request",
                              'Send {"version": N, "commands": [...]} with the version you read.')
        try:
            saved = self.server.commands.replace(body["version"], body["commands"])
        except TerminalError as exc:
            self._error(exc.status, exc.code, exc.message)
            return
        say("Saved terminal commands changed: %d now (from %s)"
            % (len(saved["commands"]), _printable(self._client_ip())))
        self._json(200, saved)

    def _ws_terminal(self):
        token = self._ws_checks()
        if token is None:
            return
        try:
            cols, rows = terminal_size(self._query())
            shell = terminal_shell(self.server.settings.shell)
        except TerminalError as exc:
            self._error(exc.status, exc.code, exc.message)
            return
        if not self.server.terminal_slot(+1):
            self._error(503, "busy", "%d terminals are open already: close one first."
                        % self.server.settings.max_terminals)
            return
        client = _printable(self._client_ip())
        try:
            home = os.path.expanduser("~")
            try:
                session = PtySession(shell, cols, rows, home, terminal_env(os.environ, home))
            except OSError as exc:
                self._error(500, "no_shell", "The shell couldn't be started: %s"
                            % _printable(exc.strerror or exc))
                return
            self._ws_accept()
            say("Terminal opened (from %s)" % client)
            # The shell is ended inside the counted part, so that stopping waits for it.
            self._ws_run(self._terminal_session, self.connection, token, session, client)
        finally:
            self.server.terminal_slot(-1)

    def _terminal_session(self, sock, token, session, client):
        self.server.terminal_register(token, sock)
        try:
            self._terminal_loop(sock, token, session)
        finally:
            self.server.terminal_unregister(token, sock)
            session.close(grace=TERMINAL_GRACE_S)
            say("Terminal closed (from %s)" % client)

    def _terminal_loop(self, sock, token, session):
        """Shell output -> binary frames; binary frames -> shell input (activity); text frames
        -> control. Ends when the shell exits, the page goes, the session ends or the server
        stops."""
        reader = SocketReader(sock)
        last_data = None  # opcode of the last data frame, for continuation frames
        backlog = False   # frames already received but not read yet (the per-turn limit)
        while True:
            if self.server.stopping.is_set():
                self._ws_close(sock, 1001)
                return
            if not self.server.sessions.valid(token):
                self._ws_close(sock, 1008)
                return
            waiting = [session.fd] if session.pending else []
            try:
                readable, writable, _ = select.select([sock, session.fd], waiting, [],
                                                      0 if backlog else WS_POLL_S)
            except (OSError, ValueError):
                return
            if backlog and sock not in readable:
                # Read already: in SocketReader's buffer or TLS's, which select can't see.
                readable.append(sock)
            if writable:
                session.flush()
            if session.fd in readable:
                data = session.read()
                if data is None:
                    self._terminal_exit(sock, session)
                    return
                if data:
                    self._ws_send(sock, data, WS_BINARY, TERMINAL_SEND_TIMEOUT_S)
            elif session.poll() is not None and not readable:
                self._terminal_exit(sock, session)
                return
            if sock not in readable:
                continue
            # Every frame that has arrived (TLS may hold several already decrypted), up to a
            # limit, so a client that never pauses can't keep the checks above from running.
            sock.settimeout(0.02)
            backlog = False
            for _ in range(TERMINAL_FRAMES_PER_TURN):
                try:
                    opcode, payload = read_frame(reader)
                except socket.timeout:
                    reader.rewind()
                    break
                except WebSocketError as exc:
                    self._ws_close(sock, exc.code)
                    return
                except (ConnectionError, OSError):
                    return
                reader.commit()
                if opcode == 0x0:
                    opcode = last_data
                if opcode == WS_BINARY:
                    last_data = WS_BINARY
                    # Typing is activity; output never is, nor the page terminal's own answers
                    # to queries in the output (they would let printed text keep the server up).
                    if not is_terminal_report(payload):
                        self._activity()
                    try:
                        session.write(payload)
                    except OverflowError:
                        self._ws_close(sock, 1009)
                        return
                elif opcode == WS_TEXT:
                    last_data = WS_TEXT
                    try:
                        msg = parse_control(payload.decode("utf-8"))
                    except ValueError:  # includes bad UTF-8 and bad JSON
                        self._ws_close(sock, 1003)
                        return
                    if msg is not None:
                        session.resize(msg["cols"], msg["rows"])
                elif opcode == WS_CLOSE:
                    self._ws_close(sock, 1000)
                    return
                elif opcode == WS_PING:
                    self._ws_send(sock, payload, WS_PONG)
            else:
                backlog = True  # the limit, not a pause: the rest is read on the next turn

    def _terminal_exit(self, sock, session):
        """The shell has ended: say how, then close normally."""
        code = session.close(grace=TERMINAL_GRACE_S)
        try:
            self._ws_send(sock, json.dumps({"type": "exit", "code": code}).encode("utf-8"),
                          WS_TEXT)
        except OSError:
            return
        self._ws_close(sock, 1000)


def _is_unspecified(bind):
    """True for any spelling of an unspecified address ("::", "::0", "0.0.0.0", ...)."""
    try:
        return ipaddress.ip_address(bind.split("%", 1)[0]).is_unspecified
    except ValueError:
        return False


def _hold_ipv6_side(bind, port):
    """For an IPv4 BIND, the matching IPv6 port: [::] for 0.0.0.0, [::1] for a loopback
    address. IPv4 and IPv6 ports are separate, so without this another user could serve the
    same port over IPv6 and catch browsers that open localhost or this computer's name there.
    The socket is bound (without SO_REUSEADDR) but never listens: connections to it are refused
    and browsers fall back to IPv4. None when there is nothing to hold or IPv6 isn't usable;
    SettingsError when another program has the port."""
    try:
        address = ipaddress.ip_address(bind.split("%", 1)[0] or "0.0.0.0")  # empty: every IPv4
    except ValueError:
        return None  # a host name
    if address.version != 4:
        return None
    if address.is_unspecified:
        other = "::"
    elif address.is_loopback:
        other = "::1"
    else:
        return None
    if not socket.has_ipv6:
        return None
    try:
        sock = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
    except OSError:
        return None  # no IPv6 on this computer
    try:
        sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
        sock.bind((other, port))
    except OSError as exc:
        sock.close()
        if exc.errno in (errno.EADDRINUSE, errno.EACCES):
            raise SettingsError(
                "Port %d is already in use for IPv6 ([%s]:%d) by another program. Change PORT "
                "in the settings at the top of this file." % (port, other, port)) from None
        return None  # IPv6 is turned off, or ::1 isn't set up
    return sock


class Server(ThreadingHTTPServer):
    daemon_threads = True
    block_on_close = False
    # socketserver's default backlog of 5 makes macOS reset connections that arrive in a burst
    # (a browser opens several at once); ConnectionSlots still limits how many are served.
    request_queue_size = 128

    def __init__(self, settings, ssl_context, idle, host_names, host_ips, hostname, ips,
                 accounts_factory=None, euid=os.geteuid):
        """host_names and host_ips are the names given to the certificate; ips and hostname
        are the start-up values reused by /api/system and the console."""
        self.settings = settings
        self._accounts_factory = accounts_factory or \
            (lambda: make_accounts(state_dir=settings.state_dir))
        self._accounts = None
        self.commands = CommandStore(settings.state_dir)
        self._accounts_made = False
        self._accounts_lock = threading.Lock()
        self._users_lock = threading.Lock()
        self.client_ip_override = None  # tests only: pretend requests come from this address
        self._euid = euid
        self.ssl_context = ssl_context
        self.scheme = "https" if ssl_context else "http"
        self.idle = idle
        self.hostname = hostname
        self.ips = list(ips)
        self.addresses = interface_addresses()  # for the reachability indicator only
        self.allowed_hosts = allowed_hosts(host_names, host_ips)
        self.sessions = Sessions(timeout_s=settings.session_timeout_s)
        self.limiter = LoginLimiter()
        self.refusals = RefusalLog()
        self.watchdog = Watchdog()
        self.stopping = threading.Event()
        self.stop_requested = threading.Event()
        self.ws_tracker = threading.Condition()
        self.ws_count = 0
        self._terminals = 0
        self._terminal_socks = {}  # session token -> its open terminal sockets
        self.slots = ConnectionSlots()  # taken in verify_request
        self._local = threading.local()
        self._sampler = StatsSampler()
        self._sample_lock = threading.Lock()
        self.hardware = Hardware(lambda: collect_hardware(self.is_elevated()))
        self.security = ChecksCache(self._security_checks)
        self.files = FileArea(settings.file_root)
        self.searches = SearchSlots()
        self.processes = Processes(elevated=self.is_elevated)
        self.services = Services(elevated=self.is_elevated)
        self.scheduled = Scheduled(elevated=self.is_elevated)
        self.updates = Updates(elevated=self.is_elevated,
                               power_pending=lambda: self.power.pending())
        self.power = Power(elevated=self.is_elevated, busy=self.updates.busy_reason)
        self._real_paths = {}  # program path -> resolved path, for files_path()
        self.logs = Logs(elevated=self.is_elevated)
        self.address_family = socket.AF_INET6 if ":" in settings.bind else socket.AF_INET
        super().__init__((settings.bind, settings.port), Handler)

    def _security_checks(self):
        reach = reachability(self.settings, self.addresses, getattr(self, "listener", None),
                             self.ips)
        return security_checks(self.settings, reach)

    def server_bind(self):
        if self.address_family == socket.AF_INET6 and _is_unspecified(self.settings.bind):
            # every spelling of "::" is dual-stack, whatever the OS default is
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        # not HTTPServer.server_bind: its getfqdn looks up this computer's name with no time
        # limit (for 0.0.0.0), which can hang the start-up; the name read at start does instead
        socketserver.TCPServer.server_bind(self)
        self.server_name = self.hostname
        self.server_port = self.server_address[1]
        self.listener = listener_of(self.socket)
        # from the address bound, not the BIND text: a host name there resolves to one
        self._held = _hold_ipv6_side(self.server_address[0], self.server_port)

    def server_close(self):
        self.watchdog.stop()
        held = getattr(self, "_held", None)
        if held is not None:
            held.close()
        super().server_close()

    def sample_stats(self):
        gpu = self._sampler.gpu()  # before the lock: a cold GPU reader can take a few seconds
        sensors = self._sampler.sensors()  # likewise, the first sensors reading
        with self._sample_lock:
            body = self._sampler.sample_base()
        body["sensors"] = sensors
        body["gpu_pct"] = gpu
        return body

    def get_accounts(self):
        """The account service, made once on first use; None where there is no backend."""
        with self._accounts_lock:
            if not self._accounts_made:
                self._accounts = self._accounts_factory()
                self._accounts_made = True
            return self._accounts

    def change_user(self, name, action, body, client):
        """One account change at a time (the safeguards read the current state, so two
        requests must not interleave). Returns (the user's listing entry for create and
        groups, else None; a warning or None). A listing that fails after the change must not
        turn it into an error."""
        with self._users_lock:
            accounts = self.get_accounts()
            warning = apply_users_change(accounts, name, action, body, say, client)
            if action not in ("create", "groups"):
                return None, warning
            wanted = body["name"] if action == "create" else name
            try:
                found = next((u for u in accounts.snapshot()["users"] if u["name"] == wanted),
                             None)
            except Exception:  # noqa: BLE001  (the change is done; report it as done)
                found = None
            return found or {"name": wanted}, warning

    def files_path(self, program):
        """Where Files finds a process's program (relative to FILE_ROOT), or None when it is
        outside FILE_ROOT or unknown. Resolved paths are remembered: the list refreshes often."""
        if not program:
            return None
        real = self._real_paths.get(program)
        if real is None:
            if len(self._real_paths) > 4096:
                self._real_paths.clear()
            real = self._real_paths[program] = os.path.realpath(program)
        # files.root is the root as the system names it (case, Unicode form), as programs are
        return files_path_of(real, self.files.root)

    def is_elevated(self):
        return self._euid() == 0

    def request_stop(self):
        self.stop_requested.set()

    def conn_key(self):
        """The watchdog key of the connection served by the current thread."""
        return self._local.key

    def verify_request(self, request, client_address):
        """Runs in the accept loop: network allow-list, then the connection cap."""
        ip = client_address[0]
        if not is_allowed(ip, self.settings.allowed_networks):
            try:
                shown = str(normalize_ip(ip))
            except ValueError:
                shown = _printable(ip)
            line = self.refusals.note(shown)
            if line:
                say(line)
            return False
        # Full (for this address or for everyone): the connection is closed at once.
        return self.slots.take(ip, has_session=self.sessions.has_live(ip))

    def signed_in_slot(self, client_address):
        """The connection served by this thread carries a valid session (once per connection)."""
        if not getattr(self._local, "signed_in", False):
            self._local.signed_in = True
            self.slots.signed_in(client_address[0])

    def release_slot(self, client_address, served=True):
        """Give back the slot verify_request took for this connection. served: released by the
        thread that served it (which knows whether it signed in)."""
        signed_in = served and getattr(self._local, "signed_in", False)
        self._local.signed_in = False
        self.slots.release(client_address[0], signed_in)

    def process_request(self, request, client_address):
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.release_slot(client_address, served=False)  # no thread was started for it
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.release_slot(client_address)

    def finish_request(self, request, client_address):
        """Runs in the connection's own thread: the TLS handshake happens here."""
        key = self._local.key = object()
        request.settimeout(HEADER_TIMEOUT_S)
        self.watchdog.arm(key, request, HEADER_DEADLINE_S)
        conn = request
        try:
            if self.ssl_context is not None:
                conn = self.ssl_context.wrap_socket(request, server_side=True,
                                                    do_handshake_on_connect=False)
                try:
                    conn.do_handshake()
                except (OSError, ssl.SSLError, ValueError):
                    return  # failed or too slow (e.g. the browser refused the certificate)
            self.RequestHandlerClass(conn, client_address, self)
        finally:
            self.watchdog.disarm(key)  # before any close, so the fd number is never reused
            if conn is not request:
                try:
                    conn.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                conn.close()

    def handle_error(self, request, client_address):
        exc = sys.exc_info()[1]
        if isinstance(exc, (OSError, ssl.SSLError)):
            return
        say("Warning: connection error: %s: %s" % (type(exc).__name__, _printable(exc)))

    def terminal_slot(self, change):
        """Take (+1) or give back (-1) one of the MAX_TERMINALS places; False when none is free."""
        with self.ws_tracker:
            if change > 0 and self._terminals >= self.settings.max_terminals:
                return False
            self._terminals += change
            return True

    def terminal_register(self, token, sock):
        with self.ws_tracker:
            self._terminal_socks.setdefault(token, set()).add(sock)

    def terminal_unregister(self, token, sock):
        with self.ws_tracker:
            socks = self._terminal_socks.get(token, set())
            socks.discard(sock)
            if not socks:
                self._terminal_socks.pop(token, None)

    def cut_terminals(self, token=None, after=TERMINAL_CUT_S):
        """Logout (one session's) or stop (all): a terminal normally notices within a quarter of
        a second and closes with its code; one stuck sending to a slow client is cut after
        `after` seconds, which ends its loop and its shell."""
        def cut():
            with self.ws_tracker:
                if token is None:
                    socks = [s for group in self._terminal_socks.values() for s in group]
                else:
                    socks = list(self._terminal_socks.get(token, ()))
            for sock in socks:
                try:
                    # The TCP socket only: SSLSocket.shutdown would drop its TLS state while the
                    # handler thread may still be sending, and the next piece would go out
                    # unencrypted. A plain shutdown makes that send fail instead.
                    socket.socket.shutdown(sock, socket.SHUT_RDWR)
                except OSError:
                    pass
        timer = threading.Timer(after, cut)
        timer.daemon = True
        timer.start()

    def wait_for_websockets(self, timeout):
        deadline = time.monotonic() + timeout
        with self.ws_tracker:
            while self.ws_count > 0:
                left = deadline - time.monotonic()
                if left <= 0:
                    return
                self.ws_tracker.wait(left)


def _tls_context(cert):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    try:
        ctx.load_cert_chain(str(cert.cert_path))
    except (OSError, ssl.SSLError) as exc:
        raise _fail("the certificate could not be loaded (%s)" % exc) from exc
    return ctx


def _listen_addresses(listener, ips):
    """Addresses for the "Listening on" lines, from the bound socket (see Listener)."""
    served = _served(listener, ips)
    if not listener.address.is_unspecified:
        return [str(a) for a in served]
    found = [str(a) for a in served if not (a.version == 6 and a.is_link_local)]
    return found or (["127.0.0.1"] if listener.address.version == 4 else ["::1"])


def _url_host(ip):
    return "[%s]" % ip if ":" in ip else ip


def _server_names(settings, hostname, ips):
    """(names, addresses) for both the certificate and the Host allow-list."""
    names = ["localhost"]
    if hostname:
        names.append(hostname)
        if not hostname.endswith(".local"):
            names.append(hostname.split(".")[0] + ".local")
    addresses = ["127.0.0.1", "::1"] + list(ips)
    if settings.bind and not _is_unspecified(settings.bind):  # "" is the IPv4 wildcard
        addresses.append(settings.bind)
    for host in settings.extra_hosts:  # validated in load_settings: a name or an address
        try:
            ipaddress.ip_address(host)
        except ValueError:
            names.append(host)
        else:
            addresses.append(host)
    return names, addresses


def _extra_urls(settings, scheme):
    """Console URLs for the EXTRA_HOSTS entries."""
    return ["%s://%s:%d" % (scheme, _url_host(host), settings.port)
            for host in settings.extra_hosts]


def _certificate_inputs(settings, hostname):
    """(names, addresses) for the certificate: stable, so without the IPv6 probe address."""
    return _server_names(settings, hostname, local_ips(probe_ipv6=False))


def _bind(settings, ctx, idle, names, addresses, hostname, ips):
    try:
        return Server(settings, ctx, idle, names, addresses, hostname, ips)
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            raise SettingsError("Port %d is already in use. Change PORT in the settings at "
                                "the top of this file." % settings.port) from None
        raise SettingsError("Could not listen on %s port %d (%s)."
                            % (settings.bind, settings.port, exc.strerror or exc)) from None


def _interrupt(*_):
    raise KeyboardInterrupt


def main(argv):
    if "--version" in argv:
        print(__version__)
        return 0
    # Until the server runs, Ctrl+C and SIGTERM abort the start-up cleanly (no traceback).
    previous = {sig: signal.signal(sig, _interrupt) for sig in (signal.SIGINT, signal.SIGTERM)}
    server = None
    try:
        try:
            settings = load_settings(globals())
            set_log_file(settings.log_file)
            if settings.password == "":
                say("Warning: PASSWORD is empty. Anyone on the allowed networks can log in.")
            hostname = socket.gethostname()
            ips = local_ips()
            names, addresses = _server_names(settings, hostname, ips)
            cert_names, cert_addresses = _certificate_inputs(settings, hostname)
            cert = ensure_certificate(settings.state_dir, cert_names, cert_addresses) \
                if settings.https else None
            ctx = _tls_context(cert) if cert else None
            idle = IdleTracker(settings.idle_timeout_s)
            server = _bind(settings, ctx, idle, names, addresses, hostname, ips)
        except (SettingsError, TlsError) as exc:
            say("Error: %s" % exc)
            return 1
        stop = server.stop_requested
        for sig in previous:
            signal.signal(sig, lambda *_: stop.set())
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.25},
                         daemon=True).start()
        idle.touch()  # the idle clock starts when the server is listening
        for ip in _listen_addresses(server.listener, ips):
            say("Listening on %s://%s:%d" % (server.scheme, _url_host(ip), settings.port))
        for url in _extra_urls(settings, server.scheme):
            say("Also answers at %s" % url)
        if cert:
            say("Certificate fingerprint (SHA-256): %s" % cert.fingerprint_sha256)
        say("Ctrl+C to stop")
        while not stop.wait(0.25):
            if server.updates.holds_idle():
                idle.touch()  # the idle timeout waits for an install (4 h at most)
            elif idle.expired():
                break
        busy = server.updates.busy_reason()
        if busy:
            say("Warning: %s They go on without SimpleAdmin; their output isn't shown." % busy)
        server.stopping.set()
        server.cut_terminals()
        server.shutdown()
        # Long enough for a terminal's shell to get its SIGKILL if it ignores the hang-up.
        server.wait_for_websockets(TERMINAL_CUT_S + TERMINAL_GRACE_S + 1.0)
        server.sessions.clear()
        server.server_close()
        say("SimpleAdmin stopped.")
        return 0
    except KeyboardInterrupt:  # during start-up
        if server is not None:
            server.server_close()
        say("SimpleAdmin stopped.")
        return 0
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)
