// The console window closing: PowerShell is ended without running its finally blocks, so what
// must not outlive SimpleAdmin (the temporary firewall rule) is removed from here.
namespace SimpleAdmin
{
    using System;
    using System.Diagnostics;
    using System.IO;
    using System.Runtime.InteropServices;

    public static class ConsoleClose
    {
        delegate bool HandlerRoutine(int ctrlType);

        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool SetConsoleCtrlHandler(HandlerRoutine handler, bool add);

        const int CtrlClose = 2, CtrlLogoff = 5, CtrlShutdown = 6;
        const int NetshWaitMs = 4000;  // Windows ends the process about 5 s after a close

        static readonly object gate = new object();
        static HandlerRoutine routine;  // kept here, or the collector frees it while Windows still calls it
        static string firewallRule;

        // Removes the firewall rule with this display name if the console window closes, the user
        // signs off or Windows shuts down. False if Windows refused the handler.
        public static bool RemoveFirewallRuleOnClose(string displayName)
        {
            if (string.IsNullOrEmpty(displayName) || displayName.IndexOf('"') >= 0)
                throw new ArgumentException("The rule name must not be empty or contain quotes.");
            lock (gate)
            {
                firewallRule = displayName;
                if (routine != null) return true;
                HandlerRoutine r = OnControl;
                if (!SetConsoleCtrlHandler(r, true)) return false;
                routine = r;
                return true;
            }
        }

        // The rule was removed on an orderly stop: nothing to do on close any more.
        public static void Forget()
        {
            lock (gate) { firewallRule = null; }
        }

        // netsh's arguments that delete every rule with this display name.
        public static string NetshArguments(string displayName)
        {
            return "advfirewall firewall delete rule name=\"" + displayName + "\"";
        }

        static bool OnControl(int ctrlType)
        {
            if (ctrlType != CtrlClose && ctrlType != CtrlLogoff && ctrlType != CtrlShutdown)
                return false;
            string rule;
            lock (gate) { rule = firewallRule; firewallRule = null; }
            if (rule != null)
            {
                try
                {
                    ProcessStartInfo info = new ProcessStartInfo(
                        Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System), "netsh.exe"),
                        NetshArguments(rule));
                    info.UseShellExecute = false;
                    info.CreateNoWindow = true;
                    info.RedirectStandardOutput = true;  // a few words; no console to show them
                    info.RedirectStandardError = true;
                    using (Process p = Process.Start(info)) { p.WaitForExit(NetshWaitMs); }
                }
                catch (Exception) { }
            }
            return false;  // the next handler (and Windows' default) still runs
        }
    }
}
