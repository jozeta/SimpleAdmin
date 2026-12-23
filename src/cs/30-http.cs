// HTTPS server: TLS through SslStream, HTTP/1.1 with keep-alive, the routes of docs/api.md, the
// stats WebSocket, the idle timer and stop. Each connection runs on its own background thread.
namespace SimpleAdmin
{
    using System;
    using System.Collections;
    using System.Collections.Generic;
    using System.Collections.Specialized;
    using System.Globalization;
    using System.IO;
    using System.Net;
    using System.Net.Security;
    using System.Net.Sockets;
    using System.Security.Authentication;
    using System.Security.Cryptography.X509Certificates;
    using System.Text;
    using System.Text.RegularExpressions;
    using System.Threading;

    // How the core asks PowerShell for system data: "stats", "system", "gpu". Returns JSON.
    public interface IActionHost
    {
        string Invoke(string name, string jsonArgs);
    }

    public sealed class Asset
    {
        public readonly string ContentType;
        public readonly byte[] Body;
        public Asset(string contentType, byte[] body) { ContentType = contentType; Body = body; }
    }

    public sealed class ServerStartException : Exception
    {
        public ServerStartException(string message) : base(message) { }
    }

    public sealed class ServerOptions
    {
        public static readonly string[] FeatureNames = {
            "dashboard", "files", "editor", "processes", "terminal", "services", "logs", "updates", "power", "users", "security",
        };

        public string Password = "";
        public int Port = 8443;
        public string Bind = "0.0.0.0";
        public X509Certificate2 Certificate;  // null: plain HTTP (HTTPS = $false)
        public SslProtocols Protocols = DefaultProtocols();
        public bool ReadOnly;  // everything can be seen, nothing changed, and no terminal
        public double IdleTimeoutSeconds = 1800;
        public double SessionTimeoutSeconds = 1800;
        public double DashboardRefreshSeconds = 2;
        public double ProcessesRefreshSeconds = 3;
        public string Shell = "";
        public int MaxTerminals = 8;
        public string StateDir = "";
        public string FileRoot = "";
        public System.Collections.Hashtable UpdateScripts;  // src/ps/55-updates.ps1, by function
        public Network[] Networks = new Network[0];
        public string Version = "";
        public string Hostname = "";
        public string[] Ips = new string[0];
        public string[] HostNames = new string[0];
        public string[] HostAddresses = new string[0];
        public readonly Dictionary<string, bool> Features = new Dictionary<string, bool>(StringComparer.Ordinal);
        public readonly Dictionary<string, Asset> Assets = new Dictionary<string, Asset>(StringComparer.Ordinal);

        public ServerOptions()
        {
            foreach (string name in FeatureNames) Features[name] = true;
        }

        public void SetFeature(string name, bool on) { Features[name] = on; }

        public void AddAsset(string url, string contentType, string base64)
        {
            Assets[url] = new Asset(contentType, Convert.FromBase64String(base64));
        }

        // TLS 1.2, plus 1.3 where Schannel serves it (Windows 11 and Server 2022, build 20348 on).
        public static SslProtocols DefaultProtocols()
        {
            int build = 0;
            try
            {
                object value = Microsoft.Win32.Registry.GetValue(
                    @"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows NT\CurrentVersion", "CurrentBuildNumber", "0");
                int.TryParse(Convert.ToString(value, CultureInfo.InvariantCulture), out build);
            }
            catch (Exception) { }
            return build >= 20348 ? SslProtocols.Tls12 | (SslProtocols)12288 : SslProtocols.Tls12;
        }
    }

    sealed class BadRequestException : Exception
    {
        public readonly int Status;
        public readonly string Code;
        public BadRequestException(int status, string code, string message) : base(message) { Status = status; Code = code; }
    }

    // Buffered reads over the connection stream; bytes past the request head stay for the body,
    // the next request or the WebSocket.
    sealed class Reader
    {
        readonly Stream stream;
        byte[] buffer = new byte[16384];
        int start, end;

        public Reader(Stream stream) { this.stream = stream; }

        // The request head without its blank line, or null if the stream ended before any byte.
        // Throws HeadTooLargeException past max bytes and IOException if it ends mid-head.
        public string ReadHead(int max)
        {
            int scanned = 0;  // bytes already searched, counted from start: Fill moves start
            while (true)
            {
                for (int i = start + scanned; i + 3 < end; i++)
                {
                    if (buffer[i] == '\r' && buffer[i + 1] == '\n' && buffer[i + 2] == '\r' && buffer[i + 3] == '\n')
                    {
                        string head = Latin1.GetString(buffer, start, i - start);
                        start = i + 4;
                        return head;
                    }
                }
                scanned = Math.Max(0, end - start - 3);
                if (end - start > max) throw new HeadTooLargeException();
                if (!Fill(max + 4))
                {
                    if (end == start) return null;
                    throw new IOException("the connection closed in the middle of a request");
                }
            }
        }

        // Up to n bytes: fewer only if the stream ended.
        public byte[] ReadExact(int n)
        {
            byte[] result = new byte[n];
            int got = Math.Min(n, end - start);
            Buffer.BlockCopy(buffer, start, result, 0, got);
            start += got;
            while (got < n)
            {
                int read = stream.Read(result, got, n - got);
                if (read <= 0) break;
                got += read;
            }
            if (got < n) Array.Resize(ref result, got);
            return result;
        }

        public byte[] TakeBuffered()
        {
            byte[] rest = new byte[end - start];
            Buffer.BlockCopy(buffer, start, rest, 0, rest.Length);
            start = end = 0;
            return rest;
        }

        bool Fill(int limit)
        {
            if (start > 0 && start == end) start = end = 0;
            if (end == buffer.Length)
            {
                if (start > 0)
                {
                    Buffer.BlockCopy(buffer, start, buffer, 0, end - start);
                    end -= start;
                    start = 0;
                }
                else
                {
                    Array.Resize(ref buffer, Math.Min(Math.Max(buffer.Length * 2, 1024), limit + 16384));
                }
            }
            int read = stream.Read(buffer, end, buffer.Length - end);
            if (read <= 0) return false;
            end += read;
            return true;
        }

        public static readonly Encoding Latin1 = Encoding.GetEncoding(28591);
    }

    sealed class HeadTooLargeException : Exception { }

    sealed class Request
    {
        public string Method, Target, Path, Version, Ip;
        public readonly List<KeyValuePair<string, string>> Headers = new List<KeyValuePair<string, string>>();
        public bool BodyRead, Close, Responded;

        public string Header(string name)
        {
            foreach (KeyValuePair<string, string> h in Headers)
                if (string.Equals(h.Key, name, StringComparison.OrdinalIgnoreCase)) return h.Value;
            return null;
        }

        public List<string> All(string name)
        {
            List<string> found = new List<string>();
            foreach (KeyValuePair<string, string> h in Headers)
                if (string.Equals(h.Key, name, StringComparison.OrdinalIgnoreCase)) found.Add(h.Value);
            return found;
        }

        public bool IsApi { get { return Path.StartsWith("/api/", StringComparison.Ordinal); } }

