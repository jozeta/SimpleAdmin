# Hardware: temperatures and fans for the stats stream (Linux hwmon, else thermal zones; macOS has
# none without root or extra tools), and GET /api/hardware: CPU, memory, machine and the disks with
# their health. SMART comes from smartctl only when it is installed and SimpleAdmin runs as root;
# macOS also reports a disk's own SMART verdict through diskutil, without root.
import json
import os
import plistlib
import re
import stat
import subprocess
import sys
import threading
import time
import xml.parsers.expat

HWMON_ROOT = "/sys/class/hwmon"
THERMAL_ROOT = "/sys/class/thermal"
SENSORS_TTL_S = 10.0       # the 2 s stats sample reuses a reading this long
HARDWARE_TTL_S = 60.0      # /api/hardware is read again after this, or on ?refresh=1
HARDWARE_REFRESH_MIN_S = 10.0  # ?refresh=1 sooner than this after the last collection is ignored
SENSORS_IDLE_STOP_S = 30.0  # the sensors thread stops when no stats were asked for this long
SENSORS_FIRST_WAIT_S = 1.0  # the request that starts the sensors thread waits at most this
SENSORS_KEEP_FAILED = 3     # failed reads in a row (~30 s) that still show the last good value
SMARTCTL_TIMEOUT_S = 10
DISKUTIL_TIMEOUT_S = 10
SYSTEM_PROFILER_TIMEOUT_S = 15
# Where smartctl is looked for: fixed system folders, never PATH. smartctl runs as root, so only
# a copy that root owns, in folders only root can change, is used (find_smartctl); Homebrew's
# folders belong to a normal account and are left out.
SMARTCTL_DIRS = ("/usr/sbin", "/usr/bin", "/sbin", "/bin", "/usr/local/sbin", "/usr/local/bin")
DISKUTIL = "/usr/sbin/diskutil"
SYSTEM_PROFILER = "/usr/sbin/system_profiler"
SYSCTL = "/usr/sbin/sysctl"
_HW_LABEL_MAX = 64
_HW_TEMP_RANGE = (-40.0, 150.0)    # a reading outside this is a broken or unset sensor
_HW_LIMIT_RANGE = (0.0, 200.0)     # limits of 0 (unset) or absurdly high are left out
_HW_DISK_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_HW_SKIP_BLOCK = ("loop", "ram", "zram", "dm-", "md", "nbd", "fd")
_HW_PLACEHOLDERS = {"", "to be filled by o.e.m.", "system product name", "system manufacturer",
                    "default string", "not specified", "not applicable", "none", "o.e.m.",
                    "oem", "unknown", "type1productconfigid"}

SMART_NOTE_BOTH = "Install smartmontools and run as root to see disk health."
SMART_NOTE_ROOT = "Run SimpleAdmin as root to see disk health."
SMART_NOTE_INSTALL = "Install smartmontools to see disk health."
SMART_NOTE_UNTRUSTED = "smartctl was found but isn't owned by root, so it isn't run as root."
SMART_NOTE_OLD = "Disk health needs smartmontools 7 or newer."
SMART_NOTE_NONE = "This disk doesn't report its health."
SMART_NOTE_TIMEOUT = "Reading this disk's health didn't finish in time."
SMART_NOTE_FAILED = "Reading this disk's health failed."
SMART_NOTE_ASLEEP = "Asleep; health not read."
_HW_ASLEEP = re.compile(r"\b(STANDBY|SLEEP)\b mode")


_HW_SYSFS_MAX = 65536          # a sysfs attribute is one page at most
_HW_PROCFS_MAX = 4 * 1024 * 1024  # /proc/cpuinfo and /proc/mounts grow with threads and mounts


def _hw_read(path, binary=False, limit=_HW_SYSFS_MAX):
    """A file's text, stripped, up to `limit` bytes; None when it can't be read."""
    try:
        with open(path, "rb") as handle:
            data = handle.read(limit)
    except OSError:
        return None
    if binary:
        return data
    return data.decode("utf-8", "replace").strip()


