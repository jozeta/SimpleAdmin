// Updates: what is waiting from Windows Update and winget, checked in the background only when
// asked, and installed as one job at a time that survives the page and SimpleAdmin.
namespace SimpleAdmin
{
    using System;
    using System.Collections;
    using System.Collections.Generic;
    using System.Collections.Specialized;
    using System.ComponentModel;
    using System.Globalization;
    using System.IO;
    using System.Text;
    using System.Text.RegularExpressions;
    using System.Threading;
    using Microsoft.Win32;

    public sealed class UpdateListing
    {
        public string Note, Error;
        public readonly List<OrderedDictionary> Updates = new List<OrderedDictionary>();

        public static OrderedDictionary Item(string id, string name, string current, string available, bool restart, bool security)
        {
            OrderedDictionary d = new OrderedDictionary();
            d["id"] = id; d["name"] = name; d["current"] = string.IsNullOrEmpty(current) ? null : current;
            d["available"] = string.IsNullOrEmpty(available) ? null : available; d["restart"] = restart; d["security"] = security;
            return d;
        }
    }

    // One tool that has updates: how to list them, and the script that installs some (or all).
    public sealed class UpdateSource
    {
        public readonly string Id, Name;
        public readonly bool NeedsRoot;
        public readonly Func<UpdateListing> List;
        public readonly Func<string[], string> Script;
        public string Skipped;  // why it isn't asked

        public UpdateSource(string id, string name, bool needsRoot, Func<UpdateListing> list, Func<string[], string> script)
        {
            Id = id; Name = name; NeedsRoot = needsRoot; List = list; Script = script;
        }
    }

    // Runs a script in a Windows PowerShell of its own, without a window.
    public static class UpdateRunner
    {
        const int PollMs = 200, MaxArguments = 32000;

        public static string PowerShell { get { return Tool.System32(@"WindowsPowerShell\v1.0\powershell.exe"); } }

        public static string Arguments(string script)
        {
            return "-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -EncodedCommand " + Convert.ToBase64String(Encoding.Unicode.GetBytes(script));
        }

        // Text as a PowerShell literal. PowerShell ends one at a curly quote too, so each kind is doubled.
        public static string Literal(string text) { return "'" + Regex.Replace(text, "['\u2018-\u201B]", "$0$0") + "'"; }

        public static string List(string[] items)
        {
            string[] quoted = new string[items.Length];
            for (int i = 0; i < items.Length; i++) quoted[i] = Literal(items[i]);
            return "@(" + string.Join(",", quoted) + ")";
        }

        // The JSON object the script prints. ApiException when there is none.
        public static IDictionary<string, object> Ask(string script, int timeoutMs)
        {
            string text = "$ProgressPreference='SilentlyContinue'\n$ErrorActionPreference='Stop'\n[Console]::OutputEncoding=New-Object Text.UTF8Encoding($false)\n"
                + "try {\n" + script + "\n} catch { @{ error = $_.Exception.GetBaseException().Message } | ConvertTo-Json -Compress }";
            ToolResult result;
            try { result = Tool.Run(PowerShell, Arguments(text), timeoutMs, Encoding.UTF8); }
            catch (Win32Exception e) { throw new ApiException(502, "failed", "Windows PowerShell couldn't be started: " + e.Message.Trim()); }
            if (result.TimedOut) throw new ApiException(502, "failed", "It didn't answer within " + timeoutMs / 1000 + " seconds.");
            IDictionary<string, object> answer = null;
            foreach (string line in result.Output.Split('\n'))
            {
                if (!line.StartsWith("{", StringComparison.Ordinal)) continue;
                try { answer = Json.Parse(line) as IDictionary<string, object>; } catch (Exception) { }
            }
            object error = null;
            if (answer != null) answer.TryGetValue("error", out error);
            if (answer == null || error is string)
                throw new ApiException(502, "failed", Log.Printable((error as string) ?? result.FirstLine() ?? "It gave no answer.", 300).Trim());
            return answer;
        }

