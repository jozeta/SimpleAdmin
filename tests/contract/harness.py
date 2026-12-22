"""Black-box harness for the SimpleAdmin contract suite (stdlib only).

``start_server(kind, overrides)`` rewrites the settings block of a temp copy of the dist file,
starts it, waits for the ``Listening on`` console line and returns a ``Running``.

CLI (used by the Playwright global setup)::

    python3 -m tests.contract.harness serve --kind py|ps [--set KEY=JSON ...]

prints one JSON line ``{"base_url", "password", "pid"}``, keeps serving until stdin closes or
SIGTERM, then stops the server.
"""

from __future__ import annotations

import argparse
import atexit
import base64
import hashlib
import http.client
import json
import os
import re
import shutil
import signal
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DIST = {"py": ROOT / "dist" / "simpleadmin.py", "ps": ROOT / "dist" / "simpleadmin.ps1"}
TEST_PASSWORD = "contract-test-pw"
START_TIMEOUT = 15.0
SETTINGS_BEGIN = "# ---- SimpleAdmin settings ----"
SETTINGS_END = "# ---- end of settings ----"

WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
LISTEN_RE = re.compile(r"^Listening on (https?)://(\S+)$", re.M)
FINGERPRINT_RE = re.compile(
    r"^Certificate fingerprint \(SHA-256\): ((?:[0-9A-F]{2}:)*[0-9A-F]{2})$", re.M
)


class HarnessError(AssertionError):
    pass


# --------------------------------------------------------------------------- config rewriting


def py_literal(value) -> str:
    return repr(value)


# PowerShell treats the typographic single quotes like ' inside single-quoted strings.
_PS_QUOTES = "'\u2018\u2019\u201a\u201b"
_PS_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def ps_literal(value) -> str:
    if value is True:
        return "$true"
    if value is False:
        return "$false"
    if value is None:
        return "$null"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, str):
        quoted = "".join("'" + ch if ch in _PS_QUOTES else ch for ch in value)
        return "'" + quoted + "'"
    if isinstance(value, (list, tuple)):
        return "@(" + ",".join(ps_literal(v) for v in value) + ")"
    if isinstance(value, dict):
        for k in value:
            if not _PS_KEY_RE.fullmatch(str(k)):
                raise ValueError(f"bad PowerShell hashtable key: {k!r}")
        return "@{ " + "; ".join(f"{k} = {ps_literal(v)}" for k, v in value.items()) + " }"
    raise TypeError(f"cannot render {value!r} for PowerShell")


def rewrite_config(source: str, kind: str, settings: dict) -> str:
    """Append the settings at the end of the config block; a later assignment wins."""
    if SETTINGS_BEGIN not in source or SETTINGS_END not in source:
        raise HarnessError("settings markers not found in the dist file")
    render = py_literal if kind == "py" else ps_literal
    prefix = "" if kind == "py" else "$"
    lines = ["# harness overrides"]
    lines += [f"{prefix}{key} = {render(value)}" for key, value in settings.items()]
    block = "\n".join(lines) + "\n"
    head, tail = source.split(SETTINGS_END, 1)
    return head + block + SETTINGS_END + tail


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# --------------------------------------------------------------------------- responses and client


class Response:
    def __init__(self, status, headers, body):
        self.status = status
        self.headers = headers  # list of (name, value)
        self.body = body

    def header(self, name):
        name = name.lower()
        for k, v in self.headers:
            if k.lower() == name:
                return v
        return None

    def set_cookies(self):
        return [v for k, v in self.headers if k.lower() == "set-cookie"]

    def json(self):
        return json.loads(self.body.decode("utf-8"))

    def text(self):
        return self.body.decode("utf-8", "replace")


def _client_context() -> ssl.SSLContext:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