        // A declared body that hasn't been read: left on a kept-alive connection, it would be
        // parsed as the next request.
        public bool UnreadBody
        {
            get
            {
                if (BodyRead) return false;
                string te = Header("Transfer-Encoding");
                if (!string.IsNullOrEmpty(te)) return true;
                string cl = Header("Content-Length");
                return (string.IsNullOrEmpty(cl) ? "0" : cl).Trim() != "0";
            }
        }
    }

    sealed class Connection
    {
        public readonly Socket Socket;
        public readonly string Ip;
        public Stream Stream;
        public Reader Reader;
        public bool SignedIn;  // a request on it carried a valid session (ConnectionSlots)
        readonly Timer deadline;
        readonly object gate = new object();
        bool armed;

        public Connection(Socket socket, string ip)
        {
            Socket = socket;
            Ip = ip;
            deadline = new Timer(delegate { Abort(); }, null, Timeout.Infinite, Timeout.Infinite);
        }

        // Starts an absolute deadline unless one is running; when it passes, the socket closes.
        public void Arm(int ms)
        {
            lock (gate)
            {
                if (armed) return;
                armed = true;
                deadline.Change(ms, Timeout.Infinite);
            }
        }

        public void Disarm()
        {
            lock (gate)
            {
                armed = false;
                deadline.Change(Timeout.Infinite, Timeout.Infinite);
            }
        }

        public void Abort()
        {
            try { Socket.Shutdown(SocketShutdown.Both); } catch (Exception) { }
            try { Socket.Close(); } catch (Exception) { }
        }

        public void Dispose()
        {
            deadline.Dispose();
            if (Stream != null) { try { Stream.Close(); } catch (Exception) { } }
            Abort();
        }
    }

    public sealed partial class Server
    {
        const int MaxHead = 64 * 1024;
        const int MaxHeaders = 100;
        const int MaxJsonBody = 64 * 1024;
        const int ReadTimeoutMs = 10000;
        const int HeaderDeadlineMs = 15000;
        const int BodyDeadlineMs = 15000;
        const int WsSendTimeoutMs = 2000;
        const double WsPollSeconds = 0.25;
        const string CookieName = "sa_session";
        const string JsonType = "application/json; charset=utf-8";
        const string TextType = "text/plain; charset=utf-8";
        const string Csp = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
            + "font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'self'; "
            + "frame-ancestors 'none'; object-src 'none'; require-trusted-types-for 'script'";
        const string FeatureOffText = "This feature is turned off in the settings (FEATURES).";
        const string ReadOnlyText = "SimpleAdmin runs in read-only mode (READ_ONLY in its settings).";
        // The sections with a Windows backend: the others are reported off, so the menu hides them.
        static readonly HashSet<string> Built = new HashSet<string>(StringComparer.Ordinal) {
            "dashboard", "files", "editor", "processes", "terminal", "services", "logs", "updates", "power", "users", "security" };
        // ?auto=1 on these: a page refreshing itself, not activity
        static readonly HashSet<string> AutoRefreshPaths = new HashSet<string>(StringComparer.Ordinal) {
            "/api/processes", "/api/processes/ports", "/api/updates", "/api/updates/job", "/api/security" };
        // READ_ONLY: the only POSTs answered, an allow-list so that a route added later is refused.
        // They sign in or out, keep the server running, stop it, end sessions (all reduce access),
        // look for updates, or stop a running file search.
        static readonly HashSet<string> ReadOnlyPosts = new HashSet<string>(StringComparer.Ordinal) {
            "/api/login", "/api/logout", "/api/keepalive", "/api/stop", "/api/sessions/end", "/api/updates/check", "/api/files/search/cancel" };
        const string BadHostText = "This address isn't allowed. Open one of the addresses SimpleAdmin printed when it started.";
        static readonly Encoding Utf8Strict = new UTF8Encoding(false, true);

        readonly ServerOptions o;
        readonly IActionHost actions;
        readonly string scheme;
        readonly HostSet allowedHosts;
        readonly LoginLimiter limiter = new LoginLimiter();
        readonly RefusalLog refusals = new RefusalLog();
        readonly GpuReader gpu;
        readonly Processes processes = new Processes();
        readonly Power power;
        readonly CommandStore commands;
        readonly FileArea files;
        readonly SearchSlots searches = new SearchSlots(4);
        public readonly Sessions Sessions;
        public readonly IdleTracker Idle;

        Socket listener;
        Socket held;  // the IPv6 side of the port for an IPv4 BIND (HoldIpv6Side)
        Listener listening;
        string[] interfaceAddresses;  // read once at start, for the reachability indicator
        volatile bool stopping;
        readonly ManualResetEvent stopRequested = new ManualResetEvent(false);
        readonly ConnectionSlots slots = new ConnectionSlots();
        int wsCount;
        readonly Dictionary<Connection, bool> connections = new Dictionary<Connection, bool>();

        public Server(ServerOptions options, IActionHost actions)
        {
            o = options;
            this.actions = actions;
            scheme = options.Certificate != null ? "https" : "http";
            allowedHosts = HostRules.AllowedHosts(options.HostNames, options.HostAddresses);
            Idle = new IdleTracker(options.IdleTimeoutSeconds);
            Sessions = new Sessions(options.SessionTimeoutSeconds);
            gpu = new GpuReader(actions);
            commands = new CommandStore(options.StateDir);
            files = new FileArea(options.FileRoot.Length > 0 ? options.FileRoot : Environment.GetFolderPath(Environment.SpecialFolder.UserProfile));
            if (SettingOn("files")) processes.FilesPath = files.PathOf;
            SetUpUpdates();
            SetUpHardware();
            power = new Power(updates.BusyReason);
        }

        public string Scheme { get { return scheme; } }

        // ---- lifecycle

        public void Start()
        {
            IPAddress address;
            if (!Net.TryParseAddress(o.Bind, out address))
                throw new ServerStartException("BIND must be an IP address such as '0.0.0.0' or '127.0.0.1', not '" + o.Bind + "'.");
            Socket socket = new Socket(address.AddressFamily, SocketType.Stream, ProtocolType.Tcp);
            try
            {
                if (address.Equals(IPAddress.IPv6Any)) socket.DualMode = true;
                // No other program can bind this address and port meanwhile. That covers one
                // address family only: for an IPv4 BIND, HoldIpv6Side below holds the IPv6 side.
                socket.ExclusiveAddressUse = true;
                socket.Bind(new IPEndPoint(address, o.Port));
                socket.Listen(128);
            }
            catch (SocketException e)
            {
                socket.Close();
                if (e.SocketErrorCode == SocketError.AddressAlreadyInUse)
                    throw new ServerStartException("Port " + o.Port + " is already in use. Change PORT in the settings at the top of this file.");
                if (e.SocketErrorCode == SocketError.AccessDenied)
                    throw new ServerStartException("Port " + o.Port + " can't be used: another program holds it or Windows reserves it. Change PORT in the settings at the top of this file.");
                throw new ServerStartException("Could not listen on " + o.Bind + " port " + o.Port + " (" + e.Message + ").");
            }
            try { held = HoldIpv6Side(address, ((IPEndPoint)socket.LocalEndPoint).Port); }
            catch (ServerStartException) { socket.Close(); throw; }
            listening = Listener.Of(socket);
            interfaceAddresses = Addresses.OfInterfaces();
            listener = socket;
            Idle.Touch();  // the idle clock starts when the server is listening
            Thread accept = new Thread(AcceptLoop);
            accept.IsBackground = true;
            accept.Name = "SimpleAdmin accept";
            accept.Start();
        }