        // Runs an install to its end and gives its output as it comes; the exit code is the answer.
        // The output goes to a file that disappears with its last user, not to a pipe: should
        // SimpleAdmin end anyway, the install goes on.
        public static int Run(string script, Action<string> output)
        {
            string path = Path.Combine(Path.GetTempPath(), "simpleadmin-updates-" + Guid.NewGuid().ToString("N"));
            using (FileStream file = new FileStream(path, FileMode.CreateNew, FileAccess.Read | FileAccess.Write, FileShare.ReadWrite, 4096, FileOptions.DeleteOnClose))
            {
                string text = "$ProgressPreference='SilentlyContinue'\n$ErrorActionPreference='Stop'\n[Console]::OutputEncoding=New-Object Text.UTF8Encoding($false)\n"
                    + "$SaJobFile=New-Object IO.StreamWriter((New-Object IO.FileStream(" + Literal(path) + ",'Open','Write','ReadWrite, Delete')),(New-Object Text.UTF8Encoding($false)))\n"
                    + "$SaJobFile.AutoFlush=$true\nfunction Write-SaJobLine([string]$Text) { $SaJobFile.WriteLine($Text) }\n"
                    + "try {\n" + script + "\n} catch { Write-SaJobLine $_.Exception.GetBaseException().Message; exit 1 }";
                string arguments = Arguments(text);
                if (arguments.Length > MaxArguments) throw new InvalidOperationException("too many updates were chosen at once");
                uint pid;
                IntPtr process = Processes.Spawn(PowerShell, Tool.Quote(PowerShell) + " " + arguments, Environment.SystemDirectory, out pid);
                try
                {
                    Decoder decoder = new UTF8Encoding(false).GetDecoder();
                    byte[] bytes = new byte[65536];
                    char[] chars = new char[65536 + 4];
                    while (true)
                    {
                        bool ended = Native.WaitForSingleObject(process, PollMs) == 0;
                        int read;
                        while ((read = file.Read(bytes, 0, bytes.Length)) > 0)
                        {
                            int n = decoder.GetChars(bytes, 0, read, chars, 0);
                            if (n > 0) output(new string(chars, 0, n));
                        }
                        if (!ended) continue;
                        uint code;
                        if (!Native.GetExitCodeProcess(process, out code)) throw new Win32Exception();
                        return unchecked((int)code);
                    }
                }
                finally { Native.CloseHandle(process); }
            }
        }
    }

    // Windows Update, through its own programming interface (Microsoft.Update.Session).
    public sealed class WindowsUpdates
    {
        const int ListMs = 300000, HistoryMs = 60000;
        readonly Hashtable functions;
        readonly object asking = new object();

        public WindowsUpdates(Hashtable functions) { this.functions = functions; }

        // A function's text, then a call of it.
        string Call(string function) { return (string)functions[function] + function; }
        string Install(string[] ids) { return (string)functions["Install-SaWindowsUpdates"] + "exit (Install-SaWindowsUpdates -Ids " + UpdateRunner.List(ids) + ")"; }

        public string[] Scripts(string[] ids) { return new string[] { Call("Get-SaWindowsUpdates"), Call("Get-SaUpdateHistory"), Install(ids) }; }

        static bool On(IDictionary<string, object> d, string key) { object v; return d.TryGetValue(key, out v) && v is bool && (bool)v; }
        static string Text(IDictionary<string, object> d, string key) { object v; return d.TryGetValue(key, out v) ? v as string : null; }

        UpdateListing Listing()
        {
            IDictionary<string, object> answer = UpdateRunner.Ask(Call("Get-SaWindowsUpdates"), ListMs);
            UpdateListing listing = new UpdateListing();
            listing.Note = Text(answer, "note");
            object updates;
            if (answer.TryGetValue("updates", out updates) && updates is IList<object>)
                foreach (object item in (IList<object>)updates)
                {
                    IDictionary<string, object> u = item as IDictionary<string, object>;
                    Guid id;
                    if (u != null && Guid.TryParseExact(Text(u, "id"), "D", out id))
                        listing.Updates.Add(UpdateListing.Item(Text(u, "id"), Text(u, "name"), null, null, On(u, "restart"), On(u, "security")));
                }
            return listing;
        }

