// The console log, and the same lines in LOG_FILE with the date and time.
namespace SimpleAdmin
{
    using System;
    using System.ComponentModel;
    using System.Globalization;
    using System.Runtime.InteropServices;
    using System.Security.Principal;
    using System.Text;
    using Microsoft.Win32.SafeHandles;

    public static class Log
    {
        static readonly object Gate = new object();
        static string file;

        // The same lines in memory, for the Logs section.
        public static readonly ActivityRecord Record = new ActivityRecord();

        // Also write every console line to this file (LOG_FILE), or stop with null.
        public static void SetFile(string path)
        {
            lock (Gate) { file = string.IsNullOrEmpty(path) ? null : path; }
        }

        // One console line, and the same line with the date and time in LOG_FILE if set; safe from
        // any thread. A log file that can't be written is reported once and then left alone.
        public static void Say(string line)
        {
            Record.Add(line);
            lock (Gate)
            {
                Print(line);
                if (file == null) return;
                try
                {
                    string time = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture);
                    PrivateFile.Append(file, Encoding.UTF8.GetBytes(time + " " + line + "\r\n"));
                }
                catch (Exception e)
                {
                    Print("LOG_FILE " + file + " can't be written (" + e.Message.Trim().TrimEnd('.') + "): writing to it stopped.");
                    file = null;
                }
            }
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

    // Appends to a regular file of this account that only this account can read. Never through a
    // link (one planted in a shared folder can't send an administrator's log into a system file):
    // the open file itself is checked, so nothing can be swapped in between.
    static class PrivateFile
    {
        const uint AppendData = 0x4, ReadAttributes = 0x80, ReadControl = 0x20000, WriteDac = 0x40000, Synchronize = 0x100000;
        const uint ShareReadWrite = 0x3, OpenAlways = 4;
        // Open a link itself, not its target; a pipe's owner can't act as this account.
        const uint OpenReparsePoint = 0x200000, AnonymousPipes = 0x100000;
        const uint TypeDisk = 1, AttributeDirectory = 0x10, AttributeReparsePoint = 0x400;
        const int FileObject = 1;
        const uint OwnerInfo = 0x1, DaclInfo = 0x4, ProtectedDacl = 0x80000000;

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
        [DllImport("advapi32.dll", SetLastError = true)]
        static extern bool GetSecurityDescriptorDacl(IntPtr descriptor, out bool present, out IntPtr dacl, out bool defaulted);
        [DllImport("advapi32.dll")]
        static extern int GetSecurityInfo(SafeFileHandle handle, int type, uint what, out IntPtr owner, IntPtr group, IntPtr dacl, IntPtr sacl, out IntPtr descriptor);
        [DllImport("advapi32.dll")]
        static extern int SetSecurityInfo(SafeFileHandle handle, int type, uint what, IntPtr owner, IntPtr group, IntPtr dacl, IntPtr sacl);

        static void Check(bool ok) { if (!ok) throw new Win32Exception(Marshal.GetLastWin32Error()); }
        static void Check(int error) { if (error != 0) throw new Win32Exception(error); }

        public static void Append(string path, byte[] data)
        {
            SecurityIdentifier user, owner;
            using (WindowsIdentity me = WindowsIdentity.GetCurrent())
            {
                user = me.User;
                owner = me.Owner;  // an administrator's new files belong to the Administrators group
            }
            IntPtr mine = IntPtr.Zero;
            // This account alone, nothing inherited from the folder.
            Check(ConvertStringSecurityDescriptorToSecurityDescriptorW("D:P(A;;FA;;;" + user.Value + ")", 1, out mine, IntPtr.Zero));
            try
            {
                SecurityAttributes security = new SecurityAttributes();
                security.Length = Marshal.SizeOf(typeof(SecurityAttributes));
                security.Descriptor = mine;  // a new file is private from the start
                using (SafeFileHandle handle = CreateFileW(path, AppendData | ReadAttributes | ReadControl | WriteDac | Synchronize,
                    ShareReadWrite, ref security, OpenAlways, OpenReparsePoint | AnonymousPipes, IntPtr.Zero))
                {
                    Check(!handle.IsInvalid);
                    FileInfo info = new FileInfo();
                    bool regular = GetFileType(handle) == TypeDisk;
                    if (regular) Check(GetFileInformationByHandle(handle, out info));
                    // One link only: a planted hard link would name another file.
                    if (!regular || (info.Attributes & (AttributeDirectory | AttributeReparsePoint)) != 0 || info.Links != 1
                        || !OwnedBy(handle, user, owner))
                        throw new InvalidOperationException("not a regular file of this account with one name");
                    bool present, defaulted;
                    IntPtr dacl;
                    Check(GetSecurityDescriptorDacl(mine, out present, out dacl, out defaulted));
                    Check(SetSecurityInfo(handle, FileObject, DaclInfo | ProtectedDacl, IntPtr.Zero, IntPtr.Zero, dacl, IntPtr.Zero));
                    int written;
                    Check(WriteFile(handle, data, data.Length, out written, IntPtr.Zero));
                }
            }
            finally { LocalFree(mine); }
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
