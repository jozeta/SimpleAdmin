// GET /api/security: SimpleAdmin's own settings, the checks of Windows (src/ps/60-security.ps1)
// and the last updates check.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Generic;
    using System.Collections.Specialized;

    public sealed partial class Updates
    {
        // The Security section's "Updates" item, from the last check.
        public OrderedDictionary SummaryCheck()
        {
            OrderedDictionary body = State();
            if (body["checked_at"] == null)
                return Server.Check("updates", "Updates", "unknown", (bool)body["checking"] ? "Checking for updates... this can take a minute." : "Updates haven't been checked yet.", "");
            int waiting = 0, security = 0, restarts = 0, answered = 0;
            List<string> failed = new List<string>(), skipped = new List<string>();
            string error = null;
            foreach (OrderedDictionary s in (OrderedDictionary[])body["sources"])
            {
                if ((bool)s["skipped"]) { skipped.Add(s["name"] + " wasn't checked: " + s["note"]); continue; }
                if (!string.IsNullOrEmpty((string)s["error"])) { failed.Add((string)s["name"]); error = error ?? (string)s["error"]; continue; }
                answered++;
                foreach (OrderedDictionary u in (OrderedDictionary[])s["updates"])
                {
                    waiting++;
                    if ((bool)u["security"]) security++;
                    if ((bool)u["restart"]) restarts++;
                }
            }
            if (answered == 0) return Server.Check("updates", "Updates", "unknown", "The update tools couldn't be asked: " + (error ?? string.Join(" ", skipped.ToArray())), "");
            bool restart = (bool)body["restart_needed"];
            List<string> parts = new List<string>();
            if (waiting == 0) parts.Add(skipped.Count > 0 ? "No updates are waiting in what was checked." : "No updates are waiting.");
            else parts.Add(waiting + (waiting == 1 ? " update is waiting" : " updates are waiting") + (security > 0 ? " (" + security + " for security)." : "."));
            if (restarts > 0) parts.Add(restarts + (restarts == 1 ? " of them restarts the computer." : " of them restart the computer."));
            if (restart) parts.Add("A restart is needed to finish installing updates.");
            if (failed.Count > 0) parts.Add(string.Join(", ", failed.ToArray()) + " couldn't be checked.");
            parts.AddRange(skipped);
            return Server.Check("updates", "Updates", waiting > 0 || restart ? "attention" : failed.Count > 0 ? "unknown" : "ok", string.Join(" ", parts.ToArray()),
                waiting > 0 ? "See them, and install them, on the Updates page." : restart ? "Restart this computer (Power) when it suits." : "");
        }
    }

    public sealed partial class Server
    {
        const double ChecksReuseSeconds = 10;
        readonly object checksGate = new object();  // one run at a time
        List<object> checksFound;
        double checksRead, checksTime;

        internal static OrderedDictionary Check(string id, string title, string state, string detail, string how)
        {
            return Obj("id", id, "title", title, "state", state, "detail", Log.Printable(detail, 300), "how", how);
        }

        List<object> RunChecks()
        {
            List<object> all = new List<object>();
            const string settings = " in the settings at the top of the SimpleAdmin file and start it again.";
            if (o.Certificate != null) all.Add(Check("https", "HTTPS", "ok", "Traffic to SimpleAdmin is encrypted.", ""));
            else all.Add(Check("https", "HTTPS", "attention", "HTTPS is off: the password and everything on these pages cross the network unencrypted.", "Set $HTTPS = $true" + settings));
            if (o.Password.Length > 0) all.Add(Check("password", "Password", "ok", "Signing in needs a password.", ""));
            else all.Add(Check("password", "Password", "attention", "The password is empty: anyone who can open this page can sign in.", "Set $PASSWORD" + settings));
            string internet = Reachability.Of(o.Networks, interfaceAddresses, listening, o.Ips, scheme, o.Port)["internet"] as string;
            const string network = "Who can connect", setNetworks = "Set $ALLOWED_NETWORKS = @('private')";
            if (internet == "blocked") all.Add(Check("network", network, "ok", "Only devices on private networks can reach SimpleAdmin.", ""));
            else if (internet == "exposed")
                all.Add(Check("network", network, "attention", "SimpleAdmin can be reached from the internet: this computer has a public address and ALLOWED_NETWORKS admits it.",
                    setNetworks + settings));
            else
                all.Add(Check("network", network, "attention", "ALLOWED_NETWORKS admits public addresses, so a port forward on your router would make SimpleAdmin reachable from the internet.",
                    setNetworks + " unless you need this."));
            all.AddRange((IEnumerable<object>)Get(RunAction("security", "{}"), "checks"));
            return all;
        }

        void ApiSecurity(Connection c, Request r)
        {
            List<object> checks;
            double at;
            lock (checksGate)
            {
                if (checksFound == null || Clock.Monotonic() - checksRead >= ChecksReuseSeconds)
                {
                    checksFound = RunChecks();
                    checksRead = Clock.Monotonic();
                    checksTime = LogPages.Now();
                }
                checks = new List<object>(checksFound);
                at = checksTime;
            }
            OrderedDictionary body = Obj("checks", checks, "checked_at", at);
            if (SettingOn("updates"))
            {
                // Fresh on every look: that check runs on its own.
                OrderedDictionary state = updates.State();
                checks.Add(updates.SummaryCheck());
                body["updates"] = Obj("checking", state["checking"], "checked_at", state["checked_at"]);
            }
            SendJson(c, r, 200, body, null);
        }
    }
}