class Client:
    """HTTP(S) client with a cookie jar. Sets Origin and X-SimpleAdmin by default."""

    def __init__(self, running: Running):
        self.running = running
        self.cookies: dict = {}

    def _connect(self):
        r = self.running
        if r.scheme == "https":
            conn = http.client.HTTPSConnection(
                r.host, r.port, timeout=10, context=_client_context()
            )
            conn.connect()
            r.check_fingerprint(conn.sock.getpeercert(binary_form=True))
            return conn
        conn = http.client.HTTPConnection(r.host, r.port, timeout=10)
        conn.connect()
        return conn

    def request(self, method, path, body=None, *, origin="default", xsa=True, headers=None,
                cookies=True):
        hdrs = {}
        if origin == "default":
            origin = self.running.base_url
        if origin is not None:
            hdrs["Origin"] = origin
        if xsa:
            hdrs["X-SimpleAdmin"] = "1"
        if cookies and self.cookies:
            hdrs["Cookie"] = "; ".join("{}={}".format(*kv) for kv in self.cookies.items())
        data = None
        if isinstance(body, bytes):  # a raw upload
            data = body
            hdrs["Content-Type"] = "application/octet-stream"
        elif body is not None:
            data = json.dumps(body).encode("utf-8")
            hdrs["Content-Type"] = "application/json; charset=utf-8"
        hdrs.update(headers or {})
        conn = self._connect()
        try:
            conn.request(method, path, body=data, headers=hdrs)
            resp = conn.getresponse()
            payload = resp.read()
            result = Response(resp.status, resp.getheaders(), payload)
        finally:
            conn.close()
        for cookie in result.set_cookies():
            pair = cookie.split(";", 1)[0]
            name, _, value = pair.partition("=")
            if value:
                self.cookies[name.strip()] = value.strip()
            else:
                self.cookies.pop(name.strip(), None)
        return result

    def get(self, path, **kw):
        return self.request("GET", path, **kw)

    def post(self, path, body=None, **kw):
        return self.request("POST", path, body, **kw)

    def login(self, password=None):
        pw = self.running.password if password is None else password
        return self.post("/api/login", {"password": pw})


# --------------------------------------------------------------------------- WebSocket (RFC 6455)


