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
    GLOBAL_MAX failures land inside GLOBAL_WINDOW across all keys, a key with GLOBAL_ALLOWANCE
    failures of its own waits >= 60 s. Keys with fewer (the owner, who hasn't been guessing) may
    still try, so a few addresses on the network can't lock everyone out. Past GLOBAL_CEILING
    failures, a key with failures of its own always waits, and a key without any may try only
    with a token from one shared bucket (one every BUCKET_EVERY seconds, at most BUCKET_SIZE
    saved). An attacker taking address after address (or pushing keys out of the table) so gets
    at most GLOBAL_CEILING + BUCKET_SIZE + GLOBAL_WINDOW / BUCKET_EVERY guesses a window, and the
    owner on a clean address waits at most BUCKET_EVERY, unless the attacker takes that token
    first. A key that logged in within GOOD_TTL is exempt from the global waits until it has
    GOOD_MISSES failures, so a typo doesn't lose that.
    """

    FREE = 4
    BASE = 30.0
    CAP = 900.0
    GLOBAL_MAX = 30
    GLOBAL_WINDOW = 900.0
    GLOBAL_WAIT = 60.0
    GLOBAL_ALLOWANCE = 2
    GLOBAL_CEILING = 2 * GLOBAL_MAX
    BUCKET_SIZE = 3
    BUCKET_EVERY = 20.0
    GOOD_MISSES = 3
    DECAY = 900.0
    GOOD_TTL = 3600.0
    MAX_KEYS = 10000

    def __init__(self, now=time.monotonic):
        self._now = now
        self._lock = threading.Lock()
        self._state = {}  # key -> [failures, blocked_until, last_failure]
        self._recent = []  # (timestamp, key) of recent failures, all keys
        self._good = {}  # key -> [time of its last successful login, failures since]
        self._bucket = [float(self.BUCKET_SIZE), now()]  # [tokens, when last counted]

    def _prune(self, now):
        self._recent = [(t, k) for t, k in self._recent if now - t < self.GLOBAL_WINDOW]
        for key in [k for k, e in self._state.items()
                    if now - max(e[1], e[2]) >= self.DECAY]:
            del self._state[key]
        for key in [k for k, g in self._good.items() if now - g[0] >= self.GOOD_TTL]:
            del self._good[key]

    def _token(self, now):
        """0 after taking a token from the shared bucket, else the seconds until the next one."""
        tokens, then = self._bucket
        tokens = min(float(self.BUCKET_SIZE), tokens + (now - then) / self.BUCKET_EVERY)
        if tokens >= 1:
            self._bucket = [tokens - 1, now]
            return 0.0
        self._bucket = [tokens, now]
        return (1 - tokens) * self.BUCKET_EVERY

    def attempt(self, ip):
        """Return the wait in seconds (> 0, nothing changes), or 0 after counting a failure."""
        key = _limiter_key(ip)
        with self._lock:
            now = self._now()
            self._prune(now)
            entry = self._state.get(key)
            wait = max(0.0, entry[1] - now) if entry else 0.0
            recent = len(self._recent)
            if key not in self._good:
                if recent > self.GLOBAL_CEILING and entry is not None:
                    return max(wait, self.GLOBAL_WAIT)
                if recent > self.GLOBAL_MAX and entry is not None \
                        and entry[0] >= self.GLOBAL_ALLOWANCE:
                    return max(wait, self.GLOBAL_WAIT)
                if recent > self.GLOBAL_CEILING:  # a clean key: the shared bucket
                    token_wait = self._token(now)
                    if token_wait > 0:
                        return token_wait
            if wait > 0:
                return wait
            if entry is None:
                entry = self._state[key] = [0, 0.0, now]
            entry[0] += 1
            entry[2] = now
            self._recent.append((now, key))
            good = self._good.get(key)
            if good is not None:
                good[1] += 1
                if good[1] >= self.GOOD_MISSES:
                    del self._good[key]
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
                self._good[key] = [self._now(), 0]

    def count(self, ip):
        with self._lock:
            entry = self._state.get(_limiter_key(ip))
            return entry[0] if entry else 0


def _utc_iso(seconds):
    """A wall-clock time as ISO 8601 UTC with a Z, to the second."""
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(seconds))


# User-Agent tokens, most specific first: Edge and Opera also say Chrome, Chrome also says Safari.
_BROWSERS = (("Edg/", "Edge"), ("EdgA/", "Edge"), ("EdgiOS/", "Edge"), ("OPR/", "Opera"),
             ("Firefox/", "Firefox"), ("FxiOS/", "Firefox"), ("CriOS/", "Chrome"),
             ("HeadlessChrome/", "Chrome"), ("Chromium/", "Chrome"), ("Chrome/", "Chrome"),
             ("Safari/", "Safari"))
_SYSTEMS = (("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"), ("CrOS", "ChromeOS"),
            ("Windows", "Windows"), ("Macintosh", "macOS"), ("Linux", "Linux"))


def browser_label(user_agent):
    """A short browser and system name from a User-Agent ("Safari on iPhone"). Only fixed names
    come out: the header is untrusted and can be long."""
    ua = user_agent[:1024] if isinstance(user_agent, str) else ""
    browser = next((name for token, name in _BROWSERS if token in ua), "Unknown browser")
    system = next((name for token, name in _SYSTEMS if token in ua), None)
    return "%s on %s" % (browser, system) if system else browser


class _Session:
    __slots__ = ("id", "ip", "browser", "since", "last", "last_wall")

    def __init__(self, ip, browser, mono, wall):
        self.id = secrets.token_urlsafe(9)  # shown to every signed-in browser: never the token
        self.ip = ip
        self.browser = browser
        self.since = wall
        self.last = mono
        self.last_wall = wall


class Sessions:
    """In-memory session tokens, each with an id that can be shown (never the token), the client's
    address and browser, and the time of its last activity. One left without activity for
    timeout_s ends (SESSION_TIMEOUT_MINUTES; 0 = never)."""

    def __init__(self, now=time.monotonic, timeout_s=0, wall=time.time):
        self._now = now
        self._wall = wall
        self._timeout = timeout_s
        self._lock = threading.Lock()
        self._tokens = {}  # token -> _Session

    def create(self, ip="", browser="Unknown browser"):
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._tokens[token] = _Session(ip, browser, self._now(), self._wall())
        return token

    def _expired(self, session, now):
        return bool(self._timeout) and now - session.last > self._timeout

    def _live(self, token):
        """The session of this token, or None; an expired one is dropped. Hold the lock."""
        session = self._tokens.get(token)
        if session is None:
            return None
        if self._expired(session, self._now()):
            del self._tokens[token]
            return None
        return session

    def valid(self, token):
        with self._lock:
            return self._live(token) is not None

    def remaining(self, token):
        """Seconds this session has left without activity; None when sessions don't time out."""
        if not self._timeout:
            return None
        with self._lock:
            session = self._tokens.get(token)
            if session is None:
                return 0.0
            return max(0.0, self._timeout - (self._now() - session.last))

    def touch(self, token):
        """Activity on this session; an ended one stays ended."""
        with self._lock:
            session = self._live(token)
            if session is not None:
                session.last = self._now()
                session.last_wall = self._wall()

    def describe(self, token):
        """{"id", "ip", "browser"} of this session, or None."""
        with self._lock:
            session = self._live(token)
            if session is None:
                return None
            return {"id": session.id, "ip": session.ip, "browser": session.browser}

    def listing(self, current=None):
        """Every live session, newest activity first, the one of `current` marked."""
        with self._lock:
            now = self._now()
            for token in [t for t, s in self._tokens.items() if self._expired(s, now)]:
                del self._tokens[token]
            rows = sorted(self._tokens.items(), key=lambda item: item[1].last, reverse=True)
            return [{"id": s.id, "ip": s.ip, "browser": s.browser, "since": _utc_iso(s.since),
                     "last_active": _utc_iso(s.last_wall), "current": token == current}
                    for token, s in rows]

    def end(self, session_id):
        """End the session with this id; its token, or None if there is no such session."""
        wanted = str(session_id).encode("utf-8", "surrogatepass")
        with self._lock:
            for token, session in list(self._tokens.items()):
                if hmac.compare_digest(session.id.encode("ascii"), wanted):
                    del self._tokens[token]
                    return token
        return None

    def end_others(self, token):
        """End every session but this token's; the tokens ended."""
        with self._lock:
            ended = [t for t in self._tokens if t != token]
            for t in ended:
                del self._tokens[t]
        return ended

    def end_all(self):
        """End every session; the tokens ended."""
        with self._lock:
            ended = list(self._tokens)
            self._tokens.clear()
        return ended

    def drop(self, token):
        with self._lock:
            self._tokens.pop(token, None)

    def clear(self):
        with self._lock:
            self._tokens.clear()