def _hw_text(value, limit=_HW_LABEL_MAX):
    """Text from the system made safe to show: printable characters only, trimmed."""
    if value is None:
        return None
    text = "".join(ch for ch in str(value) if ch.isprintable()).strip()
    return text[:limit].strip() or None


def _hw_int(path):
    text = _hw_read(path)
    try:
        return int(text)
    except (TypeError, ValueError):
        return None


def _hw_natural(name):
    """Sort key that puts hwmon2 before hwmon10 and temp2 before temp10."""
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", name)]


def _hw_listdir(path):
    try:
        return sorted(os.listdir(path), key=_hw_natural)
    except OSError:
        return []


def _hw_celsius(milli, limits=False):
    if milli is None:
        return None
    c = round(milli / 1000.0, 1)
    low, high = _HW_LIMIT_RANGE if limits else _HW_TEMP_RANGE
    if limits:
        return c if low < c < high else None
    return c if low <= c <= high else None


# ---- E1: temperatures and fans -----------------------------------------------------------------

def read_hwmon(root=HWMON_ROOT):
    """([{label, c, high, crit}], [{label, rpm}]) from every /sys/class/hwmon chip."""
    temps, fans = [], []
    for chip in _hw_listdir(root):
        base = os.path.join(root, chip)
        name = _hw_text(_hw_read(os.path.join(base, "name"))) or chip
        if name == "drivetemp":
            # Each reading sends the disk a command and resets a hard disk's spin-down timer;
            # disk temperatures are on the Hardware card (SMART) instead.
            continue
        files = _hw_listdir(base)
        for kind in ("temp", "fan"):
            numbers = [m.group(1) for m in (re.fullmatch(kind + r"(\d+)_input", f) for f in files)
                       if m]
            for n in numbers:
                prefix = os.path.join(base, "%s%s_" % (kind, n))
                label = _hw_text(_hw_read(prefix + "label"))
                if label:
                    label = _hw_text("%s %s" % (name, label))
                elif len(numbers) > 1:
                    label = _hw_text("%s %s" % (name, n))
                else:
                    label = name
                if kind == "temp":
                    c = _hw_celsius(_hw_int(prefix + "input"))
                    if c is not None:
                        temps.append({"label": label, "c": c,
                                      "high": _hw_celsius(_hw_int(prefix + "max"), True),
                                      "crit": _hw_celsius(_hw_int(prefix + "crit"), True)})
                else:
                    rpm = _hw_int(prefix + "input")
                    if rpm is not None and 0 <= rpm < 100000:
                        fans.append({"label": label, "rpm": rpm})
    return temps, fans


def read_thermal(root=THERMAL_ROOT):
    """[{label, c, high, crit}] from /sys/class/thermal/thermal_zone*: "hot" and "critical" trip
    points are the limits."""
    temps = []
    for zone in _hw_listdir(root):
        if not zone.startswith("thermal_zone"):
            continue
        base = os.path.join(root, zone)
        c = _hw_celsius(_hw_int(os.path.join(base, "temp")))
        if c is None:
            continue
        limits = {}
        for f in _hw_listdir(base):
            m = re.fullmatch(r"trip_point_(\d+)_type", f)
            if not m:
                continue
            kind = _hw_read(os.path.join(base, f))
            key = {"hot": "high", "critical": "crit"}.get(kind)
            if key and key not in limits:
                limits[key] = _hw_celsius(
                    _hw_int(os.path.join(base, "trip_point_%s_temp" % m.group(1))), True)
        temps.append({"label": _hw_text(_hw_read(os.path.join(base, "type"))) or zone, "c": c,
                      "high": limits.get("high"), "crit": limits.get("crit")})
    return temps


