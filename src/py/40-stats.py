# System statistics (CPU, memory, disks) and host information. Linux reads /proc; macOS uses
# host_statistics via ctypes, vm_stat and sysctl.
import collections
import ctypes
import glob
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import threading
import time

_LINUX_SKIP_FS = {
    "proc", "sysfs", "tmpfs", "devtmpfs", "devpts", "overlay", "squashfs", "securityfs", "debugfs",
    "tracefs", "configfs", "fusectl", "mqueue", "hugetlbfs", "pstore", "bpf", "autofs",
    "binfmt_misc", "ramfs", "efivarfs", "nsfs", "rpc_pipefs",
}
_LINUX_SKIP_FUSE = {"fuse.portal", "fuse.gvfsd-fuse", "fuse.snapfuse"}
MACOS_DATA = "/System/Volumes/Data"


def parse_proc_stat(text):
    """(busy, total) jiffies from the aggregate ``cpu`` line of /proc/stat."""
    for line in text.splitlines():
        parts = line.split()
        if parts and parts[0] == "cpu":
            nums = [int(x) for x in parts[1:]]
            total = sum(nums[:8])  # guest time is already inside user/nice
            idle = nums[3] + (nums[4] if len(nums) > 4 else 0)
            return total - idle, total
    raise ValueError("no cpu line in /proc/stat")


def cpu_percent(prev, cur):
    """CPU use between two (busy, total) samples; 0.0 when no time has passed."""
    dtotal = cur[1] - prev[1]
    if dtotal <= 0:
        return 0.0
    return max(0.0, min(100.0, (cur[0] - prev[0]) * 100.0 / dtotal))


def parse_meminfo(text):
    """(total, used) bytes; used = MemTotal - MemAvailable."""
    values = {}
    for line in text.splitlines():
        m = re.match(r"(\w+):\s+(\d+)", line)
        if m:
            values[m.group(1)] = int(m.group(2)) * 1024
    return values["MemTotal"], values["MemTotal"] - values["MemAvailable"]


def parse_vm_stat(text, page_size, total):
    """Used bytes on macOS: active + wired + compressor pages, capped at total."""
    pages = {}
    for line in text.splitlines():
        m = re.match(r"(.+?):\s+(\d+)\.?\s*$", line)
        if m:
            pages[m.group(1).strip()] = int(m.group(2))
    keys = ("Pages active", "Pages wired down", "Pages occupied by compressor")
    used = sum(pages.get(k, 0) for k in keys)
    return min(used * page_size, total)


def _unescape_mount(path):
    return re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), path)


def parse_mounts_linux(text):
    """Mount points of real filesystems from /proc/mounts."""
    out = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 3:
            continue
        mount, fstype = _unescape_mount(parts[1]), parts[2]
        if fstype in _LINUX_SKIP_FS or fstype.startswith("cgroup") or fstype in _LINUX_SKIP_FUSE:
            continue
        if mount not in out:
            out.append(mount)
    return out


def parse_mounts_macos(text):
    """Mount points from ``mount``: /, the Data volume and the visible volumes under /Volumes.

    Volumes flagged ``nobrowse`` (Recovery, Preboot, ...) are hidden system volumes and skipped;
    / and the Data volume always stay (Data carries ``nobrowse`` too).
    """
    out = []
    for line in text.splitlines():
        m = re.match(r".+? on (.+) \((.*)\)\s*$", line)
        if not m:
            continue
        mount = m.group(1)
        flags = [f.strip() for f in m.group(2).split(",")]
        visible = mount.startswith("/Volumes/") and "nobrowse" not in flags
        if (mount in ("/", MACOS_DATA) or visible) and mount not in out:
            out.append(mount)
    return out


def _run(cmd, timeout=10):
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=timeout)
    return proc.stdout.decode("utf-8", "replace")


# ---- GPU usage: the busiest GPU's busy %, or None when it can't be read ------------------------

