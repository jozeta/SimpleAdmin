// Logs: the checked query, matching, pages and counts, SimpleAdmin's own record, and following.
// The Event Log itself is read in 37-eventlog.cs.
namespace SimpleAdmin
{
    using System;
    using System.Collections;
    using System.Collections.Generic;
    using System.Collections.Specialized;
    using System.Diagnostics;
    using System.Globalization;
    using System.Text.RegularExpressions;
    using System.Threading;

    // The /api/logs query string as checked values.
    public sealed class LogQuery
    {
        public static readonly string[] AllLevels = { "critical", "error", "warning", "info", "debug" };
        const double DefaultRange = 15 * 60, MaxLast = 400.0 * 86400, MaxAhead = 86400;
        const int MaxQuery = 300, MaxExclude = 10, MaxLimit = 2000, RegexScan = 4096;

        public string Source, File, Q, Mode, Unit, User;
        public double Since, Until;
        public bool MatchCase;
        public HashSet<string> Levels;
        public List<string> Exclude = new List<string>();
        public long? Pid;
        public int Limit, Skip;
        Regex pattern;

        static ApiException Bad(string message) { return new ApiException(400, "bad_request", message); }

        static string Text(IDictionary<string, string> raw, string name)
        {
            string value;
            return raw.TryGetValue(name, out value) && value != null ? value : "";
        }

        static double Number(string text, string name)
        {
            double value;
            if (!double.TryParse(text, NumberStyles.Float, CultureInfo.InvariantCulture, out value) || double.IsNaN(value) || double.IsInfinity(value))
                throw Bad(name + " must be a number.");
            return value;
        }

        static long Whole(string text, string name)
        {
            long value;
            if (!long.TryParse(text, NumberStyles.Integer, CultureInfo.InvariantCulture, out value)) throw Bad(name + " must be a number.");
            return value;
        }

        static bool HasControl(string text)
        {
            foreach (char c in text) if (c < 0x20 || c == 0x7f) return true;
            return false;
        }

