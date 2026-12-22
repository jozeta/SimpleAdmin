"""Temperatures and fans (design E1) and disk and hardware information (design E2).

Linux is read from fake /sys and /proc trees in temporary folders; the macOS parsers from
fixtures, and the real macOS tools only where this runs on macOS.
"""
import json
import os
import plistlib
import stat
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import load_built_python

sa = load_built_python()
FIX = Path(__file__).parent / "fixtures"


def fx(name):
    return (FIX / name).read_text()


class Tree:
    """A folder of small text files: tree.put("hwmon0/name", "coretemp")."""

    def __init__(self, case):
        tmp = tempfile.TemporaryDirectory()
        case.addCleanup(tmp.cleanup)
        self.root = tmp.name

    def put(self, rel, text=""):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as handle:
            handle.write(text + "\n")
        return path

    def mkdir(self, rel):
        os.makedirs(os.path.join(self.root, rel), exist_ok=True)

    def path(self, rel=""):
        return os.path.join(self.root, rel)


# ---- E1: temperatures and fans -----------------------------------------------------------------

class HwmonTests(unittest.TestCase):
    def test_temps_and_fans_with_labels_and_limits(self):
        t = Tree(self)
        t.put("hwmon0/name", "coretemp")
        t.put("hwmon0/temp1_input", "52000")
        t.put("hwmon0/temp1_label", "Package id 0")
        t.put("hwmon0/temp1_max", "84000")
        t.put("hwmon0/temp1_crit", "100000")
        t.put("hwmon0/temp2_input", "48500")
        t.put("hwmon0/temp2_label", "Core 0")
        t.put("hwmon1/name", "acpitz")
        t.put("hwmon1/temp1_input", "27800")
        t.put("hwmon2/name", "thinkpad")
        t.put("hwmon2/fan1_input", "2900")
        t.put("hwmon2/fan2_input", "0")
        t.put("hwmon2/fan2_label", "GPU")
        temps, fans = sa.read_hwmon(t.path())
        self.assertEqual(temps, [
            {"label": "coretemp Package id 0", "c": 52.0, "high": 84.0, "crit": 100.0},
            {"label": "coretemp Core 0", "c": 48.5, "high": None, "crit": None},
            {"label": "acpitz", "c": 27.8, "high": None, "crit": None},
        ])
        self.assertEqual(fans, [{"label": "thinkpad 1", "rpm": 2900},
                                {"label": "thinkpad GPU", "rpm": 0}])

    def test_unlabelled_readings_of_one_chip_are_numbered(self):
        t = Tree(self)
        t.put("hwmon0/name", "nct6775")
        for n in (1, 2, 10):
            t.put(f"hwmon0/temp{n}_input", "30000")
        temps, _ = sa.read_hwmon(t.path())
        self.assertEqual([x["label"] for x in temps], ["nct6775 1", "nct6775 2", "nct6775 10"])

    def test_bad_and_absurd_values_are_skipped(self):
        t = Tree(self)
        t.put("hwmon0/name", "odd")
        t.put("hwmon0/temp1_input", "not a number")
        t.put("hwmon0/temp2_input", "-273000")
        t.put("hwmon0/temp3_input", "255000")
        t.put("hwmon0/temp4_input", "40000")
        t.put("hwmon0/temp4_max", "0")       # unset limits read as 0 on some chips
        t.put("hwmon0/temp4_crit", "500000")
        t.put("hwmon0/fan1_input", "-5")
        t.mkdir("hwmon0/temp5_input")         # a folder where a file should be: unreadable
        temps, fans = sa.read_hwmon(t.path())
        self.assertEqual(temps, [{"label": "odd 4", "c": 40.0, "high": None, "crit": None}])
        self.assertEqual(fans, [])

    def test_missing_root(self):
        self.assertEqual(sa.read_hwmon("/nonexistent/hwmon"), ([], []))

    def test_drivetemp_is_skipped(self):
        # reading it sends the disk a command and keeps a hard disk from spinning down
        t = Tree(self)
        t.put("hwmon0/name", "drivetemp")
        t.put("hwmon0/temp1_input", "35000")
        t.put("hwmon1/name", "k10temp")
        t.put("hwmon1/temp1_input", "41000")
        with mock.patch.object(sa, "_hw_read", wraps=sa._hw_read) as read:
            temps, _ = sa.read_hwmon(t.path())
        self.assertEqual([x["label"] for x in temps], ["k10temp"])
        self.assertNotIn(t.path("hwmon0/temp1_input"), [c.args[0] for c in read.call_args_list])

    def test_labels_are_trimmed_to_printable_text(self):
        t = Tree(self)
        t.put("hwmon0/name", "x" * 100)
        t.put("hwmon0/temp1_input", "30000")
        t.put("hwmon0/temp1_label", "a\x1bb")
        temps, _ = sa.read_hwmon(t.path())
        self.assertLessEqual(len(temps[0]["label"]), 64)
        self.assertNotIn("\x1b", temps[0]["label"])