GPU_INTERVAL_S = 2.0   # one reading per stats push, however many dashboards are open
GPU_IDLE_STOP_S = 10.0  # stop reading when no dashboard has asked for this long
GPU_RETRY_S = 60.0      # a source that failed or found nothing is tried again after this
IOREG_TIMEOUT_S = 2
NVIDIA_TIMEOUT_S = 5    # without persistence mode nvidia-smi can take a few seconds
GPU_FIRST_WAIT_S = NVIDIA_TIMEOUT_S + 1  # a cold reader waits at most this for its first reading
IOREG = "/usr/sbin/ioreg"
NVIDIA_SMI = "/usr/bin/nvidia-smi"
DRM_BUSY_GLOB = "/sys/class/drm/card*/device/gpu_busy_percent"
NVIDIA_PCI_GLOB = "/sys/bus/pci/drivers/nvidia/*/power/runtime_status"


def _busiest(values):
    """The largest of the values that are real percentages, or None."""
    good = [v for v in values if 0 <= v <= 100]
    return float(max(good)) if good else None


def parse_ioreg_gpu(text):
    """'Device Utilization %' from each IOAccelerator's PerformanceStatistics (macOS)."""
    return _busiest(int(v) for v in re.findall(r'"Device Utilization %"=(\d+)', text))


def parse_nvidia_smi(text):
    """One utilization.gpu number per line (csv, noheader, nounits); '[N/A]' lines are skipped."""
    return _busiest(int(line) for line in text.split() if line.isdigit())


def _runtime_suspended(status_path):
    """True when the kernel has put the device to sleep; reading it would wake it up.
    Other states are awake: "active", "resuming", and "unsupported" or "error" (always on)."""
    try:
        with open(status_path) as handle:
            return handle.read().strip() in ("suspended", "suspending")
    except OSError:
        return False  # no runtime power management: the device is always on


def read_drm_busy(paths):
    """The Linux DRM gpu_busy_percent files (AMD and others); unreadable ones are skipped.
    A runtime-suspended card counts as idle (0) and is not read, so polling never wakes it."""
    values = []
    for path in paths:
        if _runtime_suspended(os.path.join(os.path.dirname(path), "power", "runtime_status")):
            values.append(0)
            continue
        try:
            with open(path) as handle:
                values.append(int(handle.read().strip()))
        except (OSError, ValueError):
            continue
    return _busiest(values)


def _gpu_ioreg():
    return parse_ioreg_gpu(_run([IOREG, "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator"],
                                timeout=IOREG_TIMEOUT_S))


def _gpu_drm():
    return read_drm_busy(sorted(glob.glob(DRM_BUSY_GLOB)))


def _gpu_nvidia():
    # nvidia-smi wakes a sleeping card (e.g. a laptop's discrete GPU): when every NVIDIA device
    # is runtime-suspended, it is idle and not asked.
    # nvidia-smi asks every card unless told which, so with any card asleep each awake card is
    # asked alone (-i with one PCI bus ID, which every version accepts) and the busiest kept.
    statuses = sorted(glob.glob(NVIDIA_PCI_GLOB))
    awake = [os.path.basename(os.path.dirname(os.path.dirname(p)))
             for p in statuses if not _runtime_suspended(p)]
    if statuses and not awake:
        return 0.0
    cmd = [NVIDIA_SMI, "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"]
    if len(awake) < len(statuses):
        value = _busiest_or_none(parse_nvidia_smi(_run(cmd + ["-i", bus], timeout=NVIDIA_TIMEOUT_S))
                                 for bus in awake)
        if value is not None:
            return value
        # None of the IDs answered (e.g. a container that sees only some of the host's cards):
        # ask plainly; nvidia-smi can't wake a card it can't see.
    return parse_nvidia_smi(_run(cmd, timeout=NVIDIA_TIMEOUT_S))


def _busiest_or_none(values):
    good = [v for v in values if v is not None]
    return max(good) if good else None


def gpu_sources():
    """The ways this machine's GPU usage can be read without administrator rights."""
    if sys.platform == "darwin":
        return [_gpu_ioreg]
    sources = [_gpu_drm]
    if os.path.exists(NVIDIA_SMI):
        sources.append(_gpu_nvidia)
    return sources


