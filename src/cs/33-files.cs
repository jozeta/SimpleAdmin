// Files and the editor: everything they do, confined to FILE_ROOT. Paths cross the network relative
// to the root ("/"-separated); a full path is never accepted or returned. Every folder is opened
// relative to the handle of the one above it, starting at the root, with NtCreateFile, which can be
// told never to follow a link (OBJ_DONT_REPARSE): a folder another account swaps for a link can't
// send a change somewhere else. A link is read by SimpleAdmin itself and followed only when it
// leads to a place inside the root, so one that names a server never makes Windows sign in there.
namespace SimpleAdmin
{
    using System;
    using System.Collections;
    using System.Collections.Generic;
    using System.Collections.Specialized;
    using System.ComponentModel;
    using System.Globalization;
    using System.IO;
    using System.Runtime.InteropServices;
    using System.Security.AccessControl;
    using System.Security.Principal;
    using System.Text;
    using System.Text.RegularExpressions;
    using System.Threading;
    using Microsoft.Win32.SafeHandles;

    // Windows refused a file operation, with its own number for why.
    public sealed class NtException : Exception
    {
        public readonly uint Status;
        public NtException(uint status) : base("Windows status " + status.ToString("X8", CultureInfo.InvariantCulture)) { Status = status; }

        [DllImport("ntdll.dll")]
        static extern int RtlNtStatusToDosError(uint status);

        // Windows' own words for it.
        public string Words { get { return new Win32Exception(RtlNtStatusToDosError(Status)).Message.Trim().TrimEnd('.'); } }
    }

    // One entry of a folder, or an open file: what kind it is, and its size and times.
    public sealed class FileFacts
    {
        public string Name;
        public uint Attributes, Tag, Links;
        public long Size, Created, Written, Changed;  // times as Windows counts them (FILETIME)
        public string Id;  // which file it is (NtFile.Identity), where it was asked for

        const uint Directory = 0x10, Device = 0x40, Reparse = 0x400;
        const uint Surrogate = 0x20000000;  // a reparse tag that stands for another place

        // What a program that lists files leaves out until asked: by a dot, or by Windows' own mark
        public bool IsHidden { get { return Name.StartsWith(".", StringComparison.Ordinal) || (Attributes & 2) != 0; } }
        public bool IsLink { get { return (Attributes & Reparse) != 0 && (Tag & Surrogate) != 0; } }
        public bool IsFolder { get { return !IsLink && (Attributes & Directory) != 0; } }
        // App aliases and WSL's sockets, pipes and devices: they aren't files to read
        bool IsSpecial { get { return (Attributes & Device) != 0 || ((Attributes & Reparse) != 0 && ((Tag == 0x8000001B) || (Tag >= 0x80000023 && Tag <= 0x80000026))); } }
        public bool IsFile { get { return !IsLink && !IsFolder && !IsSpecial; } }
        // Kept in the cloud: reading it downloads it
        public bool IsAway { get { return (Attributes & 0x441000) != 0; } }
        public string Kind { get { return IsLink ? "link" : IsFolder ? "dir" : IsFile ? "file" : "other"; } }

        public static double Unix(long time) { return time <= 0 ? 0 : (time - 116444736000000000L) / 1e7; }
        // Nanoseconds since 1970, as digits: a browser would round the number.
        public static string Nanoseconds(long time) { return ((decimal)(time - 116444736000000000L) * 100).ToString("0", CultureInfo.InvariantCulture); }
    }

    // File calls that take a folder's handle and one name in it, and never follow a link.
    public static class NtFile
    {
        public const uint ReadData = 0x1, WriteData = 0x2, ReadAttributes = 0x80, WriteAttributes = 0x100, Delete = 0x10000, ReadControl = 0x20000, WriteDac = 0x40000;
        const uint Synchronize = 0x100000;
        public const uint FolderOnly = 0x1, FileOnly = 0x40;
        const uint SynchronousIo = 0x20, OpenReparsePoint = 0x200000, CompleteIfOplocked = 0x100;
        public const uint OplockBreakInProgress = 0x108;
        const uint CaseInsensitive = 0x40, DontReparse = 0x1000;
        const uint OpenExisting = 1, CreateNew = 2;
        public const uint Encrypted = 0x4000;
        const int LinkDataMax = 16384;

        [StructLayout(LayoutKind.Sequential)]
        struct UnicodeString { public ushort Length, MaximumLength; public IntPtr Buffer; }
        [StructLayout(LayoutKind.Sequential)]
        struct ObjectAttributes { public int Length; public IntPtr Root, Name; public uint Attributes; public IntPtr Security, Quality; }
        [StructLayout(LayoutKind.Sequential)]
        struct IoStatus { public IntPtr Status, Information; }

        [DllImport("ntdll.dll")]
        static extern uint NtCreateFile(out SafeFileHandle handle, uint access, ref ObjectAttributes name, out IoStatus io, IntPtr size,
            uint attributes, uint share, uint disposition, uint options, IntPtr ea, uint eaLength);
        [DllImport("ntdll.dll")]
        static extern uint NtSetInformationFile(SafeFileHandle handle, out IoStatus io, byte[] data, int length, int what);
        [DllImport("ntdll.dll")]
        static extern uint NtQueryInformationFile(SafeFileHandle handle, out IoStatus io, byte[] data, int length, int what);
        [DllImport("ntdll.dll")]
        static extern uint NtQueryVolumeInformationFile(SafeFileHandle handle, out IoStatus io, byte[] data, int length, int what);
        [DllImport("ntdll.dll")]
        static extern uint NtQuerySecurityObject(SafeFileHandle handle, uint what, byte[] data, int length, out int needed);
        [DllImport("ntdll.dll")]
        static extern uint NtSetSecurityObject(SafeFileHandle handle, uint what, byte[] data);
        [DllImport("ntdll.dll")]
        static extern uint NtFsControlFile(SafeFileHandle handle, IntPtr done, IntPtr apc, IntPtr context, out IoStatus io, uint code, byte[] input, int inputLength, byte[] output, int outputLength);
        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool GetFileInformationByHandleEx(SafeFileHandle handle, int what, byte[] data, int length);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        static extern SafeFileHandle CreateFileW(string name, uint access, uint share, IntPtr security, uint creation, uint flags, IntPtr template);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        static extern uint GetFinalPathNameByHandleW(SafeFileHandle handle, StringBuilder path, uint length, uint flags);

        static void Check(uint status) { if ((int)status < 0) throw new NtException(status); }

        static SafeFileHandle Create(SafeFileHandle folder, string name, uint access, uint disposition, uint options, byte[] security, uint attributes)
        {
            uint status;
            return Create(folder, name, access, disposition, options, security, attributes, out status);
        }

        // status: how it went, also when it went well (a success code other than 0 says more).
        static SafeFileHandle Create(SafeFileHandle folder, string name, uint access, uint disposition, uint options, byte[] security, uint attributes, out uint status)
        {
            IntPtr text = Marshal.StringToHGlobalUni(name), nameMemory = Marshal.AllocHGlobal(Marshal.SizeOf(typeof(UnicodeString)));
            GCHandle securityPin = new GCHandle();
            bool held = false;
            try
            {
                UnicodeString s = new UnicodeString();
                s.Length = s.MaximumLength = checked((ushort)(name.Length * 2));
                s.Buffer = text;
                Marshal.StructureToPtr(s, nameMemory, false);
                ObjectAttributes o = new ObjectAttributes();
                o.Length = Marshal.SizeOf(typeof(ObjectAttributes));
                folder.DangerousAddRef(ref held);
                o.Root = folder.DangerousGetHandle();
                o.Name = nameMemory;
                o.Attributes = CaseInsensitive | DontReparse;
                if (security != null)
                {
                    securityPin = GCHandle.Alloc(security, GCHandleType.Pinned);
                    o.Security = securityPin.AddrOfPinnedObject();
                }
                SafeFileHandle handle;
                IoStatus io;
                status = NtCreateFile(out handle, access | Synchronize, ref o, out io, IntPtr.Zero, attributes, 7, disposition, options | SynchronousIo, IntPtr.Zero, 0);
                if ((int)status < 0) { if (handle != null) handle.SetHandleAsInvalid(); throw new NtException(status); }
                return handle;
            }
            finally
            {
                if (held) folder.DangerousRelease();
                if (securityPin.IsAllocated) securityPin.Free();
                Marshal.FreeHGlobal(nameMemory);
                Marshal.FreeHGlobal(text);
            }
        }

        // The entry itself: a link is opened as the link. An empty name opens the folder again.
        // Another program's oplock on it is waited for only briefly (OpenWithoutWaiting).
        public static SafeFileHandle Open(SafeFileHandle folder, string name, uint access, uint options)
        {
            return OpenNotWaiting(folder, name, access, options | OpenReparsePoint, 10);
        }

        // Never blocks on an oplock: Windows answers at once (FILE_COMPLETE_IF_OPLOCKED) and the
        // open is tried again after 50 ms, up to tries times in all, while the program that holds
        // it lets go; then it throws STATUS_OPLOCK_BREAK_IN_PROGRESS (shown as "in use"). A program
        // that never lets go can't hold the server.
        static SafeFileHandle OpenNotWaiting(SafeFileHandle folder, string name, uint access, uint options, int tries)
        {
            for (int attempt = 1; ; attempt++)
            {
                uint status;
                SafeFileHandle handle = Create(folder, name, access, OpenExisting, options | CompleteIfOplocked, null, 0x80, out status);
                if (status != OplockBreakInProgress) return handle;
                handle.Dispose();
                if (attempt >= tries) throw new NtException(status);
                Thread.Sleep(50);
            }
        }

