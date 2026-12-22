// The dashboard's temperatures, fans and hardware card (docs/api.md, "Hardware"), all without
// administrator rights: a graphics card's own figures from Windows' graphics kernel (Task Manager's
// source), an NVMe disk's health log, and what src/ps/65-hardware.ps1 reads.
namespace SimpleAdmin
{
    using System;
    using System.Collections.Generic;
    using System.Collections.Specialized;
    using System.IO;
    using System.Runtime.InteropServices;
    using System.Text;
    using System.Threading;
    using Microsoft.Win32.SafeHandles;

    // Questions to a disk or volume that need no right to read it.
    static class Device
    {
        const uint QueryProperty = 0x2D1400;

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        static extern SafeFileHandle CreateFileW(string name, uint access, uint share, IntPtr security, uint creation, uint flags, IntPtr template);
        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool DeviceIoControl(SafeFileHandle device, uint code, byte[] input, int inputSize, byte[] output, int outputSize, out int got, IntPtr overlapped);

        // The answer, or null when there is no such device or it can't say.
        public static byte[] Ask(string name, uint code, byte[] input, int size)
        {
            using (SafeFileHandle device = CreateFileW("\\\\.\\" + name, 0, 3, IntPtr.Zero, 3, 0, IntPtr.Zero))
            {
                if (device.IsInvalid) return null;
                byte[] output = new byte[size];
                int got;
                if (!DeviceIoControl(device, code, input, input == null ? 0 : input.Length, output, size, out got, IntPtr.Zero)) return null;
                Array.Resize(ref output, got);
                return output;
            }
        }

        public static byte[] Property(int disk, int id) { return Ask("PhysicalDrive" + disk, QueryProperty, BitConverter.GetBytes((long)id).Join(new byte[4]), 1024); }

        // An NVMe log page (kind 2) or identify page (kind 1).
        public static byte[] NvmePage(int disk, int kind, int value, int length)
        {
            const int Header = 48;  // what is asked for, and where the page starts in the answer
            byte[] ask = new byte[Header + length];
            Put(ask, 0, 49);      // the adapter's protocol-specific property
            Put(ask, 8, 3);       // NVMe
            Put(ask, 12, kind);
            Put(ask, 16, value);
            Put(ask, 24, 40);
            Put(ask, 28, length);
            byte[] answer = Ask("PhysicalDrive" + disk, QueryProperty, ask, ask.Length);
            if (answer == null || answer.Length < ask.Length) return null;
            byte[] page = new byte[length];
            Buffer.BlockCopy(answer, Header, page, 0, length);
            return page;
        }

        static void Put(byte[] at, int offset, int value) { BitConverter.GetBytes(value).CopyTo(at, offset); }

        static byte[] Join(this byte[] a, byte[] b)
        {
            byte[] both = new byte[a.Length + b.Length];
            a.CopyTo(both, 0);
            b.CopyTo(both, a.Length);
            return both;
        }
    }

    public static class DiskMap
    {
        // The numbers of the disks a drive ("C:") is on; none when that can't be told.
        public static int[] DisksOf(string drive)
        {
            byte[] extents = Device.Ask(drive, 0x560000, null, 8 + 24 * 128);
            if (extents == null || extents.Length < 8) return new int[0];
            List<int> disks = new List<int>();
            int count = BitConverter.ToInt32(extents, 0);
            for (int i = 0; i < count && 8 + 24 * (i + 1) <= extents.Length; i++)
            {
                int disk = BitConverter.ToInt32(extents, 8 + 24 * i);
                if (!disks.Contains(disk)) disks.Add(disk);
            }
            return disks.ToArray();
        }

        // Each disk's drives, as the dashboard names them ("C:\").
        public static Dictionary<int, List<string>> Mounts()
        {
            Dictionary<int, List<string>> mounts = new Dictionary<int, List<string>>();
            foreach (DriveInfo drive in DriveInfo.GetDrives())
            {
                if (drive.DriveType != DriveType.Fixed && drive.DriveType != DriveType.Removable) continue;
                foreach (int disk in DisksOf(drive.Name.TrimEnd('\\')))
                {
                    if (!mounts.ContainsKey(disk)) mounts[disk] = new List<string>();
                    mounts[disk].Add(drive.Name);
                }
            }
            return mounts;
        }
    }

    // What an NVMe disk says about itself; null where it says nothing.
    public sealed class NvmeHealth
    {
        public bool Failing;
        public double? Celsius, High, Critical;
        public long? Hours;

