// Restart and shut down, as src/py/57-power.py: checked, then run a second after the answer.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Specialized;
    using System.Threading;

    public sealed class Power
    {
        const int DelayMs = 1000;
        const int TimeoutMs = 30000;
        const double GraceSeconds = 600;

        readonly Func<bool> elevated;
        readonly Func<string> busy;
        readonly Func<string, ToolResult> run;
        readonly Action<Action> later;
        readonly Action<string> say;
        readonly Func<double> now;
        readonly object gate = new object();
        Thread waiting;
        string pending;  // the action asked for, until its deadline or until its command fails
        double asked, until;

        public Power(Func<string> busy) : this(Rights.Elevated, busy, null, null, Log.Say, Clock.Default) { }

        // run, later, say and now can be replaced in tests.
        public Power(Func<bool> elevated, Func<string> busy, Func<string, ToolResult> run, Action<Action> later, Action<string> say, Func<double> now)
        {
            this.elevated = elevated;
            this.busy = busy;
            this.run = run ?? delegate (string args) { return Tool.Run(Tool.System32("shutdown.exe"), args, TimeoutMs); };
            this.later = later ?? InASecond;
            this.say = say;
            this.now = now;
        }

        // /f: with a time of 0 Windows would otherwise wait for programs with unsaved work.
        static string Args(string action) { return (action == "restart" ? "/r" : "/s") + " /f /t 0"; }
        static string How(string action) { return "shutdown.exe " + Args(action); }
        static string Going(string action) { return "This computer is already going to " + (action == "restart" ? "restart" : "shut down") + "."; }

        // The action asked for and not yet failed or expired, or null.
        public string Pending()
        {
            string expired = null;
            double ago = 0;
            lock (gate)
            {
                if (pending == null || now() <= until) return pending;
                expired = pending;
                ago = now() - asked;
                pending = null;
            }
            say("Warning: the " + expired + " was asked for " + (long)ago + " s ago but this computer didn't go down. It can be asked for again.");
            return null;
        }

        public OrderedDictionary Status()
        {
            string going = Pending();
            OrderedDictionary how = new OrderedDictionary();
            how["restart"] = How("restart");
            how["shutdown"] = How("shutdown");
            OrderedDictionary d = new OrderedDictionary();
            d["elevated"] = elevated();
            d["actions"] = new string[] { "restart", "shutdown" };
            d["how"] = how;
            d["busy"] = going != null ? Going(going) : NullIfEmpty(busy());
            return d;
        }

        static string NullIfEmpty(string s) { return string.IsNullOrEmpty(s) ? null : s; }

        public void Request(string action)
        {
            if (action != "restart" && action != "shutdown") throw new ApiException(400, "bad_request", "The action is restart or shutdown.");
            if (!elevated()) throw new ApiException(403, "not_elevated", "Run SimpleAdmin as administrator / root to restart or shut down this computer.");
            Pending();  // an expired request is cleared (and said) first
            lock (gate)
            {
                if (pending != null) throw new ApiException(409, "busy", Going(pending));
                pending = action;
                asked = now();
                until = asked + (DelayMs + TimeoutMs) / 1000.0 + GraceSeconds;
            }
            // Claimed first, then the updates asked (they do the same the other way round): of a
            // restart and an install asked for at once, at least one sees the other.
            bool ok = false;
            try
            {
                string why = NullIfEmpty(busy());
                if (why != null) throw new ApiException(409, "busy", why);
                later(delegate () { Go(action); });
                ok = true;
            }
            finally { if (!ok) Clear(action); }
        }

        void InASecond(Action go)
        {
            Thread t = new Thread(delegate () { Thread.Sleep(DelayMs); go(); });
            t.IsBackground = true;
            t.Name = "SimpleAdmin power";
            lock (gate) { waiting = t; }
            t.Start();
        }

        // SimpleAdmin stopping in that second waits, so an accepted request always runs.
        public void Finish()
        {
            Thread t;
            lock (gate) { t = waiting; }
            if (t != null) t.Join(DelayMs + TimeoutMs + 1000);
        }

        void Clear(string action) { lock (gate) { if (pending == action) pending = null; } }

        void Go(string action)
        {
            string why;
            try
            {
                ToolResult result = run(Args(action));
                if (result.TimedOut)
                {
                    say("Warning: the " + action + " command (" + How(action) + ") didn't answer within " + TimeoutMs / 1000 + " s; this computer may still go down.");
                    return;
                }
                if (result.ExitCode == 0) return;
                why = result.FirstLine() ?? "it ended with code " + result.ExitCode;
            }
            catch (Exception e) { why = e.Message; }
            Clear(action);  // it didn't happen: it may be asked again
            say("Error: the " + action + " couldn't be started (" + How(action) + "): " + Log.Printable(why, 200));
        }
    }
}