        // {entries: [{time, name, action, result, code}]}, the newest 100
        public IDictionary<string, object> History()
        {
            lock (asking) { return UpdateRunner.Ask(Call("Get-SaUpdateHistory"), HistoryMs); }
        }

        public UpdateSource Source() { return new UpdateSource("windowsupdate", "Windows Update", true, Listing, Install); }

        // Installed updates wait for a restart.
        public static bool RestartNeeded()
        {
            try
            {
                using (RegistryKey machine = RegistryKey.OpenBaseKey(RegistryHive.LocalMachine, Environment.Is64BitOperatingSystem ? RegistryView.Registry64 : RegistryView.Default))
                    foreach (string name in new string[] { @"WindowsUpdate\Auto Update\RebootRequired", @"Component Based Servicing\RebootPending" })
                        using (RegistryKey key = machine.OpenSubKey(@"SOFTWARE\Microsoft\Windows\CurrentVersion\" + name))
                            if (key != null) return true;
            }
            catch (System.Security.SecurityException) { }
            catch (UnauthorizedAccessException) { }
            catch (IOException) { }
            return false;
        }
    }

    // winget: the apps installed from its catalogue.
    public sealed class Winget
    {
        const int ListMs = 300000;
        const string Package = "Microsoft.DesktopAppInstaller";
        readonly Hashtable functions;

        public Winget(Hashtable functions) { this.functions = functions; }

        // The account's own winget. As administrator only the one in Windows' protected folder:
        // the account's own link can be replaced by any program it runs. Null when there is none.
        // The real Program Files: a 32-bit PowerShell is told of the one for 32-bit programs.
        public static string ProgramFolder()
        {
            Microsoft.Win32.RegistryView view = Environment.Is64BitOperatingSystem ? Microsoft.Win32.RegistryView.Registry64 : Microsoft.Win32.RegistryView.Default;
            using (Microsoft.Win32.RegistryKey machine = Microsoft.Win32.RegistryKey.OpenBaseKey(Microsoft.Win32.RegistryHive.LocalMachine, view))
            using (Microsoft.Win32.RegistryKey key = machine.OpenSubKey(@"SOFTWARE\Microsoft\Windows\CurrentVersion"))
            {
                string folder = key == null ? null : key.GetValue("ProgramFilesDir") as string;
                return string.IsNullOrEmpty(folder) ? Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles) : folder;
            }
        }

        static string Find(bool elevated)
        {
            if (!elevated)
            {
                string own = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Microsoft\WindowsApps\winget.exe");
                return File.Exists(own) ? own : null;
            }
            string best = null;
            Version newest = null;
            try
            {
                string apps = Path.Combine(ProgramFolder(), "WindowsApps");
                foreach (string folder in Directory.GetDirectories(apps, Package + "_*__8wekyb3d8bbwe"))
                {
                    Version version;
                    string[] parts = Path.GetFileName(folder).Split('_');
                    string program = Path.Combine(folder, "winget.exe");
                    if (parts.Length < 3 || !Version.TryParse(parts[1], out version) || !File.Exists(program)) continue;
                    if (newest == null || version > newest) { newest = version; best = program; }
                }
            }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
            return best;
        }

        // How many columns of a console a character takes.
        static int Width(char c)
        {
            return c >= 0x1100 && (c <= 0x115f || (c >= 0x2e80 && c <= 0xa4cf) || (c >= 0xac00 && c <= 0xd7a3) || (c >= 0xf900 && c <= 0xfaff)
                || (c >= 0xfe30 && c <= 0xfe6f) || (c >= 0xff00 && c <= 0xff60) || (c >= 0xffe0 && c <= 0xffe6)) ? 2 : 1;
        }

        static string Column(string line, int from, int to)
        {
            StringBuilder text = new StringBuilder();
            int at = 0;
            foreach (char c in line)
            {
                if (at >= from && at < to) text.Append(c);
                at += Width(c);
            }
            return text.ToString().Trim();
        }

        // Its table: a header, a line of dashes and a row an app, in columns that start where the
        // header's words do (the words are in Windows' language). A second table lists what is only
        // updated by name; it isn't read.
        public static List<OrderedDictionary> Parse(string text)
        {
            List<OrderedDictionary> found = new List<OrderedDictionary>();
            string[] lines = text.Replace("\r\n", "\n").Split('\n');
            for (int i = 1; i < lines.Length; i++)
            {
                if (!Regex.IsMatch(lines[i], @"\A-{20,}\s*\z")) continue;
                string header = lines[i - 1].Substring(lines[i - 1].LastIndexOf('\r') + 1);  // after what a progress line left
                List<int> starts = new List<int>();
                int at = 0;
                bool gap = true;
                foreach (char c in header)
                {
                    if (c != ' ' && gap) starts.Add(at);
                    gap = c == ' ';
                    at += Width(c);
                }
                if (starts.Count < 4) return found;
                starts.Add(starts.Count > 4 ? starts[4] : int.MaxValue);
                for (i++; i < lines.Length; i++)
                {
                    string id = Column(lines[i], starts[1], starts[2]), name = Column(lines[i], 0, starts[1]);
                    string current = Column(lines[i], starts[2], starts[3]), available = Column(lines[i], starts[3], starts[4]);
                    if (available.Length == 0) return found;  // the line that counts them
                    // Only plain ids: one that was cut short can't be asked for either.
                    if (!Regex.IsMatch(id, @"\A[A-Za-z0-9][A-Za-z0-9._+-]*\z")) continue;
                    found.Add(UpdateListing.Item(id, name, current, available, false, false));
                }
            }
            return found;
        }

        UpdateListing Listing(string program)
        {
            ToolResult result;
            try { result = Tool.Run(program, "upgrade --source winget --disable-interactivity", ListMs, Encoding.UTF8); }
            catch (Win32Exception e) { throw new ApiException(502, "failed", "winget couldn't be started: " + e.Message.Trim()); }
            if (result.TimedOut) throw new ApiException(502, "failed", "winget didn't answer within " + ListMs / 1000 + " seconds.");
            UpdateListing listing = new UpdateListing();
            listing.Updates.AddRange(Parse(result.Output));
            // nothing installed from it, or nothing to update: it says so with a code of its own
            uint code = unchecked((uint)result.ExitCode);
            if (listing.Updates.Count == 0 && code != 0 && code != 0x8A150014 && code != 0x8A15002B)
                listing.Error = Log.Printable(result.FirstLine() ?? "winget failed (code 0x" + code.ToString("X8", CultureInfo.InvariantCulture) + ").", 300);
            return listing;
        }

        // Null when this computer has no winget.
        public UpdateSource Source()
        {
            bool elevated = Rights.Elevated();
            string program = Find(elevated);
            if (program == null && (!elevated || Find(false) == null)) return null;
            UpdateSource source = new UpdateSource("winget", "Apps (winget)", false, delegate { return Listing(program); }, delegate (string[] ids)
            {
                return (string)functions["Install-SaWingetApps"] + "exit (Install-SaWingetApps -Winget " + UpdateRunner.Literal(program) + " -Ids " + UpdateRunner.List(ids) + ")";
            });
            if (program == null) source.Skipped = "winget wasn't found in Windows' protected folder, and as administrator SimpleAdmin runs no other copy.";
            return source;
        }
    }