class ThermalTests(unittest.TestCase):
    def test_zones_with_trip_points(self):
        t = Tree(self)
        t.put("thermal_zone0/type", "x86_pkg_temp")
        t.put("thermal_zone0/temp", "61000")
        t.put("thermal_zone0/trip_point_0_type", "passive")
        t.put("thermal_zone0/trip_point_0_temp", "90000")
        t.put("thermal_zone0/trip_point_1_type", "hot")
        t.put("thermal_zone0/trip_point_1_temp", "95000")
        t.put("thermal_zone0/trip_point_2_type", "critical")
        t.put("thermal_zone0/trip_point_2_temp", "105000")
        t.put("thermal_zone1/type", "cpu-thermal")
        t.put("thermal_zone1/temp", "45277")
        t.put("cooling_device0/type", "Processor")
        self.assertEqual(sa.read_thermal(t.path()), [
            {"label": "x86_pkg_temp", "c": 61.0, "high": 95.0, "crit": 105.0},
            {"label": "cpu-thermal", "c": 45.3, "high": None, "crit": None},
        ])


class SensorsTests(unittest.TestCase):
    def test_macos_has_none(self):
        self.assertIsNone(sa.read_sensors(system="darwin"))

    def test_hwmon_first_thermal_only_when_hwmon_has_no_temps(self):
        hw, th = Tree(self), Tree(self)
        th.put("thermal_zone0/type", "soc")
        th.put("thermal_zone0/temp", "50000")
        hw.put("hwmon0/name", "fan")
        hw.put("hwmon0/fan1_input", "1200")
        self.assertEqual(sa.read_sensors("linux", hw.path(), th.path()), {
            "temps": [{"label": "soc", "c": 50.0, "high": None, "crit": None}],
            "fans": [{"label": "fan", "rpm": 1200}]})
        hw.put("hwmon1/name", "k10temp")
        hw.put("hwmon1/temp1_input", "41000")
        self.assertEqual(sa.read_sensors("linux", hw.path(), th.path())["temps"],
                         [{"label": "k10temp", "c": 41.0, "high": None, "crit": None}])

    def test_nothing_is_none(self):
        self.assertIsNone(sa.read_sensors("linux", "/nonexistent/a", "/nonexistent/b"))

    def test_reader_reads_on_its_own_thread_and_only_the_starter_waits(self):
        started = threading.Event()
        release = threading.Event()
        calls = []

        def read():
            calls.append(threading.current_thread().name)
            started.set()
            release.wait(5)
            return {"temps": [], "fans": [{"label": "f", "rpm": len(calls)}]}

        r = sa.SensorsReader(read, interval=0.05, idle_stop=5, first_wait=0.1)
        t0 = time.monotonic()
        self.assertIsNone(r.latest())               # the starter waits at most first_wait
        self.assertLess(time.monotonic() - t0, 1.0)
        self.assertTrue(started.wait(1))
        t0 = time.monotonic()
        self.assertIsNone(r.latest())               # everyone else never waits
        self.assertLess(time.monotonic() - t0, 0.05)
        release.set()
        deadline = time.monotonic() + 2
        while r.latest() is None and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertEqual(r.latest()["fans"][0]["label"], "f")
        self.assertNotEqual(calls[0], threading.current_thread().name)

    def test_reader_stops_when_nobody_asks(self):
        calls = []
        r = sa.SensorsReader(lambda: calls.append(1) or {"temps": [], "fans": []},
                             interval=0.02, idle_stop=0.1, first_wait=1)
        r.latest()
        time.sleep(0.5)
        count = len(calls)
        time.sleep(0.2)
        self.assertEqual(len(calls), count)
        self.assertGreater(count, 0)

    def test_reader_survives_a_failing_read(self):
        r = sa.SensorsReader(mock.Mock(side_effect=OSError("gone")), interval=0.02,
                             idle_stop=0.2, first_wait=1)
        self.assertIsNone(r.latest())

    def test_reader_keeps_going_after_an_unexpected_error(self):
        answers = [{"temps": [], "fans": [{"label": "a", "rpm": 1}]}, RuntimeError("odd driver"),
                   {"temps": [], "fans": [{"label": "c", "rpm": 3}]}]
        seen = []

        def read():
            answer = answers.pop(0) if answers else {"temps": [], "fans": [{"label": "c",
                                                                            "rpm": 3}]}
            if isinstance(answer, Exception):
                raise answer
            return answer

        r = sa.SensorsReader(read, interval=0.02, idle_stop=5, first_wait=1)
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            value = r.latest()
            seen.append(value["fans"][0]["label"] if value else None)
            if seen[-1] == "c":
                break
            time.sleep(0.01)
        self.assertEqual(seen[-1], "c")
        self.assertNotIn(None, seen)  # the error kept the last good value

    def test_the_last_good_value_is_kept_for_three_failed_reads_only(self):
        good = {"temps": [{"label": "t", "c": 40.0, "high": None, "crit": None}], "fans": []}
        r = sa.SensorsReader(lambda: good, interval=1, idle_stop=5, first_wait=1)
        r._read = lambda: good
        self.assertEqual(r._read_once(), good)
        r._value = good

        def broken():
            raise RuntimeError("driver gone")
        r._read = broken
        for _ in range(3):
            self.assertEqual(r._read_once(), good)   # up to ~30 s: likely a hiccup
        self.assertIsNone(r._read_once())            # then no stale reading
        r._read = lambda: good
        self.assertEqual(r._read_once(), good)
        r._read = broken
        self.assertEqual(r._read_once(), good)       # the count starts again after a good read

    def test_a_reader_thread_that_dies_is_started_again(self):
        calls = []
        fail = [True]

        def sleep(seconds):
            if fail[0]:
                fail[0] = False
                raise RuntimeError("the loop itself broke")
            time.sleep(seconds)

        r = sa.SensorsReader(lambda: calls.append(1) or {"temps": [], "fans": []},
                             interval=0.02, idle_stop=5, first_wait=1, sleep=sleep)
        r.latest()
        deadline = time.monotonic() + 2
        while len(calls) < 3 and time.monotonic() < deadline:
            r.latest()
            time.sleep(0.01)
        self.assertGreaterEqual(len(calls), 3)

    def test_stats_sample_carries_sensors(self):
        s = sa.StatsSampler()
        with mock.patch.object(s._sensors, "latest", return_value={"temps": [], "fans": []}):
            self.assertEqual(s.sensors(), {"temps": [], "fans": []})
            self.assertEqual(s.sample()["sensors"], {"temps": [], "fans": []})
        self.assertNotIn("sensors", s.sample_base())

    def test_server_reads_sensors_outside_the_stats_lock(self):
        srv = sa.Server.__new__(sa.Server)
        srv._sample_lock = threading.Lock()
        held = []

        class FakeSampler:
            def gpu(self):
                return None

            def sensors(self):
                held.append(srv._sample_lock.locked())
                return {"temps": [], "fans": []}

            def sample_base(self):
                return {"ts": 1, "cpu_pct": 0.0, "mem": {}, "disks": []}

        srv._sampler = FakeSampler()
        self.assertEqual(srv.sample_stats()["sensors"], {"temps": [], "fans": []})
        self.assertEqual(held, [False])


