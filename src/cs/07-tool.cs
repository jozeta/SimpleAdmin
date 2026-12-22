// Running a Windows tool without a window or a shell, and whether this process has administrator
// rights.
namespace SimpleAdmin
{
    using System;
    using System.Diagnostics;
    using System.Security.Principal;
    using System.Text;
    using System.Threading;

    // A refusal the API answers with: its status, code and message.
    public sealed class ApiException : Exception
    {
        public int Status { get; private set; }
        public string Code { get; private set; }
        public ApiException(int status, string code, string message) : base(message) { Status = status; Code = code; }
    }

    public sealed class ToolResult
    {
        public int ExitCode;
        public bool TimedOut;
        public string Output = "";

        public string FirstLine()
        {
            foreach (string line in Output.Split('\r', '\n')) if (line.Trim().Length > 0) return line.Trim();
            return null;
        }
    }

    public static class Tool
    {
        const int MaxOutput = 1024 * 1024;

        public static string System32(string name)
        {
            return System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System), name);
        }

        // One argument as Windows programs split their command line.
        public static string Quote(string arg)
        {
            if (arg.Length > 0 && arg.IndexOfAny(new char[] { ' ', '\t', '"', '\n', '\v' }) < 0) return arg;
            StringBuilder b = new StringBuilder("\"");
            int slashes = 0;
            foreach (char c in arg)
            {
                if (c == '\\') { slashes++; continue; }
                b.Append('\\', c == '"' ? slashes * 2 + 1 : slashes).Append(c);
                slashes = 0;
            }
            return b.Append('\\', slashes * 2).Append('"').ToString();
        }

        // Runs program with this argument text and no input. Past timeoutMs it is ended.
        public static ToolResult Run(string program, string arguments, int timeoutMs) { return Run(program, arguments, timeoutMs, null); }

        // encoding: of its output, when it isn't the console's.
        public static ToolResult Run(string program, string arguments, int timeoutMs, Encoding encoding)
        {
            ProcessStartInfo info = new ProcessStartInfo(program, arguments);
            info.UseShellExecute = false;
            info.CreateNoWindow = true;
            info.RedirectStandardInput = info.RedirectStandardOutput = info.RedirectStandardError = true;
            info.WorkingDirectory = Environment.SystemDirectory;
            if (encoding != null) info.StandardOutputEncoding = info.StandardErrorEncoding = encoding;
            ToolResult result = new ToolResult();
            StringBuilder text = new StringBuilder();
            DataReceivedEventHandler take = delegate (object sender, DataReceivedEventArgs e)
            {
                if (e.Data == null) return;
                lock (text) { if (text.Length < MaxOutput) text.Append(e.Data).Append('\n'); }
            };
            using (Process p = new Process())
            {
                p.StartInfo = info;
                p.OutputDataReceived += take;
                p.ErrorDataReceived += take;
                p.Start();
                p.BeginOutputReadLine();
                p.BeginErrorReadLine();
                p.StandardInput.Close();
                if (p.WaitForExit(timeoutMs))
                {
                    // The rest of the output; a child that keeps the pipe open can't hold us.
                    Thread rest = new Thread(delegate () { try { p.WaitForExit(); } catch (Exception) { } });
                    rest.IsBackground = true;
                    rest.Start();
                    rest.Join(2000);
                    result.ExitCode = p.ExitCode;
                }
                else
                {
                    result.TimedOut = true;
                    result.ExitCode = -1;
                    try { p.Kill(); } catch (Exception) { }
                }
            }
            lock (text) { result.Output = text.ToString(); }
            return result;
        }
    }

    public static class Rights
    {
        static readonly bool elevated = Read();
        public static bool Elevated() { return elevated; }

        static bool Read()
        {
            using (WindowsIdentity me = WindowsIdentity.GetCurrent())
                return new WindowsPrincipal(me).IsInRole(WindowsBuiltInRole.Administrator);
        }
    }
}
