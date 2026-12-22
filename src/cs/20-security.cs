// Password check, login back-off, sessions, the refusal log and the idle timer.
// Clocks are Func<double> in seconds (monotonic by default) so the tests can drive them.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Generic;
    using System.Diagnostics;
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

    // Each key (an IPv4 address or an IPv6 /64) gets 4 free failures, then waits 30 s doubling to
    // 900 s. More than GlobalMax failures inside GlobalWindow across all keys make every attempt
    // wait at least GlobalWait. Attempt() counts a try up front, so parallel requests can't beat it.
    public sealed class LoginLimiter
    {
        const int Free = 4;
        const double Base = 30, Cap = 900, GlobalWindow = 900, GlobalWait = 60, Decay = 900, GoodTtl = 3600;
        const int GlobalMax = 30, MaxKeys = 10000;

        sealed class Entry { public int Failures; public double BlockedUntil; public double LastFailure; }
        struct Recent { public double Time; public string Key; }

        readonly Func<double> now;
        readonly object gate = new object();
        readonly Dictionary<string, Entry> state = new Dictionary<string, Entry>();
        List<Recent> recent = new List<Recent>();
        readonly Dictionary<string, double> good = new Dictionary<string, double>();

        public LoginLimiter() : this(null) { }
        public LoginLimiter(Func<double> now) { this.now = now ?? Clock.Default; }

        void Prune(double t)
        {
            recent = recent.FindAll(r => t - r.Time < GlobalWindow);
            List<string> drop = new List<string>();
            foreach (KeyValuePair<string, Entry> kv in state)
                if (t - Math.Max(kv.Value.BlockedUntil, kv.Value.LastFailure) >= Decay) drop.Add(kv.Key);
            foreach (string k in drop) state.Remove(k);
            drop.Clear();
            foreach (KeyValuePair<string, double> kv in good) if (t - kv.Value >= GoodTtl) drop.Add(kv.Key);
            foreach (string k in drop) good.Remove(k);
        }

        // The wait in seconds (> 0, nothing counted), or 0 after counting this attempt as a failure.
        public double Attempt(string ip)
        {
            string key = Net.LimiterKey(ip);
            lock (gate)
            {
                double t = now();
                Prune(t);
                Entry entry;
                state.TryGetValue(key, out entry);
                double wait = entry != null ? Math.Max(0, entry.BlockedUntil - t) : 0;
                if (recent.Count > GlobalMax && !good.ContainsKey(key)) return Math.Max(wait, GlobalWait);
                if (wait > 0) return wait;
                if (entry == null) { entry = new Entry(); entry.LastFailure = t; state[key] = entry; }
                entry.Failures++;
                entry.LastFailure = t;
                Recent r = new Recent(); r.Time = t; r.Key = key;
                recent.Add(r);
                good.Remove(key);
                int over = entry.Failures - Free;
                if (over > 0) entry.BlockedUntil = t + Math.Min(Cap, Base * Math.Pow(2, Math.Min(over - 1, 16)));
                while (state.Count > MaxKeys)
                {
                    string oldest = null;
                    double oldestTime = double.MaxValue;
                    foreach (KeyValuePair<string, Entry> kv in state)
                        if (kv.Value.LastFailure < oldestTime) { oldest = kv.Key; oldestTime = kv.Value.LastFailure; }
                    state.Remove(oldest);
                }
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

        // A correct password: reset the key, drop its failures from the global window, trust it.
        public void Succeeded(string ip)
        {
            string key = Net.LimiterKey(ip);
            lock (gate)
            {
                state.Remove(key);
                recent = recent.FindAll(r => r.Key != key);
                if (good.ContainsKey(key) || good.Count < MaxKeys) good[key] = now();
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
    public sealed class Sessions
    {
        readonly double timeout;
        readonly Func<double> now;
        readonly object gate = new object();
        readonly Dictionary<string, double> lastActive = new Dictionary<string, double>(StringComparer.Ordinal);
        readonly RandomNumberGenerator random = RandomNumberGenerator.Create();

        public Sessions() : this(0, null) { }
        public Sessions(double timeoutSeconds) : this(timeoutSeconds, null) { }
        public Sessions(double timeoutSeconds, Func<double> now)
        {
            timeout = timeoutSeconds;
            this.now = now ?? Clock.Default;
        }

        public string Create()
        {
            byte[] b = new byte[32];
            lock (gate)
            {
                random.GetBytes(b);
                string token = Convert.ToBase64String(b).TrimEnd('=').Replace('+', '-').Replace('/', '_');
                lastActive[token] = now();
                return token;
            }
        }

        // Whether the session is live; an expired one is dropped. Hold the lock.
        bool Live(string token)
        {
            double last;
            if (token == null || !lastActive.TryGetValue(token, out last)) return false;
            if (timeout <= 0 || now() - last <= timeout) return true;
            lastActive.Remove(token);
            return false;
        }

        // Looking a session up is not activity.
        public bool Valid(string token) { lock (gate) { return Live(token); } }

        // Seconds this session has left without activity; null when sessions don't time out.
        public double? Remaining(string token)
        {
            if (timeout <= 0) return null;
            lock (gate)
            {
                double last;
                if (token == null || !lastActive.TryGetValue(token, out last)) return 0;
                return Math.Max(0, timeout - (now() - last));
            }
        }

        // Activity on this session; an ended one stays ended.
        public void Touch(string token) { lock (gate) { if (Live(token)) lastActive[token] = now(); } }

        public void Drop(string token)
        {
            if (token == null) return;
            lock (gate) { lastActive.Remove(token); }
        }

        public void Clear() { lock (gate) { lastActive.Clear(); } }
    }

    // The open connections: at most Max, and at most MaxPerAddress from one address (IPv6: one /64),
    // so one device on the network can't take every place. A browser with every section and eight
    // terminals open uses about 16.
    public sealed class ConnectionSlots
    {
        const int Max = 64, MaxPerAddress = 24;

        readonly object gate = new object();
        readonly Dictionary<string, int> perAddress = new Dictionary<string, int>();
        int open;

        // False, with nothing taken, when it is full for this address or for everyone.
        public bool Take(string ip)
        {
            string key = Net.LimiterKey(ip);
            lock (gate)
            {
                int mine;
                perAddress.TryGetValue(key, out mine);
                if (open >= Max || mine >= MaxPerAddress) return false;
                open++;
                perAddress[key] = mine + 1;
                return true;
            }
        }

        // Gives back a place that Take gave this address.
        public void Release(string ip)
        {
            string key = Net.LimiterKey(ip);
            lock (gate)
            {
                open--;
                int left = perAddress[key] - 1;
                if (left > 0) perAddress[key] = left; else perAddress.Remove(key);
            }
        }
    }

    // At most one line of each wording per address per Window seconds: refused connections, failed
    // and refused logins. Those come from people who aren't logged in, so a burst of them must not
    // flood the console or LOG_FILE. The next line for that address says how many were not printed.
    // Each wording has its own table, so refused connections can't crowd out failed logins. An IPv6
    // network (/64) gets PerNet addresses of its own; past that, one machine may be taking address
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

        // What an address is counted and shown as: itself, or its IPv6 /64.
        static string Key(Table table, string ip, double t)
        {
            string net = Net.LimiterKey(ip);
            if (!net.EndsWith("/64", StringComparison.Ordinal)) return ip;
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