class WebSocket:
    """Minimal test-only client: masked text frames, close, ping replies."""

    def __init__(self, running: Running, path: str, *, origin="default", cookies=None,
                 rcvbuf=None):
        self.status = None
        self.headers = []
        self.close_code = None
        if origin == "default":
            origin = running.base_url
        if rcvbuf:  # a small window, to play a slow client whose server-side sends block
            raw = socket.socket(socket.AF_INET6 if ":" in running.host else socket.AF_INET)
            raw.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, rcvbuf)
            raw.settimeout(10)
            raw.connect((running.host, running.port))
        else:
            raw = socket.create_connection((running.host, running.port), timeout=10)
        sock = raw
        try:
            if running.scheme == "https":
                sock = _client_context().wrap_socket(raw, server_hostname=running.host)
                running.check_fingerprint(sock.getpeercert(binary_form=True))
            self.sock = sock
            self._handshake(running, path, origin, cookies)
        except BaseException:
            sock.close()
            raise

    def _handshake(self, running, path, origin, cookies):
        sock = self.sock
        key = base64.b64encode(os.urandom(16)).decode()
        lines = [
            f"GET {path} HTTP/1.1",
            f"Host: {running.host}:{running.port}",
            "Upgrade: websocket",
            "Connection: Upgrade",
            f"Sec-WebSocket-Key: {key}",
            "Sec-WebSocket-Version: 13",
        ]
        if origin is not None:
            lines.append(f"Origin: {origin}")
        if cookies:
            lines.append("Cookie: " + "; ".join("{}={}".format(*kv) for kv in cookies.items()))
        sock.sendall(("\r\n".join(lines) + "\r\n\r\n").encode())
        head = b""
        try:
            while b"\r\n\r\n" not in head:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                head += chunk
        except ConnectionResetError:
            pass  # a refused handshake may reset the connection: status stays None
        head, _, self._buf = head.partition(b"\r\n\r\n")
        text = head.decode("latin-1").split("\r\n")
        self.status = int(text[0].split()[1]) if text and text[0].startswith("HTTP/") else None
        self.headers = [tuple(h.split(":", 1)) for h in text[1:] if ":" in h]
        self.closed = self.status != 101
        if self.status == 101:
            want = base64.b64encode(hashlib.sha1((key + WS_GUID).encode()).digest()).decode()
            seen = {k.strip().lower(): v.strip() for k, v in self.headers}
            got = seen.get("sec-websocket-accept")
            if got != want:
                raise HarnessError(f"bad Sec-WebSocket-Accept: {got!r} (expected {want!r})")

    def _read(self, n):
        while len(self._buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("websocket closed by peer")
            self._buf += chunk
        out, self._buf = self._buf[:n], self._buf[n:]
        return out

    def _send_frame(self, opcode, payload=b""):
        header = bytes([0x80 | opcode])
        n = len(payload)
        if n < 126:
            header += bytes([0x80 | n])
        elif n < 65536:
            header += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            header += bytes([0x80 | 127]) + struct.pack(">Q", n)
        mask = os.urandom(4)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(header + mask + masked)

    def send_text(self, text: str):
        self._send_frame(0x1, text.encode("utf-8"))

    def send_binary(self, data: bytes):
        self._send_frame(0x2, data)

    def recv_message(self, timeout=5.0):
        """Next data message as ("text", str) or ("binary", bytes); errors as recv_text."""
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"no websocket message within {timeout:.1f} s")
            self.sock.settimeout(remaining)
            try:
                b1, b2 = self._read(2)
                length = b2 & 0x7F
                if length == 126:
                    length = struct.unpack(">H", self._read(2))[0]
                elif length == 127:
                    length = struct.unpack(">Q", self._read(8))[0]
                payload = self._read(length)
            except socket.timeout:
                raise TimeoutError(f"no websocket message within {timeout:.1f} s") from None
            opcode = b1 & 0x0F
            if opcode == 0x1:
                return "text", payload.decode("utf-8")
            if opcode == 0x2:
                return "binary", payload
            if opcode == 0x8:
                self.closed = True
                if len(payload) >= 2:
                    self.close_code = struct.unpack(">H", payload[:2])[0]
                raise ConnectionError("websocket closed by server")
            if opcode == 0x9:
                self._send_frame(0xA, payload)

    def recv_text(self, timeout=5.0):
        """Next text message; raises TimeoutError if none arrives, ConnectionError on close."""
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"no websocket message within {timeout:.1f} s")
            self.sock.settimeout(remaining)
            try:
                b1, b2 = self._read(2)
                length = b2 & 0x7F
                if length == 126:
                    length = struct.unpack(">H", self._read(2))[0]
                elif length == 127:
                    length = struct.unpack(">Q", self._read(8))[0]
                payload = self._read(length)
            except socket.timeout:
                raise TimeoutError(f"no websocket message within {timeout:.1f} s") from None
            opcode = b1 & 0x0F
            if opcode == 0x1:
                return payload.decode("utf-8")
            if opcode == 0x8:
                self.closed = True
                if len(payload) >= 2:
                    self.close_code = struct.unpack(">H", payload[:2])[0]
                raise ConnectionError("websocket closed by server")
            if opcode == 0x9:
                self._send_frame(0xA, payload)

    def close(self):
        if not self.closed:
            try:
                self._send_frame(0x8, struct.pack(">H", 1000))
            except OSError:
                pass
        self.closed = True
        try:
            self.sock.close()
        except OSError:
            pass


# --------------------------------------------------------------------------- the running server