# ---- E2: CPU, machine and disks on Linux -------------------------------------------------------

CPUINFO_X86 = """processor\t: 0
model name\t: Intel(R) Core(TM) i5-8250U CPU @ 1.60GHz
physical id\t: 0
core id\t\t: 0

processor\t: 1
model name\t: Intel(R) Core(TM) i5-8250U CPU @ 1.60GHz
physical id\t: 0
core id\t\t: 1

processor\t: 2
model name\t: Intel(R) Core(TM) i5-8250U CPU @ 1.60GHz
physical id\t: 0
core id\t\t: 0

processor\t: 3
model name\t: Intel(R) Core(TM) i5-8250U CPU @ 1.60GHz
physical id\t: 0
core id\t\t: 1
"""

CPUINFO_PI = """processor\t: 0
BogoMIPS\t: 108.00
CPU part\t: 0xd08

processor\t: 1
BogoMIPS\t: 108.00

Hardware\t: BCM2835
Model\t\t: Raspberry Pi 4 Model B Rev 1.4
"""


class CpuinfoTests(unittest.TestCase):
    def test_x86(self):
        self.assertEqual(sa.parse_cpuinfo(CPUINFO_X86),
                         {"model": "Intel(R) Core(TM) i5-8250U CPU @ 1.60GHz", "cores": 2,
                          "threads": 4})

    def test_arm_without_model_name_or_core_ids(self):
        self.assertEqual(sa.parse_cpuinfo(CPUINFO_PI),
                         {"model": "BCM2835", "cores": 2, "threads": 2})

    def test_empty(self):
        self.assertEqual(sa.parse_cpuinfo(""), {"model": None, "cores": None, "threads": None})


class MachineLinuxTests(unittest.TestCase):
    def test_dmi(self):
        t = Tree(self)
        t.put("dmi/sys_vendor", "LENOVO")
        t.put("dmi/product_name", "20KH006MMX")
        t.put("dmi/product_version", "ThinkPad X1 Carbon 6th")
        self.assertEqual(sa.read_machine_linux(t.path("dmi"), t.path("model")),
                         {"vendor": "LENOVO", "model": "ThinkPad X1 Carbon 6th (20KH006MMX)"})

    def test_product_version_is_the_name_only_for_lenovo(self):
        t = Tree(self)
        t.put("dmi/sys_vendor", "Micro-Star International Co., Ltd.")
        t.put("dmi/product_name", "MS-7C02")
        t.put("dmi/product_version", "1.0")
        self.assertEqual(sa.read_machine_linux(t.path("dmi"), t.path("model")),
                         {"vendor": "Micro-Star International Co., Ltd.", "model": "MS-7C02"})

    def test_placeholders_and_device_tree(self):
        t = Tree(self)
        t.put("dmi/sys_vendor", "To Be Filled By O.E.M.")
        t.put("dmi/product_name", "System Product Name")
        self.assertIsNone(sa.read_machine_linux(t.path("dmi"), t.path("model")))
        with open(t.path("model"), "wb") as handle:
            handle.write(b"Raspberry Pi 4 Model B Rev 1.4\x00")
        self.assertEqual(sa.read_machine_linux(t.path("dmi"), t.path("model")),
                         {"vendor": None, "model": "Raspberry Pi 4 Model B Rev 1.4"})