        public static LogQuery Parse(IDictionary<string, string> raw, double now)
        {
            foreach (string name in new string[] { "q", "unit", "user", "exclude" })
            {
                string text = Text(raw, name);
                if (name == "exclude") text = text.Replace("\r", "").Replace("\n", "");
                if (HasControl(text)) throw Bad(name + " can't hold control characters.");
            }
            LogQuery q = new LogQuery();
            q.Source = Text(raw, "source");
            if (q.Source.Length == 0) q.Source = "system";
            if (q.Source != "system" && q.Source != "simpleadmin" && q.Source != "file") throw Bad("source must be system, simpleadmin or file.");
            if (q.Source == "file")
            {
                q.File = Text(raw, "file");
                bool ok = q.File.Length > 0 && q.File.Length <= 1024 && !HasControl(q.File);
                foreach (string part in q.File.Split('/')) if (part.Length == 0 || part == "." || part == "..") ok = false;
                if (!ok) throw Bad("file must be the name of a log, as the list of logs gives it.");
            }
            string since = Text(raw, "since"), until = Text(raw, "until"), last = Text(raw, "last");
            double span = DefaultRange;
            if (last.Length > 0)
            {
                if (since.Length > 0 || until.Length > 0) throw Bad("Give last, or since and until, not both.");
                span = Number(last, "last");
                if (!(span > 0 && span <= MaxLast)) throw Bad("last must be from 1 second to 400 days.");
            }
            q.Until = until.Length == 0 ? now : Number(until, "until");
            q.Since = since.Length == 0 ? q.Until - span : Number(since, "since");
            if (q.Since > q.Until) throw Bad("since must be before until.");
            // Nothing is logged before 1970 or after tomorrow: this also keeps every range short enough to count.
            q.Since = Math.Min(Math.Max(q.Since, 0), now + MaxAhead);
            q.Until = Math.Min(Math.Max(q.Until, 0), now + MaxAhead);
            string levels;
            q.Levels = new HashSet<string>(StringComparer.Ordinal);
            if (!raw.TryGetValue("levels", out levels) || levels == null) levels = "critical,error,warning";
            foreach (string level in levels.Split(','))
            {
                if (Array.IndexOf(AllLevels, level.Trim()) < 0) throw Bad("levels must name one or more of " + string.Join(", ", AllLevels) + ".");
                q.Levels.Add(level.Trim());
            }
            q.Q = Text(raw, "q");
            if (q.Q.Length > MaxQuery) throw Bad("The search can be at most " + MaxQuery + " characters.");
            q.Mode = Text(raw, "mode");
            if (q.Mode.Length == 0) q.Mode = "text";
            if (q.Mode != "text" && q.Mode != "word" && q.Mode != "regex") throw Bad("mode must be text, word or regex.");
            string matchCase = Text(raw, "case");
            if (matchCase != "" && matchCase != "0" && matchCase != "1") throw Bad("case must be 0 or 1.");
            q.MatchCase = matchCase == "1";
            foreach (string term in Text(raw, "exclude").Split('\n'))
            {
                string t = term.Trim();
                if (t.Length == 0) continue;
                q.Exclude.Add(t);
                if (t.Length > 100 || q.Exclude.Count > MaxExclude) throw Bad("Exclude at most " + MaxExclude + " terms of up to 100 characters.");
            }
            q.Unit = Text(raw, "unit").Trim();
            if (q.Unit.Length > 200) throw Bad("The source name can be at most 200 characters.");
            q.User = Text(raw, "user").Trim();
            if (q.User.Length > 256) throw Bad("The user can be at most 256 characters.");  // COMPUTER\name, or a SID
            string pid = Text(raw, "pid");
            if (pid.Length > 0) q.Pid = Whole(pid, "pid");
            if (q.Pid < 1) throw Bad("pid must be a positive whole number.");
            string limit = Text(raw, "limit"), skip = Text(raw, "skip"), before = Text(raw, "before");
            long n = limit.Length == 0 ? 500 : Whole(limit, "limit");
            if (n < 1 || n > MaxLimit) throw Bad("limit must be from 1 to " + MaxLimit + ".");
            q.Limit = (int)n;
            n = skip.Length == 0 ? 0 : Whole(skip, "skip");
            if (n < 0 || n > 1000000) throw Bad("skip must be 0 or more.");
            q.Skip = (int)n;
            // Only a text file's pages use it; there are none here, but it is checked the same.
            if (before.Length > 0 && Whole(before, "before") < 0) throw Bad("before must be 0 or more.");
            if (q.Q.Length > 0 && q.Mode != "text") q.pattern = Pattern(q);
            return q;
        }

        static Regex Pattern(LogQuery q)
        {
            if (q.Mode == "regex" && RepeatsRepeat(q.Q))
                throw Bad("The regular expression has a repeat inside a repeat, such as (a+)+, which can take forever on a long line. Write it without one.");
            RegexOptions options = RegexOptions.CultureInvariant | (q.MatchCase ? RegexOptions.None : RegexOptions.IgnoreCase);
            try { return new Regex(q.Mode == "regex" ? q.Q : @"\b" + Regex.Escape(q.Q) + @"\b", options, TimeSpan.FromSeconds(1)); }
            catch (ArgumentException e) { throw Bad("The regular expression doesn't work: " + Log.Printable(e.Message, 300).Trim().TrimEnd('.') + "."); }
        }