        // For an IPv4 BIND, the matching IPv6 port: [::] for 0.0.0.0, [::1] for a loopback address.
        // Windows keeps IPv4 and IPv6 ports apart, so without this another user could serve the
        // same port over IPv6 and catch browsers that open localhost or this computer's name
        // there. The socket is bound with ExclusiveAddressUse but never listens: connections to it
        // are refused and browsers fall back to IPv4. Null when there is nothing to hold or IPv6
        // isn't usable; ServerStartException when another program has the port.
        static Socket HoldIpv6Side(IPAddress bound, int port)
        {
            IPAddress other;
            if (bound.AddressFamily != AddressFamily.InterNetwork) return null;
            if (bound.Equals(IPAddress.Any)) other = IPAddress.IPv6Any;
            else if (IPAddress.IsLoopback(bound)) other = IPAddress.IPv6Loopback;
            else return null;
            if (!Socket.OSSupportsIPv6) return null;
            Socket s;
            try { s = new Socket(AddressFamily.InterNetworkV6, SocketType.Stream, ProtocolType.Tcp); }
            catch (SocketException) { return null; }  // no IPv6 on this computer
            try
            {
                s.DualMode = false;
                s.ExclusiveAddressUse = true;
                s.Bind(new IPEndPoint(other, port));
                return s;
            }
            catch (SocketException e)
            {
                s.Close();
                if (e.SocketErrorCode == SocketError.AddressAlreadyInUse || e.SocketErrorCode == SocketError.AccessDenied)
                    throw new ServerStartException("Port " + port + " is already in use for IPv6 ([" + other + "]:" + port
                        + ") by another program. Change PORT in the settings at the top of this file.");
                return null;  // IPv6 is turned off, or ::1 isn't set up
            }
        }

        public void RequestStop() { stopRequested.Set(); }

        // True once a stop was asked for (POST /api/stop, Ctrl+C) or the idle time ran out.
        public bool WaitForStop(int milliseconds)
        {
            if (stopRequested.WaitOne(milliseconds)) return true;
            if (!updates.HoldsIdle()) return Idle.Expired();
            Idle.Touch();  // the idle timeout waits for an install
            return false;
        }

        // Stops listening, lets open WebSockets send their close (at most 1 s, with terminals open
        // long enough to end their shells), then ends every connection and session.
        public void Stop()
        {
            stopping = true;
            stopRequested.Set();
            string busy = updates.BusyReason();
            if (busy != null) Log.Say("Warning: " + busy + " They go on without SimpleAdmin; their output isn't shown.");
            if (listener != null) { try { listener.Close(); } catch (Exception) { } }
            if (held != null) { try { held.Close(); } catch (Exception) { } }
            CutTerminals(null);
            bool shells;
            lock (terminalGate) { shells = terminals.Count > 0; }
            DateTime until = DateTime.UtcNow.AddMilliseconds(shells ? TerminalCutMs + TerminalGraceMs + 1000 : 1000);
            while (Interlocked.CompareExchange(ref wsCount, 0, 0) > 0 && DateTime.UtcNow < until) Thread.Sleep(20);
            Sessions.Clear();
            List<Connection> all;
            lock (connections) { all = new List<Connection>(connections.Keys); }
            foreach (Connection c in all) c.Abort();
            gpu.Stop();
            sensors.Stop();
            power.Finish();
        }

        void AcceptLoop()
        {
            while (!stopping)
            {
                Socket socket;
                try { socket = listener.Accept(); }
                catch (ObjectDisposedException) { return; }
                catch (SocketException) { if (stopping) return; continue; }
                try { OnAccept(socket); }
                catch (Exception) { try { socket.Close(); } catch (Exception) { } }
            }
        }

        // Runs in the accept loop: the network allow-list first, then the connection caps.
        void OnAccept(Socket socket)
        {
            IPAddress remote = Net.Normalize(((IPEndPoint)socket.RemoteEndPoint).Address);
            string ip = remote.ToString();
            if (!Net.IsAllowed(remote, o.Networks))
            {
                SayOnce(ip, RefusalLog.RefusedText);
                socket.Close();
                return;
            }
            if (!slots.Take(ip, Sessions.HasLive(ip)))
            {
                socket.Close();
                return;
            }
            try
            {
                Thread worker = new Thread(delegate () { Serve(socket, ip); }, 256 * 1024);
                worker.IsBackground = true;
                worker.Start();
            }
            catch (Exception)
            {
                slots.Release(ip);
                socket.Close();
            }
        }

        // ---- one connection

        void Serve(Socket socket, string ip)
        {
            Connection c = new Connection(socket, ip);
            lock (connections) { connections[c] = true; }
            try
            {
                if (stopping) return;
                socket.NoDelay = true;
                socket.ReceiveTimeout = ReadTimeoutMs;
                socket.SendTimeout = ReadTimeoutMs;
                c.Arm(HeaderDeadlineMs);  // covers the TLS handshake and the first request head
                Stream stream = new NetworkStream(socket, false);
                c.Stream = stream;
                if (o.Certificate != null)
                {
                    SslStream ssl = new SslStream(stream, false);
                    c.Stream = ssl;
                    try { ssl.AuthenticateAsServer(o.Certificate, false, o.Protocols, false); }
                    catch (Exception) { return; }  // failed or too slow (e.g. the browser refused the certificate)
                }
                c.Reader = new Reader(c.Stream);
                while (!stopping)
                {
                    c.Arm(HeaderDeadlineMs);
                    Request r = ReadRequest(c);
                    if (r == null) return;
                    if (!c.SignedIn && Session(r) != null)
                    {
                        c.SignedIn = true;
                        slots.SignedIn(ip);
                    }
                    Handle(c, r);
                    if (r.Close) return;
                }
            }
            catch (IOException) { }
            catch (SocketException) { }
            catch (ObjectDisposedException) { }
            catch (AuthenticationException) { }
            catch (Exception e)
            {
                Log.Say("Warning: connection error: " + e.GetType().Name + ": " + Log.Printable(e.Message, 200));
            }
            finally
            {
                lock (connections) { connections.Remove(c); }
                c.Dispose();
                slots.Release(ip, c.SignedIn);
            }
        }