class GpuReader:
    """Reads GPU usage on its own thread, so a slow or hung tool never holds up a stats frame.

    latest() returns the newest reading (or None) at once and keeps the thread reading every
    `interval` s; with no latest() call for `idle_stop` s the thread ends, so nothing is read
    while no dashboard is open. Each reading asks every source and keeps the busiest; a source
    that fails or finds nothing is skipped for GPU_RETRY_S.
    """

    def __init__(self, sources=gpu_sources, interval=GPU_INTERVAL_S, idle_stop=GPU_IDLE_STOP_S,
                 clock=time.monotonic):
        self._sources = sources
        self._interval = interval
        self._idle_stop = idle_stop
        self._clock = clock
        self._skip_until = {}
        self._lock = threading.Lock()
        self._value = None
        self._first = threading.Event()
        self._wanted_at = 0.0
        self._thread = None

    def read_once(self):
        now = self._clock()
        values = []
        for source in self._sources():
            if self._skip_until.get(source, 0.0) > now:
                continue
            try:
                value = source()
            except (OSError, ValueError, subprocess.SubprocessError):
                value = None
            if value is None:
                self._skip_until[source] = now + GPU_RETRY_S
            else:
                values.append(value)
        return max(values) if values else None

    def _loop(self):
        while True:
            value = self.read_once()
            with self._lock:
                self._value = value
                self._first.set()
            time.sleep(self._interval)
            # Stop only after the pause, so a slow reading is never cleared before it is used.
            with self._lock:
                if time.monotonic() - self._wanted_at > self._idle_stop:
                    self._thread = None
                    self._value = None  # stale by the time anyone asks again
                    self._first.clear()
                    return

    def latest(self):
        with self._lock:
            self._wanted_at = time.monotonic()
            started = self._thread is None
            if started:
                self._thread = threading.Thread(target=self._loop, name="gpu", daemon=True)
                self._thread.start()
        # Only the caller that started the reader waits, until the first reading is done (instant
        # where the GPU is fast to read or absent), so a one-off /api/stats gets a value when
        # there is one; everyone else gets the newest reading at once.
        if started:
            self._first.wait(GPU_FIRST_WAIT_S)
        with self._lock:
            return self._value


def _macos_libc():
    libc = ctypes.CDLL("/usr/lib/libSystem.dylib")
    libc.mach_host_self.restype = ctypes.c_uint
    return libc


def _macos_cpu_ticks(libc, host):
    ticks = (ctypes.c_uint * 4)()
    count = ctypes.c_uint(4)
    libc.host_statistics.argtypes = [
        ctypes.c_uint, ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint)]
    host_cpu_load_info = 3
    rc = libc.host_statistics(host, host_cpu_load_info, ticks, ctypes.byref(count))
    if rc != 0:
        raise OSError("host_statistics failed (%d)" % rc)
    user, system, idle, nice = list(ticks)
    return user + system + nice, user + system + idle + nice


