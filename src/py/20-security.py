# Security core: network allow-list, password check, login back-off, sessions.
import hmac
import ipaddress
import secrets
import threading
import time


def normalize_ip(text):
    """Parse an address, dropping any %zone and unwrapping IPv4-mapped IPv6."""
    addr = ipaddress.ip_address(text.split("%", 1)[0])
    mapped = getattr(addr, "ipv4_mapped", None)
    return mapped if mapped is not None else addr


def is_allowed(ip, networks):
    try:
        addr = normalize_ip(ip)
    except ValueError:
        return False
    return any(addr.version == net.version and addr in net for net in networks)


def passwords_match(given, expected):
    return hmac.compare_digest(given.encode("utf-8"), expected.encode("utf-8"))


class LoginLimiter:
    """Per-IP back-off: free for 4 failures, then 30 s doubling to 900 s."""

    FREE = 4
    BASE = 30.0
    CAP = 900.0

    def __init__(self, now=time.monotonic):
        self._now = now
        self._lock = threading.Lock()
        self._state = {}  # ip -> [failures, blocked_until]

    def check(self, ip):
        with self._lock:
            entry = self._state.get(ip)
            if not entry:
                return 0
            return max(0.0, entry[1] - self._now())

    def failed(self, ip):
        with self._lock:
            entry = self._state.setdefault(ip, [0, 0.0])
            entry[0] += 1
            over = entry[0] - self.FREE
            if over > 0:
                entry[1] = self._now() + min(self.CAP, self.BASE * 2 ** (over - 1))

    def succeeded(self, ip):
        with self._lock:
            self._state.pop(ip, None)

    def count(self, ip):
        with self._lock:
            entry = self._state.get(ip)
            return entry[0] if entry else 0


class Sessions:
    """In-memory session tokens."""

    def __init__(self, now=time.monotonic):
        self._now = now
        self._lock = threading.Lock()
        self._tokens = {}

    def create(self):
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._tokens[token] = self._now()
        return token

    def valid(self, token):
        with self._lock:
            return token in self._tokens

    def drop(self, token):
        with self._lock:
            self._tokens.pop(token, None)

    def clear(self):
        with self._lock:
            self._tokens.clear()
