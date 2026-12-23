// The console log, and the same lines in LOG_FILE with the date and time.
namespace SimpleAdmin
{
    using System;
    using System.ComponentModel;
    using System.Globalization;
    using System.IO;
    using System.Runtime.InteropServices;
    using System.Security.AccessControl;
    using System.Security.Principal;
    using System.Text;
    using Microsoft.Win32.SafeHandles;

    public static class Log
    {
        static readonly object Gate = new object();
        static string file;
        static SafeFileHandle handle;

        // The same lines in memory, for the Logs section.
        public static readonly ActivityRecord Record = new ActivityRecord();

        // Also write every console line to this file (LOG_FILE), or stop with null. The file is opened
        // once, here, and that one handle is kept for the whole run: a folder swapped for a link later
        // can't send the lines anywhere else. A file that can't be used is reported once, here.
        public static void SetFile(string path)
        {
            lock (Gate)
            {
                Close();
                if (string.IsNullOrEmpty(path)) return;
                try
                {
                    handle = PrivateFile.Open(path);
                    file = path;
                }
                catch (Exception e) { Stopped(path, e); }
            }
        }

        // One console line, and the same line with the date and time in LOG_FILE if set; safe from
        // any thread. A log file that can't be written is reported once and then left alone.
        public static void Say(string line)
        {
            Record.Add(line);
            lock (Gate)
            {
                Print(line);
                if (handle == null) return;
                try
                {
                    string time = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture);
                    PrivateFile.Write(handle, Encoding.UTF8.GetBytes(time + " " + line + "\r\n"));
                }
                catch (Exception e)
                {
                    string path = file;
                    Close();
                    Stopped(path, e);
                }
            }
        }

        static void Close()
        {
            if (handle != null) handle.Dispose();
            handle = null;
            file = null;
        }

        static void Stopped(string path, Exception e)
        {
            Print("LOG_FILE " + path + " can't be written (" + e.Message.Trim().TrimEnd('.') + "): writing to it stopped.");
        }

        static void Print(string line)
        {
            Console.Out.WriteLine(line);
            Console.Out.Flush();
        }