def read_sensors(system=None, hwmon=HWMON_ROOT, thermal=THERMAL_ROOT):
    """{"temps": [...], "fans": [...]}, or None when this machine has nothing to read (macOS
    always: its sensors need root and powermetrics)."""
    if (system or sys.platform) == "darwin":
        return None
    temps, fans = read_hwmon(hwmon)
    if not temps:
        temps = read_thermal(thermal)
    if not temps and not fans:
        return None
    return {"temps": temps, "fans": fans}


class SensorsReader:
    """Reads the sensors on its own thread every `interval` s, so the stats sample only takes
    the newest value: an hwmon driver may talk to the device (nvme sends a command) and must
    never hold up a stats frame. Stops after `idle_stop` s without a latest() call, like the GPU
    reader; the caller that starts it waits at most `first_wait` for the first reading."""

    def __init__(self, read=read_sensors, interval=SENSORS_TTL_S, idle_stop=SENSORS_IDLE_STOP_S,
                 first_wait=SENSORS_FIRST_WAIT_S, sleep=time.sleep):
        self._read = read
        self._sleep = sleep
        self._failures = 0
        self._interval = interval
        self._idle_stop = idle_stop
        self._first_wait = first_wait
        self._lock = threading.Lock()
        self._value = None
        self._first = threading.Event()
        self._wanted_at = 0.0
        self._thread = None

    def _read_once(self):
        """A new reading. On any error the last good one, for up to SENSORS_KEEP_FAILED reads in
        a row (a hiccup), then None so a stale value is never shown for long; an odd driver
        never ends the thread."""
        try:
            value = self._read()
        except Exception:  # noqa: BLE001 - a sensor read must never stop the readings
            self._failures += 1
            if self._failures > SENSORS_KEEP_FAILED:
                return None
            with self._lock:
                return self._value
        self._failures = 0
        return value

    def _stopped(self):
        """Called with the lock held: the next latest() starts a new thread."""
        self._thread = None
        self._value = None  # stale by the time anyone asks again
        self._first.clear()

    def _loop(self):
        try:
            while True:
                value = self._read_once()
                with self._lock:
                    self._value = value
                    self._first.set()
                self._sleep(self._interval)
                with self._lock:
                    # decided and cleared in one hold of the lock, so a latest() in between
                    # can't count on a thread that is about to end
                    if time.monotonic() - self._wanted_at > self._idle_stop:
                        self._stopped()
                        return
        except BaseException:
            with self._lock:  # the loop broke some other way: still start again next time
                if self._thread is threading.current_thread():
                    self._stopped()
            raise

    def latest(self):
        with self._lock:
            self._wanted_at = time.monotonic()
            started = self._thread is None
            if started:
                self._thread = threading.Thread(target=self._loop, name="sensors", daemon=True)
                self._thread.start()
        if started:
            self._first.wait(self._first_wait)
        with self._lock:
            return self._value


# ---- E2: CPU, memory and machine ---------------------------------------------------------------

def parse_cpuinfo(text):
    """{"model", "cores", "threads"} from /proc/cpuinfo (x86 and ARM)."""
    threads = 0
    model = None
    board = None
    cores = set()
    phys = None
    for line in text.splitlines():
        key, sep, value = line.partition(":")
        if not sep:
            continue
        key, value = key.strip(), value.strip()
        if key == "processor":
            threads += 1
        elif key == "model name" and model is None:
            model = value
        elif key in ("Hardware", "cpu model") and board is None:
            board = value
        elif key == "physical id":
            phys = value
        elif key == "core id":
            cores.add((phys, value))
    if not threads:
        return {"model": _hw_text(model or board, 128), "cores": None, "threads": None}
    return {"model": _hw_text(model or board, 128), "cores": len(cores) or threads,
            "threads": threads}


def _hw_name(value):
    text = _hw_text(value, 128)
    return None if text is None or text.lower() in _HW_PLACEHOLDERS else text