    public sealed partial class Updates
    {
        const int KeepLines = 5000, LineMax = 2000;
        const double IdleHoldSeconds = 4 * 3600;  // an install holds off the idle timeout this long at most

        readonly Func<bool> elevated, restartNeeded;
        readonly Func<List<UpdateSource>> sources;
        readonly Func<string, Action<string>, int> run;
        readonly Func<string> powerPending;
        readonly Action<Action> background;
        readonly Action<string> say;
        readonly Func<double> clock;
        readonly object gate = new object();
        bool checking, claimed;
        double? checkedAt;
        List<OrderedDictionary> results, partial = new List<OrderedDictionary>();  // the last whole check's, and those of the one under way
        Dictionary<string, UpdateSource> known = new Dictionary<string, UpdateSource>();
        OrderedDictionary job;
        int jobs;
        long seq, jobFirst = 1;
        readonly LinkedList<KeyValuePair<long, string>> lines = new LinkedList<KeyValuePair<long, string>>();
        string pending = "";

        // Everything can be replaced in tests.
        public Updates(Func<bool> elevated, Func<List<UpdateSource>> sources, Func<string, Action<string>, int> run, Func<string> powerPending,
            Func<bool> restartNeeded, Action<Action> background, Action<string> say, Func<double> clock)
        {
            this.elevated = elevated; this.sources = sources; this.run = run; this.powerPending = powerPending;
            this.restartNeeded = restartNeeded; this.background = background ?? OnAThread; this.say = say; this.clock = clock;
        }