        // Request data made safe for one console line: no control characters, no line or paragraph
        // separators (some viewers start a new line there) and no invisible format characters such
        // as direction overrides (they change how the rest of the line reads).
        public static string Printable(string text, int limit)
        {
            if (text == null) return "";
            if (text.Length > limit) text = text.Substring(0, limit);
            StringBuilder sb = new StringBuilder(text.Length);
            foreach (char c in text)
            {
                UnicodeCategory kind = char.GetUnicodeCategory(c);
                bool hidden = kind == UnicodeCategory.Control || kind == UnicodeCategory.LineSeparator
                    || kind == UnicodeCategory.ParagraphSeparator || kind == UnicodeCategory.Format;
                sb.Append(hidden ? '?' : c);
            }
            return sb.ToString();
        }
    }

    // Opens LOG_FILE for appending: a regular file of this account with one name, reached by exactly
    // the path given. A junction, mount point or link anywhere in the path is refused, so a local user
    // who can change a folder on the way can't send an administrator's log into another file. A new
    // file belongs to this account (also when run as administrator) and only it can read it; an
    // existing file must already belong to this account (or, run as administrator, to the
    // Administrators group, as 0.9.0 made it), and its permissions are left as they are. Read takes
    // the same rules; in a checked STATE_DIR it also takes a file of SYSTEM or Administrators.
    static class PrivateFile
    {
        const uint AppendData = 0x4, ReadAttributes = 0x80, Delete = 0x10000, ReadControl = 0x20000, Synchronize = 0x100000, GenericRead = 0x80000000;
        const uint ShareRead = 0x1, ShareReadWrite = 0x3, ShareAll = 0x7, OpenExisting = 3, OpenAlways = 4, AlreadyExists = 183;
        // Open a link itself, not its target; a pipe's owner can't act as this account.
        const uint OpenReparsePoint = 0x200000, AnonymousPipes = 0x100000, BackupSemantics = 0x2000000;
        const uint TypeDisk = 1, AttributeDirectory = 0x10, AttributeReparsePoint = 0x400;
        const int FileObject = 1, DispositionInfo = 4;
        const uint OwnerInfo = 0x1;

        [StructLayout(LayoutKind.Sequential)]
        struct SecurityAttributes { public int Length; public IntPtr Descriptor; public int Inherit; }

        [StructLayout(LayoutKind.Sequential)]
        struct FileInfo
        {
            public uint Attributes, CreatedLow, CreatedHigh, AccessedLow, AccessedHigh, WrittenLow, WrittenHigh;
            public uint Volume, SizeHigh, SizeLow, Links, IndexHigh, IndexLow;
        }

        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        static extern SafeFileHandle CreateFileW(string name, uint access, uint share, ref SecurityAttributes security, uint creation, uint flags, IntPtr template);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        static extern SafeFileHandle CreateFileW(string name, uint access, uint share, IntPtr security, uint creation, uint flags, IntPtr template);
        [DllImport("kernel32.dll", SetLastError = true)]
        static extern SafeFileHandle ReOpenFile(SafeFileHandle original, uint access, uint share, uint flags);
        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool SetFileInformationByHandle(SafeFileHandle handle, int type, ref byte deleteFile, int size);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        static extern int GetFinalPathNameByHandleW(SafeFileHandle handle, StringBuilder path, int size, uint flags);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        static extern int GetLongPathNameW(string shortPath, StringBuilder longPath, int size);
        [DllImport("kernel32.dll", SetLastError = true)]
        static extern uint GetFileType(SafeFileHandle handle);
        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool GetFileInformationByHandle(SafeFileHandle handle, out FileInfo info);
        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool WriteFile(SafeFileHandle handle, byte[] data, int length, out int written, IntPtr overlapped);
        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool ReadFile(SafeFileHandle handle, byte[] data, int length, out int read, IntPtr overlapped);
        [DllImport("kernel32.dll")]
        static extern IntPtr LocalFree(IntPtr memory);
        [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        static extern bool ConvertStringSecurityDescriptorToSecurityDescriptorW(string sddl, uint revision, out IntPtr descriptor, IntPtr size);
        [DllImport("advapi32.dll")]
        static extern int GetSecurityInfo(SafeFileHandle handle, int type, uint what, out IntPtr owner, IntPtr group, IntPtr dacl, IntPtr sacl, out IntPtr descriptor);

        internal static void Check(bool ok) { if (!ok) throw new Win32Exception(Marshal.GetLastWin32Error()); }
        static void Check(int error) { if (error != 0) throw new Win32Exception(error); }

        // This account, and the owner it gives what it makes (run as administrator, the
        // Administrators group, owner of 0.9.0's files).
        internal static void Me(out SecurityIdentifier user, out SecurityIdentifier owner)
        {
            using (WindowsIdentity me = WindowsIdentity.GetCurrent())
            {
                user = me.User;
                owner = me.Owner;
            }
        }

        public static SafeFileHandle Open(string path)
        {
            string full = Path.GetFullPath(path);
            string folder = Path.GetDirectoryName(full);
            if (string.IsNullOrEmpty(folder) || string.IsNullOrEmpty(Path.GetFileName(full)))
                throw new InvalidOperationException("not a file path");
            // The folder as Windows names it, short names written out, must be the folder Windows
            // reaches: nothing is created through a junction on the way.
            string longFolder = LongName(folder);
            string expected = Path.Combine(longFolder, Path.GetFileName(full));
            using (SafeFileHandle dir = CreateFileW(folder, ReadAttributes, ShareAll, IntPtr.Zero, OpenExisting, BackupSemantics, IntPtr.Zero))
            {
                Check(!dir.IsInvalid);
                string reached = FinalPath(dir);
                if (!string.Equals(reached.TrimEnd('\\'), longFolder.TrimEnd('\\'), StringComparison.OrdinalIgnoreCase))
                    throw new InvalidOperationException("its folder is reached through a link or junction, as " + reached);
            }
            SecurityIdentifier user, owner;
            Me(out user, out owner);
            IntPtr mine = IntPtr.Zero;
            // Owned by this account, also run as administrator; this account alone, nothing inherited.
            Check(ConvertStringSecurityDescriptorToSecurityDescriptorW("O:" + user.Value + "D:P(A;;FA;;;" + user.Value + ")", 1, out mine, IntPtr.Zero));
            SafeFileHandle handle = null;
            bool keep = false;
            try
            {
                SecurityAttributes security = new SecurityAttributes();
                security.Length = Marshal.SizeOf(typeof(SecurityAttributes));
                security.Descriptor = mine;  // a new file is private from the start
                // Opened with delete sharing only to check it (Remove below can take a file made in the
                // wrong place back out); the handle kept for the run doesn't share deleting.
                handle = CreateFileW(full, AppendData | ReadAttributes | ReadControl | Synchronize,
                    ShareAll, ref security, OpenAlways, OpenReparsePoint | AnonymousPipes, IntPtr.Zero);
                bool created = Marshal.GetLastWin32Error() != AlreadyExists;
                Check(!handle.IsInvalid);
                try
                {
                    Verify(handle, expected, user, owner, false);
                }
                catch
                {
                    if (created) Remove(handle);
                    throw;
                }
                SafeFileHandle kept = ReOpenFile(handle, AppendData | ReadAttributes | ReadControl | Synchronize, ShareReadWrite, 0);
                Check(!kept.IsInvalid);
                keep = true;
                handle.Dispose();
                return kept;
            }
            finally
            {
                if (!keep && handle != null && !handle.IsClosed) handle.Dispose();
                LocalFree(mine);
            }
        }

        // A regular file with one name (a planted hard link would name another file), reached by
        // exactly the path expected and owned by this account (or, with system, also by SYSTEM or
        // the Administrators group); its size.
        static long Verify(SafeFileHandle handle, string expected, SecurityIdentifier user, SecurityIdentifier owner, bool system)
        {
            FileInfo info = new FileInfo();
            bool regular = GetFileType(handle) == TypeDisk;
            if (regular) Check(GetFileInformationByHandle(handle, out info));
            if (!regular || (info.Attributes & (AttributeDirectory | AttributeReparsePoint)) != 0 || info.Links != 1)
                throw new InvalidOperationException("not a regular file with one name");
            string reached = FinalPath(handle);
            if (!string.Equals(reached, expected, StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("it is reached through a link or junction, as " + reached);
            if (!OwnedBy(handle, user, owner, system))
                throw new InvalidOperationException("it belongs to another account");
            return ((long)info.SizeHigh << 32) | info.SizeLow;
        }

        // The whole of a file kept by this account (cert.json, the saved Terminal commands), by the
        // same rules as Open, so a file another account put there, or a link to one, is never
        // taken for this account's own. Null when there is no such file. system: also take a file
        // owned by SYSTEM or the Administrators group (only for a checked STATE_DIR: see
        // StateFolder.ReadFile).
        public static byte[] Read(string path, int max, bool system)
        {
            string full = Path.GetFullPath(path);
            string folder = Path.GetDirectoryName(full);
            if (string.IsNullOrEmpty(folder) || string.IsNullOrEmpty(Path.GetFileName(full)))
                throw new InvalidOperationException("not a file path");
            SafeFileHandle handle = CreateFileW(full, GenericRead | ReadAttributes | ReadControl | Synchronize,
                ShareRead, IntPtr.Zero, OpenExisting, OpenReparsePoint | AnonymousPipes, IntPtr.Zero);
            if (handle.IsInvalid)
            {
                int error = Marshal.GetLastWin32Error();
                handle.Dispose();
                if (error == 2 || error == 3) return null;  // no such file or folder
                throw new Win32Exception(error);
            }
            using (handle)
            {
                SecurityIdentifier user, owner;
                Me(out user, out owner);
                long size = Verify(handle, Path.Combine(LongName(folder), Path.GetFileName(full)), user, owner, system);
                if (size > max) throw new InvalidOperationException("it is larger than " + max + " bytes");
                using (MemoryStream data = new MemoryStream())
                {
                    byte[] buffer = new byte[65536];
                    int read;
                    while (true)
                    {
                        Check(ReadFile(handle, buffer, buffer.Length, out read, IntPtr.Zero));
                        if (read == 0) break;
                        data.Write(buffer, 0, read);
                        if (data.Length > max) throw new InvalidOperationException("it is larger than " + max + " bytes");
                    }
                    return data.ToArray();
                }
            }
        }

        // Writes data to a file at once (the saved Terminal commands' temp file), by the same rules.
        public static void Append(string path, byte[] data)
        {
            using (SafeFileHandle handle = Open(path)) Write(handle, data);
        }

        public static void Write(SafeFileHandle handle, byte[] data)
        {
            int written;
            Check(WriteFile(handle, data, data.Length, out written, IntPtr.Zero));
        }

        // Deletes a file this run has just made where it shouldn't have, by its handle.
        static void Remove(SafeFileHandle handle)
        {
            using (SafeFileHandle again = ReOpenFile(handle, Delete, ShareAll, 0))
            {
                if (again.IsInvalid) return;
                byte yes = 1;
                SetFileInformationByHandle(again, DispositionInfo, ref yes, 1);
            }
        }

        // The path Windows reached the open file or folder by, as C:\... or \\server\share\...
        internal static string FinalPath(SafeFileHandle handle)
        {
            StringBuilder sb = new StringBuilder(1024);
            int n = GetFinalPathNameByHandleW(handle, sb, sb.Capacity, 0);
            if (n > sb.Capacity) { sb = new StringBuilder(n + 1); n = GetFinalPathNameByHandleW(handle, sb, sb.Capacity, 0); }
            Check(n > 0 && n <= sb.Capacity);
            string p = sb.ToString();
            if (p.StartsWith(@"\\?\UNC\", StringComparison.OrdinalIgnoreCase)) return @"\\" + p.Substring(8);
            if (p.StartsWith(@"\\?\", StringComparison.Ordinal)) return p.Substring(4);
            return p;
        }

        // A path with its short (8.3) names written out, as Windows' own temp folder may have them.
        internal static string LongName(string path)
        {
            StringBuilder sb = new StringBuilder(1024);
            int n = GetLongPathNameW(path, sb, sb.Capacity);
            if (n > sb.Capacity) { sb = new StringBuilder(n + 1); n = GetLongPathNameW(path, sb, sb.Capacity); }
            Check(n > 0 && n <= sb.Capacity);
            return sb.ToString();
        }

        static bool OwnedBy(SafeFileHandle handle, SecurityIdentifier user, SecurityIdentifier owner, bool system)
        {
            IntPtr sid, descriptor;
            Check(GetSecurityInfo(handle, FileObject, OwnerInfo, out sid, IntPtr.Zero, IntPtr.Zero, IntPtr.Zero, out descriptor));
            try
            {
                SecurityIdentifier found = new SecurityIdentifier(sid);
                if (found.Equals(user) || found.Equals(owner)) return true;
                return system && (found.IsWellKnown(WellKnownSidType.LocalSystemSid) || found.IsWellKnown(WellKnownSidType.BuiltinAdministratorsSid));
            }
            finally { LocalFree(descriptor); }
        }
    }

    // STATE_DIR, where cert.json and the saved Terminal commands are kept. No other local account
    // may change it, or a file put there would be taken for this account's own, and a folder
    // swapped for a junction would send what is written there into another file. A new folder is
    // made private (this account, SYSTEM and Administrators, nothing inherited); an existing one,
    // such as 1.0.0's default in %LOCALAPPDATA%, is used only when it is reached by its own path
    // and neither it nor a folder above it can be changed by another account.
    public static class StateFolder
    {
        const uint ReadAttributes = 0x80, ReadControl = 0x20000;
        const uint ShareReadWrite = 0x3, ShareAll = 0x7, OpenExisting = 3, BackupSemantics = 0x2000000;
        const int AlreadyExists = 183;
        const int WriteData = 0x2, AppendData = 0x4, WriteEa = 0x10, DeleteChild = 0x40, WriteAttributes = 0x100;
        const int Delete = 0x10000, WriteDac = 0x40000, WriteOwner = 0x80000, GenericAll = 0x10000000, GenericWrite = 0x40000000;
        // Adds, removes or changes what is in the folder, or the folder itself.
        const int ChangesFolder = WriteData | AppendData | WriteEa | DeleteChild | WriteAttributes | Delete | WriteDac | WriteOwner | GenericAll | GenericWrite;
        // Moves or removes a folder inside this one, or this one itself.
        const int MovesChild = DeleteChild | WriteDac | WriteOwner | GenericAll, MovesItself = Delete;
        const string TrustedInstaller = "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464";

        [StructLayout(LayoutKind.Sequential)]
        struct SecurityAttributes { public int Length; public IntPtr Descriptor; public int Inherit; }

        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        static extern bool CreateDirectoryW(string name, ref SecurityAttributes security);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        static extern SafeFileHandle CreateFileW(string name, uint access, uint share, IntPtr security, uint creation, uint flags, IntPtr template);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        static extern bool MoveFileExW(string from, string to, uint flags);
        [DllImport("kernel32.dll")]
        static extern IntPtr LocalFree(IntPtr memory);
        [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        static extern bool ConvertStringSecurityDescriptorToSecurityDescriptorW(string sddl, uint revision, out IntPtr descriptor, IntPtr size);

        // Makes STATE_DIR if it is missing and checks it; throws with what to do when it can't be used.
        public static void Prepare(string path)
        {
            string full = Full(path);
            try
            {
                if (!Directory.Exists(full)) Create(full);
                if (!Directory.Exists(full)) throw new InvalidOperationException("it is not a folder");
                using (OpenFolder(full, ShareAll)) { }
                CheckAccess(full);
            }
            catch (Exception e)
            {
                throw new InvalidOperationException("STATE_DIR " + full + " can't be used (" + e.Message.Trim().TrimEnd('.') + "). " +
                    "Choose a folder that only this account and administrators can change, or leave STATE_DIR empty for " +
                    "%LOCALAPPDATA%\\SimpleAdmin.");
            }
        }

        // A file kept in STATE_DIR, or null when there is none; see PrivateFile.Read.
        // A file written in a run as administrator belongs to the Administrators group, and a
        // later run of the same account without administrator rights must still find it (or the
        // saved Terminal commands are lost and a new certificate is made). So while the folder
        // passes Prepare's check, held open so it can't be moved away meanwhile, a file owned by
        // SYSTEM or Administrators is taken too: in such a folder only this account, SYSTEM and
        // Administrators can add or replace a file, and those two can act as any account anyway.
        // In a folder that fails the check, only a file of this account is taken, as before.
        public static byte[] ReadFile(string folder, string name, int max)
        {
            string full = Full(folder);
            if (!Directory.Exists(full)) return null;
            // Holding the folder (no delete sharing) is what lets a file owned by SYSTEM or the
            // Administrators be trusted. When another program holds the folder with delete access
            // just then (a backup, an antivirus scan), read with the strict rule instead of failing,
            // so the saved commands aren't taken for none and overwritten by the next save.
            IDisposable held;
            try { held = OpenFolder(full, ShareReadWrite); }
            catch (Win32Exception e)
            {
                if (e.NativeErrorCode != 32) throw;  // only a sharing violation falls back
                held = null;
            }
            using (held)
            {
                bool checkedFolder = held != null;
                if (checkedFolder)
                {
                    try { CheckAccess(full); }
                    catch (Exception) { checkedFolder = false; }
                }
                return PrivateFile.Read(Path.Combine(full, name), max, checkedFolder);
            }
        }

        // Replaces a file in STATE_DIR at once: written privately beside it, then renamed over it.
        // The folder is checked again and held open without delete sharing until the rename is
        // done, so it can't be moved away or swapped for a junction in between; the rename itself
        // replaces a link at the name, never what it points to.
        public static void WriteFile(string folder, string name, byte[] data)
        {
            Prepare(folder);
            string full = Full(folder);
            string target = Path.Combine(full, name);
            string temporary = Path.Combine(full, Path.GetFileNameWithoutExtension(name) + "-" + Guid.NewGuid().ToString("N") + ".tmp");
            using (OpenFolder(full, ShareReadWrite))
            {
                try
                {
                    PrivateFile.Append(temporary, data);
                    // written through to the disk
                    PrivateFile.Check(MoveFileExW(temporary, target, 1 | 8));
                }
                catch (Exception)
                {
                    try { File.Delete(temporary); } catch (Exception) { }
                    throw;
                }
            }
        }

        static string Full(string path)
        {
            string full = Path.GetFullPath(path);
            string root = Path.GetPathRoot(full);
            if (full.Length > root.Length) full = full.TrimEnd('\\');
            return full;
        }

        static void Create(string full)
        {
            string parent = Path.GetDirectoryName(full);
            if (!string.IsNullOrEmpty(parent)) Directory.CreateDirectory(parent);
            SecurityIdentifier user, owner;
            PrivateFile.Me(out user, out owner);
            IntPtr descriptor;
            PrivateFile.Check(ConvertStringSecurityDescriptorToSecurityDescriptorW(
                "O:" + user.Value + "D:P(A;OICI;FA;;;" + user.Value + ")(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)", 1, out descriptor, IntPtr.Zero));
            try
            {
                SecurityAttributes security = new SecurityAttributes();
                security.Length = Marshal.SizeOf(typeof(SecurityAttributes));
                security.Descriptor = descriptor;
                if (!CreateDirectoryW(full, ref security))
                {
                    int error = Marshal.GetLastWin32Error();
                    if (error != AlreadyExists) throw new Win32Exception(error);
                }
            }
            finally { LocalFree(descriptor); }
        }

        // The folder, opened only if Windows reaches it by exactly this path (no junction or link
        // anywhere on the way).
        static SafeFileHandle OpenFolder(string full, uint share)
        {
            SafeFileHandle folder = CreateFileW(full, ReadAttributes | ReadControl, share, IntPtr.Zero, OpenExisting, BackupSemantics, IntPtr.Zero);
            if (folder.IsInvalid)
            {
                int error = Marshal.GetLastWin32Error();
                folder.Dispose();
                throw new Win32Exception(error);
            }
            try
            {
                string reached = PrivateFile.FinalPath(folder);
                if (!string.Equals(reached.TrimEnd('\\'), PrivateFile.LongName(full).TrimEnd('\\'), StringComparison.OrdinalIgnoreCase))
                    throw new InvalidOperationException("it is reached through a link or junction, as " + reached);
                return folder;
            }
            catch
            {
                folder.Dispose();
                throw;
            }
        }

        static void CheckAccess(string full)
        {
            SecurityIdentifier user, owner;
            PrivateFile.Me(out user, out owner);
            // The folder itself, also what its new files and folders would inherit.
            Inspect(full, full, ChangesFolder, true, user, owner);
            // Every folder above it: nobody else may move the folder below it away, or itself.
            for (string above = Path.GetDirectoryName(full); !string.IsNullOrEmpty(above); above = Path.GetDirectoryName(above))
            {
                bool root = Path.GetDirectoryName(above) == null;
                Inspect(above, full, root ? MovesChild : MovesChild | MovesItself, false, user, owner);
            }
        }

        static void Inspect(string folder, string stateDir, int rights, bool inherited, SecurityIdentifier user, SecurityIdentifier owner)
        {
            string which = folder == stateDir ? "it" : folder;
            RawSecurityDescriptor security;
            using (SafeFileHandle handle = CreateFileW(folder, ReadControl, ShareAll, IntPtr.Zero, OpenExisting, BackupSemantics, IntPtr.Zero))
            {
                if (handle.IsInvalid) throw new Win32Exception(Marshal.GetLastWin32Error());
                security = new RawSecurityDescriptor(NtFile.Security(handle, 1 | 4), 0);  // owner and permissions
            }
            if (security.Owner == null || !Trusted(security.Owner, user, owner))
                throw new InvalidOperationException(which + " belongs to " + Name(security.Owner));
            if (security.DiscretionaryAcl == null)
                throw new InvalidOperationException("every account can change " + which);
            foreach (GenericAce ace in security.DiscretionaryAcl)
            {
                QualifiedAce allowed = ace as QualifiedAce;
                if (allowed == null || allowed.AceQualifier != AceQualifier.AccessAllowed) continue;
                // An entry only passed on to what is made inside counts for STATE_DIR, not for a folder above.
                if (!inherited && (allowed.AceFlags & AceFlags.InheritOnly) != 0) continue;
                if ((allowed.AccessMask & rights) == 0 || Trusted(allowed.SecurityIdentifier, user, owner)) continue;
                throw new InvalidOperationException("other accounts can change " + which + ": " + Name(allowed.SecurityIdentifier));
            }
        }

        static bool Trusted(SecurityIdentifier sid, SecurityIdentifier user, SecurityIdentifier owner)
        {
            if (sid.Equals(user) || sid.Equals(owner)) return true;
            if (sid.IsWellKnown(WellKnownSidType.LocalSystemSid) || sid.IsWellKnown(WellKnownSidType.BuiltinAdministratorsSid)) return true;
            // Whoever makes something inside (and the owner) gets these: no one else.
            if (sid.IsWellKnown(WellKnownSidType.CreatorOwnerSid) || sid.IsWellKnown(WellKnownSidType.CreatorGroupSid) || sid.Value == "S-1-3-4") return true;
            return sid.Value == TrustedInstaller;
        }

        static string Name(SecurityIdentifier sid)
        {
            if (sid == null) return "no account";
            try { return sid.Translate(typeof(NTAccount)).Value; }
            catch (Exception) { return sid.Value; }
        }
    }
}