        // True when something that itself repeats is repeated without limit: the shape that
        // backtracks for ever. (The time limit stops what this doesn't see.)
        static bool RepeatsRepeat(string text)
        {
            Stack<bool> outer = new Stack<bool>();
            bool group = false, atom = false;  // whether this group, and the last item in it, hold a repeat
            for (int i = 0; i < text.Length; i++)
            {
                char c = text[i];
                if (c == '\\') { i++; atom = false; continue; }
                if (c == '[')
                {
                    i++;
                    if (i < text.Length && text[i] == '^') i++;
                    if (i < text.Length && text[i] == ']') i++;
                    while (i < text.Length && text[i] != ']') i += text[i] == '\\' ? 2 : 1;
                    atom = false;
                    continue;
                }
                if (c == '(')
                {
                    outer.Push(group);
                    group = atom = false;
                    if (i + 1 < text.Length && text[i + 1] == '?') i++;
                    continue;
                }
                if (c == ')')
                {
                    atom = group;
                    group = (outer.Count > 0 && outer.Pop()) || group;
                    continue;
                }
                bool endless = c == '*' || c == '+', several = endless;
                if (c == '{')
                {
                    Match m = Regex.Match(text.Substring(i), @"\A\{(\d{1,9})(,(\d{0,9}))?\}");
                    if (!m.Success) { atom = false; continue; }
                    endless = m.Groups[2].Success && m.Groups[3].Length == 0;
                    several = endless || int.Parse(m.Groups[m.Groups[2].Success ? 3 : 1].Value, CultureInfo.InvariantCulture) > 1;
                    i += m.Length - 1;
                }
                else if (!endless) { if (c != '?') atom = false; continue; }
                if (endless && atom) return true;
                if (several) group = atom = true;
                if (i + 1 < text.Length && text[i + 1] == '?') i++;  // as few as possible
            }
            return false;
        }

        bool Found(string text)
        {
            if (pattern == null) return text.IndexOf(Q, MatchCase ? StringComparison.Ordinal : StringComparison.OrdinalIgnoreCase) >= 0;
            try { return pattern.IsMatch(text.Length > RegexScan ? text.Substring(0, RegexScan) : text); }
            catch (RegexMatchTimeoutException) { throw Bad("The regular expression took too long on the log's entries (over 1 s an entry). Write a simpler one."); }
        }

        static bool Same(string a, string b) { return string.Equals(a, b, StringComparison.OrdinalIgnoreCase); }

        // Everything but the time. The message, slow to make, is only asked for when it matters.
        public bool Matches(LogEntry e)
        {
            if (!Levels.Contains(e.Level)) return false;
            if (Pid != null && e.Pid != Pid) return false;
            if (Unit.Length > 0 && !Same(Unit, e.Source) && !Same(Unit, e.Unit)) return false;
            if (User.Length > 0)
            {
                string name = e.User ?? "";
                if (!Same(User, name) && !Same(User, name.Substring(name.LastIndexOf('\\') + 1)) && !Same(User, e.Uid)) return false;
            }
            if (Q.Length > 0 && !Found(e.Source ?? "") && !Found(e.Message)) return false;
            foreach (string term in Exclude) if (e.Message.IndexOf(term, StringComparison.OrdinalIgnoreCase) >= 0) return false;
            return true;
        }

        public bool InRange(LogEntry e) { return e.Time >= Since && e.Time <= Until; }
    }

    public class LogEntry
    {
        const int MaxMessage = 16 * 1024;
        public readonly string Id, Level, Source, Unit;
        public readonly double Time;
        public readonly long? Pid;
        string user, uid, message;

        public LogEntry(string id, double time, string level, string source, string unit, long? pid, string user, string uid, string message)
        {
            Id = id; Time = time; Level = level; Source = source; Unit = unit; Pid = pid;
            this.user = user; this.uid = uid; this.message = message;
        }

        public virtual string User { get { return user; } }
        public virtual string Uid { get { return uid; } }
        public string Message { get { return message ?? (message = Cut(MakeMessage())); } }
        protected virtual string MakeMessage() { return ""; }
        protected virtual OrderedDictionary Fields() { return new OrderedDictionary(); }

        public static string Cut(string text) { return text.Length <= MaxMessage ? text : text.Substring(0, MaxMessage) + " [cut]"; }

        public OrderedDictionary Row()
        {
            OrderedDictionary row = new OrderedDictionary();
            row["id"] = Id; row["time"] = Time; row["level"] = Level; row["source"] = Source; row["pid"] = Pid;
            row["user"] = User; row["uid"] = Uid; row["unit"] = Unit; row["message"] = Message; row["fields"] = Fields();
            return row;
        }
    }

    // Reading ran out of time; every entry newer than Reached was read.
    public sealed class LogsTimeUp : Exception
    {
        public readonly double Reached;
        public LogsTimeUp(double reached) : base("time is up") { Reached = reached; }
    }

