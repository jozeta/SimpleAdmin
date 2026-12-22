// The Server's terminal: WS /ws/terminal and the saved commands.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Generic;
    using System.Collections.Specialized;
    using System.ComponentModel;
    using System.Text;
    using System.Threading;

    // The frames a WebSocket client sends, read in the background so a loop can wait for them and
    // for something else at once.
    sealed class WebSocketInput
    {
        readonly Connection c;
        readonly byte[] chunk = new byte[16384];
        byte[] buffer;
        int length;
        IAsyncResult pending;

        public WebSocketInput(Connection c)
        {
            this.c = c;
            buffer = c.Reader.TakeBuffered();
            length = buffer.Length;
        }

        // The next whole frame, or null. WebSocketProtocolException for a protocol violation.
        public WebSocketFrame Next()
        {
            WebSocketFrame frame = WebSocket.TryReadFrame(buffer, 0, length);
            if (frame == null) return null;
            Buffer.BlockCopy(buffer, frame.Length, buffer, 0, length - frame.Length);
            length -= frame.Length;
            return frame;
        }

        // Waits until the client sent something, also is set, or the time is up. False when the
        // client has gone.
        public bool Wait(TimeSpan time, WaitHandle also)
        {
            if (pending == null) pending = c.Stream.BeginRead(chunk, 0, chunk.Length, null, null);
            if (also != null) WaitHandle.WaitAny(new WaitHandle[] { pending.AsyncWaitHandle, also }, time);
            else pending.AsyncWaitHandle.WaitOne(time);
            if (!pending.IsCompleted) return true;
            int read = c.Stream.EndRead(pending);
            pending = null;
            if (read <= 0) return false;
            if (length + read > buffer.Length)
                Array.Resize(ref buffer, Math.Max(length + read, Math.Min(buffer.Length * 2 + 16384, WebSocket.MaxPayload + 16384)));
            Buffer.BlockCopy(chunk, 0, buffer, length, read);
            length += read;
            return true;
        }
    }

    public sealed partial class Server
    {
        const int TerminalSendTimeoutMs = 30000;  // a slow phone link may take a while to take a burst
        const int TerminalGraceMs = 2000;         // asked to close, then ended by force after this long
        const int TerminalCutMs = 1000;           // logout or stop: a socket still open after this is cut

        readonly object terminalGate = new object();
        readonly Dictionary<Connection, string> terminals = new Dictionary<Connection, string>();  // and its session
        int terminalSlots;

        void ApiCommands(Connection c, Request r)
        {
            if (r.Method == "GET") { SendJson(c, r, 200, commands.Read(), null); return; }
            IDictionary<string, object> body = ReadJson(c, r, CommandStore.MaxBody) as IDictionary<string, object>;
            object version = body == null ? null : Get(body, "version");
            if (body == null || body.Count != 2 || !body.ContainsKey("commands") || !(version is double) || (double)version != Math.Floor((double)version) || Math.Abs((double)version) > 1e15)
                throw new BadRequestException(400, "bad_request", "Send {\"version\": N, \"commands\": [...]} with the version you read.");
            OrderedDictionary saved = commands.Replace((long)(double)version, Get(body, "commands"));
            Log.Say("Saved terminal commands changed: " + ((object[])saved["commands"]).Length + " now (from " + r.Ip + ")");
            SendJson(c, r, 200, saved, null);
        }

        // A terminal normally notices the end of its session, or the stop, within a quarter of a
        // second; one stuck sending to a slow client is cut, which ends its loop and its shell.
        // token null: all of them.
        void CutTerminals(string token)
        {
            lock (terminalGate) { if (terminals.Count == 0) return; }
            Thread t = new Thread(delegate ()
            {
                Thread.Sleep(TerminalCutMs);
                List<Connection> stuck = new List<Connection>();
                lock (terminalGate)
                {
                    foreach (KeyValuePair<Connection, string> open in terminals)
                        if (token == null || open.Value == token) stuck.Add(open.Key);
                }
                foreach (Connection c in stuck) c.Abort();
            });
            t.IsBackground = true;
            t.Start();
        }

        void WsTerminal(Connection c, Request r)
        {
            string token = WsChecks(c, r);
            if (token == null) return;
            string cols, rows;
            Dictionary<string, string> query = Query(r);
            query.TryGetValue("cols", out cols);
            query.TryGetValue("rows", out rows);
            int width = TerminalRules.Size(cols, 80), height = TerminalRules.Size(rows, 24);
            string shell = TerminalRules.Shell(o.Shell);
            lock (terminalGate)
            {
                if (terminalSlots >= o.MaxTerminals) throw new ApiException(503, "busy", o.MaxTerminals + " terminals are open already: close one first.");
                terminalSlots++;
            }
            try
            {
                PtySession session;
                try { session = new PtySession(shell, width, height, Environment.GetFolderPath(Environment.SpecialFolder.UserProfile)); }
                catch (Win32Exception e) { throw new ApiException(500, "no_shell", "The shell couldn't be started: " + e.Message.Trim()); }
                Interlocked.Increment(ref wsCount);
                try
                {
                    lock (terminalGate) { terminals[c] = token; }
                    WsAccept(c, r);
                    Log.Say("Terminal opened (from " + r.Ip + ")");
                    c.Socket.SendTimeout = TerminalSendTimeoutMs;
                    TerminalLoop(c, token, session);
                }
                finally
                {
                    // The shell is ended inside the counted part, so that stopping waits for it.
                    lock (terminalGate) { terminals.Remove(c); }
                    session.Close(TerminalGraceMs);
                    Log.Say("Terminal closed (from " + r.Ip + ")");
                    Interlocked.Decrement(ref wsCount);
                }
            }
            finally { lock (terminalGate) { terminalSlots--; } }
        }

        // Shell output -> binary frames; binary frames -> shell input (activity); text frames ->
        // control. Ends when the shell exits, the page goes, the session ends or the server stops.
        void TerminalLoop(Connection c, string token, PtySession session)
        {
            WebSocketInput input = new WebSocketInput(c);
            int last = 0;  // opcode of the last data frame, for continuation frames
            while (true)
            {
                if (stopping) { WsClose(c, 1001); return; }
                if (!Sessions.Valid(token)) { WsClose(c, 1008); return; }
                byte[] output = session.Read();
                if (output == null)
                {
                    // Everything the shell wrote has been sent: say how it ended.
                    while (session.ExitCode == null && !stopping) Thread.Sleep(10);
                    WsSend(c, Encoding.UTF8.GetBytes(Json.Write(Obj("type", "exit", "code", session.ExitCode ?? 0))), WebSocket.Text);
                    WsClose(c, 1000);
                    return;
                }
                if (output.Length > 0) WsSend(c, output, WebSocket.Binary);
                WebSocketFrame frame;
                try
                {
                    while ((frame = input.Next()) != null)
                    {
                        int opcode = frame.Opcode == 0 ? last : frame.Opcode;
                        if (opcode == WebSocket.Binary)
                        {
                            last = opcode;
                            // Typing is activity; output never is, nor the terminal's own answers to
                            // queries in it (they would let printed text keep the server up).
                            if (!TerminalRules.IsReport(frame.Payload)) { Idle.Touch(); Sessions.Touch(token); }
                            if (!session.Write(frame.Payload)) { WsClose(c, 1009); return; }
                        }
                        else if (opcode == WebSocket.Text)
                        {
                            last = opcode;
                            int[] size = TerminalRules.Control(Utf8Strict.GetString(frame.Payload));
                            if (size != null) session.Resize(size[0], size[1]);
                        }
                        else if (opcode == WebSocket.Close) { WsClose(c, 1000); return; }
                        else if (opcode == WebSocket.Ping) WsSend(c, frame.Payload, WebSocket.Pong);
                    }
                }
                catch (WebSocketProtocolException e) { WsClose(c, e.Code); return; }
                catch (FormatException) { WsClose(c, 1003); return; }
                catch (DecoderFallbackException) { WsClose(c, 1003); return; }
                if (!input.Wait(output.Length > 0 ? TimeSpan.Zero : TimeSpan.FromSeconds(WsPollSeconds), session.OutputReady)) return;
            }
        }
    }
}
