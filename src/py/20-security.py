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
    return hmac.compare_digest(
        given.encode("utf-8", "surrogatepass"), expected.encode("utf-8", "surrogatepass")
    )


def _limiter_key(ip):
    """Bucket key: the address for IPv4, the /64 prefix for IPv6."""
    try:
        addr = normalize_ip(ip)
    except ValueError:
        return str(ip)
    if addr.version == 6:
        return str(ipaddress.ip_network("%s/64" % addr, strict=False))
    return str(addr)


class LoginLimiter:
    """Login back-off. attempt() counts a try up front, so parallel requests can't beat it.

    Each key gets 4 free failures, then a wait of 30 s doubling to 900 s. When more than
    GLOBAL_MAX failures land inside GLOBAL_WINDOW across all keys, every attempt waits >= 60 s.
    """

    FREE = 4
    BASE = 30.0
    CAP = 900.0
    GLOBAL_MAX = 30
    GLOBAL_WINDOW = 900.0
    GLOBAL_WAIT = 60.0
    DECAY = 900.0
    GOOD_TTL = 3600.0
    MAX_KEYS = 10000

    def __init__(self, now=time.monotonic):
        self._now = now
        self._lock = threading.Lock()
        self._state = {}  # key -> [failures, blocked_until, last_failure]
        self._recent = []  # (timestamp, key) of recent failures, all keys
        self._good = {}  # key -> time of its last successful login

    def _prune(self, now):
        self._recent = [(t, k) for t, k in self._recent if now - t < self.GLOBAL_WINDOW]
        for key in [k for k, e in self._state.items()
                    if now - max(e[1], e[2]) >= self.DECAY]:
            del self._state[key]
        for key in [k for k, t in self._good.items() if now - t >= self.GOOD_TTL]:
            del self._good[key]

    def attempt(self, ip):
        """Return the wait in seconds (> 0, nothing changes), or 0 after counting a failure."""
        key = _limiter_key(ip)
        with self._lock:
            now = self._now()
            self._prune(now)
            entry = self._state.get(key)
            wait = max(0.0, entry[1] - now) if entry else 0.0
            if len(self._recent) > self.GLOBAL_MAX and key not in self._good:
                return max(wait, self.GLOBAL_WAIT)
            if wait > 0:
                return wait
            if entry is None:
                entry = self._state[key] = [0, 0.0, now]
            entry[0] += 1
            entry[2] = now
            self._recent.append((now, key))
            self._good.pop(key, None)
            over = entry[0] - self.FREE
            if over > 0:
                exponent = min(over - 1, 16)
                entry[1] = now + min(self.CAP, self.BASE * 2 ** exponent)
            while len(self._state) > self.MAX_KEYS:
                oldest = min(self._state, key=lambda k: self._state[k][2])
                del self._state[oldest]
            return 0.0

    def check(self, ip):
        """Read-only: seconds still to wait for this client, 0 if free."""
        with self._lock:
            entry = self._state.get(_limiter_key(ip))
            if not entry:
                return 0.0
            return max(0.0, entry[1] - self._now())

    def succeeded(self, ip):
        """A correct password: reset the key, drop its attempts from the global window, trust it."""
        key = _limiter_key(ip)
        with self._lock:
            self._state.pop(key, None)
            self._recent = [(t, k) for t, k in self._recent if k != key]
            if key in self._good or len(self._good) < self.MAX_KEYS:
                self._good[key] = self._now()

    def count(self, ip):
        with self._lock:
            entry = self._state.get(_limiter_key(ip))
            return entry[0] if entry else 0


class Sessions:
    """In-memory session tokens, each with the time of its last activity. One left without
    activity for timeout_s ends (SESSION_TIMEOUT_MINUTES; 0 = never)."""

    def __init__(self, now=time.monotonic, timeout_s=0):
        self._now = now
        self._timeout = timeout_s
        self._lock = threading.Lock()
        self._tokens = {}

    def create(self):
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._tokens[token] = self._now()
        return token

    def valid(self, token):
        with self._lock:
            last = self._tokens.get(token)
            if last is None:
                return False
            if self._timeout and self._now() - last > self._timeout:
                del self._tokens[token]
                return False
            return True

    def remaining(self, token):
        """Seconds this session has left without activity; None when sessions don't time out."""
        if not self._timeout:
            return None
        with self._lock:
            last = self._tokens.get(token)
            if last is None:
                return 0.0
            return max(0.0, self._timeout - (self._now() - last))

    def touch(self, token):
        """Activity on this session; an ended one stays ended."""
        with self._lock:
            if token in self._tokens and not (
                    self._timeout and self._now() - self._tokens[token] > self._timeout):
                self._tokens[token] = self._now()

    def drop(self, token):
        with self._lock:
            self._tokens.pop(token, None)

    def clear(self):
        with self._lock:
            self._tokens.clear()