def read_machine_linux(dmi="/sys/class/dmi/id", dt_model="/proc/device-tree/model"):
    """{"vendor", "model"} from DMI, else the device tree's model (a Raspberry Pi); None if
    neither says anything real."""
    vendor = _hw_name(_hw_read(os.path.join(dmi, "sys_vendor")))
    product = _hw_name(_hw_read(os.path.join(dmi, "product_name")))
    version = _hw_name(_hw_read(os.path.join(dmi, "product_version")))
    lenovo = (vendor or "").upper() == "LENOVO"
    if lenovo and product and version and version != product:
        model = "%s (%s)" % (version, product)  # Lenovo keeps the readable name in the version
    else:
        model = product
    if vendor or model:
        return {"vendor": vendor, "model": model}
    raw = _hw_read(dt_model, binary=True)
    tree = _hw_name(raw.decode("utf-8", "replace").rstrip("\x00")) if raw else None
    return {"vendor": None, "model": tree} if tree else None


def parse_macos_sysctl(text):
    """(cpu, memory_total) from `sysctl -n machdep.cpu.brand_string hw.physicalcpu
    hw.logicalcpu hw.memsize` (one value per line, in that order)."""
    lines = [line.strip() for line in text.splitlines()]
    lines += [""] * (4 - len(lines))

    def number(text):
        return int(text) if text.isdigit() and int(text) > 0 else None

    return ({"model": _hw_text(lines[0], 128), "cores": number(lines[1]),
             "threads": number(lines[2])}, number(lines[3]))


def parse_system_profiler(text):
    """{"vendor": "Apple", "model": "MacBook Air (Mac14,2)"} from `system_profiler
    SPHardwareDataType -json`, or None. The serial number is never kept."""
    try:
        items = json.loads(text).get("SPHardwareDataType") or []
        item = items[0]
    except (ValueError, AttributeError, IndexError, KeyError, TypeError):
        return None
    if not isinstance(item, dict):
        return None
    name, ident = _hw_text(item.get("machine_name"), 128), _hw_text(item.get("machine_model"))
    model = "%s (%s)" % (name, ident) if name and ident else (name or ident)
    return {"vendor": "Apple", "model": model} if model else None


# ---- E2: disks on Linux ------------------------------------------------------------------------

def _hw_partition_map(sys_block, names):
    """{partition or disk name: disk name}, with device-mapper (LVM, LUKS) devices mapped to the
    disks under them."""
    owner = {}
    for name in names:
        owner[name] = name
        for sub in _hw_listdir(os.path.join(sys_block, name)):
            if os.path.exists(os.path.join(sys_block, name, sub, "partition")):
                owner[sub] = name
    for name in _hw_listdir(sys_block):
        if name.startswith("dm-"):
            under = [owner.get(s) for s in _hw_listdir(os.path.join(sys_block, name, "slaves"))]
            under = [u for u in under if u]
            if under:
                owner[name] = under[0]
    return owner


def linux_disks(sys_block="/sys/block", mounts_text="", realpath=os.path.realpath):
    """Whole disks from /sys/block (no loop, RAM, device-mapper or empty drives), with the mount
    points of their partitions from /proc/mounts text."""
    sizes = {}
    for name in _hw_listdir(sys_block):
        if name.startswith(_HW_SKIP_BLOCK) or not _HW_DISK_NAME.fullmatch(name):
            continue
        sectors = _hw_int(os.path.join(sys_block, name, "size"))
        if sectors:
            sizes[name] = sectors  # read once: a disk unplugged meanwhile keeps this value
    names = list(sizes)
    owner = _hw_partition_map(sys_block, names)
    mounts = {name: [] for name in names}
    for line in mounts_text.splitlines():
        parts = line.split()
        if len(parts) < 3 or not parts[0].startswith("/dev/"):
            continue
        fstype = parts[2]
        if fstype in _LINUX_SKIP_FS or fstype.startswith("cgroup") or fstype in _LINUX_SKIP_FUSE:
            continue
        disk = owner.get(os.path.basename(realpath(parts[0])))
        mount = _unescape_mount(parts[1])
        if disk in mounts and mount not in mounts[disk]:
            mounts[disk].append(mount)
    disks = []
    for name in names:
        try:
            disks.append(_hw_linux_disk(sys_block, name, sizes[name], mounts[name]))
        except Exception:  # noqa: BLE001 - one odd disk must never fail the whole answer
            continue
    return disks


