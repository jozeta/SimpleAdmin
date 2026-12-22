// The bridge to PowerShell: system actions run as PowerShell functions in a RunspacePool, the GPU
// is read on its own thread, and the start-up helpers for addresses and names.
namespace SimpleAdmin
{
    using System;
    using System.Collections;
    using System.Collections.Generic;
    using System.Collections.ObjectModel;
    using System.Management.Automation;
    using System.Management.Automation.Runspaces;
    using System.Net;
    using System.Net.NetworkInformation;
    using System.Net.Sockets;
    using System.Threading;

    // Runs each action as a PowerShell command in a pool of runspaces (the core's threads have no
    // runspace of their own). The command's single output is written as JSON.
    public sealed class RunspaceActions : IActionHost, IDisposable
    {
        readonly RunspacePool pool;
        readonly Dictionary<string, string> commands = new Dictionary<string, string>(StringComparer.Ordinal);

        public RunspaceActions(InitialSessionState state, Hashtable commands, int maxRunspaces)
        {
            foreach (DictionaryEntry entry in commands) this.commands[(string)entry.Key] = (string)entry.Value;
            // Every runspace is opened (and imports CimCmdlets) up front: one made on demand
            // would make that request wait for it.
            int size = Math.Max(1, maxRunspaces);
            pool = RunspaceFactory.CreateRunspacePool(state);
            pool.SetMaxRunspaces(size);
            pool.SetMinRunspaces(size);
            pool.Open();
        }

        public string Invoke(string name, string jsonArgs)
        {
            string command;
            if (!commands.TryGetValue(name, out command)) throw new ArgumentException("unknown action: " + name);
            using (PowerShell ps = PowerShell.Create())
            {
                ps.RunspacePool = pool;
                ps.AddCommand(command);
                if (!string.IsNullOrEmpty(jsonArgs) && jsonArgs != "{}") ps.AddParameter("ArgsJson", jsonArgs);
                Collection<PSObject> results = ps.Invoke();
                if (results.Count == 0)
                {
                    if (ps.Streams.Error.Count > 0) throw new InvalidOperationException(ps.Streams.Error[0].ToString());
                    return "null";
                }
                return Json.Write(results.Count == 1 ? (object)results[0] : results);
            }
        }

        public void Dispose()
        {
            try { pool.Close(); } catch (Exception) { }
        }
    }

    // The busiest GPU's busy %, read about every IntervalMs on its own thread while dashboards
    // ask for it, never inside a request; it stops after IdleStopSeconds without a request. A
    // failed or empty reading is null and is tried again after RetrySeconds.
    public sealed class GpuReader
    {
        const int IntervalMs = 2000;
        const double IdleStopSeconds = 10;
        const double RetrySeconds = 60;
        const int FirstWaitMs = 1000;

        readonly IActionHost actions;
        readonly object gate = new object();
        readonly ManualResetEvent stopped = new ManualResetEvent(false);
        readonly ManualResetEvent first = new ManualResetEvent(false);
        double lastAsked;
        double retryAt;
        double? latest;
        bool running;

        public GpuReader(IActionHost actions) { this.actions = actions; }

        public double? Latest()
        {
            lock (gate)
            {
                lastAsked = Clock.Monotonic();
                if (!running && !stopped.WaitOne(0))
                {
                    running = true;
                    Thread t = new Thread(Loop);
                    t.IsBackground = true;
                    t.Name = "SimpleAdmin GPU";
                    t.Start();
                }
            }
            first.WaitOne(FirstWaitMs);  // a cold reader (the first WMI query) gets a moment
            lock (gate) { return latest; }
        }

        public void Stop() { stopped.Set(); }

        void Loop()
        {
            while (true)
            {
                double now = Clock.Monotonic();
                lock (gate)
                {
                    if (stopped.WaitOne(0) || now - lastAsked > IdleStopSeconds) { running = false; return; }
                }
                double? value = null;
                if (now >= retryAt)
                {
                    try
                    {
                        object parsed = Json.Parse(actions.Invoke("gpu", "{}"));
                        if (parsed is double) value = Math.Max(0, Math.Min(100, (double)parsed));
                    }
                    catch (Exception) { }
                    if (!value.HasValue) retryAt = Clock.Monotonic() + RetrySeconds;
                }
                lock (gate) { latest = value; }
                first.Set();
                if (stopped.WaitOne(IntervalMs)) { lock (gate) { running = false; } return; }
            }
        }
    }

    // Removes a certificate from the current user's store together with its private key.
    // (PowerShell 7's certificate provider has no Remove-Item -DeleteKey.)
    public static class CertStore
    {
        public static bool Delete(string thumbprint)
        {
            System.Security.Cryptography.X509Certificates.X509Store store = new System.Security.Cryptography.X509Certificates.X509Store(
                System.Security.Cryptography.X509Certificates.StoreName.My, System.Security.Cryptography.X509Certificates.StoreLocation.CurrentUser);
            store.Open(System.Security.Cryptography.X509Certificates.OpenFlags.ReadWrite);
            try
            {
                System.Security.Cryptography.X509Certificates.X509Certificate2Collection found = store.Certificates.Find(
                    System.Security.Cryptography.X509Certificates.X509FindType.FindByThumbprint, thumbprint, false);
                foreach (System.Security.Cryptography.X509Certificates.X509Certificate2 cert in found)
                {
                    try
                    {
                        using (System.Security.Cryptography.ECDsa ec = System.Security.Cryptography.X509Certificates.ECDsaCertificateExtensions.GetECDsaPrivateKey(cert))
                        {
                            System.Security.Cryptography.ECDsaCng cng = ec as System.Security.Cryptography.ECDsaCng;
                            if (cng != null) cng.Key.Delete();
                        }
                        using (System.Security.Cryptography.RSA rsa = System.Security.Cryptography.X509Certificates.RSACertificateExtensions.GetRSAPrivateKey(cert))
                        {
                            System.Security.Cryptography.RSACng cng = rsa as System.Security.Cryptography.RSACng;
                            if (cng != null) cng.Key.Delete();
                        }
                    }
                    catch (Exception) { }  // no key, or not one this user can delete: drop the certificate anyway
                    store.Remove(cert);
                }
                return found.Count > 0;
            }
            finally { store.Close(); }
        }
    }

