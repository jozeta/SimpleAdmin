import tempfile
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


class GpuTests(unittest.TestCase):
    def test_ioreg_gpu_busiest(self):
        self.assertEqual(sa.parse_ioreg_gpu(fx("ioreg_gpu.txt")), 42.0)

    def test_ioreg_gpu_none(self):
        self.assertIsNone(sa.parse_ioreg_gpu('+-o AGX  <class AGX>\n  "IOClass" = "AGX"\n'))

    def test_nvidia_smi_busiest(self):
        self.assertEqual(sa.parse_nvidia_smi(fx("nvidia_smi.txt")), 87.0)

    def test_nvidia_smi_garbage(self):
        self.assertIsNone(sa.parse_nvidia_smi("[N/A]\n"))
        self.assertIsNone(sa.parse_nvidia_smi(""))

    def test_drm_busy(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for name, text in (("a", "35\n"), ("b", "250\n"), ("c", "x\n")):
                path = Path(tmp) / name
                path.write_text(text)
                paths.append(str(path))
            self.assertEqual(sa.read_drm_busy(paths), 35.0)  # out of range and text ignored
            self.assertIsNone(sa.read_drm_busy([]))

    def test_gpu_probe_runs_once_when_none(self):
        calls = []

        def none():
            calls.append(1)
            return None

        s = sa.StatsSampler()
        with mock.patch.object(s, "_gpu_sources", return_value=[none]):
            self.assertEqual([s._gpu() for _ in range(3)], [None, None, None])
        self.assertEqual(len(calls), 1)

    def test_gpu_probe_retries_later(self):
        s = sa.StatsSampler()
        with mock.patch.object(s, "_gpu_sources", return_value=[lambda: None]):
            self.assertIsNone(s._gpu())
        s._gpu_retry_at = 0  # the retry interval has passed
        with mock.patch.object(s, "_gpu_sources", return_value=[lambda: 12.0]):
            self.assertEqual(s._gpu(), 12.0)

    def test_gpu_failure_after_found_gives_null(self):
        results = iter([30.0, OSError("gone"), 31.0])

        def source():
            r = next(results)
            if isinstance(r, Exception):
                raise r
            return r

        s = sa.StatsSampler()
        with mock.patch.object(s, "_gpu_sources", return_value=[source]):
            self.assertEqual([s._gpu() for _ in range(3)], [30.0, None, 31.0])

    def test_gpu_sources_use_absolute_paths(self):
        with mock.patch.object(sa, "_run", return_value=fx("ioreg_gpu.txt")) as run:
            self.assertEqual(sa._gpu_ioreg(), 42.0)
        self.assertEqual(run.call_args[0][0][0], "/usr/sbin/ioreg")
        with mock.patch.object(sa, "_run", return_value="5\n") as run:
            self.assertEqual(sa._gpu_nvidia(), 5.0)
        self.assertEqual(run.call_args[0][0][0], "/usr/bin/nvidia-smi")


class LiveTests(unittest.TestCase):
    def test_sampler_live_schema(self):
        s = sa.StatsSampler()
        s.sample()
        d = s.sample()
        self.assertEqual(set(d), {"ts", "cpu_pct", "mem", "disks", "gpu_pct"})
        self.assertTrue(d["gpu_pct"] is None or 0 <= d["gpu_pct"] <= 100)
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
        self.assertEqual(set(d), {"ts", "cpu_pct", "mem", "disks", "gpu_pct"})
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