        // A file to read, opened without waiting for a program that holds it (an oplock): then it
        // throws (STATUS_OPLOCK_BREAK_IN_PROGRESS) at once, rather than waiting for that program
        // for as long as it likes.
        public static SafeFileHandle OpenWithoutWaiting(SafeFileHandle folder, string name, uint access, uint options)
        {
            return OpenNotWaiting(folder, name, access, options | OpenReparsePoint, 1);
        }

        // A file kept in the cloud, opened so that Windows fetches it. Only for one just seen to be a file.
        public static SafeFileHandle OpenAway(SafeFileHandle file, uint access) { return OpenNotWaiting(file, "", access, FileOnly, 10); }

        public static SafeFileHandle MakeFile(SafeFileHandle folder, string name, uint access, byte[] security)
        {
            return Create(folder, name, access, CreateNew, FileOnly | OpenReparsePoint, security, 0x80);
        }

        // encrypted: the new file must be (Windows' own encryption, EFS), or it isn't made at all.
        public static SafeFileHandle MakeFile(SafeFileHandle folder, string name, uint access, byte[] security, bool encrypted)
        {
            if (!encrypted) return MakeFile(folder, name, access, security);
            SafeFileHandle made = null;
            bool kept = false;
            try
            {
                made = Create(folder, name, access | ReadData | WriteData | ReadAttributes | Delete, CreateNew, FileOnly | OpenReparsePoint, security, Encrypted);
                kept = (Facts(made).Attributes & Encrypted) != 0;
            }
            catch (NtException e) { if (e.Status == 0xC0000022 || e.Status == 0xC0000035 || e.Status == 0xC0000043) throw; }
            finally
            {
                if (made != null && !kept)
                {
                    try { Remove(made); } catch (NtException) { }
                    made.Dispose();
                }
            }
            if (!kept) throw new ApiException(409, "encrypted", "This file is encrypted, and it can't be kept encrypted there, so nothing was written.");
            return made;
        }

        public static void MakeFolder(SafeFileHandle folder, string name)
        {
            Create(folder, name, ReadAttributes, CreateNew, FolderOnly | OpenReparsePoint, null, 0x80).Dispose();
        }

        // The top folder by its full path, any link in it followed: it is what the settings say.
        public static SafeFileHandle OpenRoot(string path) { return OpenRoot(path, false); }

        // asLink: a link at the end of path is opened as the link, not followed.
        public static SafeFileHandle OpenRoot(string path, bool asLink)
        {
            string full = path.StartsWith(@"\\", StringComparison.Ordinal) ? path : @"\\?\" + path;
            SafeFileHandle handle = CreateFileW(full, ReadAttributes | Synchronize, 7, IntPtr.Zero, 3, 0x02000000u | (asLink ? 0x00200000u : 0u), IntPtr.Zero);
            if (!handle.IsInvalid) return handle;
            int error = Marshal.GetLastWin32Error();
            throw new NtException(error == 5 ? 0xC0000022 : 0xC0000034);
        }