    public static class ProcessExit
    {
        [System.Runtime.InteropServices.DllImport("kernel32.dll")]
        static extern void ExitProcess(uint exitCode);

        // Ends the process at once once the console is flushed. Environment.Exit spends about 2 s
        // shutting the PowerShell engine and the runspace pool down, and a stop must finish within 3 s.
        public static void ExitNow(int code)
        {
            try { Console.Out.Flush(); Console.Error.Flush(); } catch (Exception) { }
            ExitProcess((uint)code);
        }
    }

    public static class Addresses
    {
        // Non-loopback IPv4 and IPv6 addresses of this machine: the outbound address first.
        public static string[] LocalIps(string hostname)
        {
            List<string> found = new List<string>();
            try
            {
                using (Socket probe = new Socket(AddressFamily.InterNetwork, SocketType.Dgram, ProtocolType.Udp))
                {
                    probe.Connect(new IPEndPoint(IPAddress.Parse("192.0.2.1"), 9));  // UDP connect sends nothing
                    Add(found, ((IPEndPoint)probe.LocalEndPoint).Address);
                }
            }
            catch (Exception) { }
            try { foreach (IPAddress a in Dns.GetHostAddresses(hostname)) Add(found, a); }
            catch (Exception) { }
            return found.ToArray();
        }

        static void Add(List<string> found, IPAddress address)
        {
            if (address == null || IPAddress.IsLoopback(address) || address.Equals(IPAddress.Any) || address.Equals(IPAddress.IPv6Any)) return;
            string text = Net.Normalize(address).ToString();
            if (!found.Contains(text)) found.Add(text);
        }

        // Every non-loopback address on every interface, or null when no full list can be read. Used
        // only for the reachability indicator: it can hold temporary IPv6 addresses, so it must
        // never feed the certificate names.
        public static string[] OfInterfaces()
        {
            List<string> found = new List<string>();
            try
            {
                foreach (NetworkInterface card in NetworkInterface.GetAllNetworkInterfaces())
                    foreach (UnicastIPAddressInformation info in card.GetIPProperties().UnicastAddresses) Add(found, info.Address);
            }
            catch (Exception) { return null; }
            // Nothing but loopback is no evidence of a complete list: assume the worst instead.
            return found.Count > 0 ? found.ToArray() : null;
        }

        // The addresses for the "Listening on" lines: the LAN addresses when bound to all of
        // them (IPv4 only for 0.0.0.0, no link-local IPv6 for ::), otherwise the bind address.
        public static string[] ListenAddresses(string bind, string[] ips)
        {
            if (bind != "0.0.0.0" && bind != "::") return new string[] { bind };
            List<string> result = new List<string>();
            foreach (string ip in ips)
            {
                IPAddress a;
                if (!Net.TryParseAddress(ip, out a)) continue;
                if (a.AddressFamily == AddressFamily.InterNetworkV6 && (bind == "0.0.0.0" || a.IsIPv6LinkLocal)) continue;
                result.Add(ip);
            }
            if (result.Count == 0) result.Add(bind == "0.0.0.0" ? "127.0.0.1" : "::1");
            return result.ToArray();
        }

        public static string UrlHost(string ip)
        {
            return ip.IndexOf(':') >= 0 ? "[" + ip + "]" : ip;
        }

        // Names for the certificate and the Host allow-list: localhost, the hostname and
        // <hostname>.local, then the names in EXTRA_HOSTS (its addresses are in ServerAddresses).
        public static string[] ServerNames(string hostname) { return ServerNames(hostname, new string[0]); }

        public static string[] ServerNames(string hostname, string[] extra)
        {
            List<string> names = new List<string>();
            names.Add("localhost");
            if (!string.IsNullOrEmpty(hostname))
            {
                names.Add(hostname);
                if (!hostname.EndsWith(".local", StringComparison.OrdinalIgnoreCase)) names.Add(hostname.Split('.')[0] + ".local");
            }
            foreach (string host in extra) if (!IsAddress(host)) names.Add(host);
            return names.ToArray();
        }

        static bool IsAddress(string host) { IPAddress a; return Net.TryParseAddress(host, out a); }

        public static string[] ServerAddresses(string bind, string[] ips) { return ServerAddresses(bind, ips, new string[0]); }

        public static string[] ServerAddresses(string bind, string[] ips, string[] extra)
        {
            List<string> addresses = new List<string>();
            addresses.Add("127.0.0.1");
            addresses.Add("::1");
            addresses.AddRange(ips);
            if (bind != "0.0.0.0" && bind != "::") addresses.Add(bind);
            foreach (string host in extra) if (IsAddress(host)) addresses.Add(host);
            return addresses.ToArray();
        }

        // SHA-256 of the DER certificate as uppercase hex pairs joined by colons.
        public static string Fingerprint(byte[] der)
        {
            using (System.Security.Cryptography.SHA256 sha = System.Security.Cryptography.SHA256.Create())
            {
                return BitConverter.ToString(sha.ComputeHash(der)).Replace('-', ':');
            }
        }
    }
}