class StatsSampler:
    """Samples CPU, memory, disks, temperatures and fans, and GPU. CPU % is the change since
    the previous sample().

    The first sample() takes a short (~0.2 s) baseline so it reports a real value, not 0.
    """

    def __init__(self):
        self._mac = sys.platform == "darwin"
        self._prev = None
        self._libc = None
        self._host = None
        self._last_mem = (0, 0)
        self._gpu = GpuReader()
        self._sensors = SensorsReader()  # 49-hardware: temperatures and fans, on their own thread

    def _cpu_ticks(self):
        if self._mac:
            if self._host is None:
                # mach_host_self() adds a port reference per call, so ask for it once.
                self._libc = _macos_libc()
                self._host = self._libc.mach_host_self()
            return _macos_cpu_ticks(self._libc, self._host)
        with open("/proc/stat") as handle:
            return parse_proc_stat(handle.read())

    def _cpu(self):
        try:
            if self._prev is None:
                self._prev = self._cpu_ticks()
                time.sleep(0.2)
            cur = self._cpu_ticks()
        except (OSError, ValueError):
            return 0.0
        pct = cpu_percent(self._prev, cur)
        self._prev = cur
        return round(pct, 1)

    def _read_memory(self):
        if self._mac:
            total = int(_run(["/usr/sbin/sysctl", "-n", "hw.memsize"]).strip())
            out = _run(["/usr/bin/vm_stat"])
            m = re.search(r"page size of (\d+) bytes", out)
            return total, parse_vm_stat(out, int(m.group(1)) if m else 4096, total)
        with open("/proc/meminfo") as handle:
            return parse_meminfo(handle.read())

    def _memory(self):
        """(total, used); the last good value (zeros at first) when reading fails."""
        try:
            self._last_mem = self._read_memory()
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            pass
        return self._last_mem

    def _mounts(self):
        try:
            if self._mac:
                return parse_mounts_macos(_run(["/sbin/mount"]))
            with open("/proc/mounts") as handle:
                return parse_mounts_linux(handle.read())
        except (OSError, subprocess.SubprocessError):
            return ["/"]

    def _disks(self):
        mounts = self._mounts()
        if self._mac and MACOS_DATA in mounts and "/" in mounts:
            # "/" is a read-only system snapshot sharing one container with the Data volume.
            mounts.remove("/")
            mounts[mounts.index(MACOS_DATA)] = "/"
            usage_path = {"/": MACOS_DATA}
        else:
            usage_path = {}
        if not mounts:
            mounts = ["/"]  # e.g. a container whose root is an overlay
        disks, seen = [], set()
        for mount in mounts:
            path = usage_path.get(mount, mount)
            try:
                dev = os.stat(path).st_dev
                if dev in seen:
                    continue
                usage = shutil.disk_usage(path)
            except OSError:
                continue
            seen.add(dev)
            disks.append({"mount": mount, "total": usage.total, "used": usage.used})
        return disks

    def gpu(self):
        """The newest GPU reading; may wait briefly on a cold start, so callers holding a lock
        should call this first."""
        return self._gpu.latest()

    def sensors(self):
        """The newest temperatures and fans; may wait briefly on a cold start, so callers
        holding a lock should call this first."""
        return self._sensors.latest()

    def sample_base(self):
        """Everything but the GPU and the sensors."""
        total, used = self._memory()
        return {
            "ts": time.time(),
            "cpu_pct": self._cpu(),
            "mem": {"total": total, "used": used},
            "disks": self._disks(),
        }

    def sample(self):
        body = self.sample_base()
        body["sensors"] = self.sensors()
        body["gpu_pct"] = self.gpu()
        return body


# Looking up this computer's own name can hang (no network, a name no DNS server knows, GitHub's
# macOS machines): the start-up waits this long for it, then goes on without those addresses.
HOSTNAME_LOOKUP_S = 2.0


def _hostname_addresses():
    """The addresses this computer's name resolves to, or [] when that takes too long or fails.
    The lookup runs in a daemon thread: one that never returns can't hold anything up."""
    result = []

    def look():
        try:
            result.extend(info[4][0] for info in socket.getaddrinfo(socket.gethostname(), None))
        except (OSError, UnicodeError):
            pass
    worker = threading.Thread(target=look, daemon=True)
    worker.start()
    worker.join(HOSTNAME_LOOKUP_S)
    return [] if worker.is_alive() else list(result)


def local_ips(probe_ipv6=True):
    """Non-loopback IPv4 and IPv6 addresses of this machine.

    probe_ipv6 adds the outbound IPv6 address; it can change between runs (privacy addresses), so
    callers that must stay stable, like the certificate names, pass False.
    """
    found = []

    def add(ip):
        ip = ip.split("%")[0]
        if ip and ip != "::1" and not ip.startswith("127.") and ip not in found:
            found.append(ip)

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("192.0.2.1", 9))  # UDP connect sends nothing; picks the outbound address
            add(sock.getsockname()[0])
    except OSError:
        pass
    if probe_ipv6:
        try:
            with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as sock:
                sock.connect(("2001:db8::1", 9))  # sends nothing; picks the outbound IPv6 address
                add(sock.getsockname()[0])
        except OSError:
            pass
    for ip in _hostname_addresses():
        add(ip)
    return found


_INET_RE = re.compile(r"^\s*inet6?\s+(?:addr:\s*)?([0-9A-Fa-f:.]+)", re.M)
_IP_ADDR_RE = re.compile(r"\sinet6?\s+([0-9A-Fa-f:.]+)")


def _valid(texts):
    out = []
    for text in texts:
        try:
            ipaddress.ip_address(text)
        except ValueError:
            continue
        out.append(text)
    return out


def parse_ifconfig(text):
    """Addresses from `ifconfig -a` (macOS, and Linux net-tools in either format), in order."""
    return _valid(_INET_RE.findall(text))


def parse_ip_addr(text):
    """Addresses from `ip -o addr show`, in order."""
    return _valid(_IP_ADDR_RE.findall(text))


