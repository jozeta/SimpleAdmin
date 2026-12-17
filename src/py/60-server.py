# HTTPS server: routes from docs/api.md, the stats WebSocket, idle timeout and start/stop.
import binascii
import errno
import ipaddress
import json
import math
import signal
import socket
import ssl
import sys
import threading
import time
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
MAX_JSON_BODY = 64 * 1024
WS_PUSH_INTERVAL_S = 2.0
WS_POLL_S = 0.25
JSON_TYPE = "application/json; charset=utf-8"

_print_lock = threading.Lock()


def say(line):
    """One console line; safe from any thread."""
    with _print_lock:
        print(line, flush=True)


def _printable(text, limit=200):
    """Request data made safe for one console line (no control characters)."""
    return "".join(ch if ch.isprintable() else "?" for ch in str(text)[:limit])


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

    def _respond(self, status, body=b"", ctype=None, headers=()):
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
        try:
            self._route(method)
        except _BadRequest as exc:
            self.close_connection = True
            self._error(exc.status, exc.code, str(exc))
        except (OSError, ssl.SSLError):
            self.close_connection = True  # the client went away; nothing to report
        except Exception as exc:
            self.close_connection = True
            say("Warning: internal error on %s %s: %s: %s" % (
                method, _printable(self._path()), type(exc).__name__, _printable(exc)))
            if not self._responded:
                try:
                    self._error(500, "internal", "Something went wrong on the server.")
                except OSError:
                    pass

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    # ---- request helpers

    def _origin_ok(self):
        host = self.headers.get("Host")
        origin = self.headers.get("Origin")
        if not host or not origin:
            return False
        return origin == "%s://%s" % (self.server.scheme, host)

    def _post_checks_ok(self):
        return self._origin_ok() and self.headers.get("X-SimpleAdmin") == "1"

    def _token(self):
        for header in self.headers.get_all("Cookie") or ():
            for part in header.split(";"):
                name, sep, value = part.strip().partition("=")
                if sep and name == COOKIE_NAME and value:
                    return value
        return None

    def _session(self):
        """The valid session token, or None. A valid one counts as activity."""
        token = self._token()
        if token and self.server.sessions.valid(token):
            self.server.idle.touch()
            return token
        return None

    def _read_json(self):
        if self.headers.get("Transfer-Encoding"):
            raise _BadRequest(400, "bad_request", "Chunked request bodies are not supported.")
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            raise _BadRequest(400, "bad_request", "Invalid Content-Length.") from None
        if length < 0:
            raise _BadRequest(400, "bad_request", "Invalid Content-Length.")
        if length > MAX_JSON_BODY:
            raise _BadRequest(413, "too_large", "The request body is too large.")
        raw = self.rfile.read(length) if length else b""
        if len(raw) != length:
            raise _BadRequest(400, "bad_request", "The request body was cut short.")
        if not raw:
            return {}
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise _BadRequest(400, "bad_request", "The request body is not valid JSON.") from None

    def _cookie(self, token, max_age=None):
        parts = ["%s=%s" % (COOKIE_NAME, token), "HttpOnly", "SameSite=Strict", "Path=/"]
        if max_age is not None:
            parts.append("Max-Age=%d" % max_age)
        if self.server.scheme == "https":
            parts.append("Secure")
        return ("Set-Cookie", "; ".join(parts))

    def _stats(self):
        body = self.server.sample_stats()
        left = self.server.idle.remaining()
        body["idle_remaining_s"] = None if left is None else round(left, 1)
        return body

    # ---- routes

    def _route(self, method):
        path = self._path()
        if method == "GET" and not path.startswith("/api/") and path != "/ws/stats":
            self._session()  # an authenticated page load is activity too
            asset = ASSETS.get(path)
            if asset is None:
                self._respond(404, b"404 Not Found\n", "text/plain; charset=utf-8")
            else:
                self._respond(200, asset[1], asset[0])
            return
        routes = {
            ("GET", "/api/session"): self._api_session,
            ("POST", "/api/login"): self._api_login,
            ("POST", "/api/logout"): self._api_logout,
            ("GET", "/api/system"): self._api_system,
            ("GET", "/api/stats"): self._api_stats,
            ("POST", "/api/keepalive"): self._api_keepalive,
            ("POST", "/api/stop"): self._api_stop,
            ("GET", "/ws/stats"): self._ws_stats,
        }
        handler = routes.get((method, path))
        if handler is None:
            if any(p == path for _, p in routes):
                self._error(405, "method_not_allowed", "This method is not allowed here.")
            elif path.startswith("/api/"):
                self._error(404, "not_found", "There is no such API endpoint.")
            else:
                self._respond(404, b"404 Not Found\n", "text/plain; charset=utf-8")
            return
        if path in ("/api/session", "/api/login", "/ws/stats"):
            handler()
            return
        token = self._session()
        if token is None:
            self._error(401, "not_logged_in", "Log in first.")
            return
        if method == "POST" and not self._post_checks_ok():
            self._error(403, "bad_origin", "The request did not come from this page.")
            return
        handler(token)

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
        wait = self.server.limiter.attempt(ip)
        if wait > 0:
            retry = max(1, int(math.ceil(wait)))
            self._json(429, {"error": "too_many_attempts", "retry_after": retry,
                             "message": "Too many attempts. Try again in %d seconds." % retry},
                       headers=[("Retry-After", str(retry))])
            return
        if not passwords_match(password, self.server.settings.password):
            self._error(401, "wrong_password", "Wrong password.")
            return
        self.server.limiter.succeeded(ip)
        self.server.idle.touch()
        token = self.server.sessions.create()
        self._json(200, {"ok": True}, headers=[self._cookie(token)])

    def _api_logout(self, token):
        self.server.sessions.drop(token)
        self._respond(204, headers=[self._cookie("", max_age=0)])

    def _api_system(self, token):
        body = system_info(self.server.settings)
        timeout = self.server.settings.idle_timeout_s
        body["version"] = __version__
        body["idle_timeout_s"] = int(timeout) if float(timeout).is_integer() else timeout
        self._json(200, body)

    def _api_stats(self, token):
        self._json(200, self._stats())

    def _api_keepalive(self, token):
        self._respond(204)

    def _api_stop(self, token):
        self.close_connection = True
        self._respond(202)
        self.server.request_stop()

    # ---- WebSocket

    def _ws_stats(self):
        if self._session() is None:
            self._error(401, "not_logged_in", "Log in first.")
            return
        if not self._origin_ok():
            self._error(403, "bad_origin", "The request did not come from this page.")
            return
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
            return
        self.close_connection = True
        self._respond(101, headers=[("Upgrade", "websocket"), ("Connection", "Upgrade"),
                                    ("Sec-WebSocket-Accept", ws_accept_key(key))])
        with self.server.ws_tracker:
            self.server.ws_count += 1
        try:
            self._ws_loop(self.connection)
        finally:
            with self.server.ws_tracker:
                self.server.ws_count -= 1
                self.server.ws_tracker.notify_all()

    def _ws_send(self, sock, payload, opcode):
        sock.settimeout(HEADER_TIMEOUT_S)
        sock.sendall(encode_frame(payload, opcode))

    def _ws_close(self, sock, code):
        try:
            self._ws_send(sock, code.to_bytes(2, "big"), WS_CLOSE)
        except OSError:
            pass

    def _ws_loop(self, sock):
        reader = SocketReader(sock)
        next_push = 0.0
        while True:
            if self.server.stopping.is_set():
                self._ws_close(sock, 1001)
                return
            now = time.monotonic()
            if now >= next_push:
                self._ws_send(sock, json.dumps(self._stats()).encode("utf-8"), WS_TEXT)
                next_push = now + WS_PUSH_INTERVAL_S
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