def _hw_linux_disk(sys_block, name, sectors, mounts):
    """One whole disk's entry from /sys/block/<name>."""
    base = os.path.join(sys_block, name)
    rotational = _hw_read(os.path.join(base, "queue", "rotational"))
    if name.startswith("nvme"):
        kind = "nvme"
    elif rotational == "1":
        kind = "hdd"
    elif rotational == "0":
        kind = "ssd"
    else:
        kind = "unknown"
    return {
        "name": name,
        "model": _hw_text(_hw_read(os.path.join(base, "device", "model")), 128),
        "size": sectors * 512,
        "type": kind,
        "removable": _hw_read(os.path.join(base, "removable")) == "1",
        "mounts": mounts,
        "smart": None,
        "smart_note": None,
    }


# ---- E2: disks on macOS ------------------------------------------------------------------------

def _hw_plist(data):
    try:
        value = plistlib.loads(data)
    except (plistlib.InvalidFileException, xml.parsers.expat.ExpatError, ValueError, TypeError,
            AttributeError):
        return {}
    return value if isinstance(value, dict) else {}


def _hw_macos_mounts(listing):
    """{whole disk: [mount points]} from `diskutil list -plist`: a disk's partitions, and the
    volumes (and mounted snapshots) of every APFS container stored on one of them."""
    entries = [e for e in listing.get("AllDisksAndPartitions") or [] if isinstance(e, dict)]
    part_owner = {}
    for e in entries:
        disk = e.get("DeviceIdentifier")
        part_owner[disk] = disk
        for p in e.get("Partitions") or []:
            if isinstance(p, dict):
                part_owner[p.get("DeviceIdentifier")] = disk
    found = {}
    for e in entries:
        disk = e.get("DeviceIdentifier")
        stores = [s.get("DeviceIdentifier") for s in e.get("APFSPhysicalStores") or []
                  if isinstance(s, dict)]
        physical = next((part_owner[s] for s in stores if s in part_owner), disk)
        points = [p.get("MountPoint") for p in e.get("Partitions") or [] if isinstance(p, dict)]
        for vol in e.get("APFSVolumes") or []:
            if not isinstance(vol, dict):
                continue
            points.append(vol.get("MountPoint"))
            points += [s.get("SnapshotMountPoint") for s in vol.get("MountedSnapshots") or []
                       if isinstance(s, dict)]
        points.append(e.get("MountPoint"))
        found.setdefault(physical, []).extend(p for p in points if isinstance(p, str) and p)
    return found


def _hw_macos_smart(info):
    """diskutil's own SMART verdict ("Verified" / "Failing"), with the temperature (in kelvin)
    and power-on hours where the drive reports them; None when not supported."""
    health = {"Verified": "passed", "Failing": "failed"}.get(info.get("SMARTStatus"))
    if health is None:
        return None
    extra = info.get("SMARTDeviceSpecificKeysMayVaryNotGuaranteed")
    extra = extra if isinstance(extra, dict) else {}
    kelvin = extra.get("TEMPERATURE")
    temp = round(kelvin - 273.15) if isinstance(kelvin, int) and 233 < kelvin < 473 else None
    hours = extra.get("POWER_ON_HOURS_0")
    return {"health": health, "temperature_c": temp,
            "power_on_hours": hours if isinstance(hours, int) and hours >= 0 else None}