def parse_if_inet6(text):
    """IPv6 addresses from /proc/net/if_inet6 (32 hex digits first on each line)."""
    out = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 6 and re.fullmatch(r"[0-9A-Fa-f]{32}", parts[0]):
            out.append(str(ipaddress.IPv6Address(int(parts[0], 16))))
    return out


def interface_addresses(run=None, which=None, system=None, if_inet6="/proc/net/if_inet6"):
    """Every non-loopback address on every interface, or None when no full list can be read.

    Used only for the reachability indicator: unlike local_ips it may include temporary IPv6
    addresses, so it must never feed the certificate names.
    """
    run = run or Runner()
    which = which or find_tool
    system = system or sys.platform
    found = []

    def tool(name, args, parse):
        path = which(name)
        if not path:
            return False
        try:
            code, out, _ = run([path] + args, timeout=5)
        except (OSError, ValueError, subprocess.SubprocessError):
            return False
        if code != 0:
            return False
        parsed = parse(out)
        if not parsed:  # exit 0 but a format we don't recognise: unreadable, not empty
            return False
        found.extend(parsed)
        return True

    if system == "darwin":
        ok = tool("ifconfig", ["-a"], parse_ifconfig)
    else:
        ok = tool("ip", ["-o", "addr", "show"], parse_ip_addr)
        if not ok:
            try:
                with open(if_inet6) as handle:
                    found.extend(parse_if_inet6(handle.read()))
            except (OSError, ValueError):
                pass
            ok = tool("ifconfig", ["-a"], parse_ifconfig)  # IPv4 needs ifconfig here
    if not ok:
        return None
    addresses = []
    for text in found:
        addr = normalize_ip(text)
        if not addr.is_loopback and str(addr) not in addresses:
            addresses.append(str(addr))
    # Nothing but loopback is no evidence of a complete list: assume the worst instead.
    return addresses or None


def _uptime_s():
    if sys.platform == "darwin":
        m = re.search(r"sec = (\d+)", _run(["/usr/sbin/sysctl", "-n", "kern.boottime"]))
        return max(1, int(time.time()) - int(m.group(1))) if m else 0
    with open("/proc/uptime") as handle:
        return int(float(handle.read().split()[0]))


def _os_version():
    if sys.platform == "darwin":
        return platform.mac_ver()[0]
    try:
        with open("/etc/os-release") as handle:
            for line in handle:
                if line.startswith("PRETTY_NAME="):
                    return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return platform.release()


_PRIVATE = tuple(ipaddress.ip_network(n) for n in PRIVATE_NETWORKS)
# 100.64.0.0/10 (carrier-grade NAT) is not in _PRIVATE: other customers of the same ISP share it, so
# admitting it is not "private only", and an address in it is reachable by them.
_LOOPBACK = (ipaddress.ip_network("127.0.0.0/8"), ipaddress.ip_network("::1/128"))
_MAPPED = (ipaddress.ip_network("::ffff:0:0/96"),)


def _within(net, ranges):
    """True when net is a subnet of one of ranges (same IP version only)."""
    return any(net.version == r.version and net.subnet_of(r) for r in ranges)


def _reachable_from_outside(addr):
    """True when hosts outside this network could connect to addr (a normalized address):
    anything outside the private ranges, 100.64.0.0/10 included (other ISP customers share it)."""
    if any(addr.version == r.version and addr in r for r in _PRIVATE):
        return False
    # is_global is not used: it also rejects the documentation ranges (203.0.113.0/24 etc.).
    return not (addr.is_multicast or addr.is_unspecified or addr.is_reserved)


# How the server actually listens, read from its bound socket (listener_of):
#   family      4 or 6, the socket's address family
#   address     the bound address as normalize_ip gives it (an IPv4-mapped bind reads as IPv4)
#   dual_stack  True when an IPv6 socket also accepts IPv4 (IPV6_V6ONLY is off)
Listener = collections.namedtuple("Listener", "family address dual_stack")
# Used when the listener is not known: as if listening on every address of both families.
# (Together with an address set it judges only what those addresses allow; see reachability.)
_ANY_LISTENER = Listener(6, ipaddress.ip_address("::"), True)


