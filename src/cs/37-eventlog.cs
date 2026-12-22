// The Windows Event Log: searched newest first, counted and followed.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Generic;
    using System.Collections.Specialized;
    using System.Diagnostics.Eventing.Reader;
    using System.Globalization;
    using System.Security.Principal;
    using System.Text;
    using System.Threading;
    using System.Xml;

    // One event. What takes time (its text, its account's name, its data) is made when asked for,
    // so it must be asked for before the event is disposed.
    sealed class EventEntry : LogEntry, IDisposable
    {
        const long AuditFailure = 0x10000000000000;
        const int MaxFields = 40, MaxValue = 2000;
        static readonly Dictionary<string, string> names = new Dictionary<string, string>();
        readonly EventRecord e;
        readonly string sid;
        public readonly long Record;

        public EventEntry(EventRecord e, string log)
            : base("e:" + log + ":" + (e.RecordId ?? 0).ToString(CultureInfo.InvariantCulture), e.TimeCreated == null ? 0 : LogPages.Unix(e.TimeCreated.Value),
                LevelOf(e), e.ProviderName ?? "", log, e.ProcessId > 0 ? e.ProcessId : null, null, null, null)
        {
            this.e = e;
            Record = e.RecordId ?? 0;
            sid = e.UserId == null ? null : e.UserId.Value;
        }

        static string LevelOf(EventRecord e)
        {
            switch (e.Level ?? 0)
            {
                case 1: return "critical";
                case 2: return "error";
                case 3: return "warning";
                case 5: return "debug";
            }
            return ((e.Keywords ?? 0) & AuditFailure) != 0 ? "warning" : "info";  // a failed sign-in, say
        }

        // The events that can have one of these levels, as a condition; null for all.
        public static string Condition(HashSet<string> levels)
        {
            if (levels.Count == LogQuery.AllLevels.Length) return null;
            List<string> any = new List<string>();
            if (levels.Contains("critical")) any.Add("Level=1");
            if (levels.Contains("error")) any.Add("Level=2");
            if (levels.Contains("warning")) any.Add("Level=3 or band(Keywords," + AuditFailure.ToString(CultureInfo.InvariantCulture) + ")");
            if (levels.Contains("info")) any.Add("Level=0 or Level=4 or Level>5");
            if (levels.Contains("debug")) any.Add("Level=5");
            return "(" + string.Join(" or ", any.ToArray()) + ")";
        }

        public override string Uid { get { return sid; } }

        public override string User
        {
            get
            {
                if (sid == null) return null;
                string name;
                lock (names) { if (names.TryGetValue(sid, out name)) return name; }
                try { name = new SecurityIdentifier(sid).Translate(typeof(NTAccount)).Value; }
                catch (SystemException) { name = null; }  // an account that is gone: the SID says who
                lock (names) { if (names.Count >= 1000) names.Clear(); names[sid] = name; }
                return name;
            }
        }

        protected override string MakeMessage()
        {
            string text = null;
            try { text = e.FormatDescription(); }
            catch (EventLogException) { }
            if (string.IsNullOrEmpty(text))
            {
                // The program that wrote it isn't installed any more, or never said how: its values.
                List<string> values = new List<string>();
                try
                {
                    foreach (EventProperty p in e.Properties)
                        if (p.Value != null) values.Add(p.Value is byte[] ? ((byte[])p.Value).Length + " bytes" : Convert.ToString(p.Value, CultureInfo.InvariantCulture));
                }
                catch (EventLogException) { }
                text = values.Count > 0 ? string.Join(" | ", values.ToArray()) : "(no description)";
            }
            return e.Id.ToString(CultureInfo.InvariantCulture) + ": " + text.Replace("\r\n", "\n").Trim();
        }

        protected override OrderedDictionary Fields()
        {
            OrderedDictionary fields = new OrderedDictionary();
            fields["EventID"] = e.Id.ToString(CultureInfo.InvariantCulture);
            fields["Record"] = Record.ToString(CultureInfo.InvariantCulture);
            fields["Log"] = Unit;
            if (!string.IsNullOrEmpty(e.MachineName)) fields["Computer"] = e.MachineName;
            try
            {
                XmlDocument xml = new XmlDocument();
                xml.XmlResolver = null;
                xml.LoadXml(e.ToXml());
                foreach (XmlNode part in xml.DocumentElement.ChildNodes)
                    if (part.LocalName == "EventData" || part.LocalName == "UserData") Values(part, fields);
            }
            catch (XmlException) { }  // text XML can't hold: the message has it
            catch (EventLogException) { }
            return fields;
        }

        static void Values(XmlNode from, OrderedDictionary fields)
        {
            int n = 0;
            foreach (XmlNode node in from.ChildNodes)
            {
                if (fields.Count >= MaxFields) return;
                if (node.NodeType != XmlNodeType.Element) continue;
                n++;
                if (node.FirstChild != null && node.FirstChild.NodeType == XmlNodeType.Element) { Values(node, fields); continue; }
                XmlAttribute named = node.Attributes["Name"];
                string name = named != null && named.Value.Length > 0 ? named.Value : node.LocalName == "Data" ? "Data " + n : node.LocalName;
                string value = node.InnerText;
                if (value.Length > 0 && !fields.Contains(name)) fields[name] = value.Length > MaxValue ? value.Substring(0, MaxValue) + " [cut]" : value;
            }
        }

        public void Dispose() { e.Dispose(); }
    }

    public sealed class EventLogs
    {
        const string NoAdmin = "Entries of the Security log (sign-ins, among others) aren't shown: run SimpleAdmin as administrator to see them.";
        const string None = "No system log could be read on this computer.";
        const string BusyText = "Other searches of the system log are still running. Try again in a moment.";
        const int MaxFollows = 4, MaxLogs = 500, WindowMax = 5000, WindowFew = 500, MaxSearches = 2, MaxWaiting = 4;
        const double FirstWindow = 3600, WaitSeconds = LogPages.ReadLimit + 10;
        static readonly string[] SystemLogs = { "System", "Application", "Setup", "Security" };

        // A few searches at once, and a few waiting for their turn.
        sealed class Places
        {
            readonly SemaphoreSlim free = new SemaphoreSlim(MaxSearches);
            int waiting;

            // False when stop was set first.
            public bool Enter(WaitHandle stop)
            {
                double end = Clock.Monotonic() + WaitSeconds;
                try
                {
                    // Too many wait already: only a place free now. (A count that stopped an older one
                    // may find that one still about to leave, so it looks for half a second.)
                    if (Interlocked.Increment(ref waiting) > MaxWaiting) end = Clock.Monotonic() + (stop == null ? 0 : 0.5);
                    while (!free.Wait(100))
                    {
                        if (stop != null && stop.WaitOne(0)) return false;
                        if (Clock.Monotonic() > end) throw new ApiException(503, "busy", BusyText);
                    }
                    return true;
                }
                finally { Interlocked.Decrement(ref waiting); }
            }

            public void Leave() { free.Release(); }
        }

        readonly Places searches = new Places(), counts = new Places();
        readonly object gate = new object();
        readonly Dictionary<string, ManualResetEvent> counting = new Dictionary<string, ManualResetEvent>();
        int follows;

        static ApiException Unreadable(Exception e) { return new ApiException(502, "failed", "The log couldn't be read: " + Log.Printable(e.Message, 300).Trim().TrimEnd('.') + "."); }

        static EventLogInformation Look(string log) { return EventLogSession.GlobalSession.GetLogInformation(log, PathType.LogName); }

        // The logs a query reads, each one that can be read; with what to say about the rest.
        static List<string> Channels(LogQuery q, List<string> notes)
        {
            List<string> logs = new List<string>();
            try
            {
                if (q.Source == "file")
                {
                    foreach (string name in EventLogSession.GlobalSession.GetLogNames())
                        if (string.Equals(name, q.File, StringComparison.OrdinalIgnoreCase)) { q.File = name; logs.Add(name); break; }
                    if (logs.Count == 0) throw new ApiException(404, "not_found", "There is no log with that name (any more).");
                    try { Look(q.File); }
                    catch (UnauthorizedAccessException) { throw new ApiException(403, "forbidden", "That log can only be read by an administrator: run SimpleAdmin as administrator."); }
                    return logs;
                }
                foreach (string name in SystemLogs)
                {
                    try { Look(name); logs.Add(name); }
                    catch (EventLogNotFoundException) { }
                    catch (UnauthorizedAccessException) { if (name == "Security") notes.Add(NoAdmin); }
                }
            }
            catch (EventLogException e) { throw Unreadable(e); }
            return logs;
        }

        static string Select(LogQuery q, params string[] more)
        {
            List<string> all = new List<string>(more);
            string level = EventEntry.Condition(q.Levels);
            if (level != null) all.Add(level);
            if (q.Pid != null) all.Add("Execution[@ProcessID=" + q.Pid.Value.ToString(CultureInfo.InvariantCulture) + "]");
            return all.Count == 0 ? "*" : "*[System[" + string.Join(" and ", all.ToArray()) + "]]";
        }

        // A time in a condition, moved by a moment: the exact time is checked on each event.
        static string Stamp(double time, int ms)
        {
            double t = Math.Max(-11644473600.0, Math.Min(time, 32503680000.0));  // what Windows can say, 1601 on
            return new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc).AddSeconds(Math.Floor(t)).AddMilliseconds(Math.Floor((t - Math.Floor(t)) * 1000) + ms)
                .ToString("yyyy-MM-dd'T'HH:mm:ss.fff'Z'", CultureInfo.InvariantCulture);
        }

        static void Free(List<EventEntry> entries) { foreach (EventEntry e in entries) e.Dispose(); }

        // Every event of the logs from from up to to (itself only when whole), newest first; null when
        // there are too many to hold.
        static List<EventEntry> Window(List<string> logs, LogQuery q, double from, double to, bool whole, Func<bool> timeUp)
        {
            List<EventEntry> found = new List<EventEntry>();
            bool done = false;
            try
            {
                string select = Select(q, "TimeCreated[@SystemTime>='" + Stamp(from, -1) + "' and @SystemTime<='" + Stamp(to, 2) + "']");
                foreach (string log in logs)
                {
                    EventLogQuery query = new EventLogQuery(log, PathType.LogName, select);
                    query.ReverseDirection = true;
                    using (EventLogReader reader = new EventLogReader(query))
                    {
                        EventRecord record;
                        for (int n = 1; (record = reader.ReadEvent()) != null; n++)
                        {
                            if (n % 64 == 0 && timeUp()) { record.Dispose(); throw new LogsTimeUp(to); }
                            EventEntry e = new EventEntry(record, log);
                            if (e.Time < from || e.Time > to || (e.Time == to && !whole)) { e.Dispose(); continue; }
                            found.Add(e);
                            if (found.Count > WindowMax && to - from > 1) return null;
                        }
                    }
                }
                found.Sort(delegate (EventEntry a, EventEntry b)
                {
                    if (a.Time != b.Time) return b.Time.CompareTo(a.Time);
                    int log = string.CompareOrdinal(a.Unit, b.Unit);
                    return log != 0 ? log : b.Record.CompareTo(a.Record);
                });
                done = true;
                return found;
            }
            finally { if (!done) Free(found); }
        }

        // The events in the query's range, newest first. Events are written a little out of order (and
        // far out of it when the clock was changed), so a stretch of time is read whole, then sorted.
        static IEnumerable<LogEntry> Read(List<string> logs, LogQuery q, Func<bool> timeUp)
        {
            double to = q.Until, span = FirstWindow;
            bool whole = true;
            while (true)
            {
                if (timeUp()) throw new LogsTimeUp(to);
                double from = Math.Max(q.Since, to - span);
                List<EventEntry> found = Window(logs, q, from, to, whole, timeUp);
                if (found == null) { span = (to - from) / 4; continue; }
                try { foreach (EventEntry e in found) yield return e; }
                finally { Free(found); }
                if (from <= q.Since) yield break;
                if (found.Count < WindowFew) span *= 4;
                to = from;
                whole = false;
            }
        }

        static OrderedDictionary Run(LogQuery q, Places places, WaitHandle stop, Func<IEnumerable<LogEntry>, Func<bool>, OrderedDictionary> use)
        {
            List<string> notes = new List<string>();
            List<string> logs = Channels(q, notes);
            OrderedDictionary answer;
            if (logs.Count == 0)
            {
                notes.Add(None);
                answer = use(new LogEntry[0], null);
            }
            else if (!places.Enter(stop))
            {
                answer = use(new LogEntry[0], null);  // stopped before it began: nothing read
                answer["partial"] = true;
                answer["partial_reason"] = "stopped";
            }
            else
            {
                try
                {
                    Func<bool> late = LogPages.Deadline();
                    Func<bool> timeUp = delegate { return late() || (stop != null && stop.WaitOne(0)); };
                    answer = use(Read(logs, q, timeUp), timeUp);
                }
                catch (EventLogException e) { throw Unreadable(e); }
                catch (UnauthorizedAccessException e) { throw Unreadable(e); }
                finally { places.Leave(); }
            }
            return LogPages.Describe(answer, q, logs.Count == 0 ? null : "eventlog", q.Source == "file" || Rights.Elevated(), notes);
        }

        public OrderedDictionary Search(LogQuery q)
        {
            if (q.Source == "simpleadmin") return Log.Record.Search(q);
            return Run(q, searches, null, delegate (IEnumerable<LogEntry> entries, Func<bool> timeUp) { return LogPages.Page(entries, q, timeUp); });
        }

        // A newer count for the same owner stops this one.
        public OrderedDictionary Summary(LogQuery q, string owner)
        {
            if (q.Source == "simpleadmin") return Log.Record.Summary(q);
            q.Skip = 0;
            ManualResetEvent stop = new ManualResetEvent(false), older;
            lock (gate)
            {
                if (counting.TryGetValue(owner, out older)) older.Set();
                counting[owner] = stop;
            }
            try
            {
                return Run(q, counts, stop, delegate (IEnumerable<LogEntry> entries, Func<bool> timeUp) { return LogPages.Summary(entries, q, timeUp, stop); });
            }
            finally
            {
                lock (gate)
                {
                    if (counting.TryGetValue(owner, out older) && older == stop) counting.Remove(owner);
                    stop.Close();  // no longer in the list, so nobody sets it any more
                }
            }
        }

        // The logs with something in them that this account can read (source=file).
        public OrderedDictionary Files()
        {
            List<object> found = new List<object>();
            try
            {
                List<string> names = new List<string>(EventLogSession.GlobalSession.GetLogNames());
                names.Sort(StringComparer.OrdinalIgnoreCase);
                foreach (string name in names)
                {
                    if (found.Count >= MaxLogs) break;
                    // Traces for developers: Windows can't read them backwards.
                    if (name.EndsWith("/Analytic", StringComparison.OrdinalIgnoreCase) || name.EndsWith("/Debug", StringComparison.OrdinalIgnoreCase)) continue;
                    try
                    {
                        EventLogInformation info = Look(name);
                        if (!(info.RecordCount > 0)) continue;
                        OrderedDictionary d = new OrderedDictionary();
                        d["path"] = name; d["size"] = info.FileSize ?? 0;
                        d["mtime"] = info.LastWriteTime == null ? 0 : LogPages.Unix(info.LastWriteTime.Value); d["gz"] = false;
                        found.Add(d);
                    }
                    catch (EventLogException) { }
                    catch (UnauthorizedAccessException) { }
                }
            }
            catch (EventLogException e) { throw Unreadable(e); }
            OrderedDictionary list = new OrderedDictionary();
            list["root"] = "Event Log"; list["files"] = found.ToArray();
            return list;
        }

        sealed class Watchers : IDisposable
        {
            public readonly List<EventLogWatcher> All = new List<EventLogWatcher>();
            public void Dispose() { foreach (EventLogWatcher w in All) w.Dispose(); }
        }

        public LogFollow Follow(LogQuery q)
        {
            lock (gate)
            {
                if (follows >= MaxFollows) throw new ApiException(503, "busy", MaxFollows + " logs are followed already: stop one first.");
                follows++;
            }
            LogFollow follow = null;
            Action release = delegate { lock (gate) { follows--; } };
            try
            {
                if (q.Source == "simpleadmin")
                    return follow = new LogFollow(q, LogPages.Describe(new OrderedDictionary(), q, "simpleadmin", true, null), Log.Record, release);
                List<string> notes = new List<string>();
                List<string> logs = Channels(q, notes);
                if (logs.Count == 0) throw new ApiException(404, "no_log", None);
                follow = new LogFollow(q, LogPages.Describe(new OrderedDictionary(), q, "eventlog", q.Source == "file" || Rights.Elevated(), notes), null, release);
                Watchers watchers = new Watchers();
                follow.Feed(watchers);
                foreach (string name in logs) watchers.All.Add(Watch(name, q, follow));
                return follow;
            }
            catch (Exception e)
            {
                if (follow != null) follow.Dispose(); else release();
                if (e is EventLogException || e is UnauthorizedAccessException) throw Unreadable(e);
                throw;
            }
        }

        static EventLogWatcher Watch(string log, LogQuery q, LogFollow follow)
        {
            EventLogWatcher watcher = new EventLogWatcher(new EventLogQuery(log, PathType.LogName, Select(q)), null, false);
            watcher.EventRecordWritten += delegate (object sender, EventRecordWrittenEventArgs a)
            {
                // On a thread of its own: an exception that got out would end SimpleAdmin.
                try
                {
                    if (a.EventException != null) throw a.EventException;
                    if (a.EventRecord == null) return;
                    using (EventEntry e = new EventEntry(a.EventRecord, log)) follow.Add(e);
                }
                catch (Exception e) { follow.Fail(Unreadable(e).Message); }
            };
            try { watcher.Enabled = true; }
            catch (Exception) { watcher.Dispose(); throw; }
            return watcher;
        }
    }
}