def macos_disks(list_plist, info_plist, visible):
    """Physical whole disks from `diskutil list -plist` and `diskutil info -plist <disk>`
    (info_plist(name) -> bytes). Mounts are limited to `visible` (the dashboard's list: /, the
    Data volume and the volumes under /Volumes); the Data volume is shown as / like there."""
    listing = _hw_plist(list_plist)
    mounts = _hw_macos_mounts(listing)
    # APFS containers are synthesized from a partition of a physical disk: not asked about at all
    containers = {e.get("DeviceIdentifier") for e in listing.get("AllDisksAndPartitions") or []
                  if isinstance(e, dict) and e.get("APFSPhysicalStores")}
    disks = []
    for name in listing.get("WholeDisks") or []:
        if not isinstance(name, str) or not _HW_DISK_NAME.fullmatch(name) or name in containers:
            continue
        try:
            disk = _hw_macos_disk(name, info_plist, mounts.get(name, []), visible)
        except Exception:  # noqa: BLE001 - one odd disk must never fail the whole answer
            continue
        if disk:
            disks.append(disk)
    return disks


def _hw_macos_disk(name, info_plist, mounts, visible):
    """One whole disk's entry, or None when it isn't a physical disk or can't be read."""
    try:
        info = _hw_plist(info_plist(name))
    except (OSError, subprocess.SubprocessError):
        return None
    if not info or info.get("VirtualOrPhysical") == "Virtual" \
            or info.get("BusProtocol") == "Disk Image":
        return None
    if info.get("SMARTStatus") == "Not Supported" \
            and info.get("SMARTDeviceSpecificKeysMayVaryNotGuaranteed"):
        # busy: another program was reading the drive's SMART data; asked again once
        try:
            info = _hw_plist(info_plist(name)) or info
        except (OSError, subprocess.SubprocessError):
            pass
    shown = [m for m in mounts if m in visible]
    if "/" in shown and MACOS_DATA in shown:
        shown.remove(MACOS_DATA)
    shown = ["/" if m == MACOS_DATA else m for m in shown]
    solid = info.get("SolidState")
    if info.get("BusProtocol") in ("PCI-Express", "PCI", "NVMe") and solid is not False:
        kind = "nvme"
    elif solid is True:
        kind = "ssd"
    elif solid is False:
        kind = "hdd"
    else:
        kind = "unknown"
    size = info.get("Size") or info.get("TotalSize")
    return {
        "name": name,
        "model": _hw_text(info.get("MediaName"), 128),
        "size": size if isinstance(size, int) else None,
        "type": kind,
        "removable": bool(info.get("RemovableMediaOrExternalDevice")),
        "mounts": list(dict.fromkeys(shown)),
        "smart": _hw_macos_smart(info),
        "smart_note": None,
    }


# ---- SMART through smartctl --------------------------------------------------------------------

def _hw_root_only(st):
    """Owned by root and not writable by group or others (a sticky world-writable folder such
    as /tmp is not safe either: anyone can put a file there)."""
    return st.st_uid == 0 and not st.st_mode & 0o022


def find_smartctl(dirs=SMARTCTL_DIRS, stat_fn=os.stat, realpath=os.path.realpath):
    """(path, untrusted): the first smartctl in `dirs` that is safe to run as root, by its real
    path, and whether a copy that isn't was found. Safe: a regular, executable file owned by root
    that group and others can't change, in folders up to / that are all the same."""
    untrusted = False
    for folder in dirs:
        path = realpath(os.path.join(folder, "smartctl"))
        try:
            st = stat_fn(path)
        except OSError:
            continue
        if not stat.S_ISREG(st.st_mode) or not st.st_mode & 0o111:
            continue
        trusted = _hw_root_only(st)
        parent = path
        while trusted and parent != os.path.dirname(parent):
            parent = os.path.dirname(parent)
            try:
                trusted = _hw_root_only(stat_fn(parent))
            except OSError:
                trusted = False
        if trusted:
            return path, False
        untrusted = True
    return None, untrusted