def fake_block(case):
    t = Tree(case)
    t.put("block/sda/size", "1953525168")       # 512-byte sectors: 1 TB
    t.put("block/sda/removable", "0")
    t.put("block/sda/queue/rotational", "1")
    t.put("block/sda/device/model", "WDC WD10EZEX-08W")
    t.put("block/sda/sda1/partition", "1")
    t.put("block/sda/sda2/partition", "2")
    t.put("block/nvme0n1/size", "1000215216")
    t.put("block/nvme0n1/removable", "0")
    t.put("block/nvme0n1/queue/rotational", "0")
    t.put("block/nvme0n1/device/model", "Samsung SSD 970 EVO Plus 500GB          ")
    t.put("block/nvme0n1/nvme0n1p1/partition", "1")
    t.put("block/nvme0n1/nvme0n1p2/partition", "2")
    t.put("block/sdb/size", "60437492")
    t.put("block/sdb/removable", "1")
    t.put("block/sdb/queue/rotational", "0")
    t.put("block/sdb/sdb1/partition", "1")
    t.put("block/dm-0/size", "900000000")
    t.mkdir("block/dm-0/slaves/nvme0n1p2")
    t.put("block/loop0/size", "1000")
    t.put("block/zram0/size", "1000")
    t.put("block/sr0/size", "0")                 # an empty optical drive
    return t


MOUNTS = """/dev/mapper/vg-root / ext4 rw,relatime 0 0
proc /proc proc rw 0 0
/dev/nvme0n1p1 /boot/efi vfat rw 0 0
/dev/sda1 /srv/data ext4 rw 0 0
/dev/sda1 /srv/data/bind ext4 rw 0 0
/dev/sdb1 /media/usb\\040stick vfat rw 0 0
/dev/loop0 /snap/core/1 squashfs ro 0 0
tmpfs /run tmpfs rw 0 0
"""


class LinuxDisksTests(unittest.TestCase):
    def test_disks_types_sizes_and_mounts(self):
        t = fake_block(self)
        real = {"/dev/mapper/vg-root": "/dev/dm-0"}
        disks = sa.linux_disks(t.path("block"), MOUNTS, realpath=lambda p: real.get(p, p))
        self.assertEqual([d["name"] for d in disks], ["nvme0n1", "sda", "sdb"])
        nvme, sda, sdb = disks
        self.assertEqual(nvme, {"name": "nvme0n1", "model": "Samsung SSD 970 EVO Plus 500GB",
                                "size": 1000215216 * 512, "type": "nvme", "removable": False,
                                "mounts": ["/", "/boot/efi"], "smart": None, "smart_note": None})
        self.assertEqual((sda["type"], sda["size"], sda["mounts"], sda["model"]),
                         ("hdd", 1953525168 * 512, ["/srv/data", "/srv/data/bind"],
                          "WDC WD10EZEX-08W"))
        self.assertEqual((sdb["type"], sdb["removable"], sdb["mounts"], sdb["model"]),
                         ("ssd", True, ["/media/usb stick"], None))

    def test_a_disk_unplugged_while_read_keeps_its_first_size(self):
        t = fake_block(self)
        real_int = sa._hw_int
        sizes = []

        def flaky(path):
            if path.endswith(os.path.join("sda", "size")):
                sizes.append(path)
                if len(sizes) > 1:
                    return None
            return real_int(path)

        with mock.patch.object(sa, "_hw_int", side_effect=flaky):
            disks = sa.linux_disks(t.path("block"), "", realpath=lambda p: p)
        sda = next(d for d in disks if d["name"] == "sda")
        self.assertEqual(sda["size"], 1953525168 * 512)
        self.assertEqual(len(sizes), 1)

    def test_one_failing_disk_is_skipped(self):
        t = fake_block(self)
        real_read = sa._hw_read

        def broken(path, *args, **kwargs):
            if path.endswith(os.path.join("sda", "queue", "rotational")):
                raise RuntimeError("the disk went away halfway")
            return real_read(path, *args, **kwargs)

        with mock.patch.object(sa, "_hw_read", side_effect=broken):
            disks = sa.linux_disks(t.path("block"), "", realpath=lambda p: p)
        self.assertEqual([d["name"] for d in disks], ["nvme0n1", "sdb"])

    def test_unknown_type_without_queue(self):
        t = Tree(self)
        t.put("block/vda/size", "2048")
        disks = sa.linux_disks(t.path("block"), "", realpath=lambda p: p)
        self.assertEqual((disks[0]["type"], disks[0]["removable"]), ("unknown", False))

    def test_missing_sys_block(self):
        self.assertEqual(sa.linux_disks("/nonexistent/block", MOUNTS), [])


# ---- SMART -------------------------------------------------------------------------------------