    public static class LogPages
    {
        public const double ReadLimit = 20;
        const int SummaryCap = 200000, Top = 10;
        static readonly long[] Sizes = { 1, 5, 15, 60, 300, 900, 1800, 3600, 3 * 3600, 6 * 3600, 86400, 7 * 86400 };
        static readonly DateTime Epoch = new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc);

        public static double Unix(DateTime time) { return (time.ToUniversalTime().Ticks - Epoch.Ticks) / 1e7; }
        public static double Now() { return Unix(DateTime.UtcNow); }

        public static Func<bool> Deadline()
        {
            double end = Clock.Monotonic() + ReadLimit;
            return delegate { return Clock.Monotonic() > end; };
        }

        // The first q.Limit matches of entries (newest first), after skipping q.Skip matches at
        // exactly q.Until; with more, and the next page's {until, skip}.
        public static OrderedDictionary Page(IEnumerable<LogEntry> entries, LogQuery q, Func<bool> timeUp)
        {
            List<object> rows = new List<object>();
            List<double> times = new List<double>();
            bool more = false;
            double? reached = null;
            int skip = q.Skip;
            try
            {
                foreach (LogEntry e in entries)
                {
                    if (timeUp != null && timeUp()) throw new LogsTimeUp(e.Time);
                    if (!q.InRange(e) || !q.Matches(e)) continue;
                    if (skip > 0 && e.Time == q.Until) { skip--; continue; }
                    if (rows.Count == q.Limit) { more = true; break; }
                    rows.Add(e.Row());
                    times.Add(e.Time);
                }
            }
            catch (LogsTimeUp up) { if (up.Reached > q.Since) { reached = up.Reached; more = true; } }
            OrderedDictionary next = null;
            if (more)
            {
                double last = reached != null ? Math.Min(reached.Value, q.Until) : times[times.Count - 1];
                int same = last == q.Until ? q.Skip : 0;
                foreach (double t in times) if (t == last) same++;
                // The same page again would lead nowhere: then there is no next, though there is more.
                if (last != q.Until || same != q.Skip) { next = new OrderedDictionary(); next["until"] = last; next["skip"] = same; }
            }
            OrderedDictionary page = new OrderedDictionary();
            page["entries"] = rows.ToArray(); page["more"] = more; page["next"] = next; page["partial"] = reached != null;
            page["partial_reason"] = reached != null ? "time" : null; page["since"] = q.Since; page["until"] = q.Until; page["reached"] = reached;
            return page;
        }

        // The smallest round size (seconds) that splits span into at most 60.
        public static long Bucket(double span)
        {
            foreach (long size in Sizes) if (span / size <= 60) return size;
            double days = Math.Ceiling(Math.Min(span, 1e15) / 60 / 86400);  // a double: no long can wrap here
            return (long)days * 86400;
        }

        static void Count(IDictionary<string, int> counts, string name)
        {
            int n;
            counts.TryGetValue(name, out n);
            counts[name] = n + 1;
        }

        static OrderedDictionary Counts(Dictionary<string, int> counts)
        {
            OrderedDictionary d = new OrderedDictionary();
            foreach (string level in LogQuery.AllLevels) if (counts.ContainsKey(level)) d[level] = counts[level];
            return d;
        }