        static double? FromKelvin(byte[] page, int at) { return Sensors.Reading(BitConverter.ToUInt16(page, at) - 273.0); }

        public static NvmeHealth Parse(byte[] log, byte[] identify)
        {
            NvmeHealth h = new NvmeHealth();
            h.Failing = log[0] != 0;  // spare space low, worn out, read-only, ...
            h.Celsius = FromKelvin(log, 1);
            ulong hours = BitConverter.ToUInt64(log, 128);
            if (hours > 0 && hours < 10000000) h.Hours = (long)hours;
            if (identify != null)
            {
                h.High = Sensors.Limit(FromKelvin(identify, 266));
                h.Critical = Sensors.Limit(FromKelvin(identify, 268));
            }
            return h;
        }

        // Null when the disk isn't NVMe or doesn't answer.
        public static NvmeHealth Read(int disk)
        {
            byte[] log = Device.NvmePage(disk, 2, 2, 512);
            return log == null ? null : Parse(log, Device.NvmePage(disk, 1, 1, 4096));
        }
    }

    // One reading of every temperature and fan.
    public sealed class Sensors
    {
        const int MaxDisks = 32;
        readonly List<object> temps = new List<object>(), fans = new List<object>();
        readonly Dictionary<string, int> used = new Dictionary<string, int>(StringComparer.Ordinal);

        [StructLayout(LayoutKind.Sequential)]
        struct AdapterList { public uint Count; public IntPtr Items; }
        [StructLayout(LayoutKind.Sequential)]
        struct AdapterQuery { public uint Adapter; public int Type; public IntPtr Data; public uint Size; }

        [DllImport("gdi32.dll")]
        static extern int D3DKMTEnumAdapters2(ref AdapterList list);
        [DllImport("gdi32.dll")]
        static extern int D3DKMTQueryAdapterInfo(ref AdapterQuery query);
        [DllImport("gdi32.dll")]
        static extern int D3DKMTCloseAdapter(ref uint adapter);

        // Degrees with one decimal; null for what a missing or broken sensor gives.
        public static double? Reading(double c) { return c >= -40 && c <= 150 ? (double?)Math.Round(c, 1, MidpointRounding.AwayFromZero) : null; }
        public static double? Limit(double? c) { return c > 0 && c < 200 ? c : null; }

        // Two of the same kind are told apart by a number.
        string Label(string name)
        {
            int count;
            used.TryGetValue(name, out count);
            used[name] = ++count;
            return count == 1 ? name : name + " (" + count + ")";
        }

        static OrderedDictionary Fields(params object[] pairs)
        {
            OrderedDictionary d = new OrderedDictionary();
            for (int i = 0; i < pairs.Length; i += 2) d[(string)pairs[i]] = pairs[i + 1];
            return d;
        }

        void Temperature(string label, double c, double? high, double? critical)
        {
            temps.Add(Fields("label", label, "c", c, "high", (object)high, "crit", (object)critical));
        }

        // D3DKMT_ADAPTER_PERFDATA and D3DKMT_ADAPTER_PERFDATACAPS; tenths of a degree.
        public void AddGpu(string name, byte[] perf, byte[] caps)
        {
            uint tenths = BitConverter.ToUInt32(perf, 56), rpm = BitConverter.ToUInt32(perf, 48);
            double? c = tenths == 0 ? null : Reading(tenths / 10.0);
            bool fan = rpm < 100000 && (rpm > 0 || BitConverter.ToUInt32(caps, 24) > 0);
            if (!c.HasValue && !fan) return;
            string label = Label(name);
            if (c.HasValue) Temperature(label, c.Value, Limit(BitConverter.ToUInt32(caps, 32) / 10.0), Limit(BitConverter.ToUInt32(caps, 28) / 10.0));
            if (fan) fans.Add(Fields("label", label, "rpm", (long)rpm));
        }

        static byte[] AskAdapter(uint adapter, int type, int size)
        {
            IntPtr data = Marshal.AllocHGlobal(size);
            try
            {
                byte[] answer = new byte[size];
                Marshal.Copy(answer, 0, data, size);
                AdapterQuery query = new AdapterQuery();
                query.Adapter = adapter;
                query.Type = type;
                query.Data = data;
                query.Size = (uint)size;
                if (D3DKMTQueryAdapterInfo(ref query) != 0) return null;
                Marshal.Copy(data, answer, 0, size);
                return answer;
            }
            finally { Marshal.FreeHGlobal(data); }
        }