class SmartctlTests(unittest.TestCase):
    def test_nvme_passed(self):
        self.assertEqual(sa.parse_smartctl(fx("smartctl_nvme.json")),
                         ({"health": "passed", "temperature_c": 38, "power_on_hours": 5123}, None))

    def test_sata_failed(self):
        self.assertEqual(sa.parse_smartctl(fx("smartctl_sata_failed.json")),
                         ({"health": "failed", "temperature_c": 41, "power_on_hours": 43811},
                          None))

    def test_a_sleeping_disk_is_not_woken(self):
        self.assertEqual(sa.parse_smartctl(fx("smartctl_standby.json"), code=2),
                         (None, "Asleep; health not read."))
        disks = [{"name": "sda", "smart": None, "smart_note": None}]
        run = mock.Mock(return_value=(2, fx("smartctl_standby.json"), ""))
        sa.add_smart(disks, elevated=True, tool="/usr/sbin/smartctl", run=run)
        self.assertEqual(disks[0]["smart_note"], "Asleep; health not read.")

    def test_exit_2_without_standby_is_not_asleep(self):
        smart, note = sa.parse_smartctl(fx("smartctl_usb_unknown.json"), code=2)
        self.assertEqual(note, "This disk doesn't report its health.")

    def test_no_health_reported(self):
        smart, note = sa.parse_smartctl(fx("smartctl_usb_unknown.json"))
        self.assertIsNone(smart)
        self.assertEqual(note, "This disk doesn't report its health.")

    def test_old_smartctl_or_not_json(self):
        old = json.loads(fx("smartctl_nvme.json"))
        old["smartctl"]["version"] = [6, 6]
        for text in (json.dumps(old), "smartctl 6.6 2016-05-31 r4324\n", "[]"):
            smart, note = sa.parse_smartctl(text)
            self.assertIsNone(smart, text)
            self.assertEqual(note, "Disk health needs smartmontools 7 or newer.")

    def test_notes_when_smartctl_cannot_run(self):
        disks = [{"name": "sda", "smart": None, "smart_note": None}]
        sa.add_smart(disks, elevated=False, tool=None, run=mock.Mock())
        self.assertEqual(disks[0]["smart_note"],
                         "Install smartmontools and run as root to see disk health.")
        sa.add_smart(disks, elevated=False, tool="/usr/sbin/smartctl", run=mock.Mock())
        self.assertEqual(disks[0]["smart_note"], "Run SimpleAdmin as root to see disk health.")
        sa.add_smart(disks, elevated=True, tool=None, run=mock.Mock())
        self.assertEqual(disks[0]["smart_note"], "Install smartmontools to see disk health.")

    def test_runs_smartctl_as_an_argument_list_with_a_timeout(self):
        disks = [{"name": "nvme0n1", "smart": None, "smart_note": None}]
        run = mock.Mock(return_value=(0, fx("smartctl_nvme.json"), ""))
        sa.add_smart(disks, elevated=True, tool="/usr/sbin/smartctl", run=run)
        run.assert_called_once_with(["/usr/sbin/smartctl", "-j", "-n", "standby", "-H", "-A",
                                     "/dev/nvme0n1"], timeout=10)
        self.assertEqual(disks[0]["smart"]["health"], "passed")
        self.assertIsNone(disks[0]["smart_note"])

    def test_a_nonzero_exit_still_parses_and_a_timeout_is_a_note(self):
        disks = [{"name": "sda", "smart": None, "smart_note": None},
                 {"name": "sdb", "smart": None, "smart_note": None}]
        answers = [(8, fx("smartctl_sata_failed.json"), ""),
                   sa.subprocess.TimeoutExpired(["smartctl"], 10)]

        def run(argv, timeout):
            answer = answers.pop(0)
            if isinstance(answer, Exception):
                raise answer
            return answer

        sa.add_smart(disks, elevated=True, tool="/usr/sbin/smartctl", run=run)
        self.assertEqual(disks[0]["smart"]["health"], "failed")
        self.assertIsNone(disks[1]["smart"])
        self.assertEqual(disks[1]["smart_note"],
                         "Reading this disk's health didn't finish in time.")

    def test_a_disk_with_health_from_the_system_keeps_it(self):
        smart = {"health": "passed", "temperature_c": None, "power_on_hours": None}
        disks = [{"name": "disk0", "smart": dict(smart), "smart_note": None}]
        sa.add_smart(disks, elevated=False, tool=None, run=mock.Mock())
        self.assertEqual(disks[0], {"name": "disk0", "smart": smart, "smart_note": None})

    def test_odd_names_are_never_passed_on(self):
        disks = [{"name": "-x", "smart": None, "smart_note": None}]
        run = mock.Mock()
        sa.add_smart(disks, elevated=True, tool="/usr/sbin/smartctl", run=run)
        run.assert_not_called()

    def test_an_untrusted_copy_is_a_note_not_run(self):
        disks = [{"name": "sda", "smart": None, "smart_note": None}]
        run = mock.Mock()
        for elevated in (True, False):
            sa.add_smart(disks, elevated=elevated, tool=None, run=run, untrusted=True)
            self.assertEqual(disks[0]["smart_note"], sa.SMART_NOTE_UNTRUSTED)
        run.assert_not_called()
        self.assertEqual(sa.SMART_NOTE_UNTRUSTED,
                         "smartctl was found but isn't owned by root, so it isn't run as root.")