        // Every entry that passes q, counted by time and level, by level and by source.
        public static OrderedDictionary Summary(IEnumerable<LogEntry> entries, LogQuery q, Func<bool> timeUp, WaitHandle stop)
        {
            long size = Bucket(q.Until - q.Since);
            double first = Math.Floor(q.Since / size) * size;
            double count = Math.Floor((q.Until - first) / size) + 1;
            if (!(count >= 1 && count <= 61)) throw new ApiException(400, "bad_request", "The range is too long to count.");
            Dictionary<string, int>[] buckets = new Dictionary<string, int>[(int)count];
            for (int i = 0; i < buckets.Length; i++) buckets[i] = new Dictionary<string, int>();
            Dictionary<string, int> levels = new Dictionary<string, int>(), sources = new Dictionary<string, int>();
            int total = 0;
            string partial = null;
            double? reached = null;
            double last = q.Until;
            Func<bool> stopped = delegate { return stop != null && stop.WaitOne(0); };
            try
            {
                foreach (LogEntry e in entries)
                {
                    if ((timeUp != null && timeUp()) || stopped()) throw new LogsTimeUp(e.Time);
                    if (!q.InRange(e) || !q.Matches(e)) continue;
                    if (total >= SummaryCap) { partial = "count"; reached = last; break; }
                    total++;
                    last = e.Time;
                    Count(levels, e.Level);
                    Count(sources, e.Source ?? "");
                    Count(buckets[Math.Min((int)((e.Time - first) / size), buckets.Length - 1)], e.Level);
                }
            }
            catch (LogsTimeUp up)
            {
                if (stopped()) partial = "stopped";  // a newer count took over
                else if (up.Reached > q.Since) partial = "time";
                if (partial != null) reached = up.Reached;
            }
            List<object> rows = new List<object>(), top = new List<object>();
            for (int i = 0; i < buckets.Length; i++)
            {
                OrderedDictionary b = new OrderedDictionary();
                b["t"] = first + (double)i * size; b["counts"] = Counts(buckets[i]);
                rows.Add(b);
            }
            List<KeyValuePair<string, int>> ranked = new List<KeyValuePair<string, int>>(sources);
            ranked.Sort(delegate (KeyValuePair<string, int> a, KeyValuePair<string, int> b)
            {
                return a.Value != b.Value ? b.Value.CompareTo(a.Value) : string.CompareOrdinal(a.Key, b.Key);
            });
            foreach (KeyValuePair<string, int> s in ranked)
            {
                if (top.Count == Top) break;
                OrderedDictionary d = new OrderedDictionary();
                d["name"] = s.Key; d["n"] = s.Value;
                top.Add(d);
            }
            OrderedDictionary sum = new OrderedDictionary();
            sum["since"] = q.Since; sum["until"] = q.Until; sum["bucket_s"] = size; sum["buckets"] = rows.ToArray();
            sum["levels"] = Counts(levels); sum["total"] = total; sum["untimed"] = 0; sum["sources"] = top.ToArray();
            sum["partial"] = partial != null; sum["partial_reason"] = partial; sum["reached"] = reached;
            return sum;
        }