class Running:
    def __init__(self, kind, proc, tmp, port, password):
        self.kind = kind
        self.proc = proc
        self.tmp = tmp
        self.port = port
        self.password = password
        self.host = "127.0.0.1"
        self.scheme = "https"
        self.fingerprint = None
        self._lines: list = []
        self._lock = threading.Lock()
        self._reader = threading.Thread(target=self._read_output, daemon=True)
        self._reader.start()

    def _read_output(self):
        for raw in iter(self.proc.stdout.readline, b""):
            with self._lock:
                self._lines.append(raw.decode("utf-8", "replace"))

    @property
    def base_url(self):
        return f"{self.scheme}://{self.host}:{self.port}"

    def output(self) -> str:
        with self._lock:
            return "".join(self._lines).replace("\r\n", "\n")

    def wait_for(self, regex, timeout):
        pattern = re.compile(regex, re.M)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            match = pattern.search(self.output())
            if match:
                return match
            if self.proc.poll() is not None:
                time.sleep(0.2)  # let the reader drain
                return pattern.search(self.output())
            time.sleep(0.05)
        return pattern.search(self.output())

    def check_fingerprint(self, der: bytes):
        if self.fingerprint is None:
            raise HarnessError("server printed no certificate fingerprint\n" + self.output())
        digest = hashlib.sha256(der).hexdigest().upper()
        seen = ":".join(digest[i:i + 2] for i in range(0, len(digest), 2))
        if seen != self.fingerprint:
            raise HarnessError(
                f"certificate fingerprint mismatch: served {seen}, printed {self.fingerprint}"
            )

    def client(self) -> Client:
        return Client(self)

    def ws(self, path, *, client: Client | None = None, origin="default",
           rcvbuf=None) -> WebSocket:
        return WebSocket(self, path, origin=origin, cookies=client.cookies if client else None,
                         rcvbuf=rcvbuf)

    def wait_exit(self, timeout):
        """Return the exit code, or None if the process is still running after ``timeout`` s."""
        try:
            code = self.proc.wait(timeout)
        except subprocess.TimeoutExpired:
            return None
        self._reader.join(2)
        return code

    def alive(self):
        return self.proc.poll() is None

    def stop(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(5)
        self._reader.join(2)
        # Closing the pipe under a reader that is still in readline() can raise; the reader is a
        # daemon thread and ends on EOF, so leave the pipe to it in that case.
        if self.proc.stdout and not self._reader.is_alive():
            try:
                self.proc.stdout.close()
            except (OSError, ValueError, RuntimeError):
                pass
        if self.kind == "ps":
            _note_windows_certificate(self.tmp / "state" / "cert.json")
        shutil.rmtree(self.tmp, ignore_errors=True)


# The Windows server keeps its certificate in the user's store (Cert:/CurrentUser/My), outside the
# temporary STATE_DIR. Each run makes one, so the harness removes them all in one go at exit.
_windows_certificates: list = []


def _note_windows_certificate(meta_path: Path):
    try:
        thumbprint = json.loads(meta_path.read_text(encoding="utf-8")).get("thumbprint", "")
    except (OSError, ValueError, AttributeError):
        return
    if re.fullmatch(r"[0-9A-F]{40}", str(thumbprint)):
        if not _windows_certificates:
            atexit.register(_remove_windows_certificates)
        _windows_certificates.append(thumbprint)


def _remove_windows_certificates():
    """Remove the certificates and their private keys (as the server's CertStore.Delete does)."""
    thumbs = ",".join(f"'{t}'" for t in _windows_certificates)
    script = (
        "$s = New-Object Security.Cryptography.X509Certificates.X509Store('My','CurrentUser');"
        "$s.Open('ReadWrite');"
        f"foreach ($t in @({thumbs})) {{"
        " foreach ($c in $s.Certificates.Find('FindByThumbprint', $t, $false)) {"
        "  try { $k = [Security.Cryptography.X509Certificates.ECDsaCertificateExtensions]"
        "::GetECDsaPrivateKey($c);"
        "   if ($k -is [Security.Cryptography.ECDsaCng]) { $k.Key.Delete() } } catch { }"
        "  $s.Remove($c) } };"
        "$s.Close()"
    )
    try:
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                       stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        pass


def _command(kind, script):
    if kind == "py":
        return [sys.executable, "-u", str(script)]
    exe = "pwsh" if os.environ.get("SA_PWSH") == "1" else "powershell"
    return [exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)]


PORT_IN_USE = "is already in use"


def start_server(kind: str = "py", overrides: dict | None = None, *, env: dict | None = None,
                 expect: str = "listening") -> Running:
    """Start a configured server.

    ``expect="listening"`` waits for the first ``Listening on`` line (15 s) and fails with the
    captured output otherwise. ``expect="exit"`` waits for the process to exit instead (for start-up
    errors); it fails if it is still running after 15 s.

    When the harness picked the port itself and another process took it between free_port() and
    the bind, start-up is retried once with a new port.
    """
    try:
        return _start_once(kind, overrides, env=env, expect=expect)
    except HarnessError as exc:
        if expect != "listening" or "PORT" in (overrides or {}) or PORT_IN_USE not in str(exc):
            raise
    return _start_once(kind, overrides, env=env, expect=expect)