        void AddGpus()
        {
            const int Item = 20;  // D3DKMT_ADAPTERINFO
            AdapterList list = new AdapterList();
            if (D3DKMTEnumAdapters2(ref list) != 0 || list.Count == 0 || list.Count > 1024) return;
            list.Items = Marshal.AllocHGlobal((int)list.Count * Item);
            try
            {
                if (D3DKMTEnumAdapters2(ref list) != 0) return;
                for (int i = 0; i < list.Count; i++)
                {
                    uint adapter = (uint)Marshal.ReadInt32(list.Items, i * Item);
                    try
                    {
                        byte[] name = AskAdapter(adapter, 8, 2080), perf = AskAdapter(adapter, 62, 64), caps = AskAdapter(adapter, 63, 40);
                        if (perf == null || caps == null) continue;
                        string text = name == null ? "" : Encoding.Unicode.GetString(name, 0, 520).Split('\0')[0];
                        AddGpu(text.Trim().Length > 0 ? Log.Printable(text.Trim(), 64) : "Graphics card", perf, caps);
                    }
                    finally { D3DKMTCloseAdapter(ref adapter); }
                }
            }
            finally { Marshal.FreeHGlobal(list.Items); }
        }

        // NVMe only: asking a hard disk could keep it from sleeping.
        void AddDisks()
        {
            for (int disk = 0; disk < MaxDisks; disk++)
            {
                byte[] about = Device.Property(disk, 0);
                if (about == null || about.Length < 32 || BitConverter.ToInt32(about, 28) != 17) continue;
                NvmeHealth health = NvmeHealth.Read(disk);
                if (health == null || !health.Celsius.HasValue) continue;
                int product = BitConverter.ToInt32(about, 16);
                string name = "";
                if (product > 0 && product < about.Length) name = Encoding.ASCII.GetString(about, product, about.Length - product).Split('\0')[0].Trim();
                Temperature(Label(name.Length > 0 ? Log.Printable(name, 64) : "Disk " + disk), health.Celsius.Value, health.High, health.Critical);
            }
        }

        void AddZones(IActionHost actions)
        {
            IDictionary<string, object> found = (IDictionary<string, object>)Json.Parse(actions.Invoke("thermal", "{}"));
            foreach (object item in (IEnumerable<object>)found["zones"])
            {
                IDictionary<string, object> zone = item as IDictionary<string, object>;
                if (zone != null && zone["c"] is double) Temperature(Label(Log.Printable(zone["label"] as string ?? "Thermal zone", 64)), (double)zone["c"], null, null);
            }
        }

        // Null when this machine has nothing to read.
        public OrderedDictionary Body()
        {
            return temps.Count == 0 && fans.Count == 0 ? null : Fields("temps", temps, "fans", fans);
        }

        // One source that fails doesn't take the others with it, unless none gave anything.
        public static OrderedDictionary Read(IActionHost actions)
        {
            Sensors s = new Sensors();
            Exception failed = null;
            foreach (Action source in new Action[] { s.AddGpus, s.AddDisks, delegate { s.AddZones(actions); } })
            {
                try { source(); }
                catch (Exception e) { failed = e; }
            }
            OrderedDictionary body = s.Body();
            if (body == null && failed != null) throw new IOException("The sensors couldn't be read.", failed);
            return body;
        }
    }

    // Reads the sensors every 10 s on a thread of its own while someone looks at the stats, so a
    // slow driver never holds up a frame. A failed reading keeps the last good one up to 3 times.
    public sealed class SensorsReader
    {
        const int IntervalMs = 10000, FirstWaitMs = 1000, KeepFailed = 3;
        const double IdleStopSeconds = 30;

        readonly Func<OrderedDictionary> read;
        readonly object gate = new object();
        readonly ManualResetEvent stopped = new ManualResetEvent(false), first = new ManualResetEvent(false);
        OrderedDictionary latest;
        double lastAsked;
        int failures;
        bool running;

        public SensorsReader(Func<OrderedDictionary> read) { this.read = read; }

        public OrderedDictionary Latest()
        {
            bool started = false;
            lock (gate)
            {
                lastAsked = Clock.Monotonic();
                if (!running && !stopped.WaitOne(0))
                {
                    running = started = true;
                    Thread t = new Thread(Loop);
                    t.IsBackground = true;
                    t.Name = "SimpleAdmin sensors";
                    t.Start();
                }
            }
            if (started) first.WaitOne(FirstWaitMs);
            lock (gate) { return latest; }
        }