        static void OnAThread(Action go)
        {
            Thread t = new Thread(delegate () { go(); });
            t.IsBackground = true;
            t.Name = "SimpleAdmin updates";
            t.Start();
        }

        static OrderedDictionary Copy(OrderedDictionary from)
        {
            if (from == null) return null;
            OrderedDictionary to = new OrderedDictionary();
            foreach (DictionaryEntry e in from) to.Add(e.Key, e.Value);
            return to;
        }

        // The last result (checked_at null: never checked).
        public OrderedDictionary State()
        {
            OrderedDictionary d = new OrderedDictionary();
            bool restart = restartNeeded();
            lock (gate)
            {
                d["checking"] = checking; d["checked_at"] = checkedAt; d["elevated"] = elevated();
                d["sources"] = (results ?? partial).ToArray(); d["restart_needed"] = restart; d["job"] = Copy(job);
            }
            return d;
        }

        bool Running() { return claimed || (job != null && (string)job["state"] == "running"); }

        // Starts a check unless one runs, or an install (a check follows it).
        public OrderedDictionary Check()
        {
            bool start;
            lock (gate)
            {
                start = !checking && !Running();
                if (start) { checking = true; partial = new List<OrderedDictionary>(); }
            }
            if (start) StartCheck();
            return State();
        }

        void StartCheck()
        {
            try { background(DoCheck); }
            catch (Exception) { lock (gate) { checking = false; } throw; }
        }

        void DoCheck()
        {
            List<OrderedDictionary> all = new List<OrderedDictionary>();
            Dictionary<string, UpdateSource> found = new Dictionary<string, UpdateSource>();
            try
            {
                foreach (UpdateSource s in sources())
                {
                    UpdateListing listing = new UpdateListing();
                    if (s.Skipped != null) listing.Note = s.Skipped;
                    else
                    {
                        found[s.Id] = s;
                        try { listing = s.List(); }
                        catch (Exception e) { listing.Error = Log.Printable(e.GetBaseException().Message, 300); }
                    }
                    OrderedDictionary d = new OrderedDictionary();
                    d["id"] = s.Id; d["name"] = s.Name; d["note"] = listing.Note; d["error"] = listing.Error; d["skipped"] = s.Skipped != null;
                    d["can_select"] = true; d["needs_root"] = s.NeedsRoot; d["updates"] = listing.Updates.ToArray();
                    all.Add(d);
                    lock (gate) { partial = new List<OrderedDictionary>(all); }
                }
            }
            finally
            {
                lock (gate) { results = all; known = found; checkedAt = clock(); checking = false; }
            }
        }

        // True while an install runs, for 4 hours at most: one that hangs mustn't keep SimpleAdmin
        // on the network for ever.
        public bool HoldsIdle()
        {
            lock (gate) { return claimed || (Running() && clock() - (double)job["started"] < IdleHoldSeconds); }
        }

        // Why restarting or stopping must wait, or null.
        public string BusyReason()
        {
            lock (gate)
            {
                if (claimed) return "Updates are being installed.";
                return Running() ? "Updates from " + job["name"] + " are being installed." : null;
            }
        }

        static ApiException Refuse(int status, string code, string message) { return new ApiException(status, code, message); }