class FindSmartctlTests(unittest.TestCase):
    """Only a root-owned copy in a root-owned folder chain is trusted (it runs as root). Owners
    can't be changed without root here, so the stat function is faked: every path is root's and
    0755 unless `odd` says otherwise."""

    def setUp(self):
        self.t = Tree(self)
        self.tool = self.t.put("sbin/smartctl", "#!/bin/sh")
        os.chmod(self.tool, 0o755)
        self.odd = {}

    def stat(self, path):
        real = os.stat(path)
        uid, mode = self.odd.get(path, (0, None))
        if mode is None:
            mode = stat.S_IFMT(real.st_mode) | (0o755 if stat.S_ISDIR(real.st_mode)
                                                else real.st_mode & 0o755)
        return mock.Mock(st_uid=uid, st_mode=mode)

    def find(self, dirs=None):
        return sa.find_smartctl(dirs or (self.t.path("none"), self.t.path("sbin")),
                                stat_fn=self.stat)

    def test_a_root_owned_copy_is_used(self):
        self.assertEqual(self.find(), (os.path.realpath(self.tool), False))

    def test_not_found(self):
        self.assertEqual(self.find((self.t.path("none"),)), (None, False))

    def test_owned_by_a_user(self):
        self.odd[os.path.realpath(self.tool)] = (501, None)
        self.assertEqual(self.find(), (None, True))

    def test_writable_by_group_or_others(self):
        self.odd[os.path.realpath(self.tool)] = (0, stat.S_IFREG | 0o775)
        self.assertEqual(self.find(), (None, True))

    def test_a_folder_on_the_way_owned_by_a_user(self):
        self.odd[os.path.realpath(self.t.path("sbin"))] = (501, stat.S_IFDIR | 0o755)
        self.assertEqual(self.find(), (None, True))

    def test_a_sticky_world_writable_folder_on_the_way(self):
        self.odd[os.path.realpath(self.t.root)] = (0, stat.S_IFDIR | 0o1777)
        self.assertEqual(self.find(), (None, True))

    def test_a_link_is_judged_by_its_target(self):
        other = self.t.put("user/smartctl", "#!/bin/sh")
        os.chmod(other, 0o755)
        link = self.t.path("bin/smartctl")
        os.makedirs(os.path.dirname(link))
        os.symlink(other, link)
        self.odd[os.path.realpath(self.t.path("user"))] = (501, stat.S_IFDIR | 0o755)
        self.assertEqual(self.find((self.t.path("bin"),)), (None, True))

    def test_the_first_trusted_copy_wins(self):
        other = self.t.put("bin/smartctl", "#!/bin/sh")
        os.chmod(other, 0o755)
        self.odd[os.path.realpath(other)] = (501, None)
        self.assertEqual(self.find((self.t.path("bin"), self.t.path("sbin"))),
                         (os.path.realpath(self.tool), False))

    def test_only_fixed_system_folders(self):
        self.assertEqual(sa.SMARTCTL_DIRS, ("/usr/sbin", "/usr/bin", "/sbin", "/bin",
                                            "/usr/local/sbin", "/usr/local/bin"))


# ---- E2 on macOS -------------------------------------------------------------------------------

def plist(obj):
    return plistlib.dumps(obj)


DISKUTIL_LIST = {
    "WholeDisks": ["disk0", "disk3", "disk4", "disk6"],
    "AllDisksAndPartitions": [
        {"DeviceIdentifier": "disk0", "Partitions": [
            {"DeviceIdentifier": "disk0s1"}, {"DeviceIdentifier": "disk0s2"}]},
        {"DeviceIdentifier": "disk3", "APFSPhysicalStores": [{"DeviceIdentifier": "disk0s2"}],
         "APFSVolumes": [
             {"DeviceIdentifier": "disk3s1", "MountedSnapshots": [{"SnapshotMountPoint": "/"}]},
             {"DeviceIdentifier": "disk3s5", "MountPoint": "/System/Volumes/Data"},
             {"DeviceIdentifier": "disk3s2", "MountPoint": "/System/Volumes/Preboot"},
             {"DeviceIdentifier": "disk3s6", "MountPoint": "/System/Volumes/VM"}]},
        {"DeviceIdentifier": "disk4", "Partitions": [
            {"DeviceIdentifier": "disk4s1", "MountPoint": "/Volumes/Backup"}]},
        {"DeviceIdentifier": "disk6", "Partitions": [
            {"DeviceIdentifier": "disk6s1", "MountPoint": "/Volumes/Installer"}]},
    ],
}

DISKUTIL_INFO = {
    "disk0": {"DeviceIdentifier": "disk0", "VirtualOrPhysical": "Unknown",
              "BusProtocol": "Apple Fabric", "MediaName": "APPLE SSD AP1024Z",
              "Size": 1000555581440,
              "SolidState": True, "RemovableMediaOrExternalDevice": False,
              "SMARTStatus": "Verified",
              "SMARTDeviceSpecificKeysMayVaryNotGuaranteed": {"TEMPERATURE": 316,
                                                               "POWER_ON_HOURS_0": 287}},
    "disk3": {"DeviceIdentifier": "disk3", "VirtualOrPhysical": "Virtual",
              "BusProtocol": "Apple Fabric", "Size": 994610155520},
    "disk4": {"DeviceIdentifier": "disk4", "VirtualOrPhysical": "Physical", "BusProtocol": "USB",
              "MediaName": "WD Elements 25A3", "Size": 2000365289472, "SolidState": False,
              "RemovableMediaOrExternalDevice": True, "SMARTStatus": "Not Supported"},
    "disk6": {"DeviceIdentifier": "disk6", "VirtualOrPhysical": "Virtual",
              "BusProtocol": "Disk Image", "Size": 1000},
}


