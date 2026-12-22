// The Logs routes and WS /ws/logs.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Specialized;
    using System.Text;
    using System.Text.RegularExpressions;
    using System.Threading;

    public sealed partial class Server
    {
        const double FollowEverySeconds = 0.5, FollowDrainSeconds = 2;
        readonly EventLogs logs = new EventLogs();

        void ApiLogs(Connection c, Request r, string token)
        {
            if (r.Path == "/api/logs/files") { SendJson(c, r, 200, logs.Files(), null); return; }
            LogQuery q = LogQuery.Parse(Query(r), LogPages.Now());
            if (r.Path == "/api/logs") { SendJson(c, r, 200, logs.Search(q), null); return; }
            // A page's newer count stops its older one; two tabs (view) don't stop each other's.
            string view = Asked(Query(r), "view");
            SendJson(c, r, 200, logs.Summary(q, token + (Regex.IsMatch(view, @"\A[A-Za-z0-9]{1,32}\z") ? view : "")), null);
        }

        void WsLogs(Connection c, Request r)
        {
            string token = WsChecks(c, r);
            if (token == null) return;
            // The search's own problems are sent in the stream, then close code 4000 + the HTTP
            // status: a page can't read the status of a refused upgrade.
            WsAccept(c, r);
            c.Socket.SendTimeout = WsSendTimeoutMs;
            LogFollow follow;
            try { follow = logs.Follow(LogQuery.Parse(Query(r), LogPages.Now())); }
            catch (ApiException e) { WsRefuse(c, e.Status, e.Code, e.Message); return; }
            catch (BadRequestException e) { WsRefuse(c, e.Status, e.Code, e.Message); return; }
            Interlocked.Increment(ref wsCount);
            try { LogsLoop(c, token, follow); }
            finally
            {
                follow.Dispose();
                Interlocked.Decrement(ref wsCount);
            }
        }

        void WsJson(Connection c, OrderedDictionary message, string type)
        {
            message["type"] = type;
            WsSend(c, Encoding.UTF8.GetBytes(Json.Write(message)), WebSocket.Text);
        }

        void WsRefuse(Connection c, int status, string code, string message)
        {
            WsJson(c, Obj("error", code, "message", message), "error");
            WsClose(c, 4000 + status);
        }

        // A background stream: not activity.
        void LogsLoop(Connection c, string token, LogFollow follow)
        {
            WebSocketInput input = new WebSocketInput(c);
            WsJson(c, follow.Info, "start");
            double next = Clock.Monotonic() + FollowEverySeconds, end = double.PositiveInfinity;
            while (true)
            {
                if (stopping) { WsClose(c, 1001); return; }
                if (!Sessions.Valid(token)) { WsClose(c, 1008); return; }
                double now = Clock.Monotonic();
                if (now >= next)
                {
                    string failed = follow.Failed;  // asked first: what came before it is sent first
                    if (failed != null && double.IsPositiveInfinity(end)) end = now + FollowDrainSeconds;
                    OrderedDictionary batch = follow.Take();
                    if (!Sessions.Valid(token)) { WsClose(c, 1008); return; }
                    bool some = ((object[])batch["entries"]).Length > 0;
                    if (some || (int)batch["dropped"] > 0) WsJson(c, batch, "entries");
                    if (failed != null && (!some || now >= end))
                    {
                        WsJson(c, Obj("error", "failed", "message", failed), "error");
                        WsClose(c, 1011);
                        return;
                    }
                    next = failed != null ? now : now + FollowEverySeconds;
                }
                WebSocketFrame frame;
                try
                {
                    while ((frame = input.Next()) != null)
                    {
                        if (frame.Opcode == WebSocket.Close) { WsClose(c, 1000); return; }
                        if (frame.Opcode == WebSocket.Ping) WsSend(c, frame.Payload, WebSocket.Pong);
                    }
                }
                catch (WebSocketProtocolException e) { WsClose(c, e.Code); return; }
                if (!input.Wait(TimeSpan.FromSeconds(Math.Max(0.01, Math.Min(WsPollSeconds, next - Clock.Monotonic()))), null)) return;
            }
        }
    }
}
