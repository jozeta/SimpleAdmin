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
    """Bucket key: the address for IPv4, the /64 prefix for IPv6, and all of fe80::/10 as one
    (a device on the link can use any link-local address it likes)."""
    try:
        addr = normalize_ip(ip)
    except ValueError:
        return str(ip)
    if addr.version == 6:
        if addr.is_link_local:
            return "fe80::/10"
        return str(ipaddress.ip_network("%s/64" % addr, strict=False))
    return str(addr)


class ConnectionSlots:
    """The open connections: at most MAX, and at most PER_ADDRESS from one address (_limiter_key),
    so one device on the network can't take every place. A browser with every section and eight
    terminals open uses about 16.

    Before sign-in a connection is answered once and then closed (Handler._respond), but it
    still holds its place through the TLS handshake and its first request. Whether it carries a
    session is only known once that request is in, so every connection starts as pre-login:
    those may take at most PRE_LOGIN places in all and PRE_LOGIN_PER_ADDRESS from one address.
    A connection whose request proves a valid session moves to the signed-in count (signed_in),
    so a few devices that never sign in can't take the places of a signed-in browser. A browser's
    new connection starts as pre-login too, so an address that has a live session (has_session)
    may go past PRE_LOGIN and PRE_LOGIN_PER_ADDRESS, within PER_ADDRESS and MAX: a full pre-login
    pool doesn't keep it out, and a reload of eight terminals with the stats and assets, which
    opens more than PRE_LOGIN_PER_ADDRESS new connections at once, isn't cut short."""

    MAX = 64
    PER_ADDRESS = 24
    PRE_LOGIN = 40
    PRE_LOGIN_PER_ADDRESS = 12

    def __init__(self):
        self._lock = threading.Lock()
        self._open = 0
        self._pre_login = 0
        self._per_address = {}  # key -> [open, pre-login]

    def take(self, ip, has_session=False):
        """A pre-login place; False, with nothing taken, when there is none for this address.
        has_session: the address has a live session (Sessions.has_live)."""
        key = _limiter_key(ip)
        with self._lock:
            mine = self._per_address.get(key, (0, 0))
            if (self._open >= self.MAX or mine[0] >= self.PER_ADDRESS or not has_session and (
                    self._pre_login >= self.PRE_LOGIN or mine[1] >= self.PRE_LOGIN_PER_ADDRESS)):
                return False
            self._open += 1
            self._pre_login += 1
            self._per_address[key] = (mine[0] + 1, mine[1] + 1)
            return True

    def signed_in(self, ip):
        """A connection from this address proved a session: its place is no longer pre-login."""
        key = _limiter_key(ip)
        with self._lock:
            mine = self._per_address.get(key)
            if not mine or mine[1] <= 0:
                return
            self._pre_login -= 1
            self._per_address[key] = (mine[0], mine[1] - 1)

    def release(self, ip, signed_in):
        """Gives back a place that take gave this address."""
        key = _limiter_key(ip)
        with self._lock:
            mine = self._per_address.get(key)
            if not mine:
                return
            self._open -= 1
            pre = mine[1]
            if not signed_in:
                self._pre_login -= 1
                pre -= 1
            if mine[0] > 1:
                self._per_address[key] = (mine[0] - 1, pre)
            else:
                self._per_address.pop(key, None)


