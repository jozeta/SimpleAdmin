// Password check, login back-off, sessions, the refusal log and the idle timer.
// Clocks are Func<double> in seconds (monotonic by default) so the tests can drive them.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Generic;
    using System.Collections.Specialized;
    using System.Diagnostics;
    using System.Globalization;
    using System.Net;
    using System.Security.Cryptography;
    using System.Text;

    public static class Clock
    {
        static readonly Stopwatch Watch = Stopwatch.StartNew();
        public static double Monotonic() { return Watch.Elapsed.TotalSeconds; }
        public static readonly Func<double> Default = Monotonic;
    }

    public static class Security
    {
        // Constant time for equal lengths, like Python's hmac.compare_digest.
        public static bool PasswordsMatch(string given, string expected)
        {
            byte[] a = Encoding.UTF8.GetBytes(given ?? "");
            byte[] b = Encoding.UTF8.GetBytes(expected ?? "");
            byte[] other = b.Length == 0 ? new byte[1] : b;
            int diff = a.Length ^ b.Length;
            for (int i = 0; i < a.Length; i++) diff |= a[i] ^ other[i % other.Length];
            return diff == 0;
        }
    }

    // What an attempt used, for the sign-in it may turn out to be: the window entry it added and
    // the bucket it took a shared try from (or null).
    public sealed class LoginTicket
    {
        internal LoginFailure Added;
        internal LoginBucket Bucket;
    }

    sealed class LoginFailure { public double Time; public string Key; }

    sealed class LoginBucket { public double Tokens; public double Counted; }

    // Login back-off, as LoginLimiter in src/py/20-security.py. Attempt() counts a try up front, so
    // parallel requests can't beat it.
    //
    // Each key (an IPv4 address or an IPv6 /64) gets 4 free failures, then a wait of 30 s doubling
    // to 900 s, which always ends. When more than GlobalCeiling failures land inside GlobalWindow
    // across all keys, a key with fewer than GlobalAllowance failures of its own (a new address, or
    // the owner after a typo) may try only with a token from one shared bucket (one every
    // BucketEvery seconds, at most BucketSize saved); a key past the allowance has only its own
    // back-off. Past GlobalHard failures every key needs a token, keys past the allowance from a
    // second bucket of their own, so addresses that have failed can't take the tries a new address
    // or the owner after a typo needs. No window then holds more than HardBound failures however
    // many addresses are used. A key inside its own back-off waits that and takes no token. A key
    // that signed in within GoodTtl skips both rules until its GoodMisses-th failure; signing in
    // resets the key's own count but leaves its failures in the window. All of it is in memory:
    // restarting SimpleAdmin clears it.
    public sealed class LoginLimiter
    {
        const int Free = 4;
        const double Base = 30, Cap = 900, GlobalWindow = 900, Decay = 900, GoodTtl = 3600;
        const int GlobalCeiling = 60, GlobalHard = 120, GlobalAllowance = 2, GoodMisses = 2;
        const int BucketSize = 3;
        const double BucketEvery = 20;
        // GlobalHard + 1 failures before the hard rule applies, then only the two buckets: 217
        public const int HardBound = GlobalHard + 1 + 2 * (BucketSize + (int)(GlobalWindow / BucketEvery));

        sealed class Entry { public int Failures; public double BlockedUntil; public double LastFailure; }
        sealed class Good { public double Time; public int Misses; }

        readonly Func<double> now;
        readonly object gate = new object();
        readonly int maxKeys = 10000;
        readonly Dictionary<string, Entry> state = new Dictionary<string, Entry>();
        readonly List<LoginFailure> recent = new List<LoginFailure>();  // of all keys, oldest first
        readonly Dictionary<string, Good> good = new Dictionary<string, Good>();
        readonly LoginBucket fresh, failed;  // for keys under GlobalAllowance, and keys past it

        public LoginLimiter() : this(null) { }
        public LoginLimiter(Func<double> now)
        {
            this.now = now ?? Clock.Default;
            fresh = FullBucket();
            failed = FullBucket();
        }

        LoginBucket FullBucket()
        {
            LoginBucket bucket = new LoginBucket();
            bucket.Tokens = BucketSize;
            bucket.Counted = now();
            return bucket;
        }

        void Prune(double t)
        {
            recent.RemoveAll(r => t - r.Time >= GlobalWindow);
            List<string> drop = new List<string>();
            foreach (KeyValuePair<string, Entry> kv in state)
                if (t - Math.Max(kv.Value.BlockedUntil, kv.Value.LastFailure) >= Decay) drop.Add(kv.Key);
            foreach (string k in drop) state.Remove(k);
            drop.Clear();
            foreach (KeyValuePair<string, Good> kv in good) if (t - kv.Value.Time >= GoodTtl) drop.Add(kv.Key);
            foreach (string k in drop) good.Remove(k);
        }

        // 0 after taking a token from that shared bucket, else the seconds until the next one.
        static double Token(LoginBucket bucket, double t)
        {
            bucket.Tokens = Math.Min(BucketSize, bucket.Tokens + (t - bucket.Counted) / BucketEvery);
            bucket.Counted = t;
            if (bucket.Tokens < 1) return (1 - bucket.Tokens) * BucketEvery;
            bucket.Tokens -= 1;
            return 0;
        }

        // The wait in seconds (> 0, nothing counted), or 0 after counting this attempt as a failure.
        public double Attempt(string ip)
        {
            LoginTicket unused;
            return Attempt(ip, out unused);
        }

        // The same, with a ticket for Succeeded() when the try was counted.
        public double Attempt(string ip, out LoginTicket ticket)
        {
            ticket = null;
            string key = Net.LimiterKey(ip);
            lock (gate)
            {
                double t = now();
                Prune(t);
                Entry entry;
                state.TryGetValue(key, out entry);
                if (entry != null && entry.BlockedUntil > t) return entry.BlockedUntil - t;
                int own = entry != null ? entry.Failures : 0;
                Good trusted;
                good.TryGetValue(key, out trusted);
                LoginBucket bucket = null;
                if (trusted == null && (recent.Count > GlobalHard || (recent.Count > GlobalCeiling && own < GlobalAllowance)))
                {
                    bucket = own < GlobalAllowance ? fresh : failed;
                    double wait = Token(bucket, t);
                    if (wait > 0) return wait;
                }
                if (entry == null) state[key] = entry = new Entry();
                entry.Failures++;
                entry.LastFailure = t;
                LoginFailure added = new LoginFailure();
                added.Time = t;
                added.Key = key;
                recent.Add(added);
                if (trusted != null && ++trusted.Misses >= GoodMisses) good.Remove(key);
                int over = entry.Failures - Free;
                if (over > 0) entry.BlockedUntil = t + Math.Min(Cap, Base * Math.Pow(2, Math.Min(over - 1, 16)));
                while (state.Count > maxKeys)
                {
                    string oldest = null;
                    double oldestTime = double.MaxValue;
                    foreach (KeyValuePair<string, Entry> kv in state)
                        if (kv.Value.LastFailure < oldestTime) { oldest = kv.Key; oldestTime = kv.Value.LastFailure; }
                    state.Remove(oldest);
                }
                ticket = new LoginTicket();
                ticket.Added = added;
                ticket.Bucket = bucket;
                return 0;
            }
        }

        // Read-only: seconds this client still has to wait, 0 if none.
        public double Check(string ip)
        {
            lock (gate)
            {
                Entry entry;
                if (!state.TryGetValue(Net.LimiterKey(ip), out entry)) return 0;
                return Math.Max(0, entry.BlockedUntil - now());
            }
        }

        public void Succeeded(string ip) { Succeeded(ip, null); }

        // A correct password: reset the key's own count and trust it. Attempt() counted this try up
        // front: its ticket's entry leaves the global window and its token goes back (a sign-in uses
        // no shared try). Other entries stay, a neighbour's on a shared address (NAT, an IPv6 /64)
        // too, so a sign-in makes no room. Without a ticket, the key's latest entry leaves.
        public void Succeeded(string ip, LoginTicket ticket)
        {
            string key = Net.LimiterKey(ip);
            lock (gate)
            {
                state.Remove(key);
                int own = ticket != null
                    ? recent.FindLastIndex(r => ReferenceEquals(r, ticket.Added))
                    : recent.FindLastIndex(r => r.Key == key);
                if (own >= 0) recent.RemoveAt(own);
                if (ticket != null && ticket.Bucket != null)
                    ticket.Bucket.Tokens = Math.Min(BucketSize, ticket.Bucket.Tokens + 1);
                if (good.ContainsKey(key) || good.Count < maxKeys)
                {
                    Good trusted = new Good();
                    trusted.Time = now();
                    good[key] = trusted;
                }
            }
        }

        public int Count(string ip)
        {
            lock (gate)
            {
                Entry entry;
                return state.TryGetValue(Net.LimiterKey(ip), out entry) ? entry.Failures : 0;
            }
        }
    }

    // In-memory session tokens (256 random bits, URL-safe base64) with the time of their last
    // activity. One left without activity for the timeout ends (SESSION_TIMEOUT_MINUTES; 0 = never).
    sealed class SessionEntry
    {
        public string Id, Ip, Browser;
        public DateTime Since, LastWall;
        public double Last;
    }

    public sealed class Sessions
    {
        readonly double timeout;
        readonly Func<double> now;
        readonly object gate = new object();
        readonly Dictionary<string, SessionEntry> entries = new Dictionary<string, SessionEntry>(StringComparer.Ordinal);
        readonly RandomNumberGenerator random = RandomNumberGenerator.Create();

        public Sessions() : this(0, null) { }
        public Sessions(double timeoutSeconds) : this(timeoutSeconds, null) { }
        public Sessions(double timeoutSeconds, Func<double> now)
        {
            timeout = timeoutSeconds;
            this.now = now ?? Clock.Default;
        }

        public string Create() { return Create("", "Unknown browser"); }

        public string Create(string ip, string browser)
        {
            lock (gate)
            {
                SessionEntry entry = new SessionEntry();
                entry.Id = RandomText(9);  // shown to every signed-in browser: never the token
                entry.Ip = ip;
                entry.Browser = browser;
                entry.Since = entry.LastWall = DateTime.UtcNow;
                entry.Last = now();
                string token = RandomText(32);
                entries[token] = entry;
                return token;
            }
        }

        string RandomText(int bytes)
        {
            byte[] b = new byte[bytes];
            random.GetBytes(b);
            return Convert.ToBase64String(b).TrimEnd('=').Replace('+', '-').Replace('/', '_');
        }

        // Every live session, newest activity first, the one of current marked.
        public OrderedDictionary[] Listing(string current)
        {
            lock (gate)
            {
                List<KeyValuePair<string, SessionEntry>> rows = new List<KeyValuePair<string, SessionEntry>>();
                foreach (string token in new List<string>(entries.Keys))
                    if (Live(token)) rows.Add(new KeyValuePair<string, SessionEntry>(token, entries[token]));
                rows.Sort(delegate (KeyValuePair<string, SessionEntry> a, KeyValuePair<string, SessionEntry> b) { return b.Value.Last.CompareTo(a.Value.Last); });
                return rows.ConvertAll(delegate (KeyValuePair<string, SessionEntry> row)
                {
                    OrderedDictionary d = new OrderedDictionary();
                    d["id"] = row.Value.Id;
                    d["ip"] = row.Value.Ip;
                    d["browser"] = row.Value.Browser;
                    d["since"] = Iso(row.Value.Since);
                    d["last_active"] = Iso(row.Value.LastWall);
                    d["current"] = row.Key == current;
                    return d;
                }).ToArray();
            }
        }

        static string Iso(DateTime utc) { return utc.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", CultureInfo.InvariantCulture); }

        // Ends the session with this id: its token, or null if there is no such session.
        public string End(string id)
        {
            lock (gate)
            {
                foreach (KeyValuePair<string, SessionEntry> row in entries)
                {
                    if (!Security.PasswordsMatch(id, row.Value.Id)) continue;
                    entries.Remove(row.Key);
                    return row.Key;
                }
                return null;
            }
        }

        // Ends every session but this token's; the tokens ended.
        public string[] EndOthers(string token)
        {
            lock (gate)
            {
                List<string> ended = new List<string>(entries.Keys);
                ended.Remove(token);
                foreach (string t in ended) entries.Remove(t);
                return ended.ToArray();
            }
        }

        public string[] EndAll() { return EndOthers(null); }

        // User-Agent tokens, most specific first: Edge and Opera also say Chrome, Chrome also Safari.
        static readonly string[] BrowserNames = {
            "Edg/", "Edge", "EdgA/", "Edge", "EdgiOS/", "Edge", "OPR/", "Opera", "Firefox/", "Firefox", "FxiOS/", "Firefox",
            "CriOS/", "Chrome", "HeadlessChrome/", "Chrome", "Chromium/", "Chrome", "Chrome/", "Chrome", "Safari/", "Safari",
        };
        static readonly string[] SystemNames = {
            "iPhone", "iPhone", "iPad", "iPad", "Android", "Android", "CrOS", "ChromeOS", "Windows", "Windows", "Macintosh", "macOS", "Linux", "Linux",
        };

        static string First(string[] pairs, string text)
        {
            for (int i = 0; i + 1 < pairs.Length; i += 2) if (text.IndexOf(pairs[i], StringComparison.Ordinal) >= 0) return pairs[i + 1];
            return null;
        }

        // A short browser and system name ("Safari on iPhone"). Only fixed names come out: the
        // header is untrusted and can be long.
        public static string BrowserLabel(string userAgent)
        {
            string ua = userAgent ?? "";
            if (ua.Length > 1024) ua = ua.Substring(0, 1024);
            string browser = First(BrowserNames, ua) ?? "Unknown browser", system = First(SystemNames, ua);
            return system == null ? browser : browser + " on " + system;
        }

        // Whether the session is live; an expired one is dropped. Hold the lock.
        bool Live(string token)
        {
            SessionEntry entry;
            if (token == null || !entries.TryGetValue(token, out entry)) return false;
            if (timeout <= 0 || now() - entry.Last <= timeout) return true;
            entries.Remove(token);
            return false;
        }

        // Looking a session up is not activity.
        public bool Valid(string token) { lock (gate) { return Live(token); } }

        // Whether a live session was signed in from this address (ConnectionSlots.Take).
        public bool HasLive(string ip)
        {
            IPAddress address, other;
            if (!Net.TryNormalize(ip, out address)) return false;
            lock (gate)
            {
                foreach (string token in new List<string>(entries.Keys))
                {
                    string signedFrom = entries[token].Ip;
                    if (signedFrom == null || !Net.TryNormalize(signedFrom, out other) || !other.Equals(address)) continue;
                    if (Live(token)) return true;
                }
            }
            return false;
        }

        // Seconds this session has left without activity; null when sessions don't time out.
        public double? Remaining(string token)
        {
            if (timeout <= 0) return null;
            lock (gate)
            {
                SessionEntry entry;
                if (token == null || !entries.TryGetValue(token, out entry)) return 0;
                return Math.Max(0, timeout - (now() - entry.Last));
            }
        }

        // Activity on this session; an ended one stays ended.
        public void Touch(string token)
        {
            lock (gate)
            {
                if (!Live(token)) return;
                entries[token].Last = now();
                entries[token].LastWall = DateTime.UtcNow;
            }
        }

        public void Drop(string token)
        {
            if (token == null) return;
            lock (gate) { entries.Remove(token); }
        }

        public void Clear() { lock (gate) { entries.Clear(); } }
    }

    // The open connections: at most Max, and at most MaxPerAddress from one address (Net.LimiterKey),
    // so one device on the network can't take every place. A browser with every section and eight
    // terminals open uses about 16.
    // Before sign-in a connection is answered once and then closed (Server.Respond), but it still
    // holds its place through the TLS handshake and its first request. Whether it carries a
    // session is only known once that request is in, so every connection starts as pre-login:
    // those may take at most PreLogin places in all and PreLoginPerAddress from one address. A
    // connection whose request proves a valid session moves to the signed-in count (SignedIn), so
    // a few devices that never sign in can't take the places of a signed-in browser. A browser's
    // new connection starts as pre-login too, so an address that has a live session (hasSession)
    // may go past PreLogin and PreLoginPerAddress, within MaxPerAddress and Max: a full pre-login
    // pool doesn't keep it out, and a reload of eight terminals with the stats and assets, which
    // opens more than PreLoginPerAddress new connections at once, isn't cut short.
    public sealed class ConnectionSlots
    {
        public const int Max = 64, MaxPerAddress = 24, PreLogin = 40, PreLoginPerAddress = 12;

        sealed class Count { public int Open, PreLogin; }

        readonly object gate = new object();
        readonly Dictionary<string, Count> perAddress = new Dictionary<string, Count>();
        int open, preLogin;

        // A pre-login place; false, with nothing taken, when there is none for this address.
        public bool Take(string ip) { return Take(ip, false); }

        // hasSession: the address has a live session (Sessions.HasLive).
        public bool Take(string ip, bool hasSession)
        {
            string key = Net.LimiterKey(ip);
            lock (gate)
            {
                Count mine;
                if (!perAddress.TryGetValue(key, out mine)) mine = new Count();
                if (open >= Max || mine.Open >= MaxPerAddress
                    || (!hasSession && (preLogin >= PreLogin || mine.PreLogin >= PreLoginPerAddress)))
                    return false;
                open++;
                preLogin++;
                mine.Open++;
                mine.PreLogin++;
                perAddress[key] = mine;
                return true;
            }
        }

        // A connection from this address proved a session: its place is no longer pre-login.
        public void SignedIn(string ip)
        {
            string key = Net.LimiterKey(ip);
            lock (gate)
            {
                Count mine;
                if (!perAddress.TryGetValue(key, out mine) || mine.PreLogin <= 0) return;
                preLogin--;
                mine.PreLogin--;
            }
        }

        // Gives back a pre-login place that Take gave this address.
        public void Release(string ip) { Release(ip, false); }

        // Gives back a place that Take gave this address; signedIn: SignedIn was called for it.
        public void Release(string ip, bool signedIn)
        {
            string key = Net.LimiterKey(ip);
            lock (gate)
            {
                Count mine;
                if (!perAddress.TryGetValue(key, out mine)) return;
                open--;
                if (!signedIn) { preLogin--; mine.PreLogin--; }
                mine.Open--;
                if (mine.Open <= 0) perAddress.Remove(key);
            }
        }
    }

    // At most one line of each wording per address per Window seconds: refused connections, failed
    // and refused logins. Those come from people who aren't logged in, so a burst of them must not
    // flood the console or LOG_FILE. The next line for that address says how many were not printed.
    // Each wording has its own table, so refused connections can't crowd out failed logins. An IPv6
    // network (a /64; all of fe80::/10 is one) gets PerNet addresses of its own; past that, one machine may be taking address
    // after address, and the network is counted as one. A full table holds new addresses back to
    // one line a minute, which says so, rather than forgetting an address it is counting.
    public sealed class RefusalLog
    {
        public const string RefusedText = "Refused connection from {0} (not in ALLOWED_NETWORKS)";
        const double Window = 60;
        const int MaxIps = 1024, PerNet = 4;

        sealed class Seen { public double Printed; public int Since; }

        sealed class Table
        {
            public readonly Dictionary<string, Seen> Ips = new Dictionary<string, Seen>();
            public readonly Dictionary<string, Dictionary<string, double>> Nets = new Dictionary<string, Dictionary<string, double>>();
            // The last line that said the table is full, and how many it has held back since.
            public double FullAt = double.NegativeInfinity;
            public int Held;
            // Clearing out old entries walks a whole table: each at most once a Window, as it runs
            // in the accept loop for every refused connection.
            public double IpsPruned = double.NegativeInfinity, NetsPruned = double.NegativeInfinity;
        }

        readonly Func<double> now;
        readonly object gate = new object();
        readonly Dictionary<string, Table> tables = new Dictionary<string, Table>();

        public RefusalLog() : this(null) { }
        public RefusalLog(Func<double> now) { this.now = now ?? Clock.Default; }

        static bool MayPrune(ref double last, double t)
        {
            if (t - last < Window) return false;
            last = t;
            return true;
        }

        static void Drop<T>(Dictionary<string, T> from, Predicate<T> stale)
        {
            List<string> keys = new List<string>();
            foreach (KeyValuePair<string, T> kv in from) if (stale(kv.Value)) keys.Add(kv.Key);
            foreach (string key in keys) from.Remove(key);
        }

        public string Note(string ip) { return Note(ip, RefusedText); }

        // The line to print for this address (text with {0} for it), or null to stay quiet.
        public string Note(string ip, string text)
        {
            lock (gate)
            {
                double t = now();
                Table table;
                if (!tables.TryGetValue(text, out table)) tables[text] = table = new Table();
                string key = Key(table, ip, t);
                Seen entry;
                table.Ips.TryGetValue(key, out entry);
                if (entry != null && t - entry.Printed < Window) { entry.Since++; return null; }
                if (entry == null && table.Ips.Count >= MaxIps && MayPrune(ref table.IpsPruned, t))
                {
                    Drop(table.Ips, s => t - s.Printed >= Window);
                    Drop(table.Nets, m => m.Count == 0);
                }
                string line = text.Replace("{0}", key);
                if (entry == null && table.Ips.Count >= MaxIps)
                {
                    if (t - table.FullAt < Window) { table.Held++; return null; }
                    string held = table.Held > 0 ? "; " + table.Held + " not shown" : "";
                    table.FullAt = t;
                    table.Held = 0;
                    return line + " (too many addresses at once: lines from new ones are held back to one a minute" + held + ")";
                }
                int more = entry != null ? entry.Since : 0;
                Seen fresh = new Seen();
                fresh.Printed = t;
                table.Ips[key] = fresh;
                return more > 0 ? line + " (" + more + " more)" : line;
            }
        }

        // What an address is counted and shown as: itself, or its IPv6 network (Net.LimiterKey: a
        // /64, or fe80::/10 for every link-local address).
        static string Key(Table table, string ip, double t)
        {
            string net = Net.LimiterKey(ip);
            if (net.IndexOf('/') < 0) return ip;  // IPv4: the address itself; else a /64 or fe80::/10
            Dictionary<string, double> members;
            if (!table.Nets.TryGetValue(net, out members))
            {
                if (table.Nets.Count >= MaxIps && MayPrune(ref table.NetsPruned, t))
                    Drop(table.Nets, m => { foreach (double seen in m.Values) if (t - seen < Window) return false; return true; });
                if (table.Nets.Count >= MaxIps) return net;  // no room to tell its devices apart
                table.Nets[net] = members = new Dictionary<string, double>();
            }
            Drop(members, seen => t - seen >= Window);
            string address = Net.Normalize(ip).ToString();
            if (!members.ContainsKey(address) && members.Count >= PerNet) return net;
            members[address] = t;
            return address;
        }
    }

    // Time since the last activity. A timeout of 0 never expires.
    public sealed class IdleTracker
    {
        readonly double timeout;
        readonly Func<double> now;
        readonly object gate = new object();
        double last;

        public IdleTracker(double timeoutSeconds) : this(timeoutSeconds, null) { }
        public IdleTracker(double timeoutSeconds, Func<double> now)
        {
            this.timeout = timeoutSeconds;
            this.now = now ?? Clock.Default;
            this.last = this.now();
        }

        public double TimeoutSeconds { get { return timeout; } }

        public void Touch() { lock (gate) { last = now(); } }

        public double? Remaining()
        {
            if (timeout <= 0) return null;
            lock (gate) { return Math.Max(0, timeout - (now() - last)); }
        }

        public bool Expired()
        {
            double? left = Remaining();
            return left.HasValue && left.Value <= 0;
        }
    }
}