        // Where an open file is, or null when Windows can't say.
        public static string PathOf(SafeFileHandle handle)
        {
            StringBuilder path = new StringBuilder(33000);
            uint length = GetFinalPathNameByHandleW(handle, path, (uint)path.Capacity, 0);
            if (length == 0 || length >= path.Capacity) return null;
            string text = path.ToString();
            if (text.StartsWith(@"\\?\UNC\", StringComparison.Ordinal)) return @"\\" + text.Substring(8);
            return text.StartsWith(@"\\?\", StringComparison.Ordinal) ? text.Substring(4) : text;
        }

        public static FileFacts Facts(SafeFileHandle handle)
        {
            byte[] basic = new byte[40], standard = new byte[24], tag = new byte[8];
            IoStatus io;
            Check(NtQueryInformationFile(handle, out io, basic, basic.Length, 4));
            Check(NtQueryInformationFile(handle, out io, standard, standard.Length, 5));
            FileFacts f = new FileFacts();
            f.Created = BitConverter.ToInt64(basic, 0);
            f.Written = BitConverter.ToInt64(basic, 16);
            f.Changed = BitConverter.ToInt64(basic, 24);
            f.Attributes = BitConverter.ToUInt32(basic, 32);
            f.Size = BitConverter.ToInt64(standard, 8);
            f.Links = BitConverter.ToUInt32(standard, 16);
            if ((f.Attributes & 0x400) != 0)
            {
                Check(NtQueryInformationFile(handle, out io, tag, tag.Length, 35));
                f.Tag = BitConverter.ToUInt32(tag, 4);
            }
            return f;
        }

        // What tells one file from every other: its disk and its number there.
        public static string Identity(SafeFileHandle handle)
        {
            byte[] id = new byte[24];
            if (GetFileInformationByHandleEx(handle, 18, id, id.Length)) return Convert.ToBase64String(id);
            IoStatus io;  // disks without the long number (FAT)
            byte[] number = new byte[8], volume = new byte[64];
            Check(NtQueryInformationFile(handle, out io, number, number.Length, 6));
            uint status = NtQueryVolumeInformationFile(handle, out io, volume, volume.Length, 1);
            if (status != 0x80000005) Check(status);
            return BitConverter.ToUInt32(volume, 8) + ":" + BitConverter.ToInt64(number, 0);
        }

        // What a folder (opened with ReadData) holds. Null once stop says so.
        public static List<FileFacts> Entries(SafeFileHandle folder, int max, Func<bool> stop)
        {
            bool stopped;
            List<FileFacts> found = Entries(folder, max, stop, out stopped);
            return stopped ? null : found;
        }

        // The same, giving what was read before stop said so (then stopped is true).
        public static List<FileFacts> Entries(SafeFileHandle folder, int max, Func<bool> stop, out bool stopped)
        {
            List<FileFacts> found = new List<FileFacts>();
            byte[] data = new byte[64 * 1024];
            bool first = true;
            stopped = false;
            while (true)
            {
                if (stop != null && stop()) { stopped = true; return found; }
                if (!GetFileInformationByHandleEx(folder, first ? 11 : 10, data, data.Length))
                {
                    int error = Marshal.GetLastWin32Error();
                    if (error == 18 || error == 2) return found;  // the end; an empty disk's top folder
                    throw new NtException(error == 5 ? 0xC0000022 : 0xC0000185);
                }
                first = false;
                for (int at = 0; ; )
                {
                    FileFacts f = new FileFacts();
                    f.Name = Encoding.Unicode.GetString(data, at + 104, BitConverter.ToInt32(data, at + 60));
                    f.Created = BitConverter.ToInt64(data, at + 8);
                    f.Written = BitConverter.ToInt64(data, at + 24);
                    f.Changed = BitConverter.ToInt64(data, at + 32);
                    f.Size = BitConverter.ToInt64(data, at + 40);
                    f.Attributes = BitConverter.ToUInt32(data, at + 56);
                    if ((f.Attributes & 0x400) != 0) f.Tag = BitConverter.ToUInt32(data, at + 64);
                    if (f.Name != "." && f.Name != "..") found.Add(f);
                    if (found.Count >= max) return found;
                    int next = BitConverter.ToInt32(data, at);
                    if (next == 0) break;
                    at += next;
                }
            }
        }

        public static bool IgnoresCase(SafeFileHandle folder)
        {
            byte[] flags = new byte[4];
            IoStatus io;
            return (int)NtQueryInformationFile(folder, out io, flags, flags.Length, 71) < 0 || (flags[0] & 1) == 0;
        }

        public static long FreeSpace(SafeFileHandle folder)
        {
            byte[] size = new byte[24];
            IoStatus io;
            if ((int)NtQueryVolumeInformationFile(folder, out io, size, size.Length, 3) < 0) return long.MaxValue;  // the writing will tell
            return BitConverter.ToInt64(size, 8) * BitConverter.ToUInt32(size, 16) * BitConverter.ToUInt32(size, 20);
        }

        // Moves an open file or folder (opened with Delete) into a folder, in one step: without
        // replace it fails if the name is taken.
        public static void Move(SafeFileHandle handle, SafeFileHandle folder, string name, bool replace)
        {
            byte[] text = Encoding.Unicode.GetBytes(name);
            int pointer = IntPtr.Size, start = pointer * 2 + 4;
            byte[] data = new byte[Math.Max(start + text.Length, pointer * 2 + 8)];
            BitConverter.GetBytes(text.Length).CopyTo(data, pointer * 2);
            text.CopyTo(data, start);
            bool held = false;
            IoStatus io;
            try
            {
                folder.DangerousAddRef(ref held);
                long root = folder.DangerousGetHandle().ToInt64();
                Buffer.BlockCopy(BitConverter.GetBytes(root), 0, data, pointer, pointer);
                if (replace)
                {
                    data[0] = 3;  // replace, also while another program reads the old file
                    uint status = NtSetInformationFile(handle, out io, data, data.Length, 65);
                    if ((int)status >= 0) return;
                    if (!NotKnown(status)) throw new NtException(status);
                    data[0] = 1;
                }
                Check(NtSetInformationFile(handle, out io, data, data.Length, 10));
            }
            finally { if (held) folder.DangerousRelease(); }
        }

        // The newer calls, on a disk that doesn't have them (FAT, a share)
        static bool NotKnown(uint status) { return status == 0xC0000003 || status == 0xC000000D || status == 0xC00000BB || status == 0xC0000010; }

        // Removes an open file, an empty folder or a link itself (opened with Delete), at once.
        public static void Remove(SafeFileHandle handle)
        {
            IoStatus io;
            uint status = NtSetInformationFile(handle, out io, BitConverter.GetBytes(0x13), 4, 64);  // also when read-only
            if ((int)status >= 0) return;
            if (!NotKnown(status)) throw new NtException(status);
            Check(NtSetInformationFile(handle, out io, new byte[] { 1 }, 1, 13));
        }

        // Times and attributes; 0 leaves one as it is.
        public static void SetBasics(SafeFileHandle handle, long created, long written, uint attributes)
        {
            byte[] data = new byte[40];
            BitConverter.GetBytes(created).CopyTo(data, 0);
            BitConverter.GetBytes(written).CopyTo(data, 16);
            BitConverter.GetBytes(attributes).CopyTo(data, 32);
            IoStatus io;
            Check(NtSetInformationFile(handle, out io, data, data.Length, 4));
        }

        // The owner (1) or who may use it (4), as Windows writes it down.
        public static byte[] Security(SafeFileHandle handle, uint what)
        {
            byte[] data = new byte[1024];
            int needed;
            uint status = NtQuerySecurityObject(handle, what, data, data.Length, out needed);
            if (status == 0xC0000023)
            {
                data = new byte[needed];
                status = NtQuerySecurityObject(handle, what, data, data.Length, out needed);
            }
            Check(status);
            return data;
        }

        public static void SetAccess(SafeFileHandle handle, byte[] security)
        {
            // Windows drops the "inherited automatically" mark (0x400) unless it is asked for too (0x100)
            if ((security[3] & 4) != 0) security[3] |= 1;
            Check(NtSetSecurityObject(handle, 4, security));
        }

        public static byte[] LinkData(SafeFileHandle link)
        {
            byte[] data = new byte[LinkDataMax];
            IoStatus io;
            Check(NtFsControlFile(link, IntPtr.Zero, IntPtr.Zero, IntPtr.Zero, out io, 0x900A8, null, 0, data, data.Length));
            Array.Resize(ref data, io.Information.ToInt32());
            return data;
        }

        public static void SetLinkData(SafeFileHandle empty, byte[] data)
        {
            IoStatus io;
            Check(NtFsControlFile(empty, IntPtr.Zero, IntPtr.Zero, IntPtr.Zero, out io, 0x900A4, data, data.Length, null, 0));
        }

        // The names of a file's extra streams, such as ":Zone.Identifier:$DATA".
        public static List<string> Streams(SafeFileHandle file)
        {
            List<string> found = new List<string>();
            byte[] data = new byte[64 * 1024];
            IoStatus io;
            if ((int)NtQueryInformationFile(file, out io, data, data.Length, 22) < 0 || io.Information == IntPtr.Zero) return found;
            for (int at = 0; ; )
            {
                string name = Encoding.Unicode.GetString(data, at + 24, BitConverter.ToInt32(data, at + 4));
                if (name != "::$DATA" && name.EndsWith(":$DATA", StringComparison.Ordinal)) found.Add(name);
                int next = BitConverter.ToInt32(data, at);
                if (next == 0) return found;
                at += next;
            }
        }
    }

    // Up to n bytes of an upload; fewer when the sender stopped.
    public delegate byte[] ReadBytes(int n);

    public sealed class Download : IDisposable
    {
        public Stream Stream;
        public long Size;
        public string Name;
        public void Dispose() { Stream.Dispose(); }
    }

    public sealed partial class FileArea
    {
        public const int MaxText = 1024 * 1024;  // the editor's limit
        const int MaxDepth = 64, MaxLinks = 40, Chunk = 64 * 1024;
        const int MaxCount = 100000, MaxCopy = 100000, MaxListing = 50000, MaxLinkParts = 256;
        const double CountSeconds = 3, CopyCountSeconds = 30, ListingSeconds = 10, ListingLinkSeconds = 5;
        const string TextDoing = "write in this folder";

        // The root as it was found at start (or, if it wasn't there yet, when first opened): its
        // final path, which folder it is, and whether it is a disk mounted in a folder. Every
        // request checks that it still is that folder, so a link put in its place (or in place of
        // a folder above it) since then can't send a change somewhere else.
        volatile string rootPath;
        volatile string rootId;  // null until known; "" on a disk that can't say
        bool rootMount, rootPathKnown;
        readonly object pinning = new object();

        // How much one listing reads, and how long it follows links (settable for tests).
        int listingLimit = MaxListing;
        double listingLinkBudget = ListingLinkSeconds;
        public int ListingLimit { get { return listingLimit; } set { listingLimit = value; } }
        public double ListingLinkBudget { get { return listingLinkBudget; } set { listingLinkBudget = value; } }
        readonly object copying = new object();
        static readonly Regex Reserved = new Regex(@"^(con|prn|aux|nul|conin\$|conout\$|(com|lpt)[1-9\u00B9\u00B2\u00B3])( *\.|$)", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

        public FileArea(string root)
        {
            // "D:" alone would mean the folder last used on that disk
            rootPath = Regex.IsMatch(root, "^[A-Za-z]:$") ? root + @"\" : Path.GetFullPath(root);
            try { Pin(); }
            catch (NtException) { }  // not there: each request says so (and learns it once it is)
            catch (ApiException) { }  // a link: each request refuses it
        }

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
        static extern int GetLongPathNameW(string shortPath, StringBuilder longPath, int size);

        // The configured path with short (8.3) names written out, as Windows gives a final path.
        static string LongPath(string path)
        {
            if (path.IndexOf('~') < 0) return path;
            StringBuilder sb = new StringBuilder(33000);
            int n = GetLongPathNameW(path, sb, sb.Capacity);
            return n > 0 && n < sb.Capacity ? sb.ToString() : path;
        }

        static bool SamePath(string a, string b) { return string.Equals(a.TrimEnd('\\'), b.TrimEnd('\\'), StringComparison.OrdinalIgnoreCase); }

        // A disk mounted in a folder, rather than a link (opened as itself).
        static bool IsVolumeLink(SafeFileHandle link)
        {
            // The whole substitute name must be a bare volume, \??\Volume{GUID}\, so a junction to a
            // folder inside another disk is not taken for a mounted disk.
            try
            {
                byte[] d = NtFile.LinkData(link);
                int off = BitConverter.ToUInt16(d, 8), len = BitConverter.ToUInt16(d, 10);
                string target = Encoding.Unicode.GetString(d, 16 + off, len);
                return System.Text.RegularExpressions.Regex.IsMatch(target,
                    @"\A\\\?\?\\Volume\{[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}\}\\?\z");
            }
            catch (NtException) { return false; }
            catch (ArgumentException) { return false; }
        }

        // What FILE_ROOT is, by the reparse tag on it (attributes: its attributes; the tag counts only
        // with the reparse-point one): "link" for a tag that stands for another place (the rule
        // FileFacts.IsLink uses), "mount" for a mount point, a link too unless it names a whole
        // volume (IsVolumeLink), and "folder" for anything else: no tag, or one that doesn't lead
        // elsewhere, such as OneDrive's cloud files or deduplication. Such a folder is used as it is.
        public static string RootLinkKind(uint attributes, uint tag)
        {
            if ((attributes & 0x400) == 0 || (tag & 0x20000000) == 0) return "folder";
            return tag == 0xA0000003 ? "mount" : "link";
        }

        // Learns the root, never through a link: the root opened as itself must be the configured
        // folder (its final path, so a link in a folder above it is refused too), and not a link
        // itself unless it is a disk mounted in that folder.
        void Pin()
        {
            lock (pinning)
            {
                if (rootId != null) return;
                string wanted = LongPath(rootPath);
                using (SafeFileHandle h = NtFile.OpenRoot(wanted, true))
                {
                    string at = NtFile.PathOf(h);
                    if (at == null || !SamePath(at, wanted)) throw RootIsLink();
                    FileFacts f = NtFile.Facts(h);
                    string kind = RootLinkKind(f.Attributes, f.Tag);
                    bool mount = kind == "mount";
                    if (kind == "link" || (mount && !IsVolumeLink(h))) throw RootIsLink();
                    string id;
                    using (SafeFileHandle disk = mount ? NtFile.OpenRoot(wanted, false) : null)
                    {
                        try { id = NtFile.Identity(disk ?? h); }
                        catch (NtException) { id = ""; }
                    }
                    rootPath = at;
                    rootPathKnown = true;
                    rootMount = mount;
                    rootParts = null;
                    rootId = id;
                }
            }
        }

        static ApiException RootIsLink()
        {
            return new ApiException(403, "outside_root",
                "FILE_ROOT is a link, or goes through one, so SimpleAdmin won't use it. Set FILE_ROOT to the folder the link points to.");
        }

        static ApiException RootChanged()
        {
            return new ApiException(403, "outside_root",
                "The folder SimpleAdmin may use (FILE_ROOT) was moved or replaced (by a link, say) since SimpleAdmin started, so nothing was done. Check that folder, then restart SimpleAdmin.");
        }

        // ---- refusals

        static ApiException NotFound() { return new ApiException(404, "not_found", "There is no such file or folder."); }
        static ApiException Exists() { return new ApiException(409, "exists", "Something with that name is already there."); }
        static ApiException Outside() { return new ApiException(403, "outside_root", "That is outside the folder SimpleAdmin may use (FILE_ROOT)."); }
        static ApiException NotAFolder() { return new ApiException(400, "not_a_folder", "That is a file, not a folder."); }
        static ApiException NotAFile(string message) { return new ApiException(400, "not_a_file", message); }
        static ApiException IntoItself() { return new ApiException(400, "into_itself", "A folder can't go inside itself."); }
        static ApiException IsLink() { return new ApiException(400, "is_link", "This is a link. Open the file it points to and save that instead."); }
        static ApiException NoSpace() { return new ApiException(507, "no_space", "There isn't enough free space."); }
        static ApiException ThroughLink()
        {
            return new ApiException(409, "through_link", "That path goes through a link. Open the folder the link points to and do it there.");
        }
        static ApiException Denied(string doing)
        {
            return new ApiException(403, "permission_denied", "SimpleAdmin's account isn't allowed to " + doing + ". Start it as administrator, or pick another folder.");
        }
        static ApiException InUse(string doing)
        {
            return new ApiException(409, "in_use", "Another program has this open, so SimpleAdmin can't " + doing + ". Close it there and try again.");
        }

        // What to answer when Windows refused; never names a path.
        static ApiException Refusal(NtException e, string doing)
        {
            switch (e.Status)
            {
                case 0xC0000034: case 0xC000003A: case 0xC000000F: case 0xC0000056: case 0xC0000123: return NotFound();
                case 0xC0000022: case 0xC0000061: case 0xC0000121: return Denied(doing);
                case 0xC0000043: case 0xC0000054: case NtFile.OplockBreakInProgress: return InUse(doing);
                case 0xC0000035: return Exists();
                case 0xC0000033: case 0xC0000106: return new ApiException(400, "bad_name", "Windows can't use that name here.");
                case 0xC0000101: return new ApiException(409, "not_empty", "The folder isn't empty.");
                case 0xC00000A2: return new ApiException(403, "read_only", "That disk is read-only.");
                case 0xC000007F: case 0xC0000044: return NoSpace();
                case 0xC00000D4: return new ApiException(400, "other_disk", "That folder is on another disk, so it can't be moved there. Copy it, then delete the original.");
                case 0xC000050B: case 0xC0000280: return ThroughLink();
                case 0xC0000103: return NotAFolder();
                case 0xC00000BA: return NotAFile("Only files can be opened.");
                default: return new ApiException(500, "io_error", "Windows refused: " + e.Words + ".");
            }
        }

        static T Try<T>(string doing, Func<T> work)
        {
            try { return work(); }
            catch (NtException e) { throw Refusal(e, doing); }
        }

        // Reading or writing an open file.
        static T Disk<T>(string doing, Func<T> work)
        {
            try { return work(); }
            catch (UnauthorizedAccessException) { throw Denied(doing); }
            catch (IOException e)
            {
                int code = e.HResult & 0xFFFF;
                if (code == 112 || code == 39) throw NoSpace();
                if (code == 32 || code == 33) throw InUse(doing);
                throw new ApiException(500, "io_error", "Windows refused: " + new Win32Exception(code).Message.Trim().TrimEnd('.') + ".");
            }
        }

        // ---- names and paths

        // A name for something new: Windows' own rules, so that every program can open it.
        static string NewName(string name)
        {
            bool bad = string.IsNullOrEmpty(name) || name.Length > 255 || name.IndexOfAny("/\\:*?\"<>|".ToCharArray()) >= 0
                || name.EndsWith(".", StringComparison.Ordinal) || name.EndsWith(" ", StringComparison.Ordinal) || Reserved.IsMatch(name);
            for (int i = 0; !bad && i < name.Length; i++) bad = name[i] < 32 || name[i] == 127;
            if (bad)
                throw new ApiException(400, "bad_name",
                    "Use a name of 1 to 255 characters without / \\ : * ? \" < > |, that doesn't end with a dot or a space and isn't one Windows keeps for itself (such as CON or NUL).");
            return name;
        }

        static string[] Parts(string rel)
        {
            if (rel == null) throw new ApiException(400, "bad_path", "The path must be text.");
            if (rel.Length == 0) return new string[0];
            string[] parts = rel.Split('/');
            foreach (string part in parts)
                if (part.Length == 0 || part.Length > 255 || part == "." || part == ".." || part.IndexOfAny(new char[] { '\\', ':', '\0' }) >= 0)
                    throw new ApiException(400, "bad_path", "That path isn't allowed.");
            return parts;
        }

        static string[] Parent(string[] parts)
        {
            if (parts.Length == 0) throw new ApiException(400, "bad_path", "That can't be done to the top folder.");
            string[] above = new string[parts.Length - 1];
            Array.Copy(parts, above, above.Length);
            return above;
        }

        // Where a link leads: its parts below the root, or null when that is outside (or more than
        // MaxLinkParts folders deep). text is what the link says, folder the parts of the folder it is in.
        public static string[] LinkParts(string text, bool relative, string root, string[] folder)
        {
            List<string> parts = new List<string>();
            string top = root.TrimEnd('\\');
            if (relative && !text.StartsWith(@"\", StringComparison.Ordinal)) parts.AddRange(folder);
            else
            {
                if (relative) text = root.Length > 1 && root[1] == ':' ? root.Substring(0, 2) + text : "";
                else if (text.StartsWith(@"\??\", StringComparison.Ordinal)) text = text.Substring(4);
                if (!Regex.IsMatch(text, @"^[A-Za-z]:\\")) return null;  // a server, or a disk without a letter
                string whole = text.TrimEnd('\\') + @"\";
                if (!whole.StartsWith(top + @"\", StringComparison.OrdinalIgnoreCase)) return null;
                text = whole.Substring(top.Length + 1);
            }
            foreach (string part in text.Split('\\'))
            {
                if (part.Length == 0 || part == ".") continue;
                if (part != "..") { if (part.IndexOfAny(new char[] { '/', ':', '\0' }) >= 0) return null; parts.Add(part); }
                else if (parts.Count == 0) return null;
                else parts.RemoveAt(parts.Count - 1);
                if (parts.Count > MaxLinkParts) return null;  // deeper than any real folder: never walked
            }
            return parts.ToArray();
        }

        string[] TargetOf(SafeFileHandle link, string[] folder)
        {
            byte[] d;
            try { d = NtFile.LinkData(link); }
            catch (NtException) { return null; }
            uint tag = d.Length < 16 ? 0 : BitConverter.ToUInt32(d, 0);
            if (tag != 0xA000000C && tag != 0xA0000003) return null;
            int names = tag == 0xA000000C ? 20 : 16, at = names + BitConverter.ToUInt16(d, 8), length = BitConverter.ToUInt16(d, 10);
            if (at + length > d.Length) return null;
            bool relative = tag == 0xA000000C && (d[16] & 1) != 0;
            string text = Encoding.Unicode.GetString(d, at, length);
            return LinkParts(relative ? text : LongForm(text), relative, rootPath, folder);
        }

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
        static extern int GetShortPathNameW(string longPath, StringBuilder shortPath, int size);

        // The root's folders by their own names, and by their short (8.3) names, learnt once from the
        // root (set by the administrator): a path from outside is never looked up on the disk, so a
        // link planted on the way can't make Windows ask a server.
        string[] rootParts, rootShortParts;

        string[] RootShortParts()
        {
            if (rootParts != null) return rootShortParts;
            string[] parts = rootPath.TrimEnd('\\').Split('\\');
            string[] shorts = new string[parts.Length];
            string sofar = parts[0];
            shorts[0] = parts[0];
            bool local = Regex.IsMatch(rootPath, @"^[A-Za-z]:\\");
            for (int i = 1; i < parts.Length; i++)
            {
                sofar += @"\" + parts[i];
                StringBuilder sb = new StringBuilder(33000);
                int n = local ? GetShortPathNameW(sofar, sb, sb.Capacity) : 0;
                string got = n > 0 && n < sb.Capacity ? sb.ToString() : null;
                shorts[i] = got == null ? parts[i] : got.Substring(got.LastIndexOf('\\') + 1);
            }
            rootShortParts = shorts;
            rootParts = parts;
            return shorts;
        }

        // A full path whose folders down to the root are named by their short (8.3) names, as
        // C:\Users\RUNNER~1\... for C:\Users\runneradmin\..., written with the root's own names, so it
        // compares with the root. Any other path is given back as it is.
        string LongForm(string path)
        {
            if (path == null || path.IndexOf('~') < 0) return path;
            string prefix = path.StartsWith(@"\??\", StringComparison.Ordinal) ? @"\??\" : "";
            string[] parts = path.Substring(prefix.Length).Split('\\');
            string[] shorts = RootShortParts();
            if (parts.Length < rootParts.Length) return path;
            for (int i = 0; i < rootParts.Length; i++)
            {
                if (!string.Equals(parts[i], rootParts[i], StringComparison.OrdinalIgnoreCase)
                    && !string.Equals(parts[i], shorts[i], StringComparison.OrdinalIgnoreCase)) return path;
            }
            string[] rest = new string[parts.Length - rootParts.Length];
            Array.Copy(parts, rootParts.Length, rest, 0, rest.Length);
            string root = string.Join(@"\", rootParts);
            return prefix + (rest.Length == 0 ? root + @"\" : root + @"\" + string.Join(@"\", rest));
        }

        // The parts of rel with every link on the way (and at the end) followed. Refuses one that
        // leads outside, and gives what is there.
        string[] Follow(string[] parts, string doing, out FileFacts facts) { return Follow(parts, doing, out facts, 0); }

        // until (Clock.Monotonic), when not 0: it gives up then (404).
        string[] Follow(string[] parts, string doing, out FileFacts facts, double until)
        {
            int links = 0;
            while (true)
            {
                SafeFileHandle here = OpenRoot(doing);
                try
                {
                    facts = Try(doing, delegate { return NtFile.Facts(here); });
                    string[] onward = null;
                    for (int i = 0; i < parts.Length; i++)
                    {
                        if (!facts.IsFolder) throw NotAFolder();
                        if (until > 0 && Clock.Monotonic() > until) throw NotFound();
                        string part = parts[i];
                        SafeFileHandle above = here;
                        here = Try(doing, delegate { return NtFile.Open(above, part, NtFile.ReadAttributes, 0); });
                        above.Dispose();
                        facts = Try(doing, delegate { return NtFile.Facts(here); });
                        if (!facts.IsLink) continue;
                        if (++links > MaxLinks) throw NotFound();
                        string[] folder = new string[i];
                        Array.Copy(parts, folder, i);
                        string[] target = TargetOf(here, folder);
                        if (target == null) throw Outside();
                        List<string> all = new List<string>(target);
                        for (int rest = i + 1; rest < parts.Length; rest++) all.Add(parts[rest]);
                        onward = all.ToArray();
                        break;
                    }
                    if (onward == null) return parts;
                    parts = onward;
                }
                finally { here.Dispose(); }
            }
        }

        // The root, checked to be the folder it was at start: not a link now, the same final path
        // and the same folder (its identity).
        SafeFileHandle OpenRoot(string doing)
        {
            if (rootId == null) Try(doing, delegate { Pin(); return 0; });
            string id = rootId, path = rootPath;  // id first: once it is set, so is the rest
            SafeFileHandle h = Try(doing, delegate { return NtFile.OpenRoot(path, true); });
            try
            {
                FileFacts f = Try(doing, delegate { return NtFile.Facts(h); });
                if (rootPathKnown)
                {
                    // where the root itself is (not followed), so a link above it is caught too
                    string at = NtFile.PathOf(h);
                    if (at == null || !SamePath(at, path)) throw RootChanged();
                }
                string kind = RootLinkKind(f.Attributes, f.Tag);
                if (kind != "folder")
                {
                    // only a disk mounted there at start is gone through, to that disk
                    if (!rootMount || kind != "mount" || !IsVolumeLink(h)) throw RootChanged();
                    SafeFileHandle followed = Try(doing, delegate { return NtFile.OpenRoot(path, false); });
                    h.Dispose();
                    h = followed;
                }
                else if (rootMount) throw RootChanged();
                if (id.Length > 0 && Try(doing, delegate { return NtFile.Identity(h); }) != id) throw RootChanged();
                return h;
            }
            catch (Exception) { h.Dispose(); throw; }
        }

        // The folder at parts, opened from the root one at a time without following a link. ids gets
        // the identity of every folder on the way, the last one included.
        SafeFileHandle Folder(string[] parts, string doing, HashSet<string> ids)
        {
            SafeFileHandle here = OpenRoot(doing);
            try
            {
                for (int i = 0; ; i++)
                {
                    if (ids != null) ids.Add(Try(doing, delegate { return NtFile.Identity(here); }));
                    if (i == parts.Length) return here;
                    string part = parts[i];
                    SafeFileHandle above = here;
                    here = Try(doing, delegate { return NtFile.Open(above, part, NtFile.ReadAttributes, 0); });
                    above.Dispose();
                    FileFacts facts = Try(doing, delegate { return NtFile.Facts(here); });
                    if (facts.IsLink)
                    {
                        string[] folder = new string[i];
                        Array.Copy(parts, folder, i);
                        throw TargetOf(here, folder) == null ? Outside() : ThroughLink();
                    }
                    if (!facts.IsFolder) throw NotAFolder();
                }
            }
            catch (Exception) { here.Dispose(); throw; }
        }

        // The folder rel, as a change opens it.
        public SafeFileHandle OpenFolder(string rel) { return Folder(Parts(rel), "open this folder", null); }

        static List<FileFacts> Entries(SafeFileHandle folder, int max, Func<bool> stop)
        {
            using (SafeFileHandle reading = NtFile.Open(folder, "", NtFile.ReadData, NtFile.FolderOnly)) return NtFile.Entries(reading, max, stop);
        }

        static List<FileFacts> Entries(SafeFileHandle folder, int max, Func<bool> stop, out bool stopped)
        {
            using (SafeFileHandle reading = NtFile.Open(folder, "", NtFile.ReadData, NtFile.FolderOnly)) return NtFile.Entries(reading, max, stop, out stopped);
        }

        static bool Under(string path, string top)
        {
            return path.Length > top.Length && path.StartsWith(top, StringComparison.OrdinalIgnoreCase) && path[top.Length] == '\\';
        }

        // A full path as Files names it ("Windows/explorer.exe"), or null when it isn't below the root.
        public string PathOf(string full)
        {
            if (string.IsNullOrEmpty(full)) return null;
            full = LongForm(full);
            string top = rootPath.TrimEnd('\\'), path = full.TrimEnd('\\');
            return Under(path, top) ? path.Substring(top.Length + 1).Replace('\\', '/') : null;
        }

        // Where an open folder is, below the root.
        string Rel(SafeFileHandle folder)
        {
            string path = NtFile.PathOf(folder);
            if (path != null && string.Equals(path.TrimEnd('\\'), rootPath.TrimEnd('\\'), StringComparison.OrdinalIgnoreCase)) return "";
            string rel = PathOf(path);
            if (rel == null) throw Outside();
            return rel;
        }

        static string Join(string folder, string name) { return folder.Length == 0 ? name : folder + "/" + name; }

        string RootName()
        {
            string top = rootPath.TrimEnd('\\');
            return top.Substring(top.LastIndexOf('\\') + 1);
        }

        static OrderedDictionary Obj(params object[] pairs)
        {
            OrderedDictionary d = new OrderedDictionary();
            for (int i = 0; i + 1 < pairs.Length; i += 2) d[(string)pairs[i]] = pairs[i + 1];
            return d;
        }

        // ---- reading

        // An entry of the folder rel as it is shown: a link inside the root takes its target's type,
        // size and time, so a folder link opens. linkTo is then where it leads.
        // until (Clock.Monotonic), when not 0: a link not followed by then is shown as a link.
        FileFacts Shown(FileFacts entry, SafeFileHandle folder, string rel, out string linkTo, double until)
        {
            linkTo = null;
            if (!entry.IsLink) return entry;
            if (until > 0 && Clock.Monotonic() >= until) return entry;
            try
            {
                string[] target;
                using (SafeFileHandle link = NtFile.Open(folder, entry.Name, NtFile.ReadAttributes, 0)) target = TargetOf(link, Parts(rel));
                if (target == null) return entry;
                FileFacts facts;
                linkTo = string.Join("/", Follow(target, "read this", out facts, until));
                return facts;
            }
            catch (NtException) { return entry; }
            catch (ApiException) { return entry; }
        }

        public OrderedDictionary Listing(string rel)
        {
            const string doing = "open this folder";
            FileFacts facts;
            string[] parts = Follow(Parts(rel), doing, out facts);
            if (!facts.IsFolder) throw NotAFolder();
            using (SafeFileHandle folder = Folder(parts, doing, null))
            {
                string path = Rel(folder);
                // At most MaxListing entries, read in at most ListingSeconds; links are followed for
                // ListingLinkSeconds in all, then shown as links: a folder another account filled
                // can't hold the server.
                double start = Clock.Monotonic();
                bool stopped = false;
                List<FileFacts> found = Try(doing, delegate
                {
                    bool late;
                    List<FileFacts> got = Entries(folder, listingLimit + 1, delegate { return Clock.Monotonic() - start > ListingSeconds; }, out late);
                    stopped = late;
                    return got;
                });
                bool truncated = stopped || found.Count > listingLimit;
                if (found.Count > listingLimit) found.RemoveRange(listingLimit, found.Count - listingLimit);
                List<OrderedDictionary> entries = new List<OrderedDictionary>();
                foreach (FileFacts entry in found)
                {
                    string linkTo;
                    FileFacts f = Shown(entry, folder, path, out linkTo, start + listingLinkBudget);
                    entries.Add(Obj("name", entry.Name, "type", f.Kind, "size", f.IsFile ? f.Size : 0, "mtime", FileFacts.Unix(f.Written),
                        "link", entry.IsLink, "link_to", linkTo, "hidden", entry.IsHidden));
                }
                entries.Sort(delegate(OrderedDictionary a, OrderedDictionary b)
                {
                    int order = ((string)a["type"] == "dir" ? 0 : 1).CompareTo((string)b["type"] == "dir" ? 0 : 1);
                    if (order == 0) order = CompareNames((string)a["name"], (string)b["name"]);
                    return order;
                });
                return Obj("path", path, "entries", entries, "root_name", RootName(), "fold_case", NtFile.IgnoresCase(folder), "truncated", truncated);
            }
        }

        static int CompareNames(string a, string b)
        {
            int order = string.Compare(a, b, StringComparison.OrdinalIgnoreCase);
            return order != 0 ? order : string.CompareOrdinal(a, b);
        }

        // A file for reading, reached through any links inside the root.
        FileStream OpenFile(string rel, string refusal, out FileFacts facts)
        {
            const string doing = "read this file";
            string[] parts = Follow(Parts(rel), doing, out facts);
            if (!facts.IsFile) throw NotAFile(refusal);
            using (SafeFileHandle folder = Folder(Parent(parts), doing, null))
            {
                string name = parts[parts.Length - 1];
                SafeFileHandle handle = Try(doing, delegate { return NtFile.Open(folder, name, NtFile.ReadData | NtFile.ReadAttributes, NtFile.FileOnly); });
                try
                {
                    facts = Try(doing, delegate { return NtFile.Facts(handle); });
                    if (facts.IsLink) throw ThroughLink();  // swapped since
                    if (!facts.IsFile) throw NotAFile(refusal);
                    if (facts.IsAway)
                    {
                        SafeFileHandle fetched = Try(doing, delegate { return NtFile.OpenAway(handle, NtFile.ReadData | NtFile.ReadAttributes); });
                        handle.Dispose();
                        handle = fetched;
                    }
                    return new FileStream(handle, FileAccess.Read, 1, false);
                }
                catch (Exception) { handle.Dispose(); throw; }
            }
        }

        public Download OpenDownload(string rel)
        {
            FileFacts facts;
            Download d = new Download();
            d.Stream = OpenFile(rel, "Only files can be downloaded.", out facts);
            d.Size = facts.Size;
            d.Name = rel.Substring(rel.LastIndexOf('/') + 1);
            return d;
        }

        // Up to max bytes from the start.
        static byte[] ReadUpTo(Stream stream, int max)
        {
            byte[] data = new byte[max];
            int got = 0, n;
            while (got < max && (n = stream.Read(data, got, max - got)) > 0) got += n;
            Array.Resize(ref data, got);
            return data;
        }

        public OrderedDictionary ReadText(string rel)
        {
            FileFacts facts;
            byte[] data;
            string id;
            using (FileStream stream = OpenFile(rel, "Only files can be opened.", out facts))
            {
                id = Try("read this file", delegate { return NtFile.Identity(stream.SafeFileHandle); });
                if (facts.Size <= MaxText) data = Disk("read this file", delegate { return ReadUpTo(stream, MaxText + 1); });
                else data = null;
            }
            if (data == null || data.Length > MaxText) throw new ApiException(413, "too_large", "Files over 1 MB can't be edited here.");
            string text;
            try { text = new UTF8Encoding(false, true).GetString(data); }
            catch (DecoderFallbackException) { text = "\0"; }
            if (text.IndexOf('\0') >= 0) throw new ApiException(415, "not_text", "This isn't a UTF-8 text file, so it can't be edited here.");
            return Obj("text", text, "mtime_ns", FileFacts.Nanoseconds(facts.Written), "size", facts.Size, "file_id", id);
        }

        // ---- changing

        public void MakeFolder(string rel, string name)
        {
            NewName(name);
            const string doing = "create a folder here";
            using (SafeFileHandle folder = Folder(Parts(rel), doing, null)) Try(doing, delegate { NtFile.MakeFolder(folder, name); return 0; });
        }

        public void NewFile(string rel, string name)
        {
            NewName(name);
            const string doing = "create a file here";
            using (SafeFileHandle folder = Folder(Parts(rel), doing, null)) Try(doing, delegate { NtFile.MakeFile(folder, name, NtFile.ReadAttributes, null).Dispose(); return 0; });
        }

        public void Rename(string rel, string newName)
        {
            string[] parts = Parts(rel), above = Parent(parts);
            NewName(newName);
            const string doing = "rename this";
            using (SafeFileHandle folder = Folder(above, doing, null))
            using (SafeFileHandle entry = Try(doing, delegate { return NtFile.Open(folder, parts[parts.Length - 1], NtFile.Delete | NtFile.ReadAttributes, 0); }))
                Try(doing, delegate { NtFile.Move(entry, folder, newName, false); return 0; });
        }

        public void Delete(string rel)
        {
            string[] parts = Parts(rel), above = Parent(parts);
            const string doing = "delete this";
            string name = parts[parts.Length - 1];
            using (SafeFileHandle folder = Folder(above, doing, null))
                Try(doing, delegate
                {
                    CheckDepth(folder, name, 0, "delete");  // all of it first, so a refusal deletes nothing
                    RemoveAt(folder, name, 0);
                    return 0;
                });
        }

        static void CheckDepth(SafeFileHandle folder, string name, int depth, string what)
        {
            if (depth > MaxDepth) throw new ApiException(400, "too_deep", "This folder is nested too deeply to " + what + " here.");
            using (SafeFileHandle h = NtFile.Open(folder, name, NtFile.ReadAttributes, 0))
            {
                if (!NtFile.Facts(h).IsFolder) return;
                foreach (FileFacts f in Entries(h, int.MaxValue, null)) if (f.IsFolder) CheckDepth(h, f.Name, depth + 1, what);
            }
        }

        static void RemoveAt(SafeFileHandle folder, string name, int depth)
        {
            if (depth > MaxDepth) throw new ApiException(400, "too_deep", "This folder is nested too deeply to delete here.");
            using (SafeFileHandle h = NtFile.Open(folder, name, NtFile.Delete | NtFile.ReadAttributes, 0))
            {
                if (NtFile.Facts(h).IsFolder)
                    foreach (FileFacts f in Entries(h, int.MaxValue, null))
                    {
                        try { RemoveAt(h, f.Name, depth + 1); }
                        catch (NtException e) { if (Refusal(e, "").Code != "not_found") throw; }  // gone already
                    }
                NtFile.Remove(h);
            }
        }

        static string TempName() { return ".sa-" + Guid.NewGuid().ToString("N").Substring(0, 16) + ".tmp"; }

        // A virus scanner may hold a file for a moment just after it was written.
        static void Place(SafeFileHandle temporary, SafeFileHandle folder, string name, bool replace)
        {
            for (int attempt = 0; ; attempt++)
            {
                try { NtFile.Move(temporary, folder, name, replace); return; }
                catch (NtException e)
                {
                    if (attempt >= 15 || (e.Status != 0xC0000022 && e.Status != 0xC0000043)) throw;
                }
                Thread.Sleep(50);
            }
        }

        // What is at name in the folder, or null.
        static FileFacts FactsAt(SafeFileHandle folder, string name)
        {
            try { using (SafeFileHandle h = NtFile.Open(folder, name, NtFile.ReadAttributes, 0)) return NtFile.Facts(h); }
            catch (NtException e)
            {
                if (Refusal(e, "").Code == "not_found") return null;
                throw;
            }
        }

        // The file at name, opened once for replacing it. Refused here when it is read-only, or open
        // in a program that doesn't share it.
        static SafeFileHandle OpenToReplace(SafeFileHandle folder, string name, string doing)
        {
            return Try(doing, delegate { return NtFile.Open(folder, name, NtFile.WriteData | NtFile.Delete | NtFile.ReadControl | NtFile.ReadAttributes, NtFile.FileOnly); });
        }

        // Writes a temporary file with write, then puts it at name in one step. A file it replaces
        // keeps who may use it (set before anything is written), its attributes, encryption and when it
        // was made; with streams (an edit of the same content) also its extra streams, such as the mark
        // that it was downloaded, which Windows warns by. oldFile, when given, is the old file as the
        // caller checked it: who may use it and its streams are taken from that very file, never from
        // whatever is at the name by now; it is closed here before the new file takes its place. The
        // answer's Id is the new file's.
        FileFacts WriteInto(SafeFileHandle folder, string name, FileFacts old, SafeFileHandle oldFile, bool streams, bool replace, string doing, Action<Stream> write)
        {
            byte[] access = null;
            SafeFileHandle temporary;
            try
            {
                if (old != null && oldFile == null) oldFile = OpenToReplace(folder, name, doing);
                SafeFileHandle was = oldFile;
                if (was != null) access = Try(doing, delegate { return NtFile.Security(was, 4); });
                temporary = Try(doing, delegate
                {
                    return NtFile.MakeFile(folder, TempName(), NtFile.WriteData | NtFile.ReadAttributes | NtFile.WriteAttributes | NtFile.Delete | NtFile.WriteDac, access,
                        old != null && (old.Attributes & NtFile.Encrypted) != 0);
                });
                try
                {
                    if (access != null) Try(doing, delegate { NtFile.SetAccess(temporary, access); return 0; });  // exactly as it was
                    if (was != null && streams) CopyStreams(was, temporary, true, delegate { });
                }
                catch (Exception)
                {
                    try { NtFile.Remove(temporary); } catch (NtException) { }
                    temporary.Dispose();
                    throw;
                }
            }
            finally { if (oldFile != null) oldFile.Dispose(); }
            bool placed = false;
            using (FileStream stream = new FileStream(temporary, FileAccess.Write, 1, false))
            {
                try
                {
                    write(stream);
                    Disk(doing, delegate { stream.Flush(true); return 0; });
                    return Try(doing, delegate
                    {
                        // Setting the time also keeps Windows from changing it again when the file closes
                        NtFile.SetBasics(temporary, old == null ? 0 : old.Created, DateTime.UtcNow.ToFileTimeUtc(), old == null ? 0 : KeptAttributes(old));
                        Place(temporary, folder, name, replace);
                        placed = true;
                        FileFacts now = NtFile.Facts(temporary);
                        now.Id = NtFile.Identity(temporary);
                        return now;
                    });
                }
                finally
                {
                    if (!placed) { try { NtFile.Remove(temporary); } catch (NtException) { } }
                }
            }
        }

        // Read-only, hidden, system, archive and not-indexed; 0x80 (nothing special) when none.
        static uint KeptAttributes(FileFacts f)
        {
            uint kept = f.Attributes & 0x2027;
            return kept == 0 ? 0x80 : kept;
        }

        // Streams length bytes from read (which throws once it may not go on) into the folder rel as name. A short one leaves nothing behind.
        public void Upload(string rel, string name, long length, ReadBytes read, bool overwrite)
        {
            NewName(name);
            using (SafeFileHandle folder = Folder(Parts(rel), TextDoing, null))
            {
                FileFacts old = Try(TextDoing, delegate { return FactsAt(folder, name); });
                if (old != null && (old.Attributes & 0x10) != 0) throw new ApiException(409, "is_folder", "A folder with that name is already there.");
                if (old != null && !overwrite) throw new ApiException(409, "exists", "A file with that name is already there.");
                if (NtFile.FreeSpace(folder) < length) throw new ApiException(507, "no_space", "There isn't enough free space for this file.");
                WriteInto(folder, name, old != null && old.IsFile ? old : null, null, false, overwrite, old == null ? TextDoing : "replace this file", delegate(Stream stream)
                {
                    long left = length;
                    while (left > 0)
                    {
                        byte[] chunk = read((int)Math.Min(left, Chunk));
                        if (chunk == null || chunk.Length == 0) throw new ApiException(400, "cut_short", "The upload was cut short.");
                        Disk(TextDoing, delegate { stream.Write(chunk, 0, chunk.Length); return 0; });
                        left -= chunk.Length;
                    }
                    read(0);  // a last look at whether it may still go on, before it is put in place
                });
            }
        }

        // Saves text at rel. expect {mtime_ns, size, file_id} must match the file on disk (file_id
        // only when sent); null saves anyway.
        public OrderedDictionary WriteText(string rel, string text, object expect)
        {
            byte[] data = Encoding.UTF8.GetBytes(text);
            if (data.Length > MaxText) throw new ApiException(413, "too_large", "Files over 1 MB can't be saved here.");
            string[] parts = Parts(rel), above = Parent(parts);
            string name = parts[parts.Length - 1];
            using (SafeFileHandle folder = Folder(above, TextDoing, null))
            {
                FileFacts old = Try(TextDoing, delegate { return FactsAt(folder, name); });
                if (old != null && old.IsLink) throw IsLink();
                if (old != null && !old.IsFile) throw NotAFile("Only files can be saved.");
                if (old == null) NewName(name);
                // The file is opened once: what is checked below is what the save takes who may use
                // it and its streams from, so another file put at the name meanwhile is refused.
                SafeFileHandle file = old == null ? null : OpenToReplace(folder, name, "change this file");
                try
                {
                    string id = null;
                    if (file != null)
                    {
                        old = Try(TextDoing, delegate { return NtFile.Facts(file); });
                        if (old.IsLink) throw IsLink();
                        if (!old.IsFile) throw NotAFile("Only files can be saved.");
                        id = Try(TextDoing, delegate { return NtFile.Identity(file); });
                    }
                    if (expect != null)
                    {
                        IDictionary d = expect as IDictionary;
                        if (d == null || old == null || Convert.ToString(d["mtime_ns"], CultureInfo.InvariantCulture) != FileFacts.Nanoseconds(old.Written)
                            || Convert.ToString(d["size"], CultureInfo.InvariantCulture) != old.Size.ToString(CultureInfo.InvariantCulture)
                            || (d.Contains("file_id") && Convert.ToString(d["file_id"], CultureInfo.InvariantCulture) != id))
                            throw new ApiException(409, "changed", "The file has changed on disk since it was opened.");
                    }
                    FileFacts now = WriteInto(folder, name, old, file, true, true, old == null ? TextDoing : "change this file",
                        delegate(Stream stream) { Disk(TextDoing, delegate { stream.Write(data, 0, data.Length); return 0; }); });
                    return Obj("mtime_ns", FileFacts.Nanoseconds(now.Written), "size", now.Size, "file_id", now.Id);
                }
                finally { if (file != null) file.Dispose(); }
            }
        }

        // ---- move, copy, properties

        // Moves the entry rel into the folder to, as name (default: its own). Never replaces.
        public void Move(string rel, string to, string name)
        {
            const string doing = "move this";
            string[] parts = Parts(rel), above = Parent(parts), into = Parts(to);
            string from = parts[parts.Length - 1];
            if (!string.IsNullOrEmpty(name)) NewName(name);
            using (SafeFileHandle source = Folder(above, doing, null))
            using (SafeFileHandle entry = Try(doing, delegate { return NtFile.Open(source, from, NtFile.Delete | NtFile.ReadAttributes, 0); }))
            {
                HashSet<string> way = new HashSet<string>();
                using (SafeFileHandle folder = Folder(into, "move into this folder", way))
                    Try(doing, delegate
                    {
                        if (NtFile.Facts(entry).IsFolder && way.Contains(NtFile.Identity(entry))) throw IntoItself();
                        // its own name as the disk has it, not as the request spells it
                        string own = NtFile.PathOf(entry);
                        string target = !string.IsNullOrEmpty(name) ? name : own == null ? from : own.Substring(own.LastIndexOf('\\') + 1);
                        NtFile.Move(entry, folder, target, false);
                        return 0;
                    });
            }
        }

        // Copies the entry rel (a file, a folder with everything in it, or a link as a link) into the
        // folder to, as name. Built under a temporary name and put in place at the end. The answer is
        // how many files with other names (hard links) were left out: as administrator one could be a
        // system file linked into another account's folder.
        public int Copy(string rel, string to, string name, Action activity)
        {
            if (!Monitor.TryEnter(copying)) throw new ApiException(409, "busy", "Another copy is still running. Try again when it has finished.");
            try { return CopyNow(rel, to, name, activity ?? delegate { }); }
            finally { Monitor.Exit(copying); }
        }

        int CopyNow(string rel, string to, string name, Action activity)
        {
            const string doing = "copy this", into = "copy into this folder";
            string[] parts = Parts(rel), above = Parent(parts), target = Parts(to);
            string from = parts[parts.Length - 1];
            string wanted = string.IsNullOrEmpty(name) ? from : NewName(name);
            using (SafeFileHandle source = Folder(above, doing, null))
            {
                FileFacts facts = Try(doing, delegate { return FactsAt(source, from); });
                if (facts == null) throw NotFound();
                if (facts.Kind == "other") throw NotAFile("Only files, folders and links can be copied.");
                HashSet<string> way = new HashSet<string>();
                using (SafeFileHandle folder = Folder(target, into, way))
                {
                    if (facts.IsFolder)
                    {
                        string id = Try(doing, delegate { using (SafeFileHandle h = NtFile.Open(source, from, NtFile.ReadAttributes, 0)) return NtFile.Identity(h); });
                        if (way.Contains(id)) throw IntoItself();
                    }
                    if (Try(into, delegate { return FactsAt(folder, wanted); }) != null) throw Exists();
                    long need = facts.Size;
                    if (facts.IsFolder)
                    {
                        Try("read everything in this folder", delegate { CheckDepth(source, from, 0, "copy"); return 0; });
                        Count count = new Count(MaxCopy, CopyCountSeconds);
                        Try(doing, delegate { using (SafeFileHandle h = NtFile.Open(source, from, NtFile.ReadAttributes, 0)) count.Add(h, 0); return 0; });
                        if (count.Partial)
                            throw new ApiException(400, "too_many",
                                "This folder holds too much to copy here (over " + MaxCopy + " items, or unreadable parts). Copy it in parts, or use the terminal.");
                        need = count.Bytes;
                    }
                    if (NtFile.FreeSpace(folder) < need) throw new ApiException(507, "no_space", "There isn't enough free space for the copy.");
                    string temporary = TempName();
                    int leftOut = 0;
                    bool placed = false;
                    try
                    {
                        if (!CopyEntry(source, from, folder, temporary, 0, activity, ref leftOut))
                            throw new ApiException(409, "hard_link", "This file has other names (hard links), so it may be a system file linked in. Copy it in the terminal if you are sure.");
                        activity();  // it throws once the copy may not go on
                        Try(into, delegate
                        {
                            using (SafeFileHandle h = NtFile.Open(folder, temporary, NtFile.Delete, 0)) Place(h, folder, wanted, false);
                            return 0;
                        });
                        placed = true;
                    }
                    finally
                    {
                        if (!placed) { try { RemoveAt(folder, temporary, 0); } catch (NtException) { } catch (ApiException) { } }
                    }
                    return leftOut;
                }
            }
        }

        // False for a file that was left out because it has other names.
        static bool CopyEntry(SafeFileHandle source, string from, SafeFileHandle folder, string name, int depth, Action activity, ref int leftOut)
        {
            const string doing = "read everything in this", into = "copy into this folder";
            if (depth > MaxDepth) throw new ApiException(400, "too_deep", "This folder is nested too deeply to copy here.");
            using (SafeFileHandle old = Try(doing, delegate { return NtFile.Open(source, from, NtFile.ReadAttributes, 0); }))
            {
                FileFacts facts = Try(doing, delegate { return NtFile.Facts(old); });
                if (facts.IsLink) { CopyLink(old, folder, name, (facts.Attributes & 0x10) != 0); return true; }
                if (facts.IsFolder)
                {
                    Try(into, delegate { NtFile.MakeFolder(folder, name); return 0; });
                    using (SafeFileHandle made = Try(into, delegate { return NtFile.Open(folder, name, NtFile.ReadAttributes | NtFile.WriteAttributes, NtFile.FolderOnly); }))
                    {
                        foreach (FileFacts f in Try(doing, delegate { return Entries(old, int.MaxValue, null); }))
                            if (f.Kind != "other" && !CopyEntry(old, f.Name, made, f.Name, depth + 1, activity, ref leftOut)) leftOut++;
                        Try(into, delegate { NtFile.SetBasics(made, 0, 0, KeptAttributes(facts)); return 0; });
                    }
                    return true;
                }
                if (!facts.IsFile) return true;
            }
            return CopyFile(source, from, folder, name, activity);
        }

        static void CopyLink(SafeFileHandle link, SafeFileHandle folder, string name, bool isFolder)
        {
            Try("make links (Windows lets only an administrator make some of them)", delegate
            {
                byte[] data = NtFile.LinkData(link);
                if (isFolder) NtFile.MakeFolder(folder, name);
                else NtFile.MakeFile(folder, name, NtFile.ReadAttributes, null).Dispose();
                using (SafeFileHandle made = NtFile.Open(folder, name, NtFile.WriteAttributes, 0)) NtFile.SetLinkData(made, data);
                return 0;
            });
        }

        // The extra streams of a file. Without must, a disk that has none does without them.
        static void CopyStreams(SafeFileHandle old, SafeFileHandle made, bool must, Action activity)
        {
            foreach (string stream in NtFile.Streams(old))
            {
                using (SafeFileHandle one = Try("read this file", delegate { return NtFile.Open(old, stream, NtFile.ReadData, 0); }))
                {
                    SafeFileHandle other;
                    try { other = NtFile.MakeFile(made, stream, NtFile.WriteData, null); }
                    catch (NtException e) { if (must) throw Refusal(e, TextDoing); return; }
                    using (other) Pour(one, other, activity);
                }
            }
        }

        // False, with nothing made, for a file with other names (the open file itself is asked).
        static bool CopyFile(SafeFileHandle source, string from, SafeFileHandle folder, string name, Action activity)
        {
            const string doing = "read this file", into = "copy into this folder";
            SafeFileHandle old = Try(doing, delegate { return NtFile.Open(source, from, NtFile.ReadData | NtFile.ReadAttributes, NtFile.FileOnly); });
            SafeFileHandle made = null;
            try
            {
                FileFacts facts = Try(doing, delegate { return NtFile.Facts(old); });
                if (!facts.IsFile) throw new ApiException(409, "changed", "It changed while being copied.");
                if (facts.Links > 1 && Rights.Elevated()) return false;
                if (facts.IsAway)
                {
                    SafeFileHandle fetched = Try(doing, delegate { return NtFile.OpenAway(old, NtFile.ReadData | NtFile.ReadAttributes); });
                    old.Dispose();
                    old = fetched;
                }
                made = Try(into, delegate { return NtFile.MakeFile(folder, name, NtFile.WriteData | NtFile.ReadAttributes | NtFile.WriteAttributes, null,
                    (facts.Attributes & NtFile.Encrypted) != 0); });
                CopyStreams(old, made, false, activity);  // where it was downloaded from, say
                Pour(old, made, activity);
                Try(into, delegate { NtFile.SetBasics(made, 0, facts.Written, KeptAttributes(facts)); return 0; });
                return true;
            }
            finally
            {
                old.Dispose();
                if (made != null) made.Dispose();
            }
        }

        static void Pour(SafeFileHandle from, SafeFileHandle to, Action activity)
        {
            byte[] chunk = new byte[Chunk];
            // Not disposed: the caller closes the handles
            FileStream reader = new FileStream(from, FileAccess.Read, 1, false), writer = new FileStream(to, FileAccess.Write, 1, false);
            while (true)
            {
                int n = Disk("read this file", delegate { return reader.Read(chunk, 0, chunk.Length); });
                if (n == 0) break;
                Disk("copy into this folder", delegate { writer.Write(chunk, 0, n); return 0; });
                activity();
            }
            Disk("copy into this folder", delegate { writer.Flush(); return 0; });
        }

        // How much a folder holds, links not followed; Partial when it stopped before the end.
        sealed class Count
        {
            readonly int limit;
            readonly double until;
            public int Items;
            public long Bytes;
            public bool Partial;

            public Count(int limit, double seconds) { this.limit = limit; until = Clock.Monotonic() + seconds; }
            bool Over() { return Items >= limit || Clock.Monotonic() > until; }

            public void Add(SafeFileHandle folder, int depth)
            {
                List<FileFacts> found;
                try { found = Entries(folder, limit, Over); }
                catch (NtException) { found = null; }
                if (found == null) { Partial = true; return; }  // can't look inside: say so rather than fail
                foreach (FileFacts f in found)
                {
                    if (Over()) { Partial = true; return; }
                    Items++;
                    if (f.IsFile) Bytes += f.Size;
                    if (!f.IsFolder) continue;
                    if (depth >= MaxDepth) { Partial = true; continue; }
                    try { using (SafeFileHandle h = NtFile.Open(folder, f.Name, NtFile.ReadAttributes, 0)) Add(h, depth + 1); }
                    catch (NtException) { Partial = true; }
                }
            }
        }

        static string OwnerOf(SafeFileHandle folder, string name)
        {
            try
            {
                using (SafeFileHandle h = NtFile.Open(folder, name, NtFile.ReadControl, 0))
                {
                    SecurityIdentifier sid = new RawSecurityDescriptor(NtFile.Security(h, 1), 0).Owner;
                    if (sid == null) return null;
                    try { return sid.Translate(typeof(NTAccount)).Value; }
                    catch (IdentityNotMappedException) { return sid.Value; }
                    catch (SystemException) { return sid.Value; }  // the domain can't be asked
                }
            }
            catch (NtException) { return null; }
        }

        static readonly string[] SystemFolders = {
            Environment.GetFolderPath(Environment.SpecialFolder.Windows), Environment.GetEnvironmentVariable("ProgramW6432") ?? "",
            Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),
        };

        // Null for a file Windows keeps to itself (pagefile.sys): not even its size can be asked for.
        static SafeFileHandle OpenUnlessKept(SafeFileHandle folder, string name)
        {
            try { return NtFile.Open(folder, name, NtFile.ReadAttributes, 0); }
            catch (NtException e) { if (e.Status == 0xC0000043) return null; throw; }
        }

        static FileFacts ListedAt(SafeFileHandle folder, string name)
        {
            foreach (FileFacts f in Entries(folder, int.MaxValue, null))
                if (string.Equals(f.Name, name, StringComparison.OrdinalIgnoreCase)) return f;
            throw NotFound();
        }

        // Properties of one entry. A link that points outside never says where.
        public OrderedDictionary Info(string rel)
        {
            const string doing = "read this";
            string[] parts = Parts(rel);
            bool top = parts.Length == 0;
            string name = top ? "" : parts[parts.Length - 1];
            using (SafeFileHandle folder = Folder(top ? parts : Parent(parts), doing, null))
            using (SafeFileHandle entry = Try(doing, delegate { return OpenUnlessKept(folder, name); }))
            {
                FileFacts own = Try(doing, delegate { return entry != null ? NtFile.Facts(entry) : ListedAt(folder, name); }), f = own;
                string path = Rel(folder), inside = null, where = entry == null ? null : NtFile.PathOf(entry);
                if (!top)
                {
                    if (where != null) name = where.Substring(where.LastIndexOf('\\') + 1);  // as the disk has it
                    path = Join(path, name);
                }
                if (own.IsLink)
                {
                    own.Name = name;
                    f = Shown(own, folder, Rel(folder), out inside, 0);
                }
                List<string> attributes = new List<string>();
                if ((f.Attributes & 1) != 0) attributes.Add("read_only");
                if ((f.Attributes & 2) != 0) attributes.Add("hidden");
                if ((f.Attributes & 4) != 0) attributes.Add("system");
                bool system = false;
                foreach (string one in SystemFolders) system |= one.Length > 0 && where != null && (Under(where, one) || string.Equals(where, one, StringComparison.OrdinalIgnoreCase));
                Count count = null;
                if (own.IsFolder)
                {
                    count = new Count(MaxCount, CountSeconds);
                    count.Add(entry, 0);
                }
                return Obj("name", name, "path", path, "type", own.Kind, "size", count != null ? count.Bytes : own.IsLink && inside == null || f.IsFolder ? 0 : f.Size,
                    "items", count == null ? null : (object)count.Items, "partial", count != null && count.Partial,
                    "mtime", FileFacts.Unix(f.Written), "ctime", FileFacts.Unix(f.Changed), "created", f.Created <= 0 ? null : (object)FileFacts.Unix(f.Created),
                    "mode", null, "mode_octal", null, "owner", OwnerOf(folder, top ? "" : name), "group", null, "attributes", attributes,
                    "link_inside", inside, "system", system);
            }
        }
    }
}
