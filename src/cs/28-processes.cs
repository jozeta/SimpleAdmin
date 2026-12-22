// Processes section: the process list, ports, one process's details, ending a process and starting
// a command (docs/api.md, "Processes"), as src/py/54-processes.py. Everything is read from Windows
// itself, and a command is started as a program with its arguments, never through a shell.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Generic;
    using System.Collections.Specialized;
    using System.ComponentModel;
    using System.Globalization;
    using System.IO;
    using System.Net;
    using System.Runtime.InteropServices;
    using System.Security.Principal;
    using System.Text;
    using System.Threading;

    public sealed class ProcessException : Exception
    {
        public readonly int Status;
        public readonly string Code;
        public ProcessException(int status, string code, string message) : base(message) { Status = status; Code = code; }
    }

    static class Native
    {
        public const uint QueryLimited = 0x1000, QueryInformation = 0x400, VmRead = 0x10, DupHandle = 0x40;
        public const uint Terminate = 0x1, Synchronize = 0x100000;
        public const int AccessDenied = 5;

        [StructLayout(LayoutKind.Sequential)]
        public struct UnicodeString { public ushort Length, MaximumLength; public IntPtr Buffer; }

        // SYSTEM_PROCESS_INFORMATION; Windows lays the threads of the process after it.
        [StructLayout(LayoutKind.Sequential)]
        public struct ProcessInformation
        {
            public uint NextEntryOffset, NumberOfThreads;
            public long WorkingSetPrivateSize;
            public uint HardFaultCount, ThreadsHighWatermark;
            public ulong CycleTime;
            public long CreateTime, UserTime, KernelTime;
            public UnicodeString ImageName;
            public int BasePriority;
            public IntPtr ProcessId, ParentId;
            public uint HandleCount, SessionId;
            public IntPtr UniqueProcessKey, PeakVirtualSize, VirtualSize;
            public uint PageFaultCount;
            public UIntPtr PeakWorkingSetSize, WorkingSetSize;
        }

        [StructLayout(LayoutKind.Sequential)]
        public struct MemoryStatus
        {
            public uint Length, Load;
            public ulong TotalPhys, AvailPhys, TotalPageFile, AvailPageFile, TotalVirtual, AvailVirtual, AvailExtended;
        }

        [StructLayout(LayoutKind.Sequential)]
        public struct SecurityAttributes { public int Length; public IntPtr Descriptor; public int Inherit; }

        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        public struct StartupInfoEx
        {
            public int Size;
            public IntPtr Reserved, Desktop, Title;
            public int X, Y, XSize, YSize, XChars, YChars, Fill, Flags;
            public short ShowWindow, Reserved2Size;
            public IntPtr Reserved2, StdInput, StdOutput, StdError;
            public IntPtr AttributeList;
        }

        [StructLayout(LayoutKind.Sequential)]
        public struct NewProcess { public IntPtr Process, Thread; public int ProcessId, ThreadId; }

        public delegate bool WindowCallback(IntPtr window, IntPtr parameter);

        [DllImport("ntdll.dll")]
        public static extern int NtQuerySystemInformation(int what, IntPtr buffer, int length, out int needed);
        [DllImport("ntdll.dll")]
        public static extern int NtQueryInformationProcess(IntPtr process, int what, IntPtr buffer, int length, out int needed);
        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern IntPtr OpenProcess(uint access, bool inherit, uint pid);
        [DllImport("kernel32.dll")]
        public static extern bool CloseHandle(IntPtr handle);
        [DllImport("kernel32.dll")]
        public static extern IntPtr GetCurrentProcess();
        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern bool GetProcessTimes(IntPtr process, out long created, out long exited, out long kernel, out long user);
        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern bool TerminateProcess(IntPtr process, uint code);
        [DllImport("kernel32.dll")]
        public static extern uint WaitForSingleObject(IntPtr handle, uint ms);
        [DllImport("kernel32.dll")]
        public static extern bool IsProcessCritical(IntPtr process, out bool critical);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        public static extern bool QueryFullProcessImageNameW(IntPtr process, uint flags, StringBuilder name, ref int size);
        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern bool ReadProcessMemory(IntPtr process, IntPtr address, byte[] buffer, IntPtr size, out IntPtr read);
        [DllImport("kernel32.dll")]
        public static extern bool GlobalMemoryStatusEx(ref MemoryStatus status);
        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern bool DuplicateHandle(IntPtr from, IntPtr handle, IntPtr to, out IntPtr copy, uint access, bool inherit, uint options);
        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern bool GetExitCodeProcess(IntPtr process, out uint code);
        [DllImport("kernel32.dll")]
        public static extern uint GetFileType(IntPtr handle);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        public static extern int GetFinalPathNameByHandleW(IntPtr file, StringBuilder path, int size, uint flags);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        public static extern IntPtr CreateFileW(string name, uint access, uint share, ref SecurityAttributes security, uint creation, uint flags, IntPtr template);
        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern bool InitializeProcThreadAttributeList(IntPtr list, int count, int flags, ref IntPtr size);
        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern bool UpdateProcThreadAttribute(IntPtr list, uint flags, IntPtr attribute, IntPtr value, IntPtr size, IntPtr previous, IntPtr returned);
        [DllImport("kernel32.dll")]
        public static extern void DeleteProcThreadAttributeList(IntPtr list);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        public static extern bool CreateProcessW(string program, StringBuilder command, IntPtr processSecurity, IntPtr threadSecurity,
            bool inherit, uint flags, IntPtr environment, string folder, ref StartupInfoEx startup, out NewProcess created);
        [DllImport("advapi32.dll", SetLastError = true)]
        public static extern bool OpenProcessToken(IntPtr process, uint access, out IntPtr token);
        [DllImport("advapi32.dll", SetLastError = true)]
        public static extern bool GetTokenInformation(IntPtr token, int what, IntPtr buffer, int length, out int needed);
        [DllImport("iphlpapi.dll")]
        public static extern int GetExtendedTcpTable(IntPtr table, ref int size, bool order, int family, int what, int reserved);
        [DllImport("iphlpapi.dll")]
        public static extern int GetExtendedUdpTable(IntPtr table, ref int size, bool order, int family, int what, int reserved);
        [DllImport("user32.dll")]
        public static extern bool EnumWindows(WindowCallback callback, IntPtr parameter);
        [DllImport("user32.dll")]
        public static extern uint GetWindowThreadProcessId(IntPtr window, out uint pid);
        [DllImport("user32.dll")]
        public static extern bool IsWindowVisible(IntPtr window);
        [DllImport("user32.dll")]
        public static extern IntPtr GetWindow(IntPtr window, uint what);
        [DllImport("user32.dll", CharSet = CharSet.Unicode)]
        public static extern int GetClassNameW(IntPtr window, StringBuilder name, int size);
        [DllImport("user32.dll", SetLastError = true)]
        public static extern bool PostMessageW(IntPtr window, uint message, IntPtr w, IntPtr l);
    }

    public sealed class Processes
    {
        public const int MaxCommand = 4096;         // characters in a command line for "Start a command"
        const int FirstSampleMs = 250;              // CPU on the first listing is measured over this long
        const int ListCommandMax = 4096;            // bytes of a command line in the listing
        const int InfoCommandMax = 256 * 1024;      // and in a process's details
        const string CutMark = " \u2026";
        const uint IdlePid = 0, SystemPid = 4;
        // Without these Windows stops or signs everyone out. Most are marked critical, but without
        // administrator rights the mark can't be read, so they also go by name and account.
        static readonly string[] SystemNames = {
            "System", "Registry", "Secure System", "Memory Compression", "smss.exe", "csrss.exe", "wininit.exe",
            "winlogon.exe", "services.exe", "lsass.exe", "lsaiso.exe",
        };

        // One process in Windows' own list.
        sealed class Entry
        {
            public uint Pid, Parent, Threads;
            public string Name;
            public long Created, Cpu, Memory;
        }

        // What stays the same while a process runs, remembered between refreshes.
        sealed class Facts { public long Created; public string User, Path, Command; }

        readonly object gate = new object();
        readonly bool elevated;
        readonly string me;
        readonly SecurityIdentifier system = new SecurityIdentifier(WellKnownSidType.LocalSystemSid, null);
        readonly string home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        readonly Dictionary<string, string> users = new Dictionary<string, string>(StringComparer.Ordinal);
        Dictionary<uint, Facts> known = new Dictionary<uint, Facts>();
        Dictionary<uint, Entry> before;             // the last listing, for the CPU figures
        double beforeAt;

        public Processes()
        {
            using (WindowsIdentity identity = WindowsIdentity.GetCurrent())
            {
                me = UserName(identity.User);
                elevated = new WindowsPrincipal(identity).IsInRole(WindowsBuiltInRole.Administrator);
            }
        }

        static OrderedDictionary Obj(params object[] pairs)
        {
            OrderedDictionary d = new OrderedDictionary();
            for (int i = 0; i < pairs.Length; i += 2) d[(string)pairs[i]] = pairs[i + 1];
            return d;
        }

        // ---- reading

        static Dictionary<uint, Entry> Snapshot()
        {
            int size = 1 << 20;
            while (true)
            {
                IntPtr buffer = Marshal.AllocHGlobal(size);
                try
                {
                    int needed;
                    int status = Native.NtQuerySystemInformation(5, buffer, size, out needed);
                    if (status == unchecked((int)0xC0000004)) { size = Math.Max(size * 2, needed + 65536); continue; }
                    if (status != 0) throw new ProcessException(502, "failed", "Windows didn't give the process list (0x" + status.ToString("X8") + ").");
                    Dictionary<uint, Entry> found = new Dictionary<uint, Entry>();
                    IntPtr at = buffer;
                    while (true)
                    {
                        Native.ProcessInformation p = (Native.ProcessInformation)Marshal.PtrToStructure(at, typeof(Native.ProcessInformation));
                        Entry e = new Entry();
                        e.Pid = (uint)p.ProcessId.ToInt64();
                        e.Parent = (uint)p.ParentId.ToInt64();
                        e.Threads = p.NumberOfThreads;
                        e.Created = p.CreateTime;
                        e.Cpu = p.UserTime + p.KernelTime;
                        e.Memory = (long)p.WorkingSetSize.ToUInt64();
                        if (p.ImageName.Buffer != IntPtr.Zero) e.Name = Marshal.PtrToStringUni(p.ImageName.Buffer, p.ImageName.Length / 2);
                        else e.Name = e.Pid == SystemPid ? "System" : "Process " + e.Pid;
                        if (e.Pid != IdlePid) found[e.Pid] = e;  // the idle one is what no process uses
                        if (p.NextEntryOffset == 0) break;
                        at = new IntPtr(at.ToInt64() + p.NextEntryOffset);
                    }
                    // Windows keeps the number of a parent that has ended, and may have given it to
                    // another process since: a parent younger than its child isn't its parent.
                    foreach (Entry e in found.Values)
                    {
                        Entry parent;
                        if (!found.TryGetValue(e.Parent, out parent) || parent.Created > e.Created || parent == e) e.Parent = 0;
                    }
                    return found;
                }
                finally { Marshal.FreeHGlobal(buffer); }
            }
        }

        static string Token(Entry e) { return e.Created.ToString(CultureInfo.InvariantCulture); }

        // An account as shown: with its domain only when it isn't of this computer or Windows itself.
        string UserName(SecurityIdentifier sid)
        {
            string name;
            lock (users) { if (users.TryGetValue(sid.Value, out name)) return name; }
            try
            {
                name = ((NTAccount)sid.Translate(typeof(NTAccount))).Value;
                int slash = name.IndexOf('\\');
                bool account = sid.AccountDomainSid != null;
                if (slash > 0 && (!account || string.Equals(name.Substring(0, slash), Environment.MachineName, StringComparison.OrdinalIgnoreCase)))
                    name = name.Substring(slash + 1);
            }
            catch (Exception) { name = sid.Value; }
            lock (users) { users[sid.Value] = name; }
            return name;
        }

        string UserOf(IntPtr process)
        {
            IntPtr token;
            if (!Native.OpenProcessToken(process, 0x8, out token)) return null;
            IntPtr buffer = Marshal.AllocHGlobal(256);
            try
            {
                int needed;
                if (!Native.GetTokenInformation(token, 1, buffer, 256, out needed)) return null;
                return UserName(new SecurityIdentifier(Marshal.ReadIntPtr(buffer)));
            }
            finally { Marshal.FreeHGlobal(buffer); Native.CloseHandle(token); }
        }

        static string PathOf(IntPtr process)
        {
            StringBuilder path = new StringBuilder(32768);
            int size = path.Capacity;
            return Native.QueryFullProcessImageNameW(process, 0, path, ref size) ? path.ToString() : null;
        }

        static string CommandOf(IntPtr process)
        {
            int size = 1024;
            for (int attempt = 0; attempt < 3; attempt++)
            {
                IntPtr buffer = Marshal.AllocHGlobal(size);
                try
                {
                    int needed;
                    int status = Native.NtQueryInformationProcess(process, 60, buffer, size, out needed);
                    if (status == 0)
                    {
                        Native.UnicodeString s = (Native.UnicodeString)Marshal.PtrToStructure(buffer, typeof(Native.UnicodeString));
                        return s.Length == 0 || s.Buffer == IntPtr.Zero ? null : Marshal.PtrToStringUni(s.Buffer, s.Length / 2);
                    }
                    if (needed <= size) return null;
                    size = needed;
                }
                finally { Marshal.FreeHGlobal(buffer); }
            }
            return null;
        }

        // A command line with at most this many bytes of UTF-8; a longer one ends in the mark.
        public static string Cut(string text, int max)
        {
            if (text.Length <= max / 3) return text;
            byte[] bytes = Encoding.UTF8.GetBytes(text);
            if (bytes.Length <= max) return text;
            while (max > 0 && (bytes[max] & 0xC0) == 0x80) max--;  // not in the middle of a character
            return Encoding.UTF8.GetString(bytes, 0, max) + CutMark;
        }

        Facts FactsOf(Entry e, int commandMax)
        {
            Facts f = new Facts();
            f.Created = e.Created;
            IntPtr process = Native.OpenProcess(Native.QueryLimited, false, e.Pid);
            if (process != IntPtr.Zero)
            {
                try
                {
                    long created, exited, kernel, user;
                    // the number may have gone to another process since the list was read
                    if (Native.GetProcessTimes(process, out created, out exited, out kernel, out user) && created == e.Created)
                    {
                        f.User = UserOf(process);
                        f.Path = PathOf(process);
                        f.Command = CommandOf(process);
                    }
                }
                finally { Native.CloseHandle(process); }
            }
            if (e.Pid == SystemPid) f.User = UserName(system);
            f.Command = f.Command == null ? "[" + e.Name + "]" : Cut(f.Command, commandMax);
            return f;
        }

        // Where Files finds a full path, or null: set when Files is on.
        public Func<string, string> FilesPath;
        string InFiles(string path) { return FilesPath == null ? null : FilesPath(path); }

        // ---- listing

        public OrderedDictionary Listing()
        {
            List<OrderedDictionary> rows = new List<OrderedDictionary>();
            lock (gate)
            {
                if (before == null)
                {
                    before = Snapshot();
                    beforeAt = Clock.Monotonic();
                    Thread.Sleep(FirstSampleMs);
                }
                Dictionary<uint, Entry> now = Snapshot();
                double at = Clock.Monotonic();
                double span = Math.Max(at - beforeAt, 1e-3) * 1e7;  // in Windows' 100 ns units
                Dictionary<uint, Facts> facts = new Dictionary<uint, Facts>();
                foreach (Entry e in now.Values)
                {
                    Facts f;
                    if (!known.TryGetValue(e.Pid, out f) || f.Created != e.Created) f = FactsOf(e, ListCommandMax);
                    if (f.User != null && f.Path != null) facts[e.Pid] = f;  // else asked again: it may just be starting
                    Entry old;
                    long used = before.TryGetValue(e.Pid, out old) && old.Created == e.Created ? e.Cpu - old.Cpu : 0;
                    rows.Add(Obj("pid", (long)e.Pid, "ppid", (long)e.Parent, "name", e.Name, "user", f.User,
                        "cpu_pct", Math.Round(Math.Max(used, 0) * 100.0 / span, 1), "mem", e.Memory, "command", f.Command,
                        "start", Token(e), "path", f.Path, "files_path", InFiles(f.Path)));
                }
                known = facts;
                before = now;
                beforeAt = at;
            }
            Native.MemoryStatus memory = new Native.MemoryStatus();
            memory.Length = (uint)Marshal.SizeOf(typeof(Native.MemoryStatus));
            long total = Native.GlobalMemoryStatusEx(ref memory) ? (long)memory.TotalPhys : 0;
            return Obj("me", me, "elevated", elevated, "total_mem", total, "processes", rows);
        }

        // ---- ports and connections

        static readonly string[] TcpStates = {
            null, "close", "listen", "syn_sent", "syn_recv", "established", "fin_wait1", "fin_wait2", "close_wait", "closing",
            "last_ack", "time_wait", "close",
        };

        delegate int TableReader(IntPtr table, ref int size);

        static byte[] Table(TableReader read)
        {
            int size = 65536;
            for (int attempt = 0; attempt < 8; attempt++)
            {
                IntPtr buffer = Marshal.AllocHGlobal(size);
                try
                {
                    int got = size;
                    int error = read(buffer, ref got);
                    if (error == 122) { size = got + 16384; continue; }  // it grew
                    if (error != 0) return new byte[4];  // no IPv6, say
                    byte[] data = new byte[size];
                    Marshal.Copy(buffer, data, 0, size);
                    return data;
                }
                finally { Marshal.FreeHGlobal(buffer); }
            }
            throw new ProcessException(502, "failed", "Windows didn't give the list of ports.");
        }

        static string Address(byte[] data, int at, int length)
        {
            byte[] a = new byte[length];
            Array.Copy(data, at, a, 0, length);
            return new IPAddress(a).ToString();
        }

        static int Port(byte[] data, int at) { return data[at] << 8 | data[at + 1]; }

        static int Int(byte[] data, int at) { return BitConverter.ToInt32(data, at); }

        sealed class Socket
        {
            public string Proto, Local, Remote, State;
            public int Family, LocalPort, RemotePort;
            public uint Pid;
        }

        static void ReadTcp(List<Socket> found, bool v6)
        {
            byte[] d = Table(delegate(IntPtr t, ref int size) { return Native.GetExtendedTcpTable(t, ref size, false, v6 ? 23 : 2, 5, 0); });
            int row = v6 ? 56 : 24;
            for (int i = 0, at = 4; i < Int(d, 0); i++, at += row)
            {
                Socket s = new Socket();
                s.Proto = "tcp";
                s.Family = v6 ? 6 : 4;
                int state = Int(d, v6 ? at + 48 : at);
                s.State = state > 0 && state < TcpStates.Length ? TcpStates[state] : "close";
                s.Local = v6 ? Address(d, at, 16) : Address(d, at + 4, 4);
                s.LocalPort = Port(d, v6 ? at + 20 : at + 8);
                if (s.State != "listen")
                {
                    s.Remote = v6 ? Address(d, at + 24, 16) : Address(d, at + 12, 4);
                    s.RemotePort = Port(d, v6 ? at + 44 : at + 16);
                }
                s.Pid = (uint)Int(d, v6 ? at + 52 : at + 20);
                found.Add(s);
            }
        }

        static void ReadUdp(List<Socket> found, bool v6)
        {
            byte[] d = Table(delegate(IntPtr t, ref int size) { return Native.GetExtendedUdpTable(t, ref size, false, v6 ? 23 : 2, 1, 0); });
            int row = v6 ? 28 : 12;
            for (int i = 0, at = 4; i < Int(d, 0); i++, at += row)
            {
                Socket s = new Socket();
                s.Proto = "udp";
                s.Family = v6 ? 6 : 4;
                s.State = "listen";  // Windows doesn't say where a connected one goes
                s.Local = Address(d, at, v6 ? 16 : 4);
                s.LocalPort = Port(d, v6 ? at + 20 : at + 4);
                s.Pid = (uint)Int(d, v6 ? at + 24 : at + 8);
                if (s.LocalPort != 0) found.Add(s);
            }
        }

        // Every socket's process number and name can be read without administrator rights, so the
        // answer is always complete; another account's name may still be missing.
        public OrderedDictionary Ports()
        {
            List<Socket> sockets = new List<Socket>();
            foreach (bool v6 in new bool[] { false, true }) { ReadTcp(sockets, v6); ReadUdp(sockets, v6); }
            sockets.Sort(delegate(Socket a, Socket b)
            {
                int c = (a.State != "listen").CompareTo(b.State != "listen");
                if (c == 0) c = string.CompareOrdinal(a.Proto, b.Proto);
                if (c == 0) c = a.LocalPort.CompareTo(b.LocalPort);
                if (c == 0) c = a.Family.CompareTo(b.Family);
                return c != 0 ? c : a.Pid.CompareTo(b.Pid);
            });
            Dictionary<uint, Entry> now = Snapshot();
            Dictionary<uint, string> owners = new Dictionary<uint, string>();
            List<OrderedDictionary> rows = new List<OrderedDictionary>();
            foreach (Socket s in sockets)
            {
                Entry e;
                now.TryGetValue(s.Pid, out e);  // a closed connection that waits has none
                string user = null;
                if (e != null && !owners.TryGetValue(s.Pid, out user)) owners[s.Pid] = user = FactsOf(e, ListCommandMax).User;
                rows.Add(Obj("proto", s.Proto, "family", s.Family, "local", s.Local, "local_port", s.LocalPort,
                    "remote", s.Remote, "remote_port", s.Remote == null ? null : (object)s.RemotePort, "state", s.State,
                    "pid", e == null ? null : (object)(long)s.Pid, "name", e == null ? null : e.Name, "user", user));
            }
            return Obj("ports", rows, "complete", true);
        }

        // ---- one process's details

        // The process with this number if it is still the one the token names, or a refusal.
        static Entry Same(Dictionary<uint, Entry> now, long pid, string start)
        {
            Entry e;
            if (pid > uint.MaxValue || !now.TryGetValue((uint)pid, out e)) throw Gone();
            if (Token(e) != start)
                throw new ProcessException(409, "changed", "That process has ended and its number now belongs to another one. Refresh the list.");
            return e;
        }

        static ProcessException Gone() { return new ProcessException(404, "not_found", "That process has already ended."); }

        public OrderedDictionary Info(string pid, string start)
        {
            long number;
            if (string.IsNullOrEmpty(pid) || pid.Length > 10 || !long.TryParse(pid, NumberStyles.None, CultureInfo.InvariantCulture, out number)
                || string.IsNullOrEmpty(start))
                throw new ProcessException(400, "bad_request", "Send pid as a whole number and start as text.");
            Dictionary<uint, Entry> now = Snapshot();
            Entry e = Same(now, number, start);
            Facts f = FactsOf(e, InfoCommandMax);
            List<Entry> children = new List<Entry>();
            foreach (Entry other in now.Values) if (other.Parent == e.Pid) children.Add(other);
            children.Sort(delegate(Entry a, Entry b) { return a.Pid.CompareTo(b.Pid); });
            List<OrderedDictionary> kids = new List<OrderedDictionary>();
            foreach (Entry child in children) kids.Add(Obj("pid", (long)child.Pid, "name", child.Name));
            Entry parent;
            now.TryGetValue(e.Parent, out parent);

            string cwd = null, note = null;
            List<OrderedDictionary> files = new List<OrderedDictionary>();
            int? total = null;
            IntPtr process = Native.OpenProcess(Native.QueryInformation | Native.VmRead | Native.DupHandle, false, e.Pid);
            if (process == IntPtr.Zero)
                note = elevated ? "The open files couldn't be read." : "Run SimpleAdmin as administrator to see this program's open files.";
            else
            {
                try
                {
                    cwd = FolderOf(process);
                    total = OpenFiles.Read(process, files, out note);
                }
                finally { Native.CloseHandle(process); }
            }
            return Obj("pid", (long)e.Pid, "ppid", (long)e.Parent,
                "parent", parent == null ? null : Obj("pid", (long)parent.Pid, "name", parent.Name), "children", kids,
                "command", f.Command, "cwd", cwd, "cwd_files_path", InFiles(cwd),
                "started", e.Created <= 0 ? null : (object)((e.Created - 116444736000000000L) / 10000000L), "user", f.User,
                "threads", (long)e.Threads, "files", files, "files_total", total, "files_note", note);
        }

        static byte[] ReadMemory(IntPtr process, long address, int size)
        {
            byte[] data = new byte[size];
            IntPtr read;
            return address != 0 && Native.ReadProcessMemory(process, new IntPtr(address), data, new IntPtr(size), out read) ? data : null;
        }

        // Another process's working folder, from the parameters Windows keeps in its memory.
        static string FolderOf(IntPtr process)
        {
            if (IntPtr.Size != 8) return null;  // a 32-bit PowerShell can't look into 64-bit programs
            IntPtr buffer = Marshal.AllocHGlobal(48);
            try
            {
                int needed;
                long peb32 = 0;
                if (Native.NtQueryInformationProcess(process, 26, buffer, 8, out needed) == 0) peb32 = Marshal.ReadInt64(buffer);
                byte[] text;  // the folder's UNICODE_STRING
                long at;
                if (peb32 != 0)  // a 32-bit program
                {
                    byte[] p = ReadMemory(process, peb32 + 0x10, 4);
                    if (p == null || (text = ReadMemory(process, (long)BitConverter.ToUInt32(p, 0) + 0x24, 8)) == null) return null;
                    at = BitConverter.ToUInt32(text, 4);
                }
                else
                {
                    if (Native.NtQueryInformationProcess(process, 0, buffer, 48, out needed) != 0) return null;
                    byte[] p = ReadMemory(process, Marshal.ReadInt64(buffer, 8) + 0x20, 8);
                    if (p == null || (text = ReadMemory(process, BitConverter.ToInt64(p, 0) + 0x38, 16)) == null) return null;
                    at = BitConverter.ToInt64(text, 8);
                }
                byte[] path = ReadMemory(process, at, BitConverter.ToUInt16(text, 0) & ~1);
                if (path == null || path.Length == 0) return null;
                string folder = Encoding.Unicode.GetString(path);
                return folder.Length > 3 ? folder.TrimEnd('\\') : folder;
            }
            finally { Marshal.FreeHGlobal(buffer); }
        }

        // ---- ending

        static uint OwnParent(Dictionary<uint, Entry> now, uint self)
        {
            Entry e;
            return now.TryGetValue(self, out e) ? e.Parent : 0;
        }

        public void End(long pid, string start, bool force)
        {
            Dictionary<uint, Entry> now = Snapshot();
            uint self = (uint)System.Diagnostics.Process.GetCurrentProcess().Id;
            Entry e = null;
            if (pid <= uint.MaxValue) now.TryGetValue((uint)pid, out e);
            if (pid == IdlePid || pid == SystemPid || pid == self || pid == OwnParent(now, self) || (e != null && KeepsWindowsRunning(e)))
                throw new ProcessException(400, "protected", "This process keeps the system or SimpleAdmin running, so it can't be ended here.");
            e = Same(now, pid, start);
            IntPtr process = Native.OpenProcess(Native.Terminate | Native.QueryLimited | Native.Synchronize, false, e.Pid);
            if (process == IntPtr.Zero)
            {
                if (Marshal.GetLastWin32Error() == Native.AccessDenied) throw Denied();
                throw Gone();
            }
            try
            {
                // The number can't move to another process while it is held open: checked once more.
                long created, exited, kernel, user;
                if (!Native.GetProcessTimes(process, out created, out exited, out kernel, out user) || created != e.Created
                    || Native.WaitForSingleObject(process, 0) == 0) throw Gone();
                if (!force) { AskToClose(e.Pid); return; }
                if (Native.TerminateProcess(process, 1)) return;
                if (Native.WaitForSingleObject(process, 1000) == 0) return;  // it was ending already
                throw Denied();
            }
            finally { Native.CloseHandle(process); }
        }

        ProcessException Denied()
        {
            if (!elevated) return new ProcessException(403, "not_elevated", "This process belongs to another user or runs as administrator. Run SimpleAdmin as administrator to end it.");
            return new ProcessException(403, "permission_denied", "The system doesn't allow ending this process.");
        }

        bool KeepsWindowsRunning(Entry e)
        {
            string user = null;
            IntPtr process = Native.OpenProcess(Native.QueryLimited, false, e.Pid);
            if (process != IntPtr.Zero)
            {
                try
                {
                    bool critical;
                    if (Native.IsProcessCritical(process, out critical) && critical) return true;
                    user = UserOf(process);
                }
                finally { Native.CloseHandle(process); }
            }
            foreach (string name in SystemNames)
                if (string.Equals(name, e.Name, StringComparison.OrdinalIgnoreCase)) return user == null || user == UserName(system);
            return false;
        }

        // The desktop and the taskbar: closing them asks to shut Windows down.
        static readonly string[] ShellWindows = { "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd" };

        // Asks a program to end as its own Close button does, so it can save or ask first.
        void AskToClose(uint pid)
        {
            List<IntPtr> windows = new List<IntPtr>();
            Native.EnumWindows(delegate(IntPtr window, IntPtr unused)
            {
                uint owner;
                Native.GetWindowThreadProcessId(window, out owner);
                if (owner != pid || !Native.IsWindowVisible(window) || Native.IsWindowVisible(Native.GetWindow(window, 4))) return true;  // a dialog goes with its window
                StringBuilder name = new StringBuilder(64);
                Native.GetClassNameW(window, name, name.Capacity);
                if (Array.IndexOf(ShellWindows, name.ToString()) < 0) windows.Add(window);
                return true;
            }, IntPtr.Zero);
            if (windows.Count == 0)
                throw new ProcessException(409, "needs_force", "This program has no window, so Windows can't ask it to end. Force end stops it at once.");
            bool asked = false;
            foreach (IntPtr window in windows) if (Native.PostMessageW(window, 0x10, IntPtr.Zero, IntPtr.Zero)) asked = true;
            if (!asked) throw Denied();
        }

        // ---- starting

        // The first word of a command line, as Windows programs read it: quoted, or up to a space.
        static string FirstWord(string command)
        {
            if (command[0] != '"') return command.Split(' ', '\t')[0];
            return command.Substring(1, command.IndexOf('"', 1) - 1);
        }

        static bool IsProgram(string path)
        {
            string ext = Path.GetExtension(path);
            return string.Equals(ext, ".exe", StringComparison.OrdinalIgnoreCase) || string.Equals(ext, ".com", StringComparison.OrdinalIgnoreCase);
        }

        // The file for a path, as typed or with .com or .exe added, or null.
        static string ProgramAt(string path)
        {
            path = Path.GetFullPath(path);
            if (IsProgram(path) && File.Exists(path)) return path;
            foreach (string ext in new string[] { ".com", ".exe" }) if (File.Exists(path + ext)) return path + ext;
            // Never handed to Windows, which would run a batch file through its shell.
            if (File.Exists(path))
                throw new ProcessException(400, "bad_command", Path.GetFileName(path) + " isn't a program (.exe). For a script, start what runs it, such as cmd /c or powershell -File.");
            return null;
        }

        static bool IsFull(string path)
        {
            return path.StartsWith(@"\\", StringComparison.Ordinal) || (path.Length > 2 && path[1] == ':' && path[2] == '\\');
        }

        // The full path of the program to run: a relative path from the home folder (where the
        // command runs), a bare name on PATH without its relative entries, which would also point
        // into a different folder. Null when there is none.
        public static string FindProgram(string name, string home, string searchPath)
        {
            try
            {
                name = name.Replace('/', '\\');
                if (name == "~" || name.StartsWith(@"~\", StringComparison.Ordinal)) name = home.TrimEnd('\\') + name.Substring(1);
                if (IsFull(name)) return ProgramAt(name);
                if (name.IndexOf(':') >= 0) return null;  // C:name depends on where SimpleAdmin runs
                if (name.IndexOf('\\') >= 0) return ProgramAt(name[0] == '\\' ? Path.GetPathRoot(home).TrimEnd('\\') + name : Path.Combine(home, name));
                foreach (string entry in (searchPath ?? "").Split(';'))
                {
                    string folder = entry.Trim().Trim('"').Replace('/', '\\');
                    if (!IsFull(folder)) continue;
                    string found;
                    try { found = ProgramAt(Path.Combine(folder, name)); }
                    catch (ArgumentException) { continue; }
                    catch (NotSupportedException) { continue; }
                    if (found != null) return found;
                }
                return null;
            }
            catch (ArgumentException) { return null; }       // characters no path has
            catch (NotSupportedException) { return null; }
            catch (PathTooLongException) { return null; }
        }

        // Starts the command and returns its process number. It gets no input, its output is
        // discarded, and it inherits none of SimpleAdmin's own open handles.
        public long Start(string command)
        {
            if (command == null || command.Length > MaxCommand || command.IndexOfAny(new char[] { '\0', '\r', '\n' }) >= 0)
                throw new ProcessException(400, "bad_command", "Write the command as one line of at most " + MaxCommand + " characters.");
            command = command.Trim(' ', '\t');
            if (command.Length == 0) throw new ProcessException(400, "bad_command", "Write a command to start.");
            if (command.Split('"').Length % 2 == 0) throw new ProcessException(400, "bad_command", "A quote in the command isn't closed.");
            string word = FirstWord(command);
            string program = word.Length == 0 ? null : FindProgram(word, home, Environment.GetEnvironmentVariable("PATH"));
            if (program == null) throw new ProcessException(404, "not_found", "There is no program called " + word + ".");
            try { return Launch(program, command); }
            catch (Win32Exception e)
            {
                if (e.NativeErrorCode == 740)
                    throw new ProcessException(403, "permission_denied", word + " needs administrator rights. Run SimpleAdmin as administrator to start it.");
                if (e.NativeErrorCode == Native.AccessDenied) throw new ProcessException(403, "permission_denied", "You may not run " + word + ".");
                throw new ProcessException(400, "bad_command", word + " couldn't be started: " + e.Message.Trim().TrimEnd('.') + ".");
            }
        }

        long Launch(string program, string command)
        {
            uint pid;
            Native.CloseHandle(Spawn(program, command, home, out pid));
            return pid;
        }

        // The started process's handle, for the caller to close.
        internal static IntPtr Spawn(string program, string command, string folder, out uint pid)
        {
            Native.SecurityAttributes inherit = new Native.SecurityAttributes();
            inherit.Length = Marshal.SizeOf(typeof(Native.SecurityAttributes));
            inherit.Inherit = 1;
            IntPtr nothing = Native.CreateFileW("NUL", 0xC0000000, 3, ref inherit, 3, 0, IntPtr.Zero);
            if (nothing == new IntPtr(-1)) throw new Win32Exception(Marshal.GetLastWin32Error());
            IntPtr size = IntPtr.Zero;
            Native.InitializeProcThreadAttributeList(IntPtr.Zero, 1, 0, ref size);
            IntPtr list = Marshal.AllocHGlobal(size), handles = Marshal.AllocHGlobal(IntPtr.Size);
            bool ready = false;
            try
            {
                Marshal.WriteIntPtr(handles, nothing);
                ready = Native.InitializeProcThreadAttributeList(list, 1, 0, ref size);
                // PROC_THREAD_ATTRIBUTE_HANDLE_LIST: this handle and no other is inherited
                if (!ready || !Native.UpdateProcThreadAttribute(list, 0, new IntPtr(0x20002), handles, new IntPtr(IntPtr.Size), IntPtr.Zero, IntPtr.Zero))
                    throw new Win32Exception(Marshal.GetLastWin32Error());
                Native.StartupInfoEx startup = new Native.StartupInfoEx();
                startup.Size = Marshal.SizeOf(typeof(Native.StartupInfoEx));
                startup.Flags = 0x100;  // the standard handles below
                startup.StdInput = startup.StdOutput = startup.StdError = nothing;
                startup.AttributeList = list;
                Native.NewProcess created;
                // its own console without a window, so it outlives SimpleAdmin's
                if (!Native.CreateProcessW(program, new StringBuilder(command), IntPtr.Zero, IntPtr.Zero, true, 0x08000000 | 0x00080000,
                    IntPtr.Zero, folder, ref startup, out created)) throw new Win32Exception(Marshal.GetLastWin32Error());
                Native.CloseHandle(created.Thread);
                pid = (uint)created.ProcessId;
                return created.Process;
            }
            finally
            {
                if (ready) Native.DeleteProcThreadAttributeList(list);
                Marshal.FreeHGlobal(list);
                Marshal.FreeHGlobal(handles);
                Native.CloseHandle(nothing);
            }
        }
    }

    // The files and folders a process has open. Windows can hang on asking about some handles (a
    // pipe another thread is reading), so they are asked about on a thread of their own, which is
    // left behind when one hangs and a new one takes the rest.
    static class OpenFiles
    {
        const int MaxShown = 200;
        const int HandleHangMs = 300, TotalMs = 3000;
        const int MaxStuck = 16;            // threads left behind in all, before it stops trying
        static int stuck;

        sealed class Job
        {
            public IntPtr Process;
            public List<long> Handles = new List<long>();
            public int Next;                // guarded by the job itself, as the rest
            public int Workers;             // the last one to finish closes Process
            public Worker Current;
            public List<OrderedDictionary> Files;
            public int Total;
            public readonly ManualResetEvent Done = new ManualResetEvent(false);
        }

        sealed class Worker { public bool Left; }

        // The handles of a process with the type each has, in number order.
        static List<KeyValuePair<long, uint>> HandlesOf(IntPtr process)
        {
            int size = 65536;
            for (int attempt = 0; attempt < 10; attempt++)
            {
                IntPtr buffer = Marshal.AllocHGlobal(size);
                try
                {
                    int needed;
                    int status = Native.NtQueryInformationProcess(process, 51, buffer, size, out needed);
                    if (status == unchecked((int)0xC0000004)) { size = Math.Max(size * 2, needed + 4096); continue; }
                    if (status != 0) return null;
                    List<KeyValuePair<long, uint>> found = new List<KeyValuePair<long, uint>>();
                    long count = Marshal.ReadIntPtr(buffer).ToInt64();
                    int entry = IntPtr.Size * 3 + 16;
                    for (long i = 0; i < count; i++)
                    {
                        IntPtr at = new IntPtr(buffer.ToInt64() + IntPtr.Size * 2 + i * entry);
                        found.Add(new KeyValuePair<long, uint>(Marshal.ReadIntPtr(at).ToInt64(), (uint)Marshal.ReadInt32(at, IntPtr.Size * 3 + 4)));
                    }
                    found.Sort(delegate(KeyValuePair<long, uint> a, KeyValuePair<long, uint> b) { return a.Key.CompareTo(b.Key); });
                    return found;
                }
                finally { Marshal.FreeHGlobal(buffer); }
            }
            return null;
        }

        // The number Windows gives the type "file" (it differs between versions): that of a file
        // opened here.
        static uint FileType()
        {
            Native.SecurityAttributes none = new Native.SecurityAttributes();
            none.Length = Marshal.SizeOf(typeof(Native.SecurityAttributes));
            IntPtr file = Native.CreateFileW("NUL", 0x80000000, 3, ref none, 3, 0, IntPtr.Zero);
            if (file == new IntPtr(-1)) return 0;
            try
            {
                List<KeyValuePair<long, uint>> own = HandlesOf(Native.GetCurrentProcess());
                if (own != null) foreach (KeyValuePair<long, uint> h in own) if (h.Key == file.ToInt64()) return h.Value;
                return 0;
            }
            finally { Native.CloseHandle(file); }
        }

        // Adds the first MaxShown to files and returns how many there are, or null and a note.
        public static int? Read(IntPtr process, List<OrderedDictionary> files, out string note)
        {
            note = "The open files couldn't be read.";
            uint type = FileType();
            List<KeyValuePair<long, uint>> all = HandlesOf(process);
            if (type == 0 || all == null || Volatile.Read(ref stuck) >= MaxStuck) return null;
            Job job = new Job();
            job.Files = new List<OrderedDictionary>();
            foreach (KeyValuePair<long, uint> h in all) if (h.Value == type) job.Handles.Add(h.Key);
            // The threads get a handle of their own: one left behind may use it after this returns.
            if (!Native.DuplicateHandle(Native.GetCurrentProcess(), process, Native.GetCurrentProcess(), out job.Process, 0, false, 2)) return null;
            StartWorker(job);
            double until = Clock.Monotonic() + TotalMs / 1000.0;
            int seen = -1;
            bool finished = false;
            while (!(finished = job.Done.WaitOne(HandleHangMs)))
            {
                lock (job)
                {
                    if (Clock.Monotonic() > until || (job.Next == seen && Volatile.Read(ref stuck) >= MaxStuck)) { Leave(job); break; }
                    if (job.Next == seen) { Leave(job); StartWorker(job); }
                    seen = job.Next;
                }
            }
            lock (job)
            {
                if (!finished) { note = "This program has too many open files to read in time."; return null; }
                files.AddRange(job.Files);
                note = null;
                return job.Total;
            }
        }

        static void Leave(Job job)
        {
            job.Current.Left = true;
            Interlocked.Increment(ref stuck);
        }

        static void StartWorker(Job job)
        {
            Worker me = new Worker();
            lock (job) { job.Current = me; job.Workers++; }
            Thread t = new Thread(delegate() { Work(job, me); });
            t.IsBackground = true;
            t.Name = "SimpleAdmin open files";
            t.Start();
        }

        static void Finish(Job job) { if (--job.Workers == 0) Native.CloseHandle(job.Process); }

        static void Work(Job job, Worker me)
        {
            while (true)
            {
                long handle;
                lock (job)
                {
                    if (me.Left) { Interlocked.Decrement(ref stuck); Finish(job); return; }
                    if (job.Next >= job.Handles.Count)
                    {
                        Finish(job);
                        job.Done.Set();
                        return;
                    }
                    handle = job.Handles[job.Next++];
                }
                string path = PathOf(job.Process, handle);
                lock (job)
                {
                    if (me.Left || path == null) continue;
                    job.Total++;
                    if (job.Files.Count >= MaxShown) continue;
                    OrderedDictionary file = new OrderedDictionary();
                    file["fd"] = handle;
                    file["path"] = path;
                    job.Files.Add(file);
                }
            }
        }

        // The file behind another process's handle, or null for a device, pipe or socket.
        static string PathOf(IntPtr process, long handle)
        {
            IntPtr copy;
            if (!Native.DuplicateHandle(process, new IntPtr(handle), Native.GetCurrentProcess(), out copy, 0, false, 2)) return null;
            try
            {
                if (Native.GetFileType(copy) != 1) return null;
                StringBuilder path = new StringBuilder(32768);
                int length = Native.GetFinalPathNameByHandleW(copy, path, path.Capacity, 0);
                if (length <= 0) length = Native.GetFinalPathNameByHandleW(copy, path, path.Capacity, 2);  // a disk without a letter
                if (length <= 0 || length >= path.Capacity) return null;
                string text = path.ToString();
                if (text.StartsWith(@"\\?\UNC\", StringComparison.Ordinal)) return @"\\" + text.Substring(8);
                return text.StartsWith(@"\\?\", StringComparison.Ordinal) ? text.Substring(4) : text;
            }
            finally { Native.CloseHandle(copy); }
        }
    }
}