        // Starts installing ids (all when empty) of one source from the last check.
        public OrderedDictionary Install(string id, string[] asked, string who)
        {
            List<string> ids = new List<string>();
            foreach (string one in asked) if (!ids.Contains(one)) ids.Add(one);
            UpdateSource source;
            lock (gate)
            {
                if (Running()) throw Refuse(409, "busy", "Updates are being installed already: wait for them to finish.");
                if (checking) throw Refuse(409, "busy", "A check for updates is running: try again when it's done.");
                if (results == null) throw Refuse(409, "not_checked", "Check for updates first.");
                OrderedDictionary result = results.Find(delegate (OrderedDictionary r) { return (string)r["id"] == id; });
                if (result == null || result["error"] != null || !known.TryGetValue(id, out source)) throw Refuse(400, "unknown_source", "There is no such update tool to install from.");
                if (source.NeedsRoot && !elevated()) throw Refuse(403, "not_elevated", "Installing updates needs administrator rights: run SimpleAdmin as administrator.");
                HashSet<string> listed = new HashSet<string>(StringComparer.Ordinal);
                foreach (OrderedDictionary u in (OrderedDictionary[])result["updates"]) listed.Add((string)u["id"]);
                foreach (string one in ids) if (!listed.Contains(one)) throw Refuse(400, "unknown_update", "An update asked for isn't in the last check: check again.");
                claimed = true;
            }
            // Claimed first, then Power asked (it does the same the other way round): of an install
            // and a restart asked for at once, at least one sees the other.
            string going = "unknown";
            OrderedDictionary started = null;
            try { going = powerPending(); }
            finally
            {
                lock (gate)
                {
                    claimed = false;
                    if (string.IsNullOrEmpty(going))
                    {
                        job = new OrderedDictionary();
                        job["id"] = ++jobs; job["source"] = id; job["name"] = source.Name; job["ids"] = ids.ToArray(); job["state"] = "running";
                        job["started"] = clock(); job["ended"] = null; job["code"] = null;
                        lines.Clear();
                        pending = "";
                        jobFirst = seq + 1;
                        started = Copy(job);
                    }
                }
            }
            if (started == null) throw Refuse(409, "busy", "This computer is going to " + (going == "restart" ? "restart" : "shut down") + ": install the updates after it.");
            say("Installing updates from " + source.Name + ": " + (ids.Count > 0 ? Log.Printable(string.Join(", ", ids.ToArray()), 500) : "all") + " (from " + who + ")");
            try { background(delegate () { DoInstall(source, ids.ToArray()); }); }
            catch (Exception) { Finish(null, "The install couldn't be started.", false); throw; }
            return started;
        }

        void DoInstall(UpdateSource source, string[] ids)
        {
            int? code = null;
            string why = null;
            try { code = run(source.Script(ids), Take); }
            catch (Exception e) { why = "The install couldn't be run: " + Log.Printable(e.GetBaseException().Message, 300).Trim(); }
            Finish(code, why, true);
        }

        // A piece of the output, cut into lines. One that ends in a carriage return waits for the
        // next: a line feed may follow.
        void Take(string text)
        {
            lock (gate)
            {
                pending += text;
                int from = 0, i = 0;
                for (; i < pending.Length; i++)
                {
                    if (pending[i] != '\r' && pending[i] != '\n') continue;
                    if (pending[i] == '\r' && i == pending.Length - 1) break;
                    Add(pending.Substring(from, i - from));
                    if (pending[i] == '\r' && pending[i + 1] == '\n') i++;
                    from = i + 1;
                }
                pending = pending.Substring(from);
                if (pending.Length > LineMax) { Add(pending); pending = ""; }
            }
        }

        static readonly Regex Escapes = new Regex("\u001b(\\[[0-9;?]*[ -/]*[@-~]|\\][^\u0007]*(\u0007|\u001b\\\\)|[@-Z\\\\-_])");

        void Add(string line)
        {
            StringBuilder clean = new StringBuilder();
            foreach (char c in Escapes.Replace(line, "")) if (c == '\t' || !char.IsControl(c)) clean.Append(c);
            for (int i = 0; i < clean.Length; i += LineMax)
            {
                lines.AddLast(new KeyValuePair<long, string>(++seq, clean.ToString(i, Math.Min(LineMax, clean.Length - i))));
                if (lines.Count > KeepLines) lines.RemoveFirst();
            }
        }