        // What was read, added to a page, a count or the start of following.
        public static OrderedDictionary Describe(OrderedDictionary answer, LogQuery q, string kind, bool elevated, List<string> notes)
        {
            answer["source"] = q.Source; answer["kind"] = kind;
            if (q.Source == "file") answer["file"] = q.File;
            answer["elevated"] = elevated;
            answer["notes"] = notes == null ? new object[0] : (object[])notes.ToArray();
            return answer;
        }
    }

    // SimpleAdmin's own console lines since it started, the newest in memory.
    public sealed class ActivityRecord
    {
        // Lines that people who aren't logged in can cause. Kept apart, so however many of them
        // come they never push out logins, logouts and changes.
        public const string OutsideError = "Warning: internal error on a request from someone not logged in";
        static readonly string[] Outside = { "Refused", "Login failed", "Login refused", "Warning: connection error", OutsideError };

        sealed class Line { public long Seq; public LogEntry Entry; }

        readonly object gate = new object();
        readonly LinkedList<Line> lines = new LinkedList<Line>(), outside = new LinkedList<Line>();
        readonly int keep, keepOutside;
        readonly int pid = Process.GetCurrentProcess().Id;
        long seq;

        public ActivityRecord() : this(5000, 1000) { }
        public ActivityRecord(int keep, int keepOutside) { this.keep = keep; this.keepOutside = keepOutside; }

        static bool Starts(string line, string with) { return line.StartsWith(with, StringComparison.Ordinal); }

        public static string LevelOf(string line)
        {
            if (Starts(line, "Error")) return "error";
            if (Starts(line, "Warning") || Starts(line, "Refused") || Starts(line, "Login failed") || Starts(line, "Login refused")) return "warning";
            int from = line.IndexOf(" (from ", StringComparison.Ordinal);
            if (line.Contains("couldn't") || (from < 0 ? line : line.Substring(0, from)).ToLowerInvariant().Contains("failed")) return "error";
            return "info";
        }

        public void Add(string line)
        {
            lock (gate)
            {
                bool stranger = false;
                foreach (string with in Outside) if (Starts(line, with)) stranger = true;
                LinkedList<Line> ring = stranger ? outside : lines;
                Line added = new Line();
                added.Seq = ++seq;
                added.Entry = new LogEntry("s:" + seq.ToString(CultureInfo.InvariantCulture), LogPages.Now(), LevelOf(line), "simpleadmin", null, pid, null, null, LogEntry.Cut(line));
                ring.AddLast(added);
                if (ring.Count > (stranger ? keepOutside : keep)) ring.RemoveFirst();
            }
        }

        public long LastSeq() { lock (gate) { return seq; } }

        // The lines after that number which are still kept, oldest first; it becomes the newest one's.
        public List<LogEntry> After(ref long number)
        {
            List<Line> newer = new List<Line>();
            lock (gate)
            {
                foreach (LinkedList<Line> ring in new LinkedList<Line>[] { lines, outside })
                    for (LinkedListNode<Line> n = ring.Last; n != null && n.Value.Seq > number; n = n.Previous) newer.Add(n.Value);
                number = seq;
            }
            newer.Sort(delegate (Line a, Line b) { return a.Seq.CompareTo(b.Seq); });
            List<LogEntry> entries = new List<LogEntry>();
            foreach (Line line in newer) entries.Add(line.Entry);
            return entries;
        }

        List<LogEntry> NewestFirst()
        {
            long all = 0;
            List<LogEntry> entries = After(ref all);
            entries.Reverse();
            return entries;
        }

        public OrderedDictionary Search(LogQuery q) { return LogPages.Describe(LogPages.Page(NewestFirst(), q, LogPages.Deadline()), q, "simpleadmin", true, null); }
        public OrderedDictionary Summary(LogQuery q) { return LogPages.Describe(LogPages.Summary(NewestFirst(), q, LogPages.Deadline(), null), q, "simpleadmin", true, null); }
    }

    // The new entries of one log that match a query, taken in batches. Those waiting are kept up to
    // a limit; past it the oldest go, counted as dropped.
    public sealed class LogFollow : IDisposable
    {
        const int Batch = 200, Limit = 2000;
        readonly object gate = new object();
        readonly Queue<OrderedDictionary> waiting = new Queue<OrderedDictionary>();
        readonly LogQuery q;
        readonly ActivityRecord record;  // followed by asking it; any other log sends its entries to Add
        readonly Action release;
        IDisposable feed;
        long seq;
        int dropped;
        bool closed;

        public OrderedDictionary Info { get; private set; }
        public string Failed { get; private set; }

        internal LogFollow(LogQuery q, OrderedDictionary info, ActivityRecord record, Action release)
        {
            this.q = q; Info = info; this.record = record; this.release = release;
            if (record != null) seq = record.LastSeq();
        }

        internal void Feed(IDisposable from) { feed = from; }
        internal void Fail(string message) { lock (gate) { if (Failed == null) Failed = message; } }

        internal void Add(LogEntry e)
        {
            lock (gate) { if (closed || Failed != null) return; }
            OrderedDictionary row;
            try
            {
                if (!q.Matches(e)) return;
                row = e.Row();
            }
            catch (ApiException x) { Fail(x.Message); return; }
            lock (gate)
            {
                waiting.Enqueue(row);
                if (waiting.Count > Limit) { waiting.Dequeue(); dropped++; }
            }
        }

        // {entries, oldest first; dropped: how many were left out since the last}
        public OrderedDictionary Take()
        {
            if (record != null) foreach (LogEntry e in record.After(ref seq)) Add(e);
            OrderedDictionary batch = new OrderedDictionary();
            lock (gate)
            {
                List<object> entries = new List<object>();
                while (waiting.Count > 0 && entries.Count < Batch) entries.Add(waiting.Dequeue());
                batch["entries"] = entries.ToArray(); batch["dropped"] = dropped;
                dropped = 0;
            }
            return batch;
        }

        public void Dispose()
        {
            lock (gate) { if (closed) return; closed = true; }
            try { if (feed != null) feed.Dispose(); }
            finally { release(); }
        }
    }
}
