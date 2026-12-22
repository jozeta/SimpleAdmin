// The Terminal: a shell in a Windows pseudo-console (ConPTY, Windows 10 1809 and later), and the
// saved commands. As src/py/56-terminal.py; the WebSocket side is in 32-terminal-ws.cs.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Generic;
    using System.Collections.Specialized;
    using System.ComponentModel;
    using System.IO;
    using System.Runtime.InteropServices;
    using System.Text;
    using System.Text.RegularExpressions;
    using System.Threading;
    using Microsoft.Win32.SafeHandles;

    public static class TerminalRules
    {
        // What a terminal answers by itself to queries in its output (cursor position, status,
        // attributes, modes, focus, colours, settings): sent like keystrokes but typed by no one, so
        // not activity. The same rule as REPORT in src/ui/js/terminal.js.
        static readonly Regex Report = new Regex(
            "\\A(?:\\x1b\\[[?>]?[0-9;]*(?:[Rnct]|\\$y)|\\x1b\\[[IO]"
            + "|\\x1b\\][^\\x00-\\x1f\\x7f]*(?:\\x07|\\x1b\\\\)|\\x1bP[^\\x00-\\x1f\\x7f]*\\x1b\\\\)+\\z", RegexOptions.CultureInvariant);

        public static bool IsReport(byte[] data)
        {
            return data.Length > 0 && Report.IsMatch(Encoding.GetEncoding(28591).GetString(data));
        }

        // cols or rows from the address: 1 to 1000, or the usual size when left out.
        public static int Size(string text, int usual)
        {
            if (text == null) return usual;
            int n;
            if (!Regex.IsMatch(text, "\\A[0-9]{1,9}\\z") || (n = int.Parse(text)) < 1 || n > 1000)
                throw new ApiException(400, "bad_request", "cols and rows are whole numbers from 1 to 1000.");
            return n;
        }

        // A control message: {cols, rows} for a resize, null for a type this version doesn't know;
        // FormatException for anything malformed.
        public static int[] Control(string text)
        {
            IDictionary<string, object> msg;
            try { msg = Json.Parse(text) as IDictionary<string, object>; }
            catch (Exception) { throw new FormatException(); }
            object type, cols, rows;
            if (msg == null || !msg.TryGetValue("type", out type) || !(type is string)) throw new FormatException();
            if ((string)type != "resize") return null;
            msg.TryGetValue("cols", out cols);
            msg.TryGetValue("rows", out rows);
            return new int[] { Dimension(cols), Dimension(rows) };
        }

        static int Dimension(object value)
        {
            if (!(value is double) || (double)value != Math.Floor((double)value) || (double)value < 1 || (double)value > 1000) throw new FormatException();
            return (int)(double)value;
        }

        // The shell to run: SHELL from the settings (a path, or a program in PATH), or PowerShell.
        public static string Shell(string configured)
        {
            if (string.IsNullOrEmpty(configured)) return Tool.System32("WindowsPowerShell\\v1.0\\powershell.exe");
            string home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
            string found = Processes.FindProgram(Environment.ExpandEnvironmentVariables(configured), home, Environment.GetEnvironmentVariable("PATH"));
            if (found == null || !found.EndsWith(".exe", StringComparison.OrdinalIgnoreCase))
                throw new ApiException(500, "no_shell", "The shell " + configured + " can't be started: set SHELL in the settings to the full path of one that exists.");
            return found;
        }
    }

    // One shell in a pseudo-console. Two threads carry its output and input, so that nothing here
    // waits for the shell.
    public sealed class PtySession
    {
        const int MaxPending = 1024 * 1024;   // input waiting for a shell that isn't reading
        const int MaxWaiting = 256 * 1024;    // output read ahead of the page
        const int DrainMs = 2000;

        [StructLayout(LayoutKind.Sequential)]
        struct Coord { public short X, Y; }

        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool CreatePipe(out SafeFileHandle read, out SafeFileHandle write, IntPtr security, int size);
        [DllImport("kernel32.dll")]
        static extern int CreatePseudoConsole(Coord size, SafeFileHandle input, SafeFileHandle output, uint flags, out IntPtr console);
        [DllImport("kernel32.dll")]
        static extern int ResizePseudoConsole(IntPtr console, Coord size);
        [DllImport("kernel32.dll")]
        static extern void ClosePseudoConsole(IntPtr console);
        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool GetExitCodeProcess(IntPtr process, out uint code);
        [DllImport("userenv.dll", SetLastError = true)]
        static extern bool CreateEnvironmentBlock(out IntPtr block, IntPtr token, bool inherit);
        [DllImport("userenv.dll")]
        static extern bool DestroyEnvironmentBlock(IntPtr block);

        readonly object gate = new object();
        readonly Queue<byte[]> output = new Queue<byte[]>();
        readonly Queue<byte[]> input = new Queue<byte[]>();
        readonly FileStream toShell, fromShell;
        readonly Thread reader, waiter;
        readonly ManualResetEvent consoleClosed = new ManualResetEvent(false);
        IntPtr console, process;
        long waitingOut, waitingIn;
        bool outputEnded, closing, discard;
        long? code;

        // Set while Read has something to say: output, or the end of it.
        public readonly ManualResetEvent OutputReady = new ManualResetEvent(false);
        public readonly int Id;

        public PtySession(string shell, int cols, int rows, string folder)
        {
            SafeFileHandle inRead, inWrite, outRead, outWrite;
            if (!CreatePipe(out inRead, out inWrite, IntPtr.Zero, 0)) throw new Win32Exception(Marshal.GetLastWin32Error());
            if (!CreatePipe(out outRead, out outWrite, IntPtr.Zero, 0))
            {
                int error = Marshal.GetLastWin32Error();
                inRead.Close(); inWrite.Close();
                throw new Win32Exception(error);
            }
            try
            {
                int failed;
                try { failed = CreatePseudoConsole(Pair(cols, rows), inRead, outWrite, 0, out console); }
                catch (EntryPointNotFoundException)
                {
                    throw new ApiException(501, "not_supported", "The terminal needs Windows 10 version 1809 or later.");
                }
                if (failed != 0) throw new Win32Exception(failed);
                Id = Start(shell, folder);
            }
            catch (Exception)
            {
                if (console != IntPtr.Zero) ClosePseudoConsole(console);
                inWrite.Close(); outRead.Close();
                throw;
            }
            finally { inRead.Close(); outWrite.Close(); }  // the console has its own copies
            toShell = new FileStream(inWrite, FileAccess.Write, 1);
            fromShell = new FileStream(outRead, FileAccess.Read, 1);
            reader = Background("output", ReadLoop);
            Background("input", WriteLoop);
            waiter = Background("exit", WaitLoop);
        }

        static Coord Pair(int cols, int rows) { Coord c; c.X = (short)cols; c.Y = (short)rows; return c; }

        static Thread Background(string name, ThreadStart run)
        {
            Thread t = new Thread(run, 256 * 1024);
            t.IsBackground = true;
            t.Name = "SimpleAdmin terminal " + name;
            t.Start();
            return t;
        }

        int Start(string shell, string folder)
        {
            IntPtr size = IntPtr.Zero, list, block = IntPtr.Zero, token = IntPtr.Zero;
            Native.InitializeProcThreadAttributeList(IntPtr.Zero, 1, 0, ref size);
            list = Marshal.AllocHGlobal(size);
            bool ready = false;
            try
            {
                ready = Native.InitializeProcThreadAttributeList(list, 1, 0, ref size);
                // PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE
                if (!ready || !Native.UpdateProcThreadAttribute(list, 0, new IntPtr(0x20016), console, new IntPtr(IntPtr.Size), IntPtr.Zero, IntPtr.Zero))
                    throw new Win32Exception(Marshal.GetLastWin32Error());
                // The account's own environment, as a new window gets it, not SimpleAdmin's (whose
                // module path, for one, belongs to the PowerShell it runs in).
                if (Native.OpenProcessToken(Native.GetCurrentProcess(), 0xA, out token)) CreateEnvironmentBlock(out block, token, false);
                Native.StartupInfoEx startup = new Native.StartupInfoEx();
                startup.Size = Marshal.SizeOf(typeof(Native.StartupInfoEx));
                startup.Flags = 0x100;  // no standard handles: the console's, not SimpleAdmin's
                startup.AttributeList = list;
                Native.NewProcess created;
                if (!Native.CreateProcessW(shell, new StringBuilder(Tool.Quote(shell)), IntPtr.Zero, IntPtr.Zero, false, 0x00080000 | 0x400,
                    block, folder, ref startup, out created)) throw new Win32Exception(Marshal.GetLastWin32Error());
                Native.CloseHandle(created.Thread);
                process = created.Process;
                return created.ProcessId;
            }
            finally
            {
                if (ready) Native.DeleteProcThreadAttributeList(list);
                Marshal.FreeHGlobal(list);
                if (block != IntPtr.Zero) DestroyEnvironmentBlock(block);
                if (token != IntPtr.Zero) Native.CloseHandle(token);
            }
        }

        // The exit code once the shell has ended, else null.
        public long? ExitCode { get { lock (gate) { return code; } } }

        void ReadLoop()
        {
            byte[] buffer = new byte[32768];
            try
            {
                while (true)
                {
                    int n = fromShell.Read(buffer, 0, buffer.Length);
                    if (n <= 0) break;
                    byte[] piece = new byte[n];
                    Buffer.BlockCopy(buffer, 0, piece, 0, n);
                    lock (gate)
                    {
                        while (waitingOut > MaxWaiting && !discard) Monitor.Wait(gate);
                        if (discard) continue;  // read on: the console closes only once it is empty
                        output.Enqueue(piece);
                        waitingOut += n;
                        OutputReady.Set();
                    }
                }
            }
            catch (IOException) { }
            catch (ObjectDisposedException) { }
            lock (gate) { outputEnded = true; OutputReady.Set(); }
        }

        void WriteLoop()
        {
            try
            {
                while (true)
                {
                    byte[] piece;
                    lock (gate)
                    {
                        while (input.Count == 0 && !closing) Monitor.Wait(gate);
                        if (closing) return;
                        piece = input.Peek();
                    }
                    toShell.Write(piece, 0, piece.Length);
                    lock (gate) { input.Dequeue(); waitingIn -= piece.Length; }
                }
            }
            catch (IOException) { }
            catch (ObjectDisposedException) { }
        }

        // The console stays open when the shell ends: closing it then sends the last output.
        void WaitLoop()
        {
            Native.WaitForSingleObject(process, 0xFFFFFFFF);
            uint raw;
            GetExitCodeProcess(process, out raw);
            lock (gate) { code = raw; }
            CloseConsole();
        }

        // Also ends the programs in the console (as closing its window does). Can wait for them.
        void CloseConsole()
        {
            IntPtr mine;
            lock (gate) { mine = console; console = IntPtr.Zero; }
            if (mine == IntPtr.Zero) return;
            ClosePseudoConsole(mine);
            consoleClosed.Set();
        }

        public void Resize(int cols, int rows)
        {
            lock (gate) { if (console != IntPtr.Zero) ResizePseudoConsole(console, Pair(cols, rows)); }
        }

        // Queues input; false when more is waiting than the shell will ever take.
        public bool Write(byte[] data)
        {
            lock (gate)
            {
                if (waitingIn + data.Length > MaxPending) return false;
                if (data.Length == 0 || code != null) return true;
                input.Enqueue(data);
                waitingIn += data.Length;
                Monitor.PulseAll(gate);
                return true;
            }
        }

        // The output that is there now (empty if none yet), or null once it has all been given.
        public byte[] Read()
        {
            lock (gate)
            {
                if (output.Count == 0)
                {
                    if (outputEnded) return null;
                    OutputReady.Reset();
                    return new byte[0];
                }
                byte[] piece = output.Dequeue();
                waitingOut -= piece.Length;
                if (output.Count == 0 && !outputEnded) OutputReady.Reset();
                Monitor.PulseAll(gate);
                return piece;
            }
        }

        // Ends the shell and what runs in its console, by force after graceMs. Programs with a
        // window of their own keep running, as after closing a terminal window.
        public void Close(int graceMs)
        {
            lock (gate)
            {
                if (closing) return;
                closing = discard = true;
                Monitor.PulseAll(gate);
            }
            Background("close", CloseConsole);
            if (Native.WaitForSingleObject(process, (uint)graceMs) != 0)
            {
                Native.TerminateProcess(process, 1);
                Native.WaitForSingleObject(process, 1000);
            }
            consoleClosed.WaitOne(DrainMs);
            reader.Join(500);
            if (waiter.Join(500)) Native.CloseHandle(process);  // else that thread still waits on it
            toShell.Dispose();
            fromShell.Dispose();
        }
    }

    // STATE_DIR\terminal-commands.json, {"version": N, "commands": [...]}. Every save replaces the
    // whole list and needs the version it was based on, so a page with an old copy can't undo
    // another page's change. The file is this account's alone, swapped in at once, and never read
    // through a link.
    public sealed class CommandStore
    {
        const string FileName = "terminal-commands.json";
        const int MaxCommands = 50, MaxName = 60, MaxText = 2000;
        public const int MaxBody = MaxCommands * (MaxName + MaxText) * 6 + 64 * 1024;

        readonly string folder;
        readonly object gate = new object();

        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        static extern bool MoveFileExW(string from, string to, uint flags);

        public CommandStore(string stateDir) { folder = stateDir; }
        string FilePath { get { return Path.Combine(folder, FileName); } }

        static ApiException Bad(string message) { return new ApiException(400, "bad_request", message); }

        static int Length(string text)
        {
            int n = 0;
            for (int i = 0; i < text.Length; i++, n++) if (char.IsSurrogatePair(text, i)) i++;
            return n;
        }

        static bool HasControl(string text)
        {
            foreach (char c in text) if (c != '\t' && char.IsControl(c)) return true;
            return false;
        }

        static object[] Check(object value)
        {
            IList<object> commands = value as IList<object>;
            if (commands == null) throw Bad("Send commands as a list.");
            if (commands.Count > MaxCommands) throw Bad("At most " + MaxCommands + " commands can be saved.");
            List<object> checkedOnes = new List<object>();
            foreach (object entry in commands)
            {
                string which = "Command " + (checkedOnes.Count + 1) + ": ";
                IDictionary<string, object> d = entry as IDictionary<string, object>;
                object name = null, command = null;
                if (d == null || d.Count != 2 || !d.TryGetValue("name", out name) || !d.TryGetValue("command", out command) || !(name is string) || !(command is string))
                    throw Bad(which + "send it as {\"name\": ..., \"command\": ...}.");
                if (((string)name).Trim().Length == 0 || Length((string)name) > MaxName) throw Bad(which + "the name is 1 to " + MaxName + " characters.");
                if (((string)command).Trim().Length == 0 || Length((string)command) > MaxText) throw Bad(which + "the command is 1 to " + MaxText + " characters.");
                if (HasControl((string)name) || HasControl((string)command))
                    throw Bad(which + "control characters (such as a line break) can't be saved; a tab can.");
                OrderedDictionary ok = new OrderedDictionary();
                ok["name"] = name;
                ok["command"] = command;
                checkedOnes.Add(ok);
            }
            return checkedOnes.ToArray();
        }

        static OrderedDictionary List(long version, object[] commands)
        {
            OrderedDictionary d = new OrderedDictionary();
            d["version"] = version;
            d["commands"] = commands;
            return d;
        }

        OrderedDictionary Load()
        {
            // Damaged (edited by hand) reads as empty, and the next save replaces it.
            try
            {
                FileInfo info = new FileInfo(FilePath);
                if (!info.Exists || (info.Attributes & (FileAttributes.ReparsePoint | FileAttributes.Directory)) != 0 || info.Length > MaxBody) return List(0, new object[0]);
                IDictionary<string, object> d = (IDictionary<string, object>)Json.Parse(File.ReadAllText(FilePath, new UTF8Encoding(false, true)));
                double version = (double)d["version"];
                if (version < 0 || version != Math.Floor(version) || version > 1e15) return List(0, new object[0]);
                return List((long)version, Check(d["commands"]));
            }
            catch (Exception) { return List(0, new object[0]); }
        }

        public OrderedDictionary Read() { lock (gate) { return Load(); } }

        // Saves commands in place of the list at version; the new list.
        public OrderedDictionary Replace(long version, object commands)
        {
            object[] fresh = Check(commands);
            lock (gate)
            {
                long current = (long)Load()["version"];
                if (version != current)
                    throw new ApiException(409, "stale", "The saved commands were changed on another page. Load them again, then make your change.");
                OrderedDictionary saved = List(current + 1, fresh);
                try { Write(Encoding.UTF8.GetBytes(Json.Write(saved))); }
                catch (Exception e)
                {
                    throw new ApiException(500, "save_failed", "The commands could not be saved in " + folder + " (" + e.Message.Trim().TrimEnd('.') + ").");
                }
                return saved;
            }
        }

        void Write(byte[] data)
        {
            Directory.CreateDirectory(folder);
            string temporary = Path.Combine(folder, "commands-" + Guid.NewGuid().ToString("N") + ".tmp");
            try
            {
                PrivateFile.Append(temporary, data);
                // replaces a link itself, never what it points to; written through to the disk
                if (!MoveFileExW(temporary, FilePath, 1 | 8)) throw new Win32Exception(Marshal.GetLastWin32Error());
            }
            catch (Exception)
            {
                try { File.Delete(temporary); } catch (Exception) { }
                throw;
            }
        }
    }
}
