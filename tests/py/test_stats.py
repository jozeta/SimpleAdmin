import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import load_built_python

sa = load_built_python()
FIX = Path(__file__).parent / "fixtures"


def fx(name):
    return (FIX / name).read_text()


class ParsingTests(unittest.TestCase):
    def test_cpu_percent_from_fixtures(self):
        a = sa.parse_proc_stat(fx("proc_stat_1.txt"))
        b = sa.parse_proc_stat(fx("proc_stat_2.txt"))
        self.assertEqual(a, (1500, 10000))
        self.assertEqual(b, (2000, 11200))
        self.assertAlmostEqual(sa.cpu_percent(a, b), 500 / 1200 * 100, places=4)

    def test_cpu_percent_no_time_passed(self):
        self.assertEqual(sa.cpu_percent((5, 10), (5, 10)), 0.0)

    def test_meminfo_used(self):
        self.assertEqual(sa.parse_meminfo(fx("meminfo.txt")),
                         (16384000 * 1024, (16384000 - 4096000) * 1024))

    def test_linux_mounts_filtered(self):
        self.assertEqual(sa.parse_mounts_linux(fx("proc_mounts.txt")),
                         ["/", "/home", "/boot/efi", "/mnt/remote"])

    def test_macos_mounts(self):
        # /Volumes/Recovery is nobrowse (a hidden system volume) and is skipped; Data stays.
        self.assertEqual(sa.parse_mounts_macos(fx("mount_macos.txt")),
                         ["/", "/System/Volumes/Data", "/Volumes/Backup Disk"])

    def test_vm_stat_used(self):
        # active + wired + compressor = 70000 pages of 16 KiB
        self.assertEqual(sa.parse_vm_stat(fx("vm_stat.txt"), 16384, 10 ** 12), 70000 * 16384)
        self.assertEqual(sa.parse_vm_stat(fx("vm_stat.txt"), 16384, 1000), 1000)


class LiveTests(unittest.TestCase):
    def test_sampler_live_schema(self):
        s = sa.StatsSampler()
        s.sample()
        d = s.sample()
        self.assertEqual(set(d), {"ts", "cpu_pct", "mem", "disks"})
        self.assertIsInstance(d["ts"], (int, float))
        self.assertTrue(0 <= d["cpu_pct"] <= 100)
        self.assertTrue(0 < d["mem"]["used"] <= d["mem"]["total"])
        self.assertGreaterEqual(len(d["disks"]), 1)
        for disk in d["disks"]:
            self.assertEqual(set(disk), {"mount", "total", "used"})
            self.assertLessEqual(disk["used"], disk["total"])

    def test_sample_survives_memory_failure(self):
        s = sa.StatsSampler()
        with mock.patch.object(sa, "_run", side_effect=OSError("no vm_stat")), \
                mock.patch.object(sa, "parse_meminfo", side_effect=OSError("no meminfo")):
            d = s.sample()
        self.assertEqual(d["mem"], {"total": 0, "used": 0})
        self.assertEqual(set(d), {"ts", "cpu_pct", "mem", "disks"})
        good = s.sample()
        self.assertGreater(good["mem"]["total"], 0)
        with mock.patch.object(sa, "_run", side_effect=OSError), \
                mock.patch.object(sa, "parse_meminfo", side_effect=ValueError):
            self.assertEqual(s.sample()["mem"], good["mem"])

    def test_disks_fall_back_to_root(self):
        s = sa.StatsSampler()
        with mock.patch.object(s, "_mounts", return_value=[]):
            self.assertEqual([d["mount"] for d in s._disks()], ["/"])

    def test_system_info_schema(self):
        settings = sa.load_settings({
            "PASSWORD": "x", "PORT": 1, "BIND": "127.0.0.1", "HTTPS": False, "FILE_ROOT": "~",
            "IDLE_TIMEOUT_MINUTES": 1, "ALLOWED_NETWORKS": ["private"], "SHELL": "",
            "FEATURES": {}, "STATE_DIR": "~/.sa"})
        d = sa.system_info(settings)
        self.assertEqual(set(d), {"hostname", "os", "os_version", "uptime_s", "ips", "elevated",
                                  "features"})
        self.assertIn(d["os"], ("macOS", "Linux"))
        self.assertGreater(d["uptime_s"], 0)
        self.assertIsInstance(d["elevated"], bool)
        self.assertTrue(all(not ip.startswith("127.") and ip != "::1" for ip in d["ips"]))
        self.assertEqual(d["features"], settings.features)

    def test_uptime_uses_absolute_sysctl_on_macos(self):
        fake_sys = mock.Mock(platform="darwin")
        out = "{ sec = 1000, usec = 0 } Thu Jan  1 00:16:40 1970"
        with mock.patch.object(sa, "sys", fake_sys), \
                mock.patch.object(sa, "_run", return_value=out) as run:
            self.assertGreater(sa._uptime_s(), 0)
        run.assert_called_once_with(["/usr/sbin/sysctl", "-n", "kern.boottime"])


if __name__ == "__main__":
    unittest.main()
