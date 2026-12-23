// The accounts of this computer through Windows' own account functions, called in this process: a
// password is never on a command line or in another process, in Windows PowerShell and PowerShell 7
// alike. Also GET and POST /api/users.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Generic;
    using System.Collections.Specialized;
    using System.ComponentModel;
    using System.Net;
    using System.Runtime.InteropServices;
    using System.Security.Principal;

    public sealed class RunningProgram
    {
        public int Session, Pid;
        public string Name, Sid;  // Sid: whose it is; null when this account may not know
    }

    public sealed class WindowsAccounts : IAccountStore
    {
        const int MoreData = 234, All = -1, NotFound = 2221, AlreadyMember = 1378, NotMember = 1377, FileNotFound = 2;
        const uint Script = 1, Disabled = 2, LockedOut = 0x10, Normal = 0x200, NeverExpires = 0x10000;

        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        struct User1 { public string Name, Password; public uint Age, Privilege; public string Home, Comment; public uint Flags; public string Logon; }
        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        struct User20 { public string Name, FullName, Comment; public uint Flags, Id; }
        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        struct TextInfo { public string Text; }
        [StructLayout(LayoutKind.Sequential)]
        struct FlagsInfo { public uint Flags; }
        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        struct Group1 { public string Name, Comment; }
        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        struct Member2 { public IntPtr Sid; public int Kind; public string Name; }
        [StructLayout(LayoutKind.Sequential)]
        struct Member0 { public IntPtr Sid; }
        [StructLayout(LayoutKind.Sequential)]
        struct Session { public int Id; public IntPtr Station; public int State; }
        [StructLayout(LayoutKind.Sequential)]
        struct SessionProcess { public int Session, Pid; public IntPtr Name, Sid; }

        [DllImport("netapi32.dll", CharSet = CharSet.Unicode)]
        static extern int NetUserEnum(string server, int level, int filter, out IntPtr buffer, int most, out int read, out int total, ref IntPtr resume);
        [DllImport("netapi32.dll", CharSet = CharSet.Unicode)]
        static extern int NetUserGetInfo(string server, string name, int level, out IntPtr buffer);
        [DllImport("netapi32.dll", CharSet = CharSet.Unicode)]
        static extern int NetUserModalsGet(string server, int level, out IntPtr buffer);
        [DllImport("netapi32.dll", CharSet = CharSet.Unicode)]
        static extern int NetUserAdd(string server, int level, ref User1 user, out int field);
        [DllImport("netapi32.dll", CharSet = CharSet.Unicode, EntryPoint = "NetUserSetInfo")]
        static extern int NetUserSetText(string server, string name, int level, ref TextInfo value, out int field);
        [DllImport("netapi32.dll", CharSet = CharSet.Unicode, EntryPoint = "NetUserSetInfo")]
        static extern int NetUserSetFlags(string server, string name, int level, ref FlagsInfo value, out int field);
        [DllImport("netapi32.dll", CharSet = CharSet.Unicode)]
        static extern int NetUserDel(string server, string name);
        [DllImport("netapi32.dll", CharSet = CharSet.Unicode)]
        static extern int NetLocalGroupEnum(string server, int level, out IntPtr buffer, int most, out int read, out int total, ref IntPtr resume);
        [DllImport("netapi32.dll", CharSet = CharSet.Unicode)]
        static extern int NetLocalGroupGetMembers(string server, string group, int level, out IntPtr buffer, int most, out int read, out int total, ref IntPtr resume);
        [DllImport("netapi32.dll", CharSet = CharSet.Unicode)]
        static extern int NetLocalGroupAddMembers(string server, string group, int level, ref Member0 member, int count);
        [DllImport("netapi32.dll", CharSet = CharSet.Unicode)]
        static extern int NetLocalGroupDelMembers(string server, string group, int level, ref Member0 member, int count);
        [DllImport("netapi32.dll")]
        static extern int NetApiBufferFree(IntPtr buffer);
        [DllImport("userenv.dll", CharSet = CharSet.Unicode, SetLastError = true, EntryPoint = "DeleteProfileW")]
        static extern bool DeleteProfileW(string sid, string path, string computer);
        [DllImport("wtsapi32.dll", SetLastError = true, EntryPoint = "WTSEnumerateSessionsW")]
        static extern bool WTSEnumerateSessions(IntPtr server, int reserved, int version, out IntPtr sessions, out int count);
        [DllImport("wtsapi32.dll", CharSet = CharSet.Unicode, SetLastError = true, EntryPoint = "WTSQuerySessionInformationW")]
        static extern bool WTSQuerySessionInformation(IntPtr server, int session, int what, out IntPtr buffer, out int bytes);
        [DllImport("wtsapi32.dll", SetLastError = true)]
        static extern bool WTSLogoffSession(IntPtr server, int session, bool wait);
        [DllImport("wtsapi32.dll", SetLastError = true, EntryPoint = "WTSEnumerateProcessesW")]
        static extern bool WTSEnumerateProcesses(IntPtr server, int reserved, int version, out IntPtr processes, out int count);
        [DllImport("wtsapi32.dll")]
        static extern void WTSFreeMemory(IntPtr memory);

        delegate int Listing(out IntPtr buffer, out int read, ref IntPtr resume);

        // Text Windows' own code has for what it refused, without a name or password in it.
        static ApiException Refused(int code)
        {
            string text;
            switch (code)
            {
                case 5: text = "Windows didn't allow it (access denied)."; break;
                case 86: text = "The password isn't right."; break;
                case 1371: text = "Windows doesn't allow this for a built-in account."; break;
                case 2202: text = "Windows doesn't accept that user name."; break;
                case 2221: text = "The user doesn't exist any more."; break;
                case 2220: case 1376: text = "The group doesn't exist any more."; break;
                case 2223: case 2224: case 1379: text = "A user or group with that name already exists."; break;
                case 1325: case 2245: text = "The password doesn't meet this computer's rules: it may be too short, too simple or used before."; break;
                default: text = code >= 2100 && code < 3000 ? "Windows refused it (error " + code + ")." : "Windows refused it: " + new Win32Exception(code).Message; break;
            }
            return new ApiException(502, "system_refused", text);
        }

        static void Check(int code) { if (code != 0) throw Refused(code); }

        static List<T> Read<T>(Listing list) where T : struct
        {
            List<T> all = new List<T>();
            IntPtr resume = IntPtr.Zero;
            int size = Marshal.SizeOf(typeof(T));
            while (true)
            {
                IntPtr buffer;
                int read;
                int code = list(out buffer, out read, ref resume);
                try
                {
                    if (code != 0 && code != MoreData) throw Refused(code);
                    for (int i = 0; i < read; i++) all.Add((T)Marshal.PtrToStructure(new IntPtr(buffer.ToInt64() + (long)i * size), typeof(T)));
                }
                finally { if (buffer != IntPtr.Zero) NetApiBufferFree(buffer); }
                if (code != MoreData || read == 0) return all;
            }
        }

        // The number every account of this computer starts with.
        static string ComputerSid()
        {
            IntPtr buffer;
            Check(NetUserModalsGet(null, 2, out buffer));
            try { return new SecurityIdentifier(Marshal.ReadIntPtr(buffer, IntPtr.Size)).Value; }
            finally { NetApiBufferFree(buffer); }
        }

        static bool IsMicrosoft(string name)
        {
            IntPtr buffer;
            if (NetUserGetInfo(null, name, 24, out buffer) != 0) return false;  // Windows before 8 has no such accounts
            try { return Marshal.ReadInt32(buffer) != 0; }
            finally { NetApiBufferFree(buffer); }
        }

        // On a domain controller the accounts are the whole domain's: not for this section.
        public static bool Supported()
        {
            return (string)Microsoft.Win32.Registry.GetValue("HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\Control\\ProductOptions", "ProductType", "") != "LanmanNT";
        }

        public List<LocalUser> Users()
        {
            string computer = ComputerSid();
            List<LocalUser> users = new List<LocalUser>();
            foreach (User20 u in Read<User20>(delegate (out IntPtr b, out int n, ref IntPtr r) { int total; return NetUserEnum(null, 20, 2, out b, All, out n, out total, ref r); }))
            {
                LocalUser user = new LocalUser();
                user.Name = u.Name;
                user.FullName = u.FullName ?? "";
                user.Rid = u.Id;
                user.Sid = computer + "-" + u.Id;
                user.Disabled = (u.Flags & Disabled) != 0;
                user.Microsoft = IsMicrosoft(u.Name);
                users.Add(user);
            }
            return users;
        }

        public List<LocalGroup> Groups()
        {
            string computer = ComputerSid() + "-";
            List<LocalGroup> groups = new List<LocalGroup>();
            foreach (Group1 g in Read<Group1>(delegate (out IntPtr b, out int n, ref IntPtr r) { int total; return NetLocalGroupEnum(null, 1, out b, All, out n, out total, ref r); }))
            {
                LocalGroup group = new LocalGroup();
                group.Name = g.Name;
                try { group.Sid = new NTAccount(g.Name).Translate(typeof(SecurityIdentifier)).Value; }
                catch (IdentityNotMappedException) { continue; }  // deleted meanwhile
                if (!AddMembers(group, computer)) continue;
                groups.Add(group);
            }
            return groups;
        }

        // False when the group is gone meanwhile.
        static bool AddMembers(LocalGroup group, string computer)
        {
            IntPtr resume = IntPtr.Zero;
            while (true)
            {
                IntPtr buffer;
                int read, total;
                int code = NetLocalGroupGetMembers(null, group.Name, 2, out buffer, All, out read, out total, ref resume);
                try
                {
                    if (code == 2220 || code == 1376) return false;
                    if (code != 0 && code != MoreData) throw Refused(code);
                    for (int i = 0; i < read; i++)
                    {
                        Member2 m = (Member2)Marshal.PtrToStructure(new IntPtr(buffer.ToInt64() + (long)i * Marshal.SizeOf(typeof(Member2))), typeof(Member2));
                        string sid = new SecurityIdentifier(m.Sid).Value;
                        if (sid.StartsWith(computer, StringComparison.Ordinal)) group.MemberSids.Add(sid);
                        else group.Others.Add(string.IsNullOrEmpty(m.Name) || m.Name == "\\" ? sid : m.Name);
                    }
                }
                finally { if (buffer != IntPtr.Zero) NetApiBufferFree(buffer); }
                if (code != MoreData || read == 0) return true;
            }
        }

        // The accounts not to lock or delete: the one SimpleAdmin runs as, and the one signed in
        // where it was started (another one, when an administrator's password was typed there).
        public static string[] InUse()
        {
            List<string> sids = new List<string>();
            using (WindowsIdentity me = WindowsIdentity.GetCurrent()) sids.Add(me.User.Value);
            string signedIn = SessionUser(System.Diagnostics.Process.GetCurrentProcess().SessionId, Running());
            if (signedIn != null && !sids.Contains(signedIn)) sids.Add(signedIn);
            return sids.ToArray();
        }

        static string SessionText(int session, int what)
        {
            IntPtr buffer;
            int bytes;
            if (!WTSQuerySessionInformation(IntPtr.Zero, session, what, out buffer, out bytes)) return "";
            try { return Marshal.PtrToStringUni(buffer) ?? ""; }
            finally { WTSFreeMemory(buffer); }
        }

        // The account signed in to a session, or null.
        static string SessionUser(int session, List<RunningProgram> running)
        {
            string name = SessionText(session, 5), domain = SessionText(session, 7);
            if (name.Length == 0) return null;
            try { return new NTAccount(domain, name).Translate(typeof(SecurityIdentifier)).Value; }
            catch (IdentityNotMappedException) { return DesktopOwner(running, session); }  // renamed since they signed in
        }

        // Whose desktop a session shows, or null.
        public static string DesktopOwner(List<RunningProgram> running, int session)
        {
            foreach (RunningProgram p in running)
                if (p.Session == session && p.Sid != null && string.Equals(p.Name, "explorer.exe", StringComparison.OrdinalIgnoreCase)) return p.Sid;
            return null;
        }

        // The user's programs outside the sessions that are being signed out: over SSH, a task, or
        // started as them in someone else's session.
        public static List<RunningProgram> Left(List<RunningProgram> running, string sid, List<int> signedOut)
        {
            List<RunningProgram> left = new List<RunningProgram>();
            foreach (RunningProgram p in running) if (p.Sid == sid && !signedOut.Contains(p.Session)) left.Add(p);
            return left;
        }

        public static List<RunningProgram> Running()
        {
            IntPtr list;
            int count;
            if (!WTSEnumerateProcesses(IntPtr.Zero, 0, 1, out list, out count)) throw Refused(Marshal.GetLastWin32Error());
            List<RunningProgram> running = new List<RunningProgram>();
            try
            {
                int size = Marshal.SizeOf(typeof(SessionProcess));
                for (int i = 0; i < count; i++)
                {
                    SessionProcess p = (SessionProcess)Marshal.PtrToStructure(new IntPtr(list.ToInt64() + (long)i * size), typeof(SessionProcess));
                    RunningProgram program = new RunningProgram();
                    program.Session = p.Session;
                    program.Pid = p.Pid;
                    program.Name = Marshal.PtrToStringUni(p.Name) ?? "";
                    if (p.Sid != IntPtr.Zero) program.Sid = new SecurityIdentifier(p.Sid).Value;
                    running.Add(program);
                }
            }
            finally { WTSFreeMemory(list); }
            return running;
        }

        public void Create(string name, string fullName, string password)
        {
            User1 user = new User1();
            user.Name = name;
            user.Password = password;
            user.Privilege = 1;  // a user: groups give more
            user.Flags = Script | Normal | NeverExpires;
            int field;
            Check(NetUserAdd(null, 1, ref user, out field));
            if (fullName.Length == 0) return;
            try { SetText(name, 1011, fullName); }
            catch (Exception)
            {
                NetUserDel(null, name);
                throw;
            }
        }

        static void SetText(string name, int level, string text)
        {
            TextInfo info = new TextInfo();
            info.Text = text;
            int field;
            Check(NetUserSetText(null, name, level, ref info, out field));
        }

        public void SetPassword(LocalUser user, string password) { SetText(user.Name, 1003, password); }

        public void SetDisabled(LocalUser user, bool disabled)
        {
            IntPtr buffer;
            Check(NetUserGetInfo(null, user.Name, 20, out buffer));
            uint flags;
            try { flags = ((User20)Marshal.PtrToStructure(buffer, typeof(User20))).Flags; }
            finally { NetApiBufferFree(buffer); }
            FlagsInfo info = new FlagsInfo();
            // unlocking also ends the wait after too many wrong passwords
            info.Flags = disabled ? flags | Disabled : flags & ~(Disabled | LockedOut);
            int field;
            Check(NetUserSetFlags(null, user.Name, 1008, ref info, out field));
        }

        void Member(LocalUser user, LocalGroup group, bool join)
        {
            SecurityIdentifier sid = new SecurityIdentifier(user.Sid);
            byte[] bytes = new byte[sid.BinaryLength];
            sid.GetBinaryForm(bytes, 0);
            GCHandle pin = GCHandle.Alloc(bytes, GCHandleType.Pinned);
            try
            {
                Member0 member = new Member0();
                member.Sid = pin.AddrOfPinnedObject();
                int code = join ? NetLocalGroupAddMembers(null, group.Name, 0, ref member, 1) : NetLocalGroupDelMembers(null, group.Name, 0, ref member, 1);
                if (code != (join ? AlreadyMember : NotMember)) Check(code);
            }
            finally { pin.Free(); }
        }

        public void Join(LocalUser user, LocalGroup group) { Member(user, group, true); }
        public void Leave(LocalUser user, LocalGroup group) { Member(user, group, false); }

        // Signs them out everywhere, then ends what they run elsewhere.
        public void EndSessions(LocalUser user)
        {
            IntPtr list;
            int count, failed = 0;
            List<RunningProgram> running = Running();
            List<int> signedOut = new List<int>();
            if (!WTSEnumerateSessions(IntPtr.Zero, 0, 1, out list, out count)) throw Refused(Marshal.GetLastWin32Error());
            try
            {
                for (int i = 0; i < count; i++)
                {
                    Session s = (Session)Marshal.PtrToStructure(new IntPtr(list.ToInt64() + (long)i * Marshal.SizeOf(typeof(Session))), typeof(Session));
                    if (SessionUser(s.Id, running) != user.Sid) continue;
                    if (WTSLogoffSession(IntPtr.Zero, s.Id, false)) signedOut.Add(s.Id);
                    else failed = Marshal.GetLastWin32Error();
                }
            }
            finally { WTSFreeMemory(list); }
            string sid = user.Sid;
            List<int> none = new List<int>();
            int killFailed;
            int left = EndAll(delegate { return Left(Running(), sid, none); }, signedOut, Kill, EndRounds, SignOutRounds, EndPauseMs, out killFailed);
            if (failed != 0) throw Refused(failed);
            if (left > 0)
            {
                if (killFailed != 0) throw Refused(killFailed);
                throw new ApiException(502, "system_refused", "Some of their programs are still running.");
            }
        }

        const int EndRounds = 20, SignOutRounds = 10, EndPauseMs = 250;  // about 5 s, half of it for the sign-outs

        // 0, or why Windows didn't end the program.
        static int Kill(RunningProgram p)
        {
            try { using (System.Diagnostics.Process program = System.Diagnostics.Process.GetProcessById(p.Pid)) program.Kill(); }
            catch (ArgumentException) { }          // ended by itself
            catch (InvalidOperationException) { }  // likewise
            catch (Win32Exception e) { return e.NativeErrorCode; }
            return 0;
        }

        // Ends someone's programs round after round, since a program can start another while the
        // last ones are ended: until theirs (all their programs now, wherever they run) gives none,
        // or the rounds are used up. A program in a session being signed out is left to the sign-out
        // for the first graceRounds. Returns how many are still running (0: all ended); failed is
        // the last reason Windows gave for not ending one.
        public static int EndAll(Func<List<RunningProgram>> theirs, List<int> signedOut, Func<RunningProgram, int> end, int rounds, int graceRounds, int pauseMs, out int failed)
        {
            failed = 0;
            for (int round = 0; ; round++)
            {
                List<RunningProgram> found = theirs();
                if (found.Count == 0 || round >= rounds) return found.Count;
                foreach (RunningProgram p in found)
                {
                    if (round < graceRounds && signedOut.Contains(p.Session)) continue;
                    int code = end(p);
                    if (code != 0) failed = code;
                }
                if (pauseMs > 0) System.Threading.Thread.Sleep(pauseMs);
            }
        }

        // Whether Windows has their settings open, which it has while they are signed in.
        public bool ProfileInUse(LocalUser user)
        {
            using (Microsoft.Win32.RegistryKey key = Microsoft.Win32.Registry.Users.OpenSubKey(user.Sid)) return key != null;
        }

        public void Delete(LocalUser user) { Check(NetUserDel(null, user.Name)); }

        public void DeleteProfile(LocalUser user)
        {
            if (DeleteProfileW(user.Sid, null, null)) return;
            int code = Marshal.GetLastWin32Error();
            if (code != FileNotFound) throw Refused(code);  // someone who never signed in has no folder
        }
    }

    public sealed partial class Server
    {
        const string UsersNotSupportedText = "Managing users is not supported on a domain controller.";
        const string UsersNotElevatedText = "Run SimpleAdmin as administrator / root to manage users.";
        readonly object usersGate = new object();  // one change at a time
        readonly bool usersSupported = WindowsAccounts.Supported();

        // False, after answering, when a change isn't allowed at all: before its body is read.
        bool UsersGateOk(Connection c, Request r)
        {
            if (!usersSupported) SendJsonError(c, r, 501, "not_supported", UsersNotSupportedText);
            else if (r.Method != "POST") return true;
            else if (!Rights.Elevated()) SendJsonError(c, r, 403, "not_elevated", UsersNotElevatedText);
            else if (scheme != "https" && (r.Path == "/api/users" || r.Path.EndsWith("/password", StringComparison.Ordinal)) && !IPAddress.IsLoopback(IPAddress.Parse(r.Ip)))
                SendJsonError(c, r, 403, "needs_https", "Passwords can only be sent over HTTPS.");
            else return true;
            return false;
        }

        static OrderedDictionary UserNamed(OrderedDictionary snapshot, string name)
        {
            foreach (object item in (List<object>)snapshot["users"])
            {
                OrderedDictionary user = (OrderedDictionary)item;
                if (string.Equals((string)user["name"], name, StringComparison.OrdinalIgnoreCase)) return user;
            }
            return null;
        }

        void ApiUsers(Connection c, Request r)
        {
            Accounts accounts = new Accounts(new WindowsAccounts(), WindowsAccounts.InUse());
            if (r.Method == "GET")
            {
                OrderedDictionary all = accounts.Snapshot();
                SendJson(c, r, 200, Obj("elevated", Rights.Elevated(), "filevault", false, "users", all["users"], "groups", all["groups"]), null);
                return;
            }
            IDictionary<string, object> body = ReadJson(c, r) as IDictionary<string, object>;
            if (body == null) throw new BadRequestException(400, "bad_request", "The request body must be a JSON object.");
            string[] route = AccountChange.Route(r.Path);
            string action = route[1];
            AccountChange done;
            OrderedDictionary user = null;
            lock (usersGate)
            {
                done = AccountChange.Apply(accounts, route[0], action, body);
                Changed(r, done.Said);
                if (action == "create" || action == "groups") user = UserNamed(accounts.Snapshot(), done.Name);
            }
            if (done.Warning != null) SendJson(c, r, 200, Obj("warning", done.Warning), null);
            else if (user != null) SendJson(c, r, action == "create" ? 201 : 200, Obj("user", user), null);
            else Respond(c, r, 204, null, null, null);
        }
    }
}