class MacosTests(unittest.TestCase):
    def test_disks(self):
        visible = ["/", "/System/Volumes/Data", "/Volumes/Backup", "/Volumes/Installer"]
        disks = sa.macos_disks(plist(DISKUTIL_LIST), lambda n: plist(DISKUTIL_INFO[n]), visible)
        self.assertEqual(disks, [
            {"name": "disk0", "model": "APPLE SSD AP1024Z", "size": 1000555581440, "type": "ssd",
             "removable": False, "mounts": ["/"],
             "smart": {"health": "passed", "temperature_c": 43, "power_on_hours": 287},
             "smart_note": None},
            {"name": "disk4", "model": "WD Elements 25A3", "size": 2000365289472, "type": "hdd",
             "removable": True, "mounts": ["/Volumes/Backup"], "smart": None,
             "smart_note": None},
        ])

    def test_apfs_containers_are_not_asked_about(self):
        asked = []

        def info(name):
            asked.append(name)
            return plist(DISKUTIL_INFO[name])
        sa.macos_disks(plist(DISKUTIL_LIST), info, [])
        self.assertEqual(asked, ["disk0", "disk4", "disk6"])

    def test_a_busy_smart_answer_is_asked_again_once(self):
        # Asked while another program reads the drive, diskutil may say "Not Supported" for a
        # drive whose SMART keys it lists in the same answer.
        busy = dict(DISKUTIL_INFO["disk0"], SMARTStatus="Not Supported")
        answers = {"disk0": [busy, DISKUTIL_INFO["disk0"]]}
        listing = plist({"WholeDisks": ["disk0"], "AllDisksAndPartitions": []})
        disks = sa.macos_disks(listing, lambda n: plist(answers[n].pop(0)), [])
        self.assertEqual(disks[0]["smart"]["health"], "passed")
        answers = {"disk0": [busy, busy, DISKUTIL_INFO["disk0"]]}
        disks = sa.macos_disks(listing, lambda n: plist(answers[n].pop(0)), [])
        self.assertIsNone(disks[0]["smart"])
        self.assertEqual(len(answers["disk0"]), 1)

    def test_failing_and_nvme(self):
        info = dict(DISKUTIL_INFO["disk0"], SMARTStatus="Failing", BusProtocol="PCI-Express",
                    SMARTDeviceSpecificKeysMayVaryNotGuaranteed={})
        disks = sa.macos_disks(plist({"WholeDisks": ["disk0"], "AllDisksAndPartitions": []}),
                               lambda n: plist(info), [])
        self.assertEqual((disks[0]["type"], disks[0]["smart"]),
                         ("nvme", {"health": "failed", "temperature_c": None,
                                   "power_on_hours": None}))

    def test_a_disk_that_cannot_be_read_is_skipped(self):
        def info(name):
            if name == "disk4":
                raise sa.subprocess.TimeoutExpired(["diskutil"], 10)
            return plist(DISKUTIL_INFO[name])
        disks = sa.macos_disks(plist(DISKUTIL_LIST), info, [])
        self.assertEqual([d["name"] for d in disks], ["disk0"])

    def test_a_garbled_plist_skips_that_disk(self):
        garbled = b"<?xml version='1.0'?><plist><dict><key>Size</key"

        def info(name):
            return garbled if name == "disk4" else plist(DISKUTIL_INFO[name])
        disks = sa.macos_disks(plist(DISKUTIL_LIST), info, [])
        self.assertEqual([d["name"] for d in disks], ["disk0"])
        self.assertEqual(sa.macos_disks(garbled, info, []), [])

    def test_a_disk_that_fails_to_build_is_skipped(self):
        class Broken(dict):
            def get(self, key, default=None):
                if key == "MediaName":
                    raise RuntimeError("an answer shaped in a way nobody expected")
                return super().get(key, default)

        odd = Broken(DISKUTIL_INFO["disk4"])

        def info(name):
            return plist(DISKUTIL_INFO[name]) if name != "disk4" else odd
        with mock.patch.object(sa, "_hw_plist", side_effect=lambda d: d if isinstance(d, dict)
                               else plistlib.loads(d)):
            disks = sa.macos_disks(plist(DISKUTIL_LIST), info, [])
        self.assertEqual([d["name"] for d in disks], ["disk0"])

    def test_system_profiler(self):
        self.assertEqual(sa.parse_system_profiler(fx("system_profiler_hardware.json")),
                         {"vendor": "Apple", "model": "MacBook Air (Mac14,2)"})
        self.assertIsNone(sa.parse_system_profiler("{}"))
        self.assertIsNone(sa.parse_system_profiler("not json"))

    def test_sysctl(self):
        self.assertEqual(sa.parse_macos_sysctl("Apple M2\n8\n8\n17179869184\n"),
                         ({"model": "Apple M2", "cores": 8, "threads": 8}, 17179869184))
        self.assertEqual(sa.parse_macos_sysctl(""),
                         ({"model": None, "cores": None, "threads": None}, None))


# ---- the cache and the whole body --------------------------------------------------------------

KEYS = {"cpu", "memory_total", "machine", "disks", "read_at"}
DISK_KEYS = {"name", "model", "size", "type", "removable", "mounts", "smart", "smart_note"}