class LoginLimiter:
    """Login back-off. attempt() counts a try up front, so parallel requests can't beat it.

    Each key gets 4 free failures, then a wait of 30 s doubling to 900 s, which always ends.
    When more than GLOBAL_CEILING failures land inside GLOBAL_WINDOW across all keys, a key with
    fewer than GLOBAL_ALLOWANCE failures of its own (a new address, or the owner after a typo)
    may try only with a token from one shared bucket (one every BUCKET_EVERY seconds, at most
    BUCKET_SIZE saved); a key past the allowance has only its own back-off. Past GLOBAL_HARD
    failures every key needs a token, keys past the allowance from a second bucket of their
    own, so addresses that have failed can't take the tries a new address or the owner after a
    typo needs. No window then holds more than HARD_BOUND failures however many addresses are
    used. A key inside its own back-off waits that and takes no token. A key that signed in
    within GOOD_TTL skips both rules until its GOOD_MISSES-th failure; signing in resets the
    key's own count but leaves its failures in the window. All of it is in memory: restarting
    SimpleAdmin clears it.
    """

    FREE = 4
    BASE = 30.0
    CAP = 900.0
    GLOBAL_WINDOW = 900.0
    GLOBAL_CEILING = 60
    GLOBAL_HARD = 120
    GLOBAL_ALLOWANCE = 2
    BUCKET_SIZE = 3
    BUCKET_EVERY = 20.0
    # GLOBAL_HARD + 1 failures before the hard rule applies, then only the two buckets: 217
    HARD_BOUND = GLOBAL_HARD + 1 + 2 * (BUCKET_SIZE + int(GLOBAL_WINDOW / BUCKET_EVERY))
    GOOD_MISSES = 2
    DECAY = 900.0
    GOOD_TTL = 3600.0
    MAX_KEYS = 10000

    def __init__(self, now=time.monotonic):
        self._now = now
        self._lock = threading.Lock()
        self._state = {}  # key -> [failures, blocked_until, last_failure]
        self._recent = []  # (timestamp, key) of recent failures, all keys
        self._good = {}  # key -> [time of its last successful login, failures since]
        # [tokens, when last counted]: keys under GLOBAL_ALLOWANCE, and keys past it
        self._buckets = {name: [float(self.BUCKET_SIZE), now()] for name in ("fresh", "failed")}

    def _prune(self, now):
        # the same tuples: a ticket names its entry by identity
        self._recent = [e for e in self._recent if now - e[0] < self.GLOBAL_WINDOW]
        for key in [k for k, e in self._state.items()
                    if now - max(e[1], e[2]) >= self.DECAY]:
            del self._state[key]
        for key in [k for k, g in self._good.items() if now - g[0] >= self.GOOD_TTL]:
            del self._good[key]

    def _token(self, now, name):
        """0 after taking a token from that shared bucket, else the seconds until the next one."""
        tokens, then = self._buckets[name]
        tokens = min(float(self.BUCKET_SIZE), tokens + (now - then) / self.BUCKET_EVERY)
        if tokens >= 1:
            self._buckets[name] = [tokens - 1, now]
            return 0.0
        self._buckets[name] = [tokens, now]
        return (1 - tokens) * self.BUCKET_EVERY

    def attempt(self, ip):
        """Return the wait in seconds (> 0, nothing changes), or 0 after counting a failure."""
        return self.attempt_ticket(ip)[0]

    def attempt_ticket(self, ip):
        """(wait, ticket): as attempt(), with a ticket for succeeded() when the try was counted:
        (the exact window entry it added, the bucket it took a token from or None)."""
        key = _limiter_key(ip)
        with self._lock:
            now = self._now()
            self._prune(now)
            entry = self._state.get(key)
            wait = max(0.0, entry[1] - now) if entry else 0.0
            if wait > 0:
                return wait, None
            own = entry[0] if entry else 0
            bucket = None
            recent = len(self._recent)
            if key not in self._good and (recent > self.GLOBAL_HARD or (
                    recent > self.GLOBAL_CEILING and own < self.GLOBAL_ALLOWANCE)):
                bucket = "fresh" if own < self.GLOBAL_ALLOWANCE else "failed"
                token_wait = self._token(now, bucket)
                if token_wait > 0:
                    return token_wait, None
            if entry is None:
                entry = self._state[key] = [0, 0.0, now]
            entry[0] += 1
            entry[2] = now
            added = (now, key)
            self._recent.append(added)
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
            return 0.0, (added, bucket)

    def check(self, ip):
        """Read-only: seconds still to wait for this client, 0 if free."""
        with self._lock:
            entry = self._state.get(_limiter_key(ip))
            if not entry:
                return 0.0
            return max(0.0, entry[1] - self._now())

    def succeeded(self, ip, ticket=None):
        """A correct password: reset the key's own count and trust it. attempt_ticket() counted
        this try up front: its ticket's entry leaves the global window and its token goes back
        (a sign-in uses no shared try). Other entries stay, a neighbour's on a shared address
        (NAT, an IPv6 /64) too, so a sign-in makes no room. Without a ticket, the key's latest
        entry leaves."""
        key = _limiter_key(ip)
        with self._lock:
            self._state.pop(key, None)
            if ticket is not None:
                added, bucket = ticket
                for i in range(len(self._recent) - 1, -1, -1):
                    if self._recent[i] is added:
                        del self._recent[i]
                        break
                if bucket is not None:
                    tokens, then = self._buckets[bucket]
                    self._buckets[bucket] = [min(float(self.BUCKET_SIZE), tokens + 1), then]
            else:
                for i in range(len(self._recent) - 1, -1, -1):
                    if self._recent[i][1] == key:
                        del self._recent[i]
                        break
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

    def has_live(self, ip):
        """Whether a live session was signed in from this address (ConnectionSlots.take)."""
        try:
            addr = normalize_ip(ip)
        except ValueError:
            return False
        with self._lock:
            for token in list(self._tokens):
                session = self._tokens[token]
                try:
                    same = normalize_ip(session.ip) == addr
                except ValueError:
                    continue
                if same and self._live(token) is not None:
                    return True
        return False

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
