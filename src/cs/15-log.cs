// The console log, and the same lines in LOG_FILE with the date and time.
namespace SimpleAdmin
{
    using System;
    using System.ComponentModel;
    using System.Globalization;
    using System.IO;
    using System.Runtime.InteropServices;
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

        // Request data made safe for one console line (no control characters).
        public static string Printable(string text, int limit)
        {
            if (text == null) return "";
            if (text.Length > limit) text = text.Substring(0, limit);
            StringBuilder sb = new StringBuilder(text.Length);
            foreach (char c in text) sb.Append(char.IsControl(c) ? '?' : c);
            return sb.ToString();
        }
    }

    // Opens LOG_FILE for appending: a regular file of this account with one name, reached by exactly
    // the path given. A junction, mount point or link anywhere in the path is refused, so a local user
    // who can change a folder on the way can't send an administrator's log into another file. A new
    // file belongs to this account (also when run as administrator) and only it can read it; an
    // existing file must already belong to this account (or, run as administrator, to the
    // Administrators group, as 0.9.0 made it), and its permissions are left as they are.
    static class PrivateFile
    {
        const uint AppendData = 0x4, ReadAttributes = 0x80, Delete = 0x10000, ReadControl = 0x20000, Synchronize = 0x100000;
        const uint ShareReadWrite = 0x3, ShareAll = 0x7, OpenExisting = 3, OpenAlways = 4, AlreadyExists = 183;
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
        [DllImport("kernel32.dll")]
        static extern IntPtr LocalFree(IntPtr memory);
        [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        static extern bool ConvertStringSecurityDescriptorToSecurityDescriptorW(string sddl, uint revision, out IntPtr descriptor, IntPtr size);
        [DllImport("advapi32.dll")]
        static extern int GetSecurityInfo(SafeFileHandle handle, int type, uint what, out IntPtr owner, IntPtr group, IntPtr dacl, IntPtr sacl, out IntPtr descriptor);

        static void Check(bool ok) { if (!ok) throw new Win32Exception(Marshal.GetLastWin32Error()); }
        static void Check(int error) { if (error != 0) throw new Win32Exception(error); }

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
            using (WindowsIdentity me = WindowsIdentity.GetCurrent())
            {
                user = me.User;
                owner = me.Owner;  // run as administrator: the Administrators group, owner of 0.9.0's files
            }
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
                    FileInfo info = new FileInfo();
                    bool regular = GetFileType(handle) == TypeDisk;
                    if (regular) Check(GetFileInformationByHandle(handle, out info));
                    // One link only: a planted hard link would name another file.
                    if (!regular || (info.Attributes & (AttributeDirectory | AttributeReparsePoint)) != 0 || info.Links != 1)
                        throw new InvalidOperationException("not a regular file with one name");
                    string reached = FinalPath(handle);
                    if (!string.Equals(reached, expected, StringComparison.OrdinalIgnoreCase))
                        throw new InvalidOperationException("it is reached through a link or junction, as " + reached);
                    if (!OwnedBy(handle, user, owner))
                        throw new InvalidOperationException("it belongs to another account");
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
        static string FinalPath(SafeFileHandle handle)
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
        static string LongName(string path)
        {
            StringBuilder sb = new StringBuilder(1024);
            int n = GetLongPathNameW(path, sb, sb.Capacity);
            if (n > sb.Capacity) { sb = new StringBuilder(n + 1); n = GetLongPathNameW(path, sb, sb.Capacity); }
            Check(n > 0 && n <= sb.Capacity);
            return sb.ToString();
        }

        static bool OwnedBy(SafeFileHandle handle, SecurityIdentifier user, SecurityIdentifier owner)
        {
            IntPtr sid, descriptor;
            Check(GetSecurityInfo(handle, FileObject, OwnerInfo, out sid, IntPtr.Zero, IntPtr.Zero, IntPtr.Zero, out descriptor));
            try
            {
                SecurityIdentifier found = new SecurityIdentifier(sid);
                return found.Equals(user) || found.Equals(owner);
            }
            finally { LocalFree(descriptor); }
        }
    }
}