class HardwareCacheTests(unittest.TestCase):
    def test_cached_for_60_s_and_refresh_bypasses_at_most_every_10_s(self):
        now = [0.0]
        collect = mock.Mock(side_effect=lambda: {"n": collect.call_count})
        hw = sa.Hardware(collect=collect, clock=lambda: now[0])
        self.assertEqual(hw.get(), {"n": 1})
        now[0] = 9.9
        self.assertEqual(hw.get(refresh=True), {"n": 1})   # too soon: the cached answer
        now[0] = 59.0
        self.assertEqual(hw.get(), {"n": 1})
        self.assertEqual(hw.get(refresh=True), {"n": 2})
        now[0] = 119.5
        self.assertEqual(hw.get(), {"n": 3})

    def test_requests_during_a_collection_share_it(self):
        release = threading.Event()
        calls = []

        def collect():
            calls.append(1)
            release.wait(5)
            return {"n": len(calls)}

        hw = sa.Hardware(collect=collect)
        results = []
        threads = [threading.Thread(target=lambda: results.append(hw.get(refresh=True)))
                   for _ in range(5)]
        for th in threads:
            th.start()
        deadline = time.monotonic() + 2
        while not calls and time.monotonic() < deadline:
            time.sleep(0.01)
        time.sleep(0.1)
        release.set()
        for th in threads:
            th.join(5)
        self.assertEqual(calls, [1])
        self.assertEqual(results, [{"n": 1}] * 5)

    def test_a_failed_collection_fails_everyone_who_waited_for_it(self):
        release = threading.Event()
        calls = []

        def collect():
            calls.append(1)
            if len(calls) == 1:
                release.wait(5)
                raise OSError("boom")
            return {"n": len(calls)}

        hw = sa.Hardware(collect=collect)
        outcomes = []

        def ask():
            try:
                outcomes.append(hw.get(refresh=True))
            except OSError as exc:
                outcomes.append(str(exc))

        threads = [threading.Thread(target=ask) for _ in range(5)]
        for th in threads:
            th.start()
        deadline = time.monotonic() + 2
        while not calls and time.monotonic() < deadline:
            time.sleep(0.01)
        time.sleep(0.1)
        release.set()
        for th in threads:
            th.join(5)
        self.assertEqual(calls, [1])
        self.assertEqual(outcomes, ["boom"] * 5)
        self.assertEqual(hw.get(), {"n": 2})  # a later request starts a new collection

    def test_a_failed_collection_is_not_cached(self):
        collect = mock.Mock(side_effect=[OSError("boom"), {"n": 2}])
        hw = sa.Hardware(collect=collect)
        with self.assertRaises(OSError):
            hw.get()
        self.assertEqual(hw.get(), {"n": 2})

    def test_linux_body(self):
        t = fake_block(self)
        t.put("cpuinfo", CPUINFO_X86)
        t.put("meminfo", fx("meminfo.txt"))
        t.put("mounts", MOUNTS)
        t.put("dmi/sys_vendor", "Dell Inc.")
        t.put("dmi/product_name", "OptiPlex 7070")
        body = sa.collect_linux(elevated=False, proc=t.path(), sys_block=t.path("block"),
                                dmi=t.path("dmi"), dt_model=t.path("none"),
                                mounts=t.path("mounts"), smartctl=None)
        self.assertEqual(set(body), KEYS)
        self.assertEqual(body["cpu"]["cores"], 2)
        self.assertEqual(body["cpu"]["threads"], os.cpu_count())  # the live count wins
        self.assertEqual(body["memory_total"], 16384000 * 1024)
        self.assertEqual(body["machine"], {"vendor": "Dell Inc.", "model": "OptiPlex 7070"})
        self.assertEqual(len(body["disks"]), 3)
        for disk in body["disks"]:
            self.assertEqual(set(disk), DISK_KEYS)
            self.assertEqual(disk["smart_note"],
                             "Install smartmontools and run as root to see disk health.")

    def test_large_proc_files_are_read_whole(self):
        t = fake_block(self)
        flags = "x" * 300
        many = "".join(f"processor\t: {n}\nmodel name\t: Big CPU\nphysical id\t: 0\n"
                       f"core id\t\t: {n}\nflags\t\t: {flags}\n\n" for n in range(400))
        self.assertGreater(len(many), 65536 * 2)
        t.put("cpuinfo", many)
        t.put("meminfo", fx("meminfo.txt"))
        filler = "".join(f"tmpfs /run/user/{n} tmpfs rw 0 0\n" for n in range(3000))
        self.assertGreater(len(filler), 65536)
        t.put("mounts", filler + "/dev/sda1 /srv/data ext4 rw 0 0\n")
        body = sa.collect_linux(elevated=False, proc=t.path(), sys_block=t.path("block"),
                                dmi=t.path("dmi"), dt_model=t.path("none"),
                                mounts=t.path("mounts"), smartctl=None)
        self.assertEqual(body["cpu"]["cores"], 400)
        self.assertEqual(body["cpu"]["threads"], os.cpu_count())
        sda = next(d for d in body["disks"] if d["name"] == "sda")
        self.assertEqual(sda["mounts"], ["/srv/data"])

    def test_linux_body_survives_missing_files(self):
        body = sa.collect_linux(elevated=False, proc="/nonexistent", sys_block="/nonexistent",
                                dmi="/nonexistent", dt_model="/nonexistent",
                                mounts="/nonexistent", smartctl=None)
        self.assertEqual(body["disks"], [])
        self.assertIsNone(body["memory_total"])
        self.assertIsNone(body["machine"])
        self.assertIsNone(body["cpu"]["model"])
        self.assertGreater(body["cpu"]["threads"], 0)  # os.cpu_count() as the last resort

    @unittest.skipUnless(sys.platform == "darwin", "the real macOS tools")
    def test_macos_body_for_real(self):
        body = sa.collect_hardware(elevated=False)
        self.assertEqual(set(body), KEYS)
        self.assertTrue(body["cpu"]["model"])
        self.assertGreater(body["cpu"]["threads"], 0)
        self.assertGreater(body["memory_total"], 0)
        self.assertEqual(body["machine"]["vendor"], "Apple")
        self.assertTrue(body["disks"])
        for disk in body["disks"]:
            self.assertEqual(set(disk), DISK_KEYS)
            self.assertIn(disk["type"], ("ssd", "hdd", "nvme", "unknown"))
        self.assertTrue(any("/" in d["mounts"] for d in body["disks"]), body["disks"])


if __name__ == "__main__":
    unittest.main()
