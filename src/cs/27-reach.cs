// Where this server can be reached from (`reach` in /api/system), as reachability() in
// src/py/40-stats.py: worked out from the allow-list, the addresses on this computer's interfaces
// and the listening socket. Nothing is sent to any outside host.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Generic;
    using System.Collections.Specialized;
    using System.Net;
    using System.Net.Sockets;

    // How the server actually listens, read from its bound socket.
    public sealed class Listener
    {
        public readonly IPAddress Address;  // an IPv4-mapped address reads as IPv4
        public readonly bool DualStack;     // an IPv6 socket that also accepts IPv4

        public Listener(IPAddress address, bool dualStack)
        {
            Address = Net.Normalize(address);
            DualStack = dualStack;
        }

        public static Listener Of(Socket socket)
        {
            bool dual = socket.AddressFamily == AddressFamily.InterNetworkV6 && socket.DualMode;
            return new Listener(((IPEndPoint)socket.LocalEndPoint).Address, dual);
        }

        public bool Wildcard { get { return Address.Equals(IPAddress.Any) || Address.Equals(IPAddress.IPv6Any); } }
    }

    public static class Reachability
    {
        // 100.64.0.0/10 (carrier-grade NAT) is not private: other customers of the same ISP share
        // it, so admitting it is not "private only", and an address in it is reachable by them.
        static readonly Network[] Private = Net.ParseNetworks(Net.PrivateNetworks);
        static readonly Network[] Loopback = Net.ParseNetworks(new string[] { "127.0.0.0/8", "::1/128" });
        static readonly Network[] Mapped = Net.ParseNetworks(new string[] { "::ffff:0:0/96" });
        // Unspecified, multicast and reserved addresses: nobody can connect to them.
        static readonly Network[] Unusable = Net.ParseNetworks(new string[] {
            "0.0.0.0/32", "224.0.0.0/4", "240.0.0.0/4",
            "ff00::/8", "::/8", "100::/8", "200::/7", "400::/6", "800::/5", "1000::/4", "4000::/3", "6000::/3",
            "8000::/3", "a000::/3", "c000::/3", "e000::/4", "f000::/5", "f800::/6", "fe00::/9",
        });

        static bool Within(Network net, Network[] ranges)
        {
            foreach (Network range in ranges) if (net.IsWithin(range)) return true;
            return false;
        }

        static bool InAny(IPAddress address, IEnumerable<Network> nets)
        {
            foreach (Network net in nets) if (net.Contains(address)) return true;
            return false;
        }

        // The addresses the listener answers on: the bound address, or for a wildcard bind the
        // non-loopback addresses of the families it serves, IPv4 first.
        static List<IPAddress> Served(Listener listener, string[] addresses)
        {
            List<IPAddress> v4 = new List<IPAddress>(), v6 = new List<IPAddress>();
            if (!listener.Wildcard) { v4.Add(listener.Address); return v4; }
            foreach (string text in addresses)
            {
                IPAddress a;
                if (!Net.TryNormalize(text, out a) || IPAddress.IsLoopback(a)) continue;
                List<IPAddress> family = a.AddressFamily == AddressFamily.InterNetwork ? v4 : v6;
                if (!family.Contains(a)) family.Add(a);
            }
            if (listener.Address.AddressFamily == AddressFamily.InterNetwork) return v4;
            if (!listener.DualStack) return v6;
            v4.AddRange(v6);
            return v4;
        }

        // addresses: every interface address, or null when they couldn't be read (then the answer
        // assumes the worst). shown: the addresses the page lists; the URL prefers one of them, and
        // uses only them when addresses is null.
        public static OrderedDictionary Of(Network[] nets, string[] addresses, Listener listener, string[] shown, string scheme, int port)
        {
            List<Network> beyondLoopback = new List<Network>(), beyondPrivate = new List<Network>();
            foreach (Network net in nets)
            {
                if (!Within(net, Loopback)) beyondLoopback.Add(net);
                // Clients' IPv4-mapped addresses are unwrapped, so mapped networks never admit anyone.
                if (!Within(net, Private) && !Within(net, Mapped)) beyondPrivate.Add(net);
            }
            if (IPAddress.IsLoopback(listener.Address) || beyondLoopback.Count == 0) return Answer(false, null, "blocked");

            bool complete = addresses != null;
            List<IPAddress> served = Served(listener, complete ? addresses : shown);
            bool usable = false, exposed = false;
            IPAddress best = null;
            foreach (IPAddress a in served)
            {
                if (!InAny(a, Private) && !InAny(a, Unusable) && InAny(a, beyondPrivate)) exposed = true;
                if (listener.Wildcard && IsLinkLocal(a)) continue;
                usable = true;
                if (InAny(a, beyondLoopback) && (best == null || Better(a, best, shown))) best = a;
            }
            // The benefit of the doubt when the addresses are unknown, or none is usable.
            bool reachable = best != null || !complete || (listener.Wildcard && !usable);
            string url = best == null ? null : scheme + "://" + Addresses.UrlHost(best.ToString()) + ":" + port;
            string internet = "port_forward_only";
            if (beyondPrivate.Count == 0) internet = "blocked";
            else if (!complete || exposed) internet = "exposed";
            return Answer(reachable, url, internet);
        }

        static bool IsLinkLocal(IPAddress a)
        {
            byte[] b = a.GetAddressBytes();
            return a.IsIPv6LinkLocal || (b.Length == 4 && b[0] == 169 && b[1] == 254);
        }

        // IPv4 first, and among those one the page shows.
        static bool Better(IPAddress a, IPAddress than, string[] shown)
        {
            if (a.AddressFamily != than.AddressFamily) return a.AddressFamily == AddressFamily.InterNetwork;
            return IsShown(a, shown) && !IsShown(than, shown);
        }

        static bool IsShown(IPAddress address, string[] shown)
        {
            foreach (string text in shown)
            {
                IPAddress a;
                if (Net.TryNormalize(text, out a) && a.Equals(address)) return true;
            }
            return false;
        }

        static OrderedDictionary Answer(bool reachable, string url, string internet)
        {
            OrderedDictionary lan = new OrderedDictionary(), answer = new OrderedDictionary();
            lan["reachable"] = reachable;
            lan["url"] = url;
            answer["lan"] = lan;
            answer["internet"] = internet;
            return answer;
        }
    }
}
