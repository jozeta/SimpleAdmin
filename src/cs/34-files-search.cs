// Files' search: names and, when asked, the contents of small text files below a folder. It never
// follows a link, never enters another disk mounted in a folder, and never fetches a file kept in
// the cloud. It stops at MaxResults, after SearchSeconds, or when its page stops waiting.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Generic;
    using System.Collections.Specialized;
    using System.IO;
    using System.Text;
    using System.Threading;
    using Microsoft.Win32.SafeHandles;

    public sealed partial class FileArea
    {
        const int MaxResults = 500, MaxSearchDepth = 32, MaxFolderEntries = 100000, MaxQuery = 200, SnippetChars = 200;
        const int MaxSearchFile = 2 * 1024 * 1024;
        const double SearchSeconds = 20;

        // Text with case and the ways to write an accent evened out; the same length as its NFC form.
        static string Fold(string text)
        {
            try { text = text.Normalize(NormalizationForm.FormC); }
            catch (ArgumentException) { }  // half a surrogate pair: a name can hold one
            return text.ToUpperInvariant();
        }

        // Two pointers, going back only to the last *: never the endless backtracking of a regex.
        static bool Glob(string pattern, string name)
        {
            int p = 0, n = 0, star = -1, mark = 0;
            while (n < name.Length)
            {
                if (p < pattern.Length && pattern[p] == '*') { star = p++; mark = n; }
                else if (p < pattern.Length && (pattern[p] == '?' || pattern[p] == name[n])) { p++; n++; }
                else if (star >= 0) { p = star + 1; n = ++mark; }
                else return false;
            }
            while (p < pattern.Length && pattern[p] == '*') p++;
            return p == pattern.Length;
        }

        sealed class Finder
        {
            public string Want, Reason;
            public bool Contents, Partial;
            public int Skipped;
            public WaitHandle Cancel;
            public readonly double Until = Clock.Monotonic() + SearchSeconds;
            public readonly List<OrderedDictionary> Results = new List<OrderedDictionary>();
            bool Wild { get { return Want.IndexOf('*') >= 0 || Want.IndexOf('?') >= 0; } }

            public bool Matches(string name) { return Wild ? Glob(Want, Fold(name)) : Fold(name).Contains(Want); }

            public bool Over()
            {
                if (Reason != null) return true;
                if (Cancel != null && Cancel.WaitOne(0)) Reason = "cancelled";
                else if (Results.Count >= MaxResults) Reason = "limit";
                else if (Clock.Monotonic() > Until) Reason = "time";
                return Reason != null;
            }
        }

        public OrderedDictionary Search(string rel, string q, bool content, WaitHandle cancel)
        {
            bool bad = q == null || q.Trim().Length == 0 || q.Length > MaxQuery;
            for (int i = 0; !bad && i < q.Length; i++) bad = q[i] < 32 || q[i] == 127;
            if (bad) throw new ApiException(400, "bad_request", "Type what to look for: up to " + MaxQuery + " characters on one line.");
            const string doing = "search this folder";
            FileFacts facts;
            string[] parts = Follow(Parts(rel), doing, out facts);
            if (!facts.IsFolder) throw NotAFolder();
            Finder finder = new Finder();
            finder.Want = Fold(q);
            finder.Contents = content;
            finder.Cancel = cancel;
            using (SafeFileHandle folder = Folder(parts, doing, null))
            {
                // the folder itself must be readable; those below that aren't are passed over
                Try(doing, delegate { NtFile.Open(folder, "", NtFile.ReadData, NtFile.FolderOnly).Dispose(); return 0; });
                Walk(finder, folder, Rel(folder), false, 0);
            }
            string reason = finder.Reason ?? (finder.Partial ? "limit" : null);
            return Obj("results", finder.Results, "truncated", reason != null, "reason", reason, "skipped", finder.Skipped);
        }

        void Walk(Finder finder, SafeFileHandle folder, string here, bool hidden, int depth)
        {
            List<FileFacts> found;
            try { found = Entries(folder, MaxFolderEntries, finder.Over); }
            catch (NtException) { return; }
            if (found == null) return;
            if (found.Count >= MaxFolderEntries) finder.Partial = true;
            found.Sort(delegate(FileFacts a, FileFacts b) { return CompareNames(a.Name, b.Name); });
            foreach (FileFacts entry in found)
            {
                if (finder.Over()) return;
                bool hit = finder.Matches(entry.Name);
                int line = 0;
                string snippet = null;
                if (finder.Contents && entry.IsFile && !entry.IsAway && entry.Size > 0 && entry.Size <= MaxSearchFile)
                    hit |= FindIn(folder, entry.Name, finder.Want, out line, out snippet);
                if (entry.IsLink && IsDisk(folder, entry)) finder.Skipped++;
                if (!hit) continue;
                string linkTo;
                FileFacts f = Shown(entry, folder, here, out linkTo, finder.Until);
                finder.Results.Add(Obj("path", Join(here, entry.Name), "kind", f.Kind, "size", f.IsFile ? f.Size : 0, "mtime", FileFacts.Unix(f.Written),
                    "line", line == 0 ? null : (object)line, "snippet", snippet, "link", entry.IsLink, "link_to", linkTo, "hidden", hidden || entry.IsHidden));
            }
            if (depth >= MaxSearchDepth) return;
            foreach (FileFacts entry in found)
            {
                if (!entry.IsFolder) continue;
                if (finder.Over()) return;
                try
                {
                    using (SafeFileHandle below = NtFile.Open(folder, entry.Name, NtFile.ReadAttributes, NtFile.FolderOnly))
                        if (NtFile.Facts(below).IsFolder) Walk(finder, below, Join(here, entry.Name), hidden || entry.IsHidden, depth + 1);
                }
                catch (NtException) { }  // can't be opened, or gone
            }
        }

        // A disk mounted in a folder, rather than a link to one.
        static bool IsDisk(SafeFileHandle folder, FileFacts entry)
        {
            if (entry.Tag != 0xA0000003) return false;
            try
            {
                using (SafeFileHandle link = NtFile.Open(folder, entry.Name, NtFile.ReadAttributes, 0))
                    return Encoding.Unicode.GetString(NtFile.LinkData(link), 16, 22) == @"\??\Volume{";
            }
            catch (NtException) { return false; }
            catch (ArgumentException) { return false; }
        }

        static readonly string[] LineEnds = { "\r\n", "\n", "\r" };

        // The first line of a text file that holds want: false for a file that isn't text.
        static bool FindIn(SafeFileHandle folder, string name, string want, out int line, out string snippet)
        {
            line = 0;
            snippet = null;
            byte[] data;
            try
            {
                // a file another program holds (an oplock) is passed over at once, never waited for
                SafeFileHandle handle = NtFile.OpenWithoutWaiting(folder, name, NtFile.ReadData | NtFile.ReadAttributes, NtFile.FileOnly);
                using (FileStream stream = new FileStream(handle, FileAccess.Read, 1, false))
                {
                    FileFacts facts = NtFile.Facts(handle);
                    if (!facts.IsFile || facts.IsAway) return false;
                    data = ReadUpTo(stream, (int)Math.Min(facts.Size, MaxSearchFile) + 1);
                }
            }
            catch (NtException) { return false; }
            catch (IOException) { return false; }
            catch (UnauthorizedAccessException) { return false; }
            if (data.Length > MaxSearchFile || Array.IndexOf(data, (byte)0, 0, Math.Min(data.Length, 8192)) >= 0) return false;
            string text = Encoding.UTF8.GetString(data);
            if (Fold(text).IndexOf(want, StringComparison.Ordinal) < 0) return false;
            string[] lines = text.Split(LineEnds, StringSplitOptions.None);
            for (int i = 0; i < lines.Length; i++)
            {
                string one = lines[i].Trim(), folded = Fold(one);
                int at = folded.IndexOf(want, StringComparison.Ordinal);
                if (at < 0) continue;
                line = i + 1;
                if (one.Length > SnippetChars)
                {
                    int start = Math.Max(0, Math.Min(at - SnippetChars / 3, one.Length - SnippetChars));
                    one = one.Substring(start, SnippetChars);
                }
                snippet = one;
                return true;
            }
            return false;
        }
    }

    // One search at a time for each session (a new one stops the last), and a few sessions at once.
    // A page cancels by the id it gave, so a late cancel never stops a newer search. A search still
    // running long after its own time limit (stuck on a disk that doesn't answer) is told to stop and
    // no longer holds a place, so it can't keep everyone else from searching.
    public sealed class SearchSlots
    {
        sealed class Running { public ManualResetEvent Stop; public string Id; public double Started; }

        readonly int limit;
        readonly double stuckSeconds;
        readonly Dictionary<string, Running> running = new Dictionary<string, Running>(StringComparer.Ordinal);

        public SearchSlots(int limit) : this(limit, 60) { }
        public SearchSlots(int limit, double stuckSeconds) { this.limit = limit; this.stuckSeconds = stuckSeconds; }

        // What stops the new search, or null when too many are running.
        public ManualResetEvent Start(string session, string id)
        {
            lock (running)
            {
                double now = Clock.Monotonic();
                List<string> stuck = new List<string>();
                foreach (KeyValuePair<string, Running> one in running)
                    if (now - one.Value.Started > stuckSeconds) stuck.Add(one.Key);
                foreach (string key in stuck)
                {
                    running[key].Stop.Set();
                    running.Remove(key);
                }
                Running old;
                if (running.TryGetValue(session, out old)) old.Stop.Set();
                else if (running.Count >= limit) return null;
                Running started = new Running();
                started.Stop = new ManualResetEvent(false);
                started.Id = id;
                started.Started = now;
                running[session] = started;
                return started.Stop;
            }
        }

        public void Cancel(string session, string id)
        {
            lock (running)
            {
                Running now;
                if (running.TryGetValue(session, out now) && now.Id == id) now.Stop.Set();
            }
        }

        public void Done(string session, ManualResetEvent stop)
        {
            lock (running)
            {
                Running now;
                if (running.TryGetValue(session, out now) && now.Stop == stop) running.Remove(session);
            }
        }
    }
}