        public void Stop() { stopped.Set(); }

        public OrderedDictionary ReadOnce()
        {
            try
            {
                OrderedDictionary value = read();
                failures = 0;
                latest = value;
            }
            catch (Exception) { if (++failures > KeepFailed) latest = null; }
            return latest;
        }

        void Loop()
        {
            while (true)
            {
                ReadOnce();
                first.Set();
                bool ended = stopped.WaitOne(IntervalMs);
                lock (gate)
                {
                    if (!ended && Clock.Monotonic() - lastAsked <= IdleStopSeconds) continue;
                    running = false;
                    latest = null;  // stale by the time anyone asks again
                    first.Reset();
                    return;
                }
            }
        }
    }

    // Collected at most once a minute; asked to refresh, at most every 10 s. One collection at a
    // time, whose answer or error every request that waited for it gets. A failure isn't kept.
    public sealed class HardwareCache
    {
        const double KeepSeconds = 60, RefreshSeconds = 10;
        readonly Func<OrderedDictionary> collect;
        readonly Func<double> clock;
        readonly object gate = new object();
        OrderedDictionary value;
        Exception error;
        double at;
        long ended;
        bool running;

        public HardwareCache(Func<OrderedDictionary> collect, Func<double> clock)
        {
            this.collect = collect;
            this.clock = clock;
        }

        public OrderedDictionary Get(bool refresh)
        {
            lock (gate)
            {
                if (running)
                {
                    long before = ended;
                    while (running && ended == before) Monitor.Wait(gate);
                    if (error != null) throw new InvalidOperationException(error.Message, error);
                    return value;
                }
                double age = clock() - at;
                if (value != null && age < KeepSeconds && !(refresh && age >= RefreshSeconds)) return value;
                running = true;
            }
            OrderedDictionary found = null;
            Exception failed = null;
            try { found = collect(); }
            catch (Exception e) { failed = e; }
            lock (gate)
            {
                error = failed;
                if (failed == null)
                {
                    value = found;
                    at = clock();
                }
                else value = null;
                running = false;
                ended++;
                Monitor.PulseAll(gate);
            }
            if (failed != null) throw new InvalidOperationException(failed.Message, failed);
            return found;
        }
    }

    public sealed partial class Server
    {
        HardwareCache hardware;
        SensorsReader sensors;

        void SetUpHardware()
        {
            sensors = new SensorsReader(delegate { return Sensors.Read(actions); });
            hardware = new HardwareCache(CollectHardware, Clock.Monotonic);
        }

        OrderedDictionary CollectHardware()
        {
            IDictionary<string, object> found = RunAction("hardware", "{}");
            Dictionary<int, List<string>> mounts = DiskMap.Mounts();
            List<object> disks = new List<object>();
            foreach (object item in (IEnumerable<object>)Get(found, "disks"))
            {
                IDictionary<string, object> d = (IDictionary<string, object>)item;
                int number = Convert.ToInt32(Get(d, "number"));
                string type = (string)Get(d, "type"), health = Get(d, "health") as string;
                object celsius = Get(d, "temperature_c"), hours = Get(d, "power_on_hours");
                NvmeHealth own = null;
                if (type == "nvme")
                {
                    try { own = NvmeHealth.Read(number); } catch (Exception) { }
                }
                if (own != null)
                {
                    if (own.Failing) health = "failed";
                    else if (health == null) health = "passed";
                    if (own.Celsius.HasValue) celsius = Math.Round(own.Celsius.Value);
                    if (own.Hours.HasValue) hours = own.Hours.Value;
                }
                object smart = health == null ? null : Obj("health", health, "temperature_c", celsius, "power_on_hours", hours);
                disks.Add(Obj("name", Get(d, "name"), "model", Get(d, "model"), "size", Get(d, "size"), "type", type, "removable", Get(d, "removable"),
                    "mounts", mounts.ContainsKey(number) ? mounts[number] : new List<string>(), "smart", smart,
                    "smart_note", smart == null ? "This disk doesn't report its health." : null));
            }
            return Obj("cpu", Get(found, "cpu"), "memory_total", Get(found, "memory_total"), "machine", Get(found, "machine"), "disks", disks, "read_at", LogPages.Now());
        }

        void ApiHardware(Connection c, Request r)
        {
            SendJson(c, r, 200, hardware.Get(Asked(Query(r), "refresh") == "1"), null);
        }
    }
}