class Server(ThreadingHTTPServer):
    daemon_threads = True
    block_on_close = False

    def __init__(self, settings, ssl_context, idle):
        self.settings = settings
        self.ssl_context = ssl_context
        self.scheme = "https" if ssl_context else "http"
        self.idle = idle
        self.sessions = Sessions()
        self.limiter = LoginLimiter()
        self.stopping = threading.Event()
        self.stop_requested = threading.Event()
        self.ws_tracker = threading.Condition()
        self.ws_count = 0
        self._sampler = StatsSampler()
        self._sample_lock = threading.Lock()
        self.address_family = socket.AF_INET6 if ":" in settings.bind else socket.AF_INET
        super().__init__((settings.bind, settings.port), Handler)

    def server_bind(self):
        if self.address_family == socket.AF_INET6 and self.settings.bind == "::":
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()

    def sample_stats(self):
        with self._sample_lock:
            return self._sampler.sample()

    def request_stop(self):
        self.stop_requested.set()

    def verify_request(self, request, client_address):
        ip = client_address[0]
        if is_allowed(ip, self.settings.allowed_networks):
            return True
        try:
            shown = str(normalize_ip(ip))
        except ValueError:
            shown = _printable(ip)
        say("Refused connection from %s (not in ALLOWED_NETWORKS)" % shown)
        return False

    def finish_request(self, request, client_address):
        """Runs in the connection's own thread: the TLS handshake happens here."""
        request.settimeout(HEADER_TIMEOUT_S)
        if self.ssl_context is None:
            self.RequestHandlerClass(request, client_address, self)
            return
        try:
            conn = self.ssl_context.wrap_socket(request, server_side=True)
        except (OSError, ssl.SSLError, ValueError):
            return  # failed handshake (e.g. the browser refused the certificate)
        try:
            self.RequestHandlerClass(conn, client_address, self)
        finally:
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