def _hw_asleep(data):
    """True when smartctl skipped the disk because `-n standby` found it asleep: it then exits
    with 2 and says "Device is in STANDBY mode" (or SLEEP) in its messages."""
    info = data.get("smartctl") if isinstance(data, dict) else None
    messages = info.get("messages") if isinstance(info, dict) else None
    return any(isinstance(m, dict) and isinstance(m.get("string"), str)
               and _HW_ASLEEP.search(m["string"]) for m in messages or [])


def parse_smartctl(text, code=None):
    """(smart, note) from `smartctl -j -n standby -H -A` output (and its exit code): smart is
    {"health", "temperature_c", "power_on_hours"} or None, and note says why when it is None."""
    try:
        data = json.loads(text)
    except ValueError:
        data = None
    if code == 2 and _hw_asleep(data):
        return None, SMART_NOTE_ASLEEP
    try:
        version = data["smartctl"]["version"]
        if int(version[0]) < 7:
            raise ValueError("too old")
    except (ValueError, KeyError, IndexError, TypeError):
        return None, SMART_NOTE_OLD
    status = data.get("smart_status")
    passed = status.get("passed") if isinstance(status, dict) else None
    if not isinstance(passed, bool):
        return None, SMART_NOTE_NONE

    def whole(section, key):
        value = data.get(section)
        value = value.get(key) if isinstance(value, dict) else None
        return value if isinstance(value, int) and not isinstance(value, bool) else None

    return {"health": "passed" if passed else "failed",
            "temperature_c": whole("temperature", "current"),
            "power_on_hours": whole("power_on_time", "hours")}, None