def _stack_dump(running) -> str:
    """The output of a Python server that hangs, with where each of its threads is: SIGABRT makes
    faulthandler (PYTHONFAULTHANDLER) print the stacks before the process ends."""
    if running.kind == "py" and running.proc.poll() is None:
        running.proc.send_signal(signal.SIGABRT)
        try:
            running.proc.wait(5)
        except subprocess.TimeoutExpired:
            pass
        running._reader.join(2)
    return running.output()


def _start_once(kind, overrides, *, env, expect) -> Running:
    if kind not in DIST:
        raise ValueError("kind must be 'py' or 'ps'")
    tmp = Path(tempfile.mkdtemp(prefix="sa-contract-"))
    try:
        settings = {
            "PORT": free_port(),
            "BIND": "127.0.0.1",
            "STATE_DIR": str(tmp / "state"),
            "PASSWORD": TEST_PASSWORD,
        }
        settings.update(overrides or {})
        source = DIST[kind].read_text(encoding="utf-8")
        script = tmp / DIST[kind].name
        text = rewrite_config(source, kind, settings)
        script.write_bytes(text.encode("utf-8-sig" if kind == "ps" else "utf-8"))
        full_env = dict(os.environ)
        full_env.update({"PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1",
                         # a start-up that hangs is dumped on SIGABRT (see _stack_dump)
                         "PYTHONFAULTHANDLER": "1"})
        full_env.update(env or {})
        proc = subprocess.Popen(
            _command(kind, script), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, env=full_env, cwd=str(tmp),
        )
    except Exception as exc:
        shutil.rmtree(tmp, ignore_errors=True)
        if isinstance(exc, HarnessError):
            raise
        raise HarnessError(f"could not start the {kind} server: {exc!r}") from exc
    running = Running(kind, proc, tmp, int(settings["PORT"]), str(settings["PASSWORD"]))
    started = time.monotonic()
    try:
        if expect == "exit":
            if running.wait_exit(START_TIMEOUT) is None:
                raise HarnessError(
                    f"server did not exit within {START_TIMEOUT:.0f} s\n"
                    f"--- output ---\n{running.output()}"
                )
            return running
        match = running.wait_for(LISTEN_RE.pattern, START_TIMEOUT)
        if not match:
            waited = time.monotonic() - started
            code = proc.poll()
            raise HarnessError(
                f"server did not print 'Listening on' after {waited:.1f} s "
                f"(limit {START_TIMEOUT:.0f} s, exit code {code})\n"
                f"--- output ---\n{_stack_dump(running) if code is None else running.output()}"
            )
        running.scheme = match.group(1)
        if running.scheme == "https":
            fp = running.wait_for(FINGERPRINT_RE.pattern, 3.0)
            if not fp:
                raise HarnessError(
                    "no certificate fingerprint line\n--- output ---\n" + running.output()
                )
            running.fingerprint = fp.group(1)
        return running
    except BaseException:
        running.stop()
        raise


# --------------------------------------------------------------------------- CLI


def _serve(args) -> int:
    overrides = {}
    for item in args.set or []:
        key, sep, raw = item.partition("=")
        if not sep:
            print("--set needs KEY=JSON", file=sys.stderr)
            return 2
        overrides[key] = json.loads(raw)
    stop_event = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop_event.set())
    running = start_server(args.kind, overrides)

    def watch_stdin():
        try:
            while sys.stdin.read(4096):
                pass
        finally:
            stop_event.set()

    threading.Thread(target=watch_stdin, daemon=True).start()
    info = {"base_url": running.base_url, "password": running.password, "pid": running.proc.pid}
    print(json.dumps(info), flush=True)
    try:
        while not stop_event.is_set() and running.alive():
            stop_event.wait(0.2)
        died = not stop_event.is_set()
    finally:
        running.stop()
    if died:
        print(f"server exited on its own (code {running.proc.returncode})\n{running.output()}",
              file=sys.stderr)
        return 1
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="harness")
    sub = parser.add_subparsers(dest="cmd", required=True)
    serve = sub.add_parser("serve", help="start a configured server and print its address")
    serve.add_argument("--kind", choices=["py", "ps"], default="py")
    serve.add_argument("--set", action="append", metavar="KEY=JSON")
    args = parser.parse_args(argv)
    return _serve(args)


if __name__ == "__main__":
    sys.exit(main())