        // A check is marked as running in the same step, so a page never sees the job done and no
        // check; it is started after.
        void Finish(int? code, string why, bool thenCheck)
        {
            string name;
            lock (gate)
            {
                Take("\n");
                if (why != null) Add(why);
                name = (string)job["name"];
                job["code"] = code; job["state"] = code == 0 ? "done" : "failed"; job["ended"] = clock();
                thenCheck = thenCheck && !checking;
                if (thenCheck) { checking = true; partial = new List<OrderedDictionary>(); }
            }
            if (code == 0) say("Updates from " + name + " installed.");
            else say("Error: installing updates from " + name + " failed (" + (code != null ? "exit code " + code : why) + ").");
            if (thenCheck) { try { StartCheck(); } catch (Exception) { } }
        }

        // The job and its output lines after line since; dropped: those no longer kept.
        public OrderedDictionary JobSince(long since)
        {
            lock (gate)
            {
                List<OrderedDictionary> newer = new List<OrderedDictionary>();
                foreach (KeyValuePair<long, string> line in lines)
                {
                    if (line.Key <= since) continue;
                    OrderedDictionary l = new OrderedDictionary();
                    l["seq"] = line.Key; l["text"] = line.Value;
                    newer.Add(l);
                }
                long first = newer.Count > 0 ? (long)newer[0]["seq"] : seq + 1;
                OrderedDictionary d = new OrderedDictionary();
                d["job"] = Copy(job); d["lines"] = newer.ToArray(); d["next"] = seq;
                d["dropped"] = Math.Max(0, first - Math.Max(since, jobFirst - 1) - 1);
                return d;
            }
        }
    }

    public sealed partial class Server
    {
        Updates updates;
        WindowsUpdates windowsUpdates;

        void SetUpUpdates()
        {
            Hashtable scripts = o.UpdateScripts ?? new Hashtable();
            windowsUpdates = new WindowsUpdates(scripts);
            Winget winget = new Winget(scripts);
            updates = new Updates(Rights.Elevated, delegate ()
            {
                List<UpdateSource> all = new List<UpdateSource>();
                all.Add(windowsUpdates.Source());
                UpdateSource apps = winget.Source();
                if (apps != null) all.Add(apps);
                return all;
            }, UpdateRunner.Run, delegate () { return power.Pending(); }, WindowsUpdates.RestartNeeded, null, Log.Say, LogPages.Now);
        }

        void ApiUpdates(Connection c, Request r)
        {
            switch (r.Path)
            {
                case "/api/updates": SendJson(c, r, 200, updates.State(), null); return;
                case "/api/updates/check": SendJson(c, r, 202, updates.Check(), null); return;
                case "/api/updates/history": SendJson(c, r, 200, windowsUpdates.History(), null); return;
                case "/api/updates/apps": SendJson(c, r, 200, RunAction("apps", "{}"), null); return;
                case "/api/updates/job":
                    string since = Asked(Query(r), "since");
                    if (since.Length == 0) since = "0";
                    if (!Regex.IsMatch(since, @"\A[0-9]{1,12}\z")) throw new BadRequestException(400, "bad_request", "since is the number of the last line seen.");
                    SendJson(c, r, 200, updates.JobSince(long.Parse(since, CultureInfo.InvariantCulture)), null);
                    return;
            }
            IDictionary<string, object> body = ReadJson(c, r) as IDictionary<string, object>;
            string source = body == null ? null : Get(body, "source") as string;
            object asked = body == null ? null : Get(body, "ids") ?? new object[0];
            IList<object> items = asked as IList<object>;
            List<string> ids = new List<string>();
            if (items != null) foreach (object id in items) if (id is string) ids.Add((string)id);
            if (source == null || items == null || ids.Count != items.Count)
                throw new BadRequestException(400, "bad_request", "Send {\"source\": ..., \"ids\": [...]} (ids empty for all).");
            SendJson(c, r, 202, Obj("job", updates.Install(source, ids.ToArray(), r.Ip)), null);
        }
    }
}
