import unittest
from pathlib import Path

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
        self.assertEqual(sa.parse_mounts_linux(fx("proc_mounts.txt")), ["/", "/home", "/boot/efi"])

    def test_macos_mounts(self):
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


if __name__ == "__main__":
    unittest.main()