def _listen_addresses(bind):
    if bind not in ("0.0.0.0", "::"):
        return [bind]
    found = []
    for ip in local_ips():
        try:
            addr = ipaddress.ip_address(ip)
        except ValueError:
            continue
        if addr.version == 6 and (bind == "0.0.0.0" or addr.is_link_local):
            continue
        found.append(ip)
    return found or (["127.0.0.1"] if bind == "0.0.0.0" else ["::1"])


def _url_host(ip):
    return "[%s]" % ip if ":" in ip else ip


def _certificate(settings):
    host = socket.gethostname()
    hostnames = ["localhost", host]
    if host and not host.endswith(".local"):
        hostnames.append(host.split(".")[0] + ".local")
    ips = ["127.0.0.1", "::1"] + local_ips()
    if settings.bind not in ("0.0.0.0", "::"):
        ips.append(settings.bind)
    return ensure_certificate(settings.state_dir, hostnames, ips)


def main(argv):
    if "--version" in argv:
        print(__version__)
        return 0
    try:
        settings = load_settings(globals())
        if settings.password == "":
            say("Warning: PASSWORD is empty. Anyone on the allowed networks can log in.")
        cert = _certificate(settings) if settings.https else None
        ctx = _tls_context(cert) if cert else None
        idle = IdleTracker(settings.idle_timeout_s)
        try:
            server = Server(settings, ctx, idle)
        except OSError as exc:
            if exc.errno == errno.EADDRINUSE:
                raise SettingsError("Port %d is already in use. Change PORT in the settings at "
                                    "the top of this file." % settings.port) from None
            raise SettingsError("Could not listen on %s port %d (%s)."
                                % (settings.bind, settings.port, exc.strerror or exc)) from None
    except (SettingsError, TlsError) as exc:
        say("Error: %s" % exc)
        return 1
    except KeyboardInterrupt:  # Ctrl+C while starting (e.g. during certificate creation)
        say("SimpleAdmin stopped.")
        return 0

    stop = server.stop_requested
    previous = {}
    for sig in (signal.SIGINT, signal.SIGTERM):
        previous[sig] = signal.signal(sig, lambda *_: stop.set())
    try:
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.25},
                         daemon=True).start()
        for ip in _listen_addresses(settings.bind):
            say("Listening on %s://%s:%d" % (server.scheme, _url_host(ip), settings.port))
        if cert:
            say("Certificate fingerprint (SHA-256): %s" % cert.fingerprint_sha256)
        say("Ctrl+C to stop")
        while not stop.wait(0.25):
            if idle.expired():
                break
        server.stopping.set()
        server.shutdown()
        server.wait_for_websockets(1.0)
        server.sessions.clear()
        server.server_close()
        say("SimpleAdmin stopped.")
        return 0
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)