def add_smart(disks, elevated, tool, run, untrusted=False):
    """Fills each disk's smart / smart_note in place. smartctl runs only as root and only a
    trusted copy (tool, from find_smartctl; untrusted: an unsafe copy was found and skipped); a
    disk that already has a verdict from the system (macOS) keeps it otherwise."""
    for disk in disks:
        if not (tool and elevated):
            if disk.get("smart") is None:
                disk["smart_note"] = (SMART_NOTE_ROOT if tool else
                                      SMART_NOTE_UNTRUSTED if untrusted else
                                      SMART_NOTE_INSTALL if elevated else SMART_NOTE_BOTH)
            continue
        name = disk.get("name") or ""
        if not _HW_DISK_NAME.fullmatch(name):
            continue
        try:
            # -n standby: a sleeping disk is left asleep (reading it would spin it up)
            code, out, _ = run([tool, "-j", "-n", "standby", "-H", "-A", "/dev/" + name],
                               timeout=SMARTCTL_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            smart, note = None, SMART_NOTE_TIMEOUT
        except (OSError, subprocess.SubprocessError, ValueError):
            smart, note = None, SMART_NOTE_FAILED
        else:
            smart, note = parse_smartctl(out, code)
        if smart is not None or disk.get("smart") is None:
            disk["smart"], disk["smart_note"] = smart, note


# ---- the whole body ----------------------------------------------------------------------------

def collect_linux(elevated, proc="/proc", sys_block="/sys/block", dmi="/sys/class/dmi/id",
                  dt_model="/proc/device-tree/model", mounts="/proc/mounts",
                  smartctl=find_smartctl, run=None):
    """The /api/hardware body on Linux, without anything that fails stopping the rest."""
    big = _HW_PROCFS_MAX
    cpu = parse_cpuinfo(_hw_read(os.path.join(proc, "cpuinfo"), limit=big) or "")
    cpu["threads"] = os.cpu_count() or cpu["threads"]  # every online thread, however many
    cpu["cores"] = cpu["cores"] or cpu["threads"]
    try:
        memory = parse_meminfo(_hw_read(os.path.join(proc, "meminfo"), limit=big) or "")[0]
    except (KeyError, ValueError):
        memory = None
    disks = linux_disks(sys_block, _hw_read(mounts, limit=big) or "")
    tool, untrusted = smartctl() if callable(smartctl) else (smartctl, False)
    add_smart(disks, elevated, tool, run or Runner(), untrusted)
    return {"cpu": cpu, "memory_total": memory, "machine": read_machine_linux(dmi, dt_model),
            "disks": disks, "read_at": time.time()}


_macos_machine = []  # system_profiler is slow-ish and the answer never changes: asked once


def _hw_macos_machine(run):
    if not _macos_machine:
        try:
            _, out, _ = run([SYSTEM_PROFILER, "SPHardwareDataType", "-json"],
                            timeout=SYSTEM_PROFILER_TIMEOUT_S)
        except (OSError, subprocess.SubprocessError, ValueError):
            return None  # asked again next time
        _macos_machine.append(parse_system_profiler(out))
    return _macos_machine[0]


def _hw_diskutil(args):
    proc = subprocess.run([DISKUTIL] + args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          stdin=subprocess.DEVNULL, timeout=DISKUTIL_TIMEOUT_S)
    return proc.stdout


def collect_macos(elevated, run=None, smartctl=find_smartctl, diskutil=_hw_diskutil):
    """The /api/hardware body on macOS."""
    run = run or Runner()
    try:
        _, out, _ = run([SYSCTL, "-n", "machdep.cpu.brand_string", "hw.physicalcpu",
                         "hw.logicalcpu", "hw.memsize"], timeout=5)
    except (OSError, subprocess.SubprocessError, ValueError):
        out = ""
    cpu, memory = parse_macos_sysctl(out)
    try:
        visible = parse_mounts_macos(_run(["/sbin/mount"]))
        disks = macos_disks(diskutil(["list", "-plist"]),
                            lambda name: diskutil(["info", "-plist", name]), visible)
    except (OSError, subprocess.SubprocessError):
        disks = []
    tool, untrusted = smartctl() if callable(smartctl) else (smartctl, False)
    add_smart(disks, elevated, tool, run, untrusted)
    return {"cpu": cpu, "memory_total": memory, "machine": _hw_macos_machine(run),
            "disks": disks, "read_at": time.time()}


def collect_hardware(elevated):
    if sys.platform == "darwin":
        return collect_macos(elevated)
    return collect_linux(elevated)


class Hardware:
    """GET /api/hardware: collected at most once a minute; ?refresh=1 collects again, but at most
    once every HARDWARE_REFRESH_MIN_S. One collection at a time (smartctl may take seconds per
    disk), and a request that comes in while one runs waits for it and gets its answer, so
    requests never queue up collections. A collection that fails is not cached."""

    def __init__(self, collect, ttl=HARDWARE_TTL_S, refresh_min=None, clock=time.monotonic):
        self._collect = collect
        self._ttl = ttl
        self._refresh_min = HARDWARE_REFRESH_MIN_S if refresh_min is None else refresh_min
        self._clock = clock
        self._cond = threading.Condition()
        self._value = None
        self._at = None
        self._running = False
        self._generation = 0   # counts every collection that ended, failed or not
        self._error = None     # the exception of the last collection if it failed

    def get(self, refresh=False):
        with self._cond:
            while True:
                if self._running:
                    # Share the running collection's outcome, an answer or its error.
                    generation = self._generation
                    while self._running and self._generation == generation:
                        self._cond.wait()
                    if self._error is not None:
                        raise self._error
                    return self._value
                age = None if self._at is None else self._clock() - self._at
                if age is not None and age < self._ttl and not (refresh
                                                                and age >= self._refresh_min):
                    return self._value
                self._running = True
                break
        try:
            value = self._collect()
        except BaseException as exc:
            with self._cond:
                self._error = exc  # not cached: the next request collects again
                self._generation += 1
                self._running = False
                self._cond.notify_all()
            raise
        with self._cond:
            self._value = value
            self._error = None
            self._at = self._clock()
            self._generation += 1
            self._running = False
            self._cond.notify_all()
        return value