def listener_of(sock):
    """The Listener for a bound socket."""
    family = 6 if sock.family == socket.AF_INET6 else 4
    address = normalize_ip(sock.getsockname()[0])
    dual = family == 6 and not sock.getsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY)
    return Listener(family, address, dual)


def _served(listener, addresses):
    """Addresses the listener answers on: the bound address, or for an unspecified bind the
    non-loopback addresses of the families it serves, IPv4 first. All normalized."""
    bound = listener.address
    if not bound.is_unspecified:
        return [bound]
    if bound.version == 4:  # 0.0.0.0, or ::ffff:0.0.0.0 on an IPv6 socket
        families = (4,)
    else:
        families = (4, 6) if listener.dual_stack else (6,)
    known = []
    for text in addresses:
        try:
            addr = normalize_ip(text)
        except ValueError:
            continue
        if not addr.is_loopback and addr not in known:
            known.append(addr)
    return [a for want in families for a in known if a.version == want]


def _in_any(addr, nets):
    return any(addr.version == n.version and addr in n for n in nets)


def reachability(settings, addresses, listener=None, ips=()):
    """Where this server can be reached from, worked out from the allow-list, the addresses on
    this computer's interfaces and the listening socket.

    addresses: every interface address (interface_addresses), or None when they could not be
    read. listener: the server's Listener (None: unknown, see _ANY_LISTENER). ips: the displayed
    addresses; the URL prefers one of them, and uses only them when addresses is None.
    Returns {"lan": {"reachable", "url"}, "internet": "blocked"|"exposed"|"port_forward_only"}.
    Nothing is sent to any outside host.
    """
    listener = listener or _ANY_LISTENER
    nets = settings.allowed_networks
    if listener.address.is_loopback or all(_within(net, _LOOPBACK) for net in nets):
        return {"lan": {"reachable": False, "url": None}, "internet": "blocked"}
    # is_allowed unwraps IPv4-mapped clients, so mapped allow-list networks never admit anyone.
    public_nets = [n for n in nets if not _within(n, _PRIVATE) and not _within(n, _MAPPED)]
    lan_nets = [n for n in nets if not _within(n, _LOOPBACK)]
    wildcard = listener.address.is_unspecified
    complete = addresses is not None

    served = _served(listener, addresses if complete else ips)
    candidates = [a for a in served if not (wildcard and a.is_link_local)]
    inside = [a for a in candidates if _in_any(a, lan_nets)]
    shown = set()
    for text in ips:
        try:
            shown.add(normalize_ip(text))
        except ValueError:
            pass
    inside.sort(key=lambda a: (a.version, a not in shown))
    # Benefit of the doubt when the address list is unknown, or holds no usable address of a
    # served family; otherwise only an allowed served address counts.
    reachable = bool(inside) or not complete or (wildcard and not candidates)
    url = None
    if inside:
        host = "[%s]" % inside[0] if inside[0].version == 6 else str(inside[0])
        url = "%s://%s:%d" % ("https" if settings.https else "http", host, settings.port)

    if not public_nets:
        internet = "blocked"
    elif not complete:
        internet = "exposed"  # without the full list, a public address can't be ruled out
    elif any(_reachable_from_outside(a) and _in_any(a, public_nets) for a in served):
        internet = "exposed"
    else:
        internet = "port_forward_only"
    return {"lan": {"reachable": reachable, "url": url}, "internet": internet}


_UNREAD = object()


def system_info(settings, ips=None, hostname=None, listener=None, addresses=_UNREAD):
    """The /api/system body without version and idle_timeout_s.

    ips and hostname, when given, are the values cached at start-up; listener is the server's
    Listener (None: unknown, judged as listening everywhere); addresses is the cached
    interface_addresses() result (read now when not given), used only for "reach".
    """
    try:
        uptime = _uptime_s()
    except (OSError, ValueError, subprocess.SubprocessError):
        uptime = 0
    ips = local_ips() if ips is None else list(ips)
    return {
        "hostname": socket.gethostname() if hostname is None else hostname,
        "os": "macOS" if sys.platform == "darwin" else "Linux",
        "os_version": _os_version(),
        "uptime_s": uptime,
        "ips": ips,
        "reach": reachability(settings, interface_addresses() if addresses is _UNREAD
                              else addresses, listener, ips),
        "elevated": os.geteuid() == 0,
        "features": dict(settings.features),
    }