        // The next request, or null when the client closed the connection (or a reply already
        // ended it). The header deadline is disarmed once the head is in.
        Request ReadRequest(Connection c)
        {
            string head;
            try { head = c.Reader.ReadHead(MaxHead); }
            catch (HeadTooLargeException)
            {
                Request big = new Request();
                big.Path = "/"; big.Method = "GET"; big.Close = true; big.Ip = c.Ip;
                c.Disarm();
                SendText(c, big, 431, "431 Request Header Fields Too Large\n");
                return null;
            }
            c.Disarm();
            if (head == null) return null;
            Request r = new Request();
            r.Ip = c.Ip;
            r.Path = "/";
            string[] lines = head.Split(new string[] { "\r\n" }, StringSplitOptions.None);
            string[] words = lines[0].Split(new char[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
            if (words.Length == 0) { r.Close = true; return r.Close ? null : r; }
            if (words.Length != 3 || !Regex.IsMatch(words[2], @"^HTTP/1\.[0-9]$"))
            {
                r.Method = "GET"; r.Close = true;
                if (words.Length >= 2) r.Path = words[1].Split('?')[0];
                if (words.Length == 3 && Regex.IsMatch(words[2], @"^HTTP/[2-9]\.[0-9]$")) SendError(c, r, 505);
                else SendError(c, r, 400);
                return null;
            }
            r.Method = words[0];
            r.Target = words[1];
            r.Path = r.Target.Split('?')[0];
            r.Version = words[2];
            for (int i = 1; i < lines.Length; i++)
            {
                string line = lines[i];
                int colon = line.IndexOf(':');
                if (colon <= 0 || line[0] == ' ' || line[0] == '\t' || r.Headers.Count >= MaxHeaders)
                {
                    r.Close = true;
                    if (r.Headers.Count >= MaxHeaders) SendError(c, r, 431); else SendError(c, r, 400);
                    return null;
                }
                r.Headers.Add(new KeyValuePair<string, string>(line.Substring(0, colon).Trim(), line.Substring(colon + 1).Trim()));
            }
            string connection = (r.Header("Connection") ?? "").ToLowerInvariant();
            if (r.Version == "HTTP/1.1") r.Close = connection.Contains("close");
            else r.Close = !connection.Contains("keep-alive");
            return r;
        }

        void Handle(Connection c, Request r)
        {
            // Allowed hosts: right after the network allow-list and before routing.
            if (r.All("Host").Count > 1)
            {
                r.Close = true;
                if (r.IsApi) SendJsonError(c, r, 400, "bad_request", "The request has more than one Host header.");
                else SendText(c, r, 400, "400 Bad Request\n");
                return;
            }
            if (!HostRules.HostOk(r.Header("Host"), allowedHosts, o.Port, scheme))
            {
                r.Close = true;
                if (r.IsApi) SendJsonError(c, r, 403, "bad_host", BadHostText);
                else SendText(c, r, 403, BadHostText + "\n");
                return;
            }
            if (r.Method != "GET" && r.Method != "POST")
            {
                r.Close = true;
                SendError(c, r, 501);
                return;
            }
            try
            {
                Route(c, r);
            }
            catch (BadRequestException e)
            {
                r.Close = true;
                SendJsonError(c, r, e.Status, e.Code, e.Message);
            }
            catch (ApiException e) { SendJsonError(c, r, e.Status, e.Code, e.Message); }
            catch (IOException) { r.Close = true; }
            catch (SocketException) { r.Close = true; }
            catch (ObjectDisposedException) { r.Close = true; }
            catch (Exception e)
            {
                r.Close = true;
                Exception inner = e;
                while (inner.InnerException != null) inner = inner.InnerException;
                if (Session(r) == null) SayOnce(r.Ip, ActivityRecord.OutsideError + " (from {0})");
                else Log.Say("Warning: internal error on " + r.Method + " " + Log.Printable(r.Path, 200) + ": "
                    + inner.GetType().Name + ": " + Log.Printable(inner.Message, 200));
                if (!r.Responded)
                {
                    try { SendJsonError(c, r, 500, "internal", "Something went wrong on the server."); }
                    catch (Exception) { }
                }
            }
        }

        // ---- responses

        static string Reason(int status)
        {
            switch (status)
            {
                case 101: return "Switching Protocols";
                case 200: return "OK";
                case 201: return "Created";
                case 202: return "Accepted";
                case 204: return "No Content";
                case 400: return "Bad Request";
                case 401: return "Unauthorized";
                case 403: return "Forbidden";
                case 404: return "Not Found";
                case 405: return "Method Not Allowed";
                case 409: return "Conflict";
                case 411: return "Length Required";
                case 413: return "Request Entity Too Large";
                case 415: return "Unsupported Media Type";
                case 429: return "Too Many Requests";
                case 431: return "Request Header Fields Too Large";
                case 500: return "Internal Server Error";
                case 501: return "Not Implemented";
                case 502: return "Bad Gateway";
                case 503: return "Service Unavailable";
                case 505: return "HTTP Version Not Supported";
                case 507: return "Insufficient Storage";
                default: return "Unknown";
            }
        }

        void Respond(Connection c, Request r, int status, byte[] body, string contentType, string[] extra)
        {
            Respond(c, r, status, body, contentType, extra, body == null ? 0 : body.Length);
        }

        // length: of what the caller sends after this, when the body isn't in memory.
        void Respond(Connection c, Request r, int status, byte[] body, string contentType, string[] extra, long length)
        {
            if (r.UnreadBody) r.Close = true;
            // Without a session a connection gets one answer: it can't hold a place for long
            // (ConnectionSlots). A browser signs in and goes on over a new connection.
            if (!r.Close && status != 101 && Session(r) == null) r.Close = true;
            StringBuilder h = new StringBuilder();
            h.Append("HTTP/1.1 ").Append(status).Append(' ').Append(Reason(status)).Append("\r\n");
            h.Append("Server: SimpleAdmin\r\n");
            h.Append("Date: ").Append(DateTime.UtcNow.ToString("r", CultureInfo.InvariantCulture)).Append("\r\n");
            h.Append("Content-Security-Policy: ").Append(Csp).Append("\r\n");
            h.Append("X-Content-Type-Options: nosniff\r\n");
            h.Append("Referrer-Policy: no-referrer\r\n");
            if (r.IsApi) h.Append("Cache-Control: no-store\r\n");
            if (contentType != null) h.Append("Content-Type: ").Append(contentType).Append("\r\n");
            if (extra != null)
                for (int i = 0; i + 1 < extra.Length; i += 2) h.Append(extra[i]).Append(": ").Append(extra[i + 1]).Append("\r\n");
            if (status != 101 && status != 204) h.Append("Content-Length: ").Append(length).Append("\r\n");
            if (r.Close && status != 101) h.Append("Connection: close\r\n");
            h.Append("\r\n");
            byte[] head = Encoding.ASCII.GetBytes(h.ToString());
            byte[] all = new byte[head.Length + (body == null ? 0 : body.Length)];
            Buffer.BlockCopy(head, 0, all, 0, head.Length);
            if (body != null) Buffer.BlockCopy(body, 0, all, head.Length, body.Length);
            r.Responded = true;
            c.Stream.Write(all, 0, all.Length);
            c.Stream.Flush();
        }

        void SendText(Connection c, Request r, int status, string text)
        {
            Respond(c, r, status, Encoding.UTF8.GetBytes(text), TextType, null);
        }

        void SendJson(Connection c, Request r, int status, object value, string[] extra)
        {
            Respond(c, r, status, Encoding.UTF8.GetBytes(Json.Write(value)), JsonType, extra);
        }

        void SendJsonError(Connection c, Request r, int status, string code, string message)
        {
            SendJsonError(c, r, status, code, message, null);
        }

        void SendJsonError(Connection c, Request r, int status, string code, string message, string[] extra)
        {
            SendJson(c, r, status, Obj("error", code, "message", message), extra);
        }

        // The generic error page (Python's send_error): nothing from the request is echoed.
        void SendError(Connection c, Request r, int status)
        {
            string phrase = Reason(status);
            if (r.IsApi) SendJsonError(c, r, status, phrase.ToLowerInvariant().Replace(' ', '_'), phrase);
            else SendText(c, r, status, status + " " + phrase + "\n");
        }

        static OrderedDictionary Obj(params object[] pairs)
        {
            OrderedDictionary d = new OrderedDictionary();
            for (int i = 0; i + 1 < pairs.Length; i += 2) d[(string)pairs[i]] = pairs[i + 1];
            return d;
        }

        // ---- request helpers

        string Token(Request r)
        {
            foreach (string header in r.All("Cookie"))
            {
                foreach (string part in header.Split(';'))
                {
                    string p = part.Trim();
                    int eq = p.IndexOf('=');
                    if (eq > 0 && p.Substring(0, eq) == CookieName && eq + 1 < p.Length) return p.Substring(eq + 1);
                }
            }
            return null;
        }

        // The valid session token, or null. Looking it up is not activity.
        string Session(Request r)
        {
            string token = Token(r);
            return token != null && Sessions.Valid(token) ? token : null;
        }

        bool OriginOk(Request r)
        {
            return HostRules.OriginOk(r.Header("Origin"), r.Header("Host"), allowedHosts, o.Port, scheme);
        }

        bool PostChecksOk(Request r)
        {
            return OriginOk(r) && r.Header("X-SimpleAdmin") == "1";
        }

        string[] Cookie(string token, bool expire)
        {
            string value = CookieName + "=" + token + "; HttpOnly; SameSite=Strict; Path=/";
            if (expire) value += "; Max-Age=0";
            if (scheme == "https") value += "; Secure";
            return new string[] { "Set-Cookie", value };
        }

        object ReadJson(Connection c, Request r) { return ReadJson(c, r, MaxJsonBody); }

        object ReadJson(Connection c, Request r, int limit) { return ReadJson(c, r, limit, BodyDeadlineMs); }

        object ReadJson(Connection c, Request r, int limit, int deadlineMs)
        {
            if (!string.IsNullOrEmpty(r.Header("Transfer-Encoding")))
                throw new BadRequestException(400, "bad_request", "Chunked request bodies are not supported.");
            string text = r.Header("Content-Length");
            long length;
            if (string.IsNullOrEmpty(text)) text = "0";
            if (!long.TryParse(text.Trim(), NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out length) || length < 0)
                throw new BadRequestException(400, "bad_request", "Invalid Content-Length.");
            if (length > limit) throw new BadRequestException(413, "too_large", "The request body is too large.");
            byte[] raw;
            c.Arm(deadlineMs);
            try { raw = c.Reader.ReadExact((int)length); }
            finally { c.Disarm(); }
            r.BodyRead = true;
            if (raw.Length != length) throw new BadRequestException(400, "bad_request", "The request body was cut short.");
            if (raw.Length == 0) return new Dictionary<string, object>();
            try { return Json.Parse(Utf8Strict.GetString(raw)); }
            catch (Exception) { throw new BadRequestException(400, "bad_request", "The request body is not valid JSON."); }
        }

        static string FeatureFor(string path)
        {
            if (path == "/api/users" || path.StartsWith("/api/users/", StringComparison.Ordinal)) return "users";
            if (path == "/api/stats" || path == "/ws/stats" || path == "/api/hardware") return "dashboard";
            if (path == "/api/processes" || path.StartsWith("/api/processes/", StringComparison.Ordinal)) return "processes";
            if (path == "/api/services" || path.StartsWith("/api/services/", StringComparison.Ordinal)) return "services";
            if (path == "/api/files/text") return "editor";
            if (path == "/api/files" || path.StartsWith("/api/files/", StringComparison.Ordinal)) return "files";
            if (path == "/api/power") return "power";
            if (path == "/api/security") return "security";
            if (path == "/api/updates" || path.StartsWith("/api/updates/", StringComparison.Ordinal)) return "updates";
            if (path == "/api/logs" || path.StartsWith("/api/logs/", StringComparison.Ordinal) || path == "/ws/logs") return "logs";
            if (path == "/ws/terminal" || path.StartsWith("/api/terminal/", StringComparison.Ordinal)) return "terminal";
            return null;
        }

        bool SettingOn(string feature)
        {
            bool on;
            return !o.Features.TryGetValue(feature, out on) || on;
        }

        // Running any command is as strong as the terminal, so it needs both switches.
        bool MayStartCommands { get { return SettingOn("processes") && SettingOn("terminal"); } }

        // False, after answering 403 feature_off, if FEATURES turns this path's feature off.
        bool FeatureOn(Connection c, Request r)
        {
            string feature = FeatureFor(r.Path);
            // the editor is a part of Files
            if (feature == null || (SettingOn(feature) && (feature != "editor" || SettingOn("files")) && (r.Path != "/api/processes/start" || MayStartCommands))) return true;
            SendJsonError(c, r, 403, "feature_off", FeatureOffText);
            return false;
        }

        // ---- routes

        void Route(Connection c, Request r)
        {
            string path = r.Path;
            string method = r.Method;
            if (method == "GET" && !r.IsApi && path != "/ws/stats" && path != "/ws/terminal" && path != "/ws/logs")
            {
                Asset asset;
                if (o.Assets.TryGetValue(path, out asset)) Respond(c, r, 200, asset.Body, asset.ContentType, null);
                else SendText(c, r, 404, "404 Not Found\n");
                return;
            }
            if (r.IsApi && (stopping || stopRequested.WaitOne(0)))
            {
                // A kept-alive connection can still bring a request after the sessions are gone:
                // "stopping", not "not logged in", so the page says SimpleAdmin stopped.
                r.Close = true;
                SendJsonError(c, r, 503, "stopping", "SimpleAdmin is stopping.");
                return;
            }
            string allowed;  // the methods this path answers
            switch (path)
            {
                case "/api/session": case "/api/system": case "/api/stats": case "/ws/stats": case "/ws/terminal":
                case "/ws/logs": case "/api/logs": case "/api/logs/summary": case "/api/logs/files":
                case "/api/security": case "/api/hardware": case "/api/sessions":
                case "/api/processes": case "/api/processes/ports": case "/api/processes/info":
                case "/api/services": case "/api/services/info": case "/api/services/scheduled":
                    allowed = "GET"; break;
                case "/api/files": case "/api/files/download": case "/api/files/info": case "/api/files/search":
                    allowed = "GET"; break;
                case "/api/files/upload": case "/api/files/mkdir": case "/api/files/new": case "/api/files/rename":
                case "/api/files/move": case "/api/files/copy": case "/api/files/delete": case "/api/files/chmod":
                case "/api/files/chown": case "/api/files/search/cancel":
                    allowed = "POST"; break;
                case "/api/files/text": case "/api/power": case "/api/terminal/commands": allowed = "GET POST"; break;
                case "/api/login": case "/api/logout": case "/api/keepalive": case "/api/stop":
                case "/api/sessions/end": case "/api/processes/end": case "/api/processes/start":
                case "/api/services/action": case "/api/updates/check": case "/api/updates/install": allowed = "POST"; break;
                case "/api/updates": case "/api/updates/job": case "/api/updates/history": case "/api/updates/apps": allowed = "GET"; break;
                case "/api/users": allowed = "GET POST"; break;
                default: allowed = AccountChange.Route(path) != null ? "POST" : null; break;
            }
            if (allowed == null)
            {
                if (r.IsApi) SendJsonError(c, r, 404, "not_found", "There is no such API endpoint.");
                else SendText(c, r, 404, "404 Not Found\n");
                return;
            }
            if (allowed.IndexOf(method, StringComparison.Ordinal) < 0)
            {
                SendJsonError(c, r, 405, "method_not_allowed", "This method is not allowed here.");
                return;
            }
            if (path == "/api/session") { ApiSession(c, r); return; }
            if (path == "/api/login") { ApiLogin(c, r); return; }
            if (path == "/ws/stats") { WsStats(c, r); return; }
            if (path == "/ws/terminal") { WsTerminal(c, r); return; }
            if (path == "/ws/logs") { WsLogs(c, r); return; }
            string token = Session(r);
            if (token == null) { SendJsonError(c, r, 401, "not_logged_in", "Log in first."); return; }
            if (method == "POST" && !PostChecksOk(r))
            {
                SendJsonError(c, r, 403, "bad_origin", "The request did not come from this page.");
                return;
            }
            if (method == "POST" && o.ReadOnly && !ReadOnlyPosts.Contains(path))
            {
                SendJsonError(c, r, 403, "read_only_mode", ReadOnlyText);
                return;
            }
            if (!FeatureOn(c, r)) return;
            if (FeatureFor(path) == "users" && !UsersGateOk(c, r)) return;
            if (!IsAutoRefresh(r))
            {
                Idle.Touch();  // only requests that pass every check count as activity
                Sessions.Touch(token);
            }
            if (FeatureFor(path) == "users") { ApiUsers(c, r); return; }  // a name is part of the path
            switch (path)
            {
                case "/api/logout":
                    Sessions.Drop(token);
                    CutTerminals(token);
                    Log.Say("Logged out (from " + r.Ip + ")");
                    Respond(c, r, 204, null, null, Cookie("", true));
                    break;
                case "/api/system": SendJson(c, r, 200, SystemBody(), null); break;
                case "/api/stats": SendJson(c, r, 200, StatsBody(token), null); break;
                case "/api/processes": case "/api/processes/ports": case "/api/processes/info":
                case "/api/processes/end": case "/api/processes/start": ApiProcesses(c, r); break;
                case "/api/services": SendJson(c, r, 200, RunAction("services", "{}"), null); break;
                case "/api/services/scheduled": SendJson(c, r, 200, RunAction("scheduled", "{}"), null); break;
                case "/api/services/info":
                    string service;
                    if (!Query(r).TryGetValue("id", out service)) service = "";
                    SendJson(c, r, 200, RunAction("service-info", Json.Write(Obj("id", service))), null);
                    break;
                case "/api/services/action": ServiceAction(c, r); break;
                case "/api/sessions": SendJson(c, r, 200, Obj("sessions", Sessions.Listing(token)), null); break;
                case "/api/sessions/end": EndSessions(c, r, token); break;
                case "/api/power": ApiPower(c, r); break;
                case "/api/security": ApiSecurity(c, r); break;
                case "/api/hardware": ApiHardware(c, r); break;
                case "/api/updates": case "/api/updates/check": case "/api/updates/install": case "/api/updates/job":
                case "/api/updates/history": case "/api/updates/apps": ApiUpdates(c, r); break;
                case "/api/logs": case "/api/logs/summary": case "/api/logs/files": ApiLogs(c, r, token); break;
                case "/api/terminal/commands": ApiCommands(c, r); break;
                case "/api/files": case "/api/files/download": case "/api/files/info": case "/api/files/search": case "/api/files/upload":
                case "/api/files/mkdir": case "/api/files/new": case "/api/files/rename": case "/api/files/move": case "/api/files/copy":
                case "/api/files/delete": case "/api/files/chmod": case "/api/files/chown": case "/api/files/search/cancel": case "/api/files/text":
                    ApiFiles(c, r, token); break;
                case "/api/keepalive": Respond(c, r, 204, null, null, null); break;
                case "/api/stop":
                    string busy = updates.BusyReason();
                    if (busy != null) throw new ApiException(409, "busy", busy + " SimpleAdmin can stop when they're done.");
                    r.Close = true;
                    Respond(c, r, 202, null, null, null);
                    RequestStop();
                    break;
            }
        }

        // ?auto=1 on these: a page refreshing itself, not activity.
        static bool IsAutoRefresh(Request r)
        {
            if (!AutoRefreshPaths.Contains(r.Path)) return false;
            string value;
            return Query(r).TryGetValue("auto", out value) && value == "1";
        }

        static string Unescape(string text)
        {
            List<byte> bytes = new List<byte>();
            for (int i = 0; i < text.Length; i++)
            {
                char ch = text[i];
                byte code;
                if (ch == '+') bytes.Add(32);
                else if (ch != '%') bytes.AddRange(Utf8Strict.GetBytes(ch.ToString()));
                else if (i + 2 < text.Length && byte.TryParse(text.Substring(i + 1, 2), NumberStyles.AllowHexSpecifier, CultureInfo.InvariantCulture, out code))
                {
                    bytes.Add(code);
                    i += 2;
                }
                else bytes.Add(37);
            }
            return Utf8Strict.GetString(bytes.ToArray());
        }

        // The query string by name; a repeated name is refused.
        static Dictionary<string, string> Query(Request r)
        {
            Dictionary<string, string> found = new Dictionary<string, string>(StringComparer.Ordinal);
            int mark = r.Target.IndexOf('?');
            if (mark < 0 || mark == r.Target.Length - 1) return found;
            foreach (string pair in r.Target.Substring(mark + 1).Split('&'))
            {
                int equals = pair.IndexOf('=');
                string name, value;
                try
                {
                    if (equals < 0) throw new ArgumentException();
                    name = Unescape(pair.Substring(0, equals));
                    value = Unescape(pair.Substring(equals + 1));
                }
                catch (ArgumentException) { throw new BadRequestException(400, "bad_request", "The query string is malformed."); }  // also bad UTF-8
                if (found.ContainsKey(name)) throw new BadRequestException(400, "bad_request", Log.Printable(name, 80) + " is given twice.");
                found[name] = value;
            }
            return found;
        }

        void ApiProcesses(Connection c, Request r)
        {
            try
            {
                if (r.Path == "/api/processes") SendJson(c, r, 200, processes.Listing(), null);
                else if (r.Path == "/api/processes/ports") SendJson(c, r, 200, processes.Ports(), null);
                else if (r.Path == "/api/processes/info")
                {
                    string pid, start;
                    Dictionary<string, string> query = Query(r);
                    query.TryGetValue("pid", out pid);
                    query.TryGetValue("start", out start);
                    SendJson(c, r, 200, processes.Info(pid, start), null);
                }
                else if (r.Path == "/api/processes/end") EndProcess(c, r);
                else StartProcess(c, r);
            }
            catch (ProcessException e) { SendJsonError(c, r, e.Status, e.Code, e.Message); }
        }

        void ApiPower(Connection c, Request r)
        {
            if (r.Method == "GET") { SendJson(c, r, 200, power.Status(), null); return; }
            IDictionary<string, object> body = ReadJson(c, r) as IDictionary<string, object>;
            string action = body == null ? null : Get(body, "action") as string;
            power.Request(action);
            Log.Say((action == "restart" ? "Restart" : "Shutdown") + " requested (from " + r.Ip + ")");
            SendJson(c, r, 202, Obj("action", action), null);
        }

        // Ends one session by id, every other one, or all. Their streams notice by themselves.
        void EndSessions(Connection c, Request r, string token)
        {
            IDictionary<string, object> body = ReadJson(c, r) as IDictionary<string, object>;
            object id = body == null ? null : Get(body, "id");
            bool others = body != null && true.Equals(Get(body, "others")), all = body != null && true.Equals(Get(body, "all"));
            if (body == null || body.Count != 1 || !(others || all || (id is string && ((string)id).Length > 0)))
                throw new BadRequestException(400, "bad_request", "Send {\"id\": ...}, {\"others\": true} or {\"all\": true}.");
            string[] ended;
            string what;
            if (others)
            {
                ended = Sessions.EndOthers(token);
                what = ended.Length + " other session" + (ended.Length == 1 ? "" : "s");
            }
            else if (all) { ended = Sessions.EndAll(); what = "every session"; }
            else
            {
                what = "a session";
                foreach (OrderedDictionary row in Sessions.Listing(token))
                    if ((string)row["id"] == (string)id) what = "the session of " + row["browser"] + " from " + row["ip"];
                string found = Sessions.End((string)id);
                if (found == null) { SendJsonError(c, r, 404, "not_found", "That session has already ended."); return; }
                if (found == token) what = "its own session";
                ended = new string[] { found };
            }
            foreach (string gone in ended) CutTerminals(gone);
            Log.Say("Signed out " + what + " (by " + r.Ip + ")");
            if (Array.IndexOf(ended, token) >= 0) Respond(c, r, 204, null, null, Cookie("", true));
            else SendJson(c, r, 200, Obj("ended", ended.Length), null);
        }

        // A PowerShell action's answer: its object, or its refusal as an ApiException.
        IDictionary<string, object> RunAction(string name, string args)
        {
            IDictionary<string, object> result;
            try { result = ActionResult(actions.Invoke(name, args)); }
            catch (Exception e)
            {
                Exception inner = e;
                while (inner.InnerException != null) inner = inner.InnerException;
                throw new ApiException(502, "failed", inner.Message.Trim());
            }
            IDictionary<string, object> refusal = Get(result, "refusal") as IDictionary<string, object>;
            if (refusal == null) return result;
            throw new ApiException((int)(double)Get(refusal, "status"), (string)Get(refusal, "code"), (string)Get(refusal, "message"));
        }

        readonly object serviceGate = new object();

        void ServiceAction(Connection c, Request r)
        {
            IDictionary<string, object> body = ReadJson(c, r) as IDictionary<string, object>;
            string id = body == null ? null : Get(body, "id") as string, action = body == null ? null : Get(body, "action") as string;
            if (id == null || action == null) throw new BadRequestException(400, "bad_request", "Send id and action as text.");
            string what = "Service " + Log.Printable(id, 120);
            string done = action == "start" ? "started" : action == "stop" ? "stopped" : "restarted";
            IDictionary<string, object> result;
            try
            {
                // One at a time: a slow one must not take every runspace from the dashboard.
                lock (serviceGate) { result = RunAction("service-action", Json.Write(Obj("id", id, "action", action))); }
            }
            catch (ApiException e)
            {
                // It was tried: who asked is logged either way
                if (e.Code == "failed") Log.Say(what + " couldn't be " + done + ": " + Log.Printable(e.Message, 200) + " (from " + r.Ip + ")");
                throw;
            }
            // Logged before the answer: a browser that has gone must not lose the line.
            Log.Say(what + " " + done + " (from " + r.Ip + ")");
            SendJson(c, r, 200, result, null);
        }

        void EndProcess(Connection c, Request r)
        {
            IDictionary<string, object> body = ReadJson(c, r) as IDictionary<string, object>;
            if (body == null) throw new BadRequestException(400, "bad_request", "Send pid, start and force.");
            object pid = Get(body, "pid"), force = Get(body, "force");
            string start = Get(body, "start") as string;
            if (!(pid is double) || (double)pid < 0 || (double)pid > uint.MaxValue || (double)pid != Math.Floor((double)pid) || start == null || !(force is bool))
                throw new BadRequestException(400, "bad_request", "Send pid as a whole number, start as text and force as true or false.");
            processes.End((long)(double)pid, start, (bool)force);
            Log.Say("Process " + (long)(double)pid + ((bool)force ? " force-ended" : " asked to end") + " (from " + r.Ip + ")");
            Respond(c, r, 204, null, null, null);
        }

        void StartProcess(Connection c, Request r)
        {
            IDictionary<string, object> body = ReadJson(c, r) as IDictionary<string, object>;
            string command = body == null ? null : Get(body, "command") as string;
            if (command == null) throw new BadRequestException(400, "bad_request", "Send command as text.");
            long pid = processes.Start(command);
            string program = Log.Printable(command.Trim().Split(' ', '\t')[0], 80);
            Log.Say("Started " + program + " as process " + pid + " (from " + r.Ip + ")");
            SendJson(c, r, 201, Obj("pid", pid), null);
        }

        void ApiSession(Connection c, Request r)
        {
            SendJson(c, r, 200, Obj("authenticated", Session(r) != null, "version", o.Version), null);
        }

        void ApiLogin(Connection c, Request r)
        {
            if (!PostChecksOk(r))
            {
                SendJsonError(c, r, 403, "bad_origin", "The request did not come from this page.");
                return;
            }
            IDictionary<string, object> body = ReadJson(c, r) as IDictionary<string, object>;
            object value = null;
            if (body != null) body.TryGetValue("password", out value);
            string password = value as string;
            if (password == null) throw new BadRequestException(400, "bad_request", "Send the password as {\"password\": ...}.");
            LoginTicket ticket;
            double wait = limiter.Attempt(r.Ip, out ticket);
            if (wait > 0)
            {
                int retry = Math.Max(1, (int)Math.Ceiling(wait));
                SayOnce(r.Ip, "Login refused: too many attempts (from {0})");
                SendJson(c, r, 429, Obj("error", "too_many_attempts", "retry_after", retry,
                    "message", "Too many attempts. Try again in " + retry + " seconds."),
                    new string[] { "Retry-After", retry.ToString(CultureInfo.InvariantCulture) });
                return;
            }
            if (!Security.PasswordsMatch(password, o.Password))
            {
                SayOnce(r.Ip, "Login failed: wrong password (from {0})");
                SendJsonError(c, r, 401, "wrong_password", "Wrong password.");
                return;
            }
            limiter.Succeeded(r.Ip, ticket);
            Idle.Touch();
            string token = Sessions.Create(r.Ip, Sessions.BrowserLabel(r.Header("User-Agent")));
            Log.Say("Logged in (from " + r.Ip + ")");
            SendJson(c, r, 200, Obj("ok", true), Cookie(token, false));
        }

        // A line about someone not logged in, at most once a minute per address (RefusalLog).
        void SayOnce(string ip, string text)
        {
            string line = refusals.Note(ip, text);
            if (line != null) Log.Say(line);
        }

        static IDictionary<string, object> ActionResult(string json)
        {
            IDictionary<string, object> d = Json.Parse(json) as IDictionary<string, object>;
            if (d == null) throw new InvalidOperationException("the system action did not return an object");
            return d;
        }

        static object Get(IDictionary<string, object> d, string key)
        {
            object value;
            return d.TryGetValue(key, out value) ? value : null;
        }

        OrderedDictionary SystemBody()
        {
            IDictionary<string, object> info = ActionResult(actions.Invoke("system", "{}"));
            OrderedDictionary features = new OrderedDictionary();
            foreach (string name in ServerOptions.FeatureNames)
            {
                features[name] = Built.Contains(name) && SettingOn(name);
            }
            return Obj("hostname", o.Hostname, "os", Get(info, "os"), "os_version", Get(info, "os_version"),
                "uptime_s", Get(info, "uptime_s"), "ips", o.Ips,
                "reach", Reachability.Of(o.Networks, interfaceAddresses, listening, o.Ips, scheme, o.Port), "elevated", Get(info, "elevated"),
                "features", features, "start_commands", MayStartCommands, "version", o.Version, "idle_timeout_s", Number(o.IdleTimeoutSeconds),
                "session_timeout_s", Number(o.SessionTimeoutSeconds),
                "refresh", Obj("dashboard_s", Number(o.DashboardRefreshSeconds), "processes_s", Number(o.ProcessesRefreshSeconds)),
                "read_only", o.ReadOnly);
        }

        // A whole number without its decimals in JSON.
        static object Number(double value)
        {
            return value == Math.Floor(value) ? (object)(long)value : value;
        }

        static object Tenths(double? value)
        {
            return value.HasValue ? (object)Math.Round(value.Value, 1) : null;
        }

        OrderedDictionary StatsBody(string token)
        {
            double? gpuPct = gpu.Latest();  // before the sample: a cold reader may wait briefly
            OrderedDictionary read = sensors.Latest();
            IDictionary<string, object> s = ActionResult(actions.Invoke("stats", "{}"));
            return Obj("ts", Get(s, "ts"), "cpu_pct", Get(s, "cpu_pct"), "mem", Get(s, "mem"), "disks", Get(s, "disks"), "sensors", read,
                "gpu_pct", gpuPct.HasValue ? (object)gpuPct.Value : null,
                "idle_remaining_s", Tenths(Idle.Remaining()), "session_remaining_s", Tenths(Sessions.Remaining(token)));
        }

        // ---- WebSocket

        // The session token if this upgrade request passes the checks, else null (answered).
        string WsChecks(Connection c, Request r)
        {
            string token = Session(r);
            if (token == null) { SendJsonError(c, r, 401, "not_logged_in", "Log in first."); return null; }
            if (!OriginOk(r)) { SendJsonError(c, r, 403, "bad_origin", "The request did not come from this page."); return null; }
            if (o.ReadOnly && r.Path == "/ws/terminal") { SendJsonError(c, r, 403, "read_only_mode", ReadOnlyText); return null; }
            if (!FeatureOn(c, r)) return null;
            string key = r.Header("Sec-WebSocket-Key") ?? "";
            bool upgrade = (r.Header("Upgrade") ?? "").ToLowerInvariant() == "websocket";
            bool connection = (r.Header("Connection") ?? "").ToLowerInvariant().Contains("upgrade");
            bool version = r.Header("Sec-WebSocket-Version") == "13";
            if (!(upgrade && connection && WebSocket.KeyOk(key) && version))
            {
                SendJsonError(c, r, 400, "bad_request", "Expected a WebSocket upgrade.");
                return null;
            }
            return token;
        }

        void WsAccept(Connection c, Request r)
        {
            r.Close = true;
            Respond(c, r, 101, null, null, new string[] {
                "Upgrade", "websocket", "Connection", "Upgrade", "Sec-WebSocket-Accept", WebSocket.AcceptKey(r.Header("Sec-WebSocket-Key") ?? "") });
        }

        void WsStats(Connection c, Request r)
        {
            string token = WsChecks(c, r);
            if (token == null) return;
            WsAccept(c, r);
            Interlocked.Increment(ref wsCount);
            try { WsLoop(c, token); }
            finally { Interlocked.Decrement(ref wsCount); }
        }

        void WsSend(Connection c, byte[] payload, int opcode)
        {
            byte[] frame = WebSocket.EncodeFrame(payload, opcode);
            c.Stream.Write(frame, 0, frame.Length);
            c.Stream.Flush();
        }

        void WsClose(Connection c, int code)
        {
            try { WsSend(c, new byte[] { (byte)(code >> 8), (byte)code }, WebSocket.Close); }
            catch (Exception) { }
        }

        void WsLoop(Connection c, string token)
        {
            c.Socket.SendTimeout = WsSendTimeoutMs;
            WebSocketInput input = new WebSocketInput(c);
            double nextPush = 0;
            while (true)
            {
                if (stopping) { WsClose(c, 1001); return; }
                if (!Sessions.Valid(token)) { WsClose(c, 1008); return; }  // logged out or timed out: the socket must not outlive it
                double now = Clock.Monotonic();
                if (now >= nextPush)
                {
                    byte[] payload;
                    try { payload = Encoding.UTF8.GetBytes(Json.Write(StatsBody(token))); }
                    catch (Exception) { WsClose(c, 1011); return; }
                    WsSend(c, payload, WebSocket.Text);
                    nextPush = now + o.DashboardRefreshSeconds;
                }
                while (true)
                {
                    WebSocketFrame frame;
                    try { frame = input.Next(); }
                    catch (WebSocketProtocolException e) { WsClose(c, e.Code); return; }
                    if (frame == null) break;
                    if (frame.Opcode == WebSocket.Close) { WsClose(c, 1000); return; }
                    if (frame.Opcode == WebSocket.Ping) WsSend(c, frame.Payload, WebSocket.Pong);
                    // Pongs and data frames from the client are ignored in this version.
                }
                double waitSeconds = Math.Max(0.01, Math.Min(WsPollSeconds, nextPush - Clock.Monotonic()));
                if (!input.Wait(TimeSpan.FromSeconds(waitSeconds), null)) return;
            }
        }
    }
}
