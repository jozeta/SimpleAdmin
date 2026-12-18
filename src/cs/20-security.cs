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

    // In-memory session tokens (256 random bits, URL-safe base64).
    public sealed class Sessions
    {
        readonly object gate = new object();
        readonly Dictionary<string, bool> tokens = new Dictionary<string, bool>(StringComparer.Ordinal);
        readonly RandomNumberGenerator random = RandomNumberGenerator.Create();

        public string Create()
        {
            byte[] b = new byte[32];
            lock (gate) { random.GetBytes(b); }
            string token = Convert.ToBase64String(b).TrimEnd('=').Replace('+', '-').Replace('/', '_');
            lock (gate) { tokens[token] = true; }
            return token;
        }

        public bool Valid(string token)
        {
            if (token == null) return false;
            lock (gate) { return tokens.ContainsKey(token); }
        }

        public void Drop(string token)
        {
            if (token == null) return;
            lock (gate) { tokens.Remove(token); }
        }

        public void Clear() { lock (gate) { tokens.Clear(); } }
    }

    // At most one "Refused connection" line per address per Window seconds; the next line for that
    // address says how many refusals were not printed.
    public sealed class RefusalLog
    {
        const double Window = 60;
        const int MaxIps = 1024;
        sealed class Seen { public double Printed; public int Since; }

        readonly Func<double> now;
        readonly object gate = new object();
        readonly Dictionary<string, Seen> seen = new Dictionary<string, Seen>();

        public RefusalLog() : this(null) { }
        public RefusalLog(Func<double> now) { this.now = now ?? Clock.Default; }

        public string Note(string ip)
        {
            int more;
            lock (gate)
            {
                double t = now();
                Seen entry;
                seen.TryGetValue(ip, out entry);
                if (entry != null && t - entry.Printed < Window) { entry.Since++; return null; }
                more = entry != null ? entry.Since : 0;
                if (entry == null && seen.Count >= MaxIps)
                {
                    List<string> drop = new List<string>();
                    foreach (KeyValuePair<string, Seen> kv in seen) if (t - kv.Value.Printed >= Window) drop.Add(kv.Key);
                    foreach (string k in drop) seen.Remove(k);
                    while (seen.Count >= MaxIps)
                    {
                        string oldest = null;
                        double oldestTime = double.MaxValue;
                        foreach (KeyValuePair<string, Seen> kv in seen)
                            if (kv.Value.Printed < oldestTime) { oldest = kv.Key; oldestTime = kv.Value.Printed; }
                        seen.Remove(oldest);
                    }
                }
                Seen fresh = new Seen();
                fresh.Printed = t;
                seen[ip] = fresh;
            }
            string line = "Refused connection from " + ip + " (not in ALLOWED_NETWORKS)";
            return more > 0 ? line + " (" + more + " more)" : line;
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
