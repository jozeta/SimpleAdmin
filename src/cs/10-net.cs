// Network allow-list (ALLOWED_NETWORKS) and the Host / Origin rules of docs/api.md.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Generic;
    using System.Globalization;
    using System.Net;
    using System.Net.Sockets;
    using System.Text.RegularExpressions;

    public sealed class Network
    {
        readonly byte[] bytes;
        readonly int prefix;
        public readonly AddressFamily Family;

        public Network(IPAddress address, int prefix)
        {
            this.bytes = address.GetAddressBytes();
            this.prefix = prefix;
            this.Family = address.AddressFamily;
        }

        public bool Contains(IPAddress address)
        {
            if (address == null || address.AddressFamily != Family) return false;
            byte[] other = address.GetAddressBytes();
            int full = prefix / 8, rest = prefix % 8;
            for (int i = 0; i < full; i++) if (other[i] != bytes[i]) return false;
            if (rest == 0) return true;
            int mask = (0xFF << (8 - rest)) & 0xFF;
            return (other[full] & mask) == (bytes[full] & mask);
        }

        // Whether every address of this network is in the other one.
        public bool IsWithin(Network other)
        {
            return prefix >= other.prefix && other.Contains(new IPAddress(bytes));
        }

        public override string ToString()
        {
            return new IPAddress(bytes) + "/" + prefix.ToString(CultureInfo.InvariantCulture);
        }
    }

    public static class Net
    {
        public static readonly string[] PrivateNetworks = {
            "127.0.0.0/8", "::1/128", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
            "169.254.0.0/16", "fe80::/10", "fc00::/7",
        };
        static readonly Regex Dotted = new Regex(@"^([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})$");

        // Strict parse: dotted-quad IPv4 (no leading zeros) or IPv6 without a zone.
        public static bool TryParseAddress(string text, out IPAddress address)
        {
            address = null;
            if (string.IsNullOrEmpty(text) || text.IndexOf('%') >= 0) return false;
            if (text.IndexOf(':') >= 0)
            {
                IPAddress parsed;
                if (!IPAddress.TryParse(text, out parsed) || parsed.AddressFamily != AddressFamily.InterNetworkV6) return false;
                address = parsed;
                return true;
            }
            Match m = Dotted.Match(text);
            if (!m.Success) return false;
            byte[] b = new byte[4];
            for (int i = 0; i < 4; i++)
            {
                string part = m.Groups[i + 1].Value;
                int n = int.Parse(part, CultureInfo.InvariantCulture);
                if (n > 255 || (part.Length > 1 && part[0] == '0')) return false;
                b[i] = (byte)n;
            }
            address = new IPAddress(b);
            return true;
        }

        // Drops any %zone and unwraps IPv4-mapped IPv6 (a dual-stack socket reports ::ffff:a.b.c.d).
        public static IPAddress Normalize(string text)
        {
            if (text == null) throw new FormatException("no address");
            int zone = text.IndexOf('%');
            if (zone >= 0) text = text.Substring(0, zone);
            IPAddress address;
            if (!TryParseAddress(text, out address)) throw new FormatException("not an IP address: " + text);
            return Normalize(address);
        }

        public static IPAddress Normalize(IPAddress address)
        {
            if (address.AddressFamily == AddressFamily.InterNetworkV6)
            {
                if (address.IsIPv4MappedToIPv6) return address.MapToIPv4();
                return new IPAddress(address.GetAddressBytes());  // without the scope id
            }
            return address;
        }

        public static bool TryNormalize(string text, out IPAddress address)
        {
            try { address = Normalize(text); return true; }
            catch (FormatException) { address = null; return false; }
        }

        static string Quote(string s)
        {
            return s.IndexOf('\'') >= 0 && s.IndexOf('"') < 0 ? "\"" + s + "\"" : "'" + s.Replace("'", "\\'") + "'";
        }

        public static Network ParseNetwork(string text)
        {
            string head = "ALLOWED_NETWORKS has an invalid network " + Quote(text ?? "");
            if (text == null) throw new ArgumentException(head + " (not text)");
            int slash = text.IndexOf('/');
            string addressText = slash < 0 ? text : text.Substring(0, slash);
            IPAddress address;
            if (!TryParseAddress(addressText, out address))
                throw new ArgumentException(head + " (" + Quote(text) + " does not appear to be an IPv4 or IPv6 network)");
            int max = address.AddressFamily == AddressFamily.InterNetwork ? 32 : 128;
            int prefix = max;
            if (slash >= 0)
            {
                string p = text.Substring(slash + 1);
                if (!Regex.IsMatch(p, "^[0-9]{1,3}$") || (prefix = int.Parse(p, CultureInfo.InvariantCulture)) > max)
                    throw new ArgumentException(head + " (" + Quote(p) + " is not a valid netmask)");
            }
            Network net = new Network(address, prefix);
            byte[] b = address.GetAddressBytes();
            for (int bit = prefix; bit < max; bit++)
            {
                if ((b[bit / 8] & (0x80 >> (bit % 8))) != 0)
                {
                    Network masked = new Network(Masked(address, prefix), prefix);
                    throw new ArgumentException(head + " (" + text + " has host bits set); use the network address, e.g. " + masked);
                }
            }
            return net;
        }

        static IPAddress Masked(IPAddress address, int prefix)
        {
            byte[] b = address.GetAddressBytes();
            for (int bit = prefix; bit < b.Length * 8; bit++) b[bit / 8] = (byte)(b[bit / 8] & ~(0x80 >> (bit % 8)));
            return new IPAddress(b);
        }

        // "private" expands to PrivateNetworks; anything else is one CIDR (or one address).
        public static Network[] ParseNetworks(string[] items)
        {
            List<Network> result = new List<Network>();
            foreach (string item in items ?? new string[0])
            {
                if (item == null) throw new ArgumentException("ALLOWED_NETWORKS entries must be text");
                if (item == "private") { foreach (string p in PrivateNetworks) result.Add(ParseNetwork(p)); }
                else result.Add(ParseNetwork(item));
            }
            return result.ToArray();
        }

        public static bool IsAllowed(IPAddress address, Network[] networks)
        {
            if (address == null) return false;
            address = Normalize(address);
            foreach (Network net in networks) if (net.Contains(address)) return true;
            return false;
        }

        public static bool IsAllowed(string address, Network[] networks)
        {
            IPAddress parsed;
            return TryNormalize(address, out parsed) && IsAllowed(parsed, networks);
        }

        public static bool IsLoopback(string address)
        {
            IPAddress parsed;
            return TryNormalize(address, out parsed) && IPAddress.IsLoopback(parsed);
        }

        // Login back-off bucket: the address for IPv4, the /64 prefix for IPv6, and all of
        // fe80::/10 as one (a device on the link can use any link-local address it likes).
        public static string LimiterKey(string address)
        {
            IPAddress parsed;
            if (!TryNormalize(address, out parsed)) return address ?? "";
            if (parsed.AddressFamily == AddressFamily.InterNetworkV6)
            {
                byte[] b = parsed.GetAddressBytes();
                if (b[0] == 0xFE && (b[1] & 0xC0) == 0x80) return "fe80::/10";
                return Masked(parsed, 64) + "/64";
            }
            return parsed.ToString();
        }
    }

    public sealed class HostPort
    {
        public string Host;
        public int Port;  // -1 when the value names no port
        public HostPort(string host, int port) { Host = host; Port = port; }
    }

    public sealed class HostSet
    {
        readonly Dictionary<string, bool> items = new Dictionary<string, bool>(StringComparer.Ordinal);
        public void Add(string host) { items[host] = true; }
        public bool Contains(string host) { return host != null && items.ContainsKey(host); }
        public string[] ToArray() { return new List<string>(items.Keys).ToArray(); }
    }

    public static class HostRules
    {
        static readonly Regex Name = new Regex("^[a-z0-9._-]+$");
        static readonly Regex PortPart = new Regex("^:[0-9]{1,5}$");

        // Parses a Host header value (or the part of an Origin after the scheme). Names come back
        // lower-cased with one trailing dot dropped; IPv6 as "[compressed]" without a zone.
        public static HostPort SplitHost(string value)
        {
            if (string.IsNullOrEmpty(value) || value != value.Trim()) return null;
            string host, rest;
            if (value[0] == '[')
            {
                int end = value.IndexOf(']');
                if (end < 0) return null;
                string inner = value.Substring(1, end - 1);
                int zone = inner.IndexOf('%');
                if (zone >= 0) inner = inner.Substring(0, zone);
                IPAddress address;
                if (!Net.TryParseAddress(inner, out address) || address.AddressFamily != AddressFamily.InterNetworkV6) return null;
                host = "[" + address + "]";
                rest = value.Substring(end + 1);
            }
            else
            {
                int colons = value.Split(':').Length - 1;
                if (colons > 1) return null;
                int colon = value.IndexOf(':');
                host = colon < 0 ? value : value.Substring(0, colon);
                rest = colon < 0 ? "" : value.Substring(colon);
                host = host.ToLowerInvariant();
                if (host.EndsWith(".", StringComparison.Ordinal)) host = host.Substring(0, host.Length - 1);
                if (!Name.IsMatch(host)) return null;
                IPAddress v4;
                if (Net.TryParseAddress(host, out v4)) host = v4.ToString();
            }
            if (rest.Length == 0) return new HostPort(host, -1);
            if (!PortPart.IsMatch(rest)) return null;
            int port = int.Parse(rest.Substring(1), CultureInfo.InvariantCulture);
            if (port > 65535) return null;
            return new HostPort(host, port);
        }

        // The names this server answers to: its names (no ports) and addresses, normalised.
        public static HostSet AllowedHosts(string[] names, string[] addresses)
        {
            HostSet set = new HostSet();
            foreach (string name in names ?? new string[0])
            {
                HostPort parsed = SplitHost(name);
                if (parsed != null && parsed.Port < 0) set.Add(parsed.Host);
            }
            foreach (string text in addresses ?? new string[0])
            {
                IPAddress address;
                if (text == null || !Net.TryNormalize(text, out address)) continue;
                set.Add(address.AddressFamily == AddressFamily.InterNetworkV6 ? "[" + address + "]" : address.ToString());
            }
            return set;
        }

        static bool IsIpLiteral(string host)
        {
            IPAddress unused;
            return host.StartsWith("[", StringComparison.Ordinal) || Net.TryParseAddress(host, out unused);
        }

        static int WithDefault(int port, string scheme)
        {
            return port >= 0 ? port : (scheme == "https" ? 443 : 80);
        }

        // An IP literal with our port is fine (an address cannot be rebound); a name must be ours.
        public static bool HostOk(string value, HostSet allowed, int port, string scheme)
        {
            HostPort parsed = SplitHost(value);
            if (parsed == null || WithDefault(parsed.Port, scheme) != port) return false;
            return IsIpLiteral(parsed.Host) || allowed.Contains(parsed.Host);
        }

        // Origin must be <scheme>://<this request's Host>, and that Host must be allowed.
        public static bool OriginOk(string origin, string hostHeader, HostSet allowed, int port, string scheme)
        {
            string prefix = scheme + "://";
            if (origin == null || !origin.StartsWith(prefix, StringComparison.Ordinal)) return false;
            if (!HostOk(hostHeader, allowed, port, scheme)) return false;
            HostPort o = SplitHost(origin.Substring(prefix.Length));
            HostPort h = SplitHost(hostHeader);
            return o != null && o.Host == h.Host && WithDefault(o.Port, scheme) == WithDefault(h.Port, scheme);
        }
    }
}
