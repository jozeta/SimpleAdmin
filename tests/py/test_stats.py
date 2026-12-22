import ipaddress
import socket
import subprocess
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

    def test_reader_takes_busiest_source(self):
        # E.g. an AMD APU at 3 % and an NVIDIA card at 100 %: both are read, the busiest wins.
        r = sa.GpuReader(lambda: [lambda: 3.0, lambda: 100.0])
        self.assertEqual(r.read_once(), 100.0)

    def test_reader_backs_off_a_failing_or_empty_source(self):
        calls = {"bad": 0, "none": 0}

        def bad():
            calls["bad"] += 1
            raise subprocess.TimeoutExpired("nvidia-smi", 5)

        def none():
            calls["none"] += 1
            return None

        now = [1000.0]
        r = sa.GpuReader(lambda: [bad, none], clock=lambda: now[0])
        self.assertEqual([r.read_once() for _ in range(3)], [None, None, None])
        self.assertEqual(calls, {"bad": 1, "none": 1})  # not re-run every frame
        now[0] += sa.GPU_RETRY_S + 1
        r.read_once()
        self.assertEqual(calls, {"bad": 2, "none": 2})  # tried again after the back-off

    def test_reader_recovers_after_back_off(self):
        results = iter([30.0, OSError("gone"), 31.0])

        def source():
            r = next(results)
            if isinstance(r, Exception):
                raise r
            return r

        now = [1000.0]
        r = sa.GpuReader(lambda: [source], clock=lambda: now[0])
        self.assertEqual(r.read_once(), 30.0)
        self.assertIsNone(r.read_once())
        now[0] += sa.GPU_RETRY_S + 1
        self.assertEqual(r.read_once(), 31.0)

    def test_latest_is_shared_and_off_the_caller(self):
        calls = []

        def slow():
            calls.append(1)
            time.sleep(0.05)
            return 40.0

        r = sa.GpuReader(lambda: [slow], interval=0.5, idle_stop=0.3)
        self.assertEqual(r.latest(), 40.0)  # the very first call waits briefly for a reading
        t0 = time.monotonic()
        values = [r.latest() for _ in range(20)]
        self.assertLess(time.monotonic() - t0, 0.05)  # callers never wait on the GPU read
        self.assertEqual(set(values), {40.0})
        self.assertLessEqual(len(calls), 2)  # 20 callers, one reading

    def test_latest_stops_reading_when_nobody_asks(self):
        calls = []
        r = sa.GpuReader(lambda: [lambda: calls.append(1) or 5.0], interval=0.02, idle_stop=0.1)
        r.latest()
        time.sleep(0.4)
        n = len(calls)
        time.sleep(0.2)
        self.assertEqual(len(calls), n)  # no dashboard open: no GPU reads
        self.assertEqual(r.latest(), 5.0)  # and it starts again on demand

    def test_drm_suspended_card_is_idle_and_not_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            dev = Path(tmp) / "card0" / "device"
            (dev / "power").mkdir(parents=True)
            (dev / "gpu_busy_percent").write_text("80\n")
            (dev / "power" / "runtime_status").write_text("suspended\n")
            busy = str(dev / "gpu_busy_percent")
            with mock.patch("builtins.open", wraps=open) as opened:
                self.assertEqual(sa.read_drm_busy([busy]), 0.0)
            self.assertNotIn(busy, [str(c.args[0]) for c in opened.call_args_list])
            (dev / "power" / "runtime_status").write_text("active\n")
            self.assertEqual(sa.read_drm_busy([busy]), 80.0)

    def test_only_suspended_counts_as_asleep(self):
        # "unsupported" (no runtime PM: always on) and "error" are awake cards that must be read.
        with tempfile.TemporaryDirectory() as tmp:
            dev = Path(tmp) / "card0" / "device"
            (dev / "power").mkdir(parents=True)
            (dev / "gpu_busy_percent").write_text("90\n")
            busy = str(dev / "gpu_busy_percent")
            for status, expected in (("unsupported", 90.0), ("error", 90.0), ("active", 90.0),
                                     ("resuming", 90.0), ("suspended", 0.0), ("suspending", 0.0)):
                (dev / "power" / "runtime_status").write_text(status + "\n")
                self.assertEqual(sa.read_drm_busy([busy]), expected, status)

    def test_cold_reader_waits_for_a_slow_first_reading(self):
        # A one-off GET /api/stats on a machine whose GPU tool takes about a second.
        def slow():
            time.sleep(0.8)
            return 64.0

        r = sa.GpuReader(lambda: [slow], interval=0.5, idle_stop=0.3)
        self.assertEqual(r.latest(), 64.0)

    def test_only_the_starting_caller_waits(self):
        # The first reading is slow; a second caller (another dashboard) must not wait for it.
        def slow():
            time.sleep(0.6)
            return 70.0

        r = sa.GpuReader(lambda: [slow], interval=0.5, idle_stop=2.0)
        first = threading.Thread(target=r.latest)
        first.start()
        time.sleep(0.05)
        t0 = time.monotonic()
        self.assertIsNone(r.latest())
        self.assertLess(time.monotonic() - t0, 0.1)
        first.join()
        self.assertEqual(r.latest(), 70.0)

    def test_server_reads_gpu_outside_the_stats_lock(self):
        srv = sa.Server.__new__(sa.Server)
        srv._sample_lock = threading.Lock()
        held = []

        class FakeSampler:
            def gpu(self):
                held.append(srv._sample_lock.locked())
                return 12.0

            def sensors(self):
                return None

            def sample_base(self):
                return {"ts": 1, "cpu_pct": 0.0, "mem": {}, "disks": []}

        srv._sampler = FakeSampler()
        self.assertEqual(srv.sample_stats()["gpu_pct"], 12.0)
        self.assertEqual(held, [False])

    def _nvidia_cards(self, tmp, cards):
        for bus, status in cards:
            (Path(tmp) / bus / "power").mkdir(parents=True)
            (Path(tmp) / bus / "power" / "runtime_status").write_text(status + "\n")
        return str(Path(tmp) / "*" / "power" / "runtime_status")

    def test_nvidia_asks_each_awake_card_alone(self):
        cards = (("0000:01:00.0", "unsupported"), ("0000:02:00.0", "suspended"),
                 ("0000:03:00.0", "active"))
        answers = {"0000:01:00.0": "40\n", "0000:03:00.0": "75\n"}
        with tempfile.TemporaryDirectory() as tmp:
            pattern = self._nvidia_cards(tmp, cards)
            with mock.patch.object(sa, "NVIDIA_PCI_GLOB", pattern), \
                    mock.patch.object(sa, "_run",
                                      side_effect=lambda cmd, timeout: answers[cmd[-1]]) as run:
                self.assertEqual(sa._gpu_nvidia(), 75.0)
        # One card per call (older nvidia-smi takes one -i id); the sleeping card is never asked.
        asked = [c.args[0][-1] for c in run.call_args_list]
        self.assertEqual(asked, ["0000:01:00.0", "0000:03:00.0"])
        self.assertTrue(all(c.args[0][-2] == "-i" for c in run.call_args_list))

    def test_nvidia_falls_back_when_ids_are_not_visible(self):
        # In a container sysfs lists host cards nvidia-smi can't see: ask plainly instead.
        def fake(cmd, timeout):
            return "No devices were found\n" if "-i" in cmd else "33\n"

        cards = (("0000:01:00.0", "active"), ("0000:02:00.0", "suspended"))
        with tempfile.TemporaryDirectory() as tmp:
            pattern = self._nvidia_cards(tmp, cards)
            with mock.patch.object(sa, "NVIDIA_PCI_GLOB", pattern), \
                    mock.patch.object(sa, "_run", side_effect=fake):
                self.assertEqual(sa._gpu_nvidia(), 33.0)

    def test_nvidia_not_woken_when_suspended(self):
        with tempfile.TemporaryDirectory() as tmp:
            status = Path(tmp) / "0000:01:00.0" / "power"
            status.mkdir(parents=True)
            (status / "runtime_status").write_text("suspended\n")
            pattern = str(Path(tmp) / "*" / "power" / "runtime_status")
            with mock.patch.object(sa, "NVIDIA_PCI_GLOB", pattern), \
                    mock.patch.object(sa, "_run") as run:
                self.assertEqual(sa._gpu_nvidia(), 0.0)
            run.assert_not_called()

    def test_gpu_sources_use_absolute_paths(self):
        with mock.patch.object(sa, "_run", return_value=fx("ioreg_gpu.txt")) as run:
            self.assertEqual(sa._gpu_ioreg(), 42.0)
        self.assertEqual(run.call_args[0][0][0], "/usr/sbin/ioreg")
        with mock.patch.object(sa, "_run", return_value="5\n") as run, \
                mock.patch.object(sa, "NVIDIA_PCI_GLOB", "/nonexistent/*/runtime_status"):
            self.assertEqual(sa._gpu_nvidia(), 5.0)
        self.assertEqual(run.call_args[0][0][0], "/usr/bin/nvidia-smi")


class LiveTests(unittest.TestCase):
    def test_sampler_live_schema(self):
        s = sa.StatsSampler()
        s.sample()
        d = s.sample()
        self.assertEqual(set(d), {"ts", "cpu_pct", "mem", "disks", "sensors", "gpu_pct"})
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
        self.assertEqual(set(d), {"ts", "cpu_pct", "mem", "disks", "sensors", "gpu_pct"})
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
        self.assertEqual(set(d), {"hostname", "os", "os_version", "uptime_s", "ips",
                                  "reach", "elevated", "features"})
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


def cfg(bind="0.0.0.0", nets=None, https=True, port=8443):
    return sa.load_settings({
        "PASSWORD": "x", "PORT": port, "BIND": bind, "HTTPS": https, "FILE_ROOT": "~",
        "IDLE_TIMEOUT_MINUTES": 30, "ALLOWED_NETWORKS": nets or ["private"], "SHELL": "",
        "FEATURES": {}, "STATE_DIR": "~/.simpleadmin",
    })


def lis(address="0.0.0.0", family=None, dual=False):
    """A listener as the server records it: family 4/6, normalized address, dual-stack flag."""
    addr = sa.normalize_ip(address)
    return sa.Listener(family or addr.version, addr, dual)


ANY4 = lis("0.0.0.0")
DUAL = lis("::", dual=True)
V6ONLY = lis("::")
NO_LAN = {"lan": {"reachable": False, "url": None}, "internet": "blocked"}


class ReachabilityTests(unittest.TestCase):
    def test_default_private_allow_list_blocks_internet(self):
        r = sa.reachability(cfg(), ["192.168.0.195"], ANY4)
        self.assertEqual(r, {"lan": {"reachable": True, "url": "https://192.168.0.195:8443"},
                             "internet": "blocked"})

    def test_global_ipv6_with_private_allow_list_is_blocked(self):
        r = sa.reachability(cfg(), ["192.168.0.195", "2a01:4f8::1"], DUAL)
        self.assertEqual(r["internet"], "blocked")

    def test_open_allow_list_with_public_address_is_exposed(self):
        r = sa.reachability(cfg(nets=["0.0.0.0/0"]), ["203.0.113.7"], ANY4)
        self.assertEqual(r["internet"], "exposed")
        r = sa.reachability(cfg(nets=["::/0"]), ["2a01:4f8::1"], DUAL)
        self.assertEqual(r["internet"], "exposed")
        r = sa.reachability(cfg(nets=["::/0"]), ["2a01:4f8::1"], V6ONLY)
        self.assertEqual(r["internet"], "exposed")

    def test_open_allow_list_without_public_address_needs_port_forward(self):
        r = sa.reachability(cfg(nets=["0.0.0.0/0"]), ["192.168.0.195"], ANY4)
        self.assertEqual(r["internet"], "port_forward_only")

    def test_cgnat_address_admitted_by_allow_list_is_exposed(self):
        # other customers of the same ISP share 100.64.0.0/10 and can connect
        r = sa.reachability(cfg(nets=["0.0.0.0/0"]), ["100.64.3.4"], ANY4)
        self.assertEqual(r["internet"], "exposed")
        r = sa.reachability(cfg(nets=["8.0.0.0/8"]), ["100.64.3.4"], ANY4)
        self.assertEqual(r["internet"], "port_forward_only")

    def test_loopback_listener_is_only_this_computer(self):
        for address in ("127.0.0.1", "127.0.0.2", "::1", "::ffff:127.0.0.1"):
            r = sa.reachability(cfg(nets=["0.0.0.0/0", "::/0"]), ["192.168.0.195"],
                                lis(address))
            self.assertEqual(r, NO_LAN, address)

    def test_specific_listener_address_is_the_url(self):
        r = sa.reachability(cfg(), ["192.168.0.195", "10.0.0.5"], lis("10.0.0.5"))
        self.assertEqual(r["lan"], {"reachable": True, "url": "https://10.0.0.5:8443"})

    def test_specific_listener_outside_allow_list_is_not_reachable(self):
        r = sa.reachability(cfg(nets=["192.168.0.0/16"]), ["192.168.0.5", "10.0.0.5"],
                            lis("10.0.0.5"))
        self.assertEqual(r["lan"], {"reachable": False, "url": None})

    def test_loopback_only_allow_list_is_not_lan_reachable(self):
        r = sa.reachability(cfg(nets=["127.0.0.1/32"]), ["192.168.0.195"], ANY4)
        self.assertEqual(r, NO_LAN)

    def test_no_known_address_has_no_url(self):
        self.assertEqual(sa.reachability(cfg(), [], ANY4)["lan"],
                         {"reachable": True, "url": None})
        self.assertEqual(sa.reachability(cfg(), ["fe80::1"], DUAL)["lan"],
                         {"reachable": True, "url": None})

    def test_ipv6_url_is_bracketed_and_http_when_https_off(self):
        r = sa.reachability(cfg(https=False), ["fd00::5"], DUAL)
        self.assertEqual(r["lan"]["url"], "http://[fd00::5]:8443")

    def test_wildcard_listeners_use_first_ipv4_then_ipv6(self):
        for listener in (DUAL, ANY4):
            r = sa.reachability(cfg(), ["fd00::5", "192.168.0.9", "fe80::1"], listener)
            self.assertEqual(r["lan"]["url"], "https://192.168.0.9:8443", listener)
        r = sa.reachability(cfg(), ["fe80::1", "fd00::5"], DUAL)
        self.assertEqual(r["lan"]["url"], "https://[fd00::5]:8443")

    def test_ipv6_only_listener_serves_only_ipv6(self):
        r = sa.reachability(cfg(), ["192.168.0.9", "fd00::5"], V6ONLY)
        self.assertEqual(r["lan"]["url"], "https://[fd00::5]:8443")
        r = sa.reachability(cfg(nets=["0.0.0.0/0"]), ["203.0.113.7", "fd00::5"], V6ONLY)
        self.assertEqual(r["internet"], "port_forward_only")

    def test_dual_stack_listener_serves_public_ipv4(self):
        # (a) "::0" / "0::0" are dual-stack once bound: the public IPv4 address is served
        r = sa.reachability(cfg(nets=["0.0.0.0/0"]), ["203.0.113.7", "fd00::5"], DUAL)
        self.assertEqual(r["internet"], "exposed")
        r = sa.reachability(cfg(), ["192.168.0.9"], DUAL)
        self.assertEqual(r["lan"], {"reachable": True, "url": "https://192.168.0.9:8443"})

    def test_specific_public_listener_counts_as_exposed(self):
        # (b) a hostname BIND is judged by the address it resolved to
        r = sa.reachability(cfg(nets=["0.0.0.0/0"]), ["192.168.0.5"], lis("203.0.113.7"))
        self.assertEqual(r["internet"], "exposed")

    def test_mapped_listener_address_is_ipv4(self):
        # (d) an IPv6 socket bound to ::ffff:203.0.113.7 serves that IPv4 address
        r = sa.reachability(cfg(nets=["0.0.0.0/0"]), ["192.168.0.5"],
                            lis("::ffff:203.0.113.7", family=6))
        self.assertEqual(r["internet"], "exposed")
        r = sa.reachability(cfg(), ["192.168.0.5"], lis("::ffff:192.168.0.5", family=6))
        self.assertEqual(r["lan"]["url"], "https://192.168.0.5:8443")

    def test_mapped_unspecified_listener_serves_only_ipv4(self):
        r = sa.reachability(cfg(), ["fd00::5", "192.168.0.5"],
                            lis("::ffff:0.0.0.0", family=6, dual=True))
        self.assertEqual(r["lan"]["url"], "https://192.168.0.5:8443")

    def test_unseen_ipv6_is_not_assumed(self):
        # (c) no fallback: without a known public IPv6 address nothing is exposed
        r = sa.reachability(cfg(nets=["::/0"]), ["192.168.0.5"], DUAL)
        self.assertEqual(r["internet"], "port_forward_only")
        self.assertEqual(r["lan"], {"reachable": False, "url": None})
        r = sa.reachability(cfg(nets=["::/0"]), ["192.168.0.5", "fd00::5"], DUAL)
        self.assertEqual(r["internet"], "port_forward_only")
        r = sa.reachability(cfg(nets=["0.0.0.0/0"]), ["192.168.0.5"], DUAL)
        self.assertEqual(r["internet"], "port_forward_only")

    def test_mapped_allow_list_networks_never_admit_anyone(self):
        # (c) is_allowed unwraps mapped clients, so ::ffff:0:0/96 can never match
        r = sa.reachability(cfg(nets=["private", "::ffff:0:0/96"]), ["192.168.0.5"], DUAL)
        self.assertEqual(r["internet"], "blocked")
        r = sa.reachability(cfg(nets=["private", "::ffff:0:0/96"]), ["203.0.113.7"], DUAL)
        self.assertEqual(r["internet"], "blocked")

    def test_mapped_known_addresses_are_unwrapped(self):
        r = sa.reachability(cfg(nets=["0.0.0.0/0"]), ["::ffff:203.0.113.7"], DUAL)
        self.assertEqual(r["internet"], "exposed")
        self.assertEqual(r["lan"]["url"], "https://203.0.113.7:8443")

    def test_url_prefers_address_inside_allowed_network(self):
        r = sa.reachability(cfg(nets=["10.0.0.0/8"]), ["192.168.0.5", "10.0.0.5"], ANY4)
        self.assertEqual(r["lan"]["url"], "https://10.0.0.5:8443")

    def test_partial_overlaps(self):
        self.assertEqual(sa.reachability(cfg(nets=["192.0.0.0/2"]), ["203.0.113.7"],
                                         ANY4)["internet"], "exposed")
        self.assertEqual(sa.reachability(cfg(nets=["private", "0.0.0.0/0"]), ["8.8.8.8"],
                                         ANY4)["internet"], "exposed")
        # a public address the allow-list does not admit is not exposed
        self.assertEqual(sa.reachability(cfg(nets=["100.64.0.0/10"]), ["8.8.8.8"],
                                         ANY4)["internet"], "port_forward_only")

    def test_cgnat_allow_list_counts_as_public(self):
        # 100.64.0.0/10 is shared with other ISP customers, so admitting it is not "private only";
        # with only private interface addresses it needs a port forward.
        r = sa.reachability(cfg(nets=["100.64.0.0/10"]), ["192.168.0.5"], ANY4)
        self.assertEqual(r["internet"], "port_forward_only")

    def test_known_addresses_outside_allow_list_are_not_reachable(self):
        r = sa.reachability(cfg(nets=["10.0.0.0/8"]), ["192.168.0.5"], ANY4)
        self.assertEqual(r["lan"], {"reachable": False, "url": None})

    def test_bind_setting_is_not_reread(self):
        # the listener decides, whatever the BIND text says
        r = sa.reachability(cfg(bind="localhost.localdomain"), ["192.168.0.5"], ANY4)
        self.assertEqual(r["lan"]["url"], "https://192.168.0.5:8443")

    def test_unknown_listener_assumes_every_address(self):
        r = sa.reachability(cfg(nets=["0.0.0.0/0", "::/0"]), ["192.168.0.5", "2a01:4f8::1"],
                            None)
        self.assertEqual(r, {"lan": {"reachable": True, "url": "https://192.168.0.5:8443"},
                             "internet": "exposed"})
        self.assertEqual(sa.reachability(cfg(), ["203.0.113.7"], None)["internet"], "blocked")

    def test_system_info_passes_the_listener(self):
        body = sa.system_info(cfg(), ips=["192.168.0.5"], hostname="h", listener=lis("127.0.0.1"))
        self.assertEqual(body["reach"], NO_LAN)

    def test_listener_of_reads_the_socket(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            self.assertEqual(sa.listener_of(sock),
                             sa.Listener(4, ipaddress.ip_address("127.0.0.1"), False))

    def test_local_ips_probes_ipv6(self):
        class FakeSock:
            def __init__(self, family=None, *a, **k):
                self.family = family

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def connect(self, addr):
                pass

            def getsockname(self):
                return ("192.168.0.5", 1) if self.family == sa.socket.AF_INET \
                    else ("2a01:4f8::1", 1, 0, 0)

        with mock.patch.object(sa.socket, "socket", FakeSock), \
                mock.patch.object(sa.socket, "getaddrinfo", side_effect=OSError):
            self.assertEqual(sa.local_ips(), ["192.168.0.5", "2a01:4f8::1"])

    def test_a_hostname_lookup_that_hangs_is_given_up(self):
        # GitHub's macOS machines (and a Mac whose name doesn't resolve) never answer it: the
        # start-up must not wait for it
        release = sa.threading.Event()
        self.addCleanup(release.set)

        def hang(*args, **kwargs):
            release.wait(30)
            return [(sa.socket.AF_INET, 0, 0, "", ("10.9.9.9", 0))]
        with mock.patch.object(sa, "HOSTNAME_LOOKUP_S", 0.2), \
                mock.patch.object(sa.socket, "getaddrinfo", side_effect=hang):
            start = sa.time.monotonic()
            got = sa.local_ips(probe_ipv6=False)
            self.assertLess(sa.time.monotonic() - start, 2)
        self.assertNotIn("10.9.9.9", got)

    def test_a_quick_hostname_lookup_adds_its_addresses(self):
        answer = [(sa.socket.AF_INET, 0, 0, "", ("10.9.9.9", 0))]
        with mock.patch.object(sa.socket, "getaddrinfo", return_value=answer):
            self.assertIn("10.9.9.9", sa.local_ips(probe_ipv6=False))

    def test_listener_family_limits_what_is_exposed(self):
        # An IPv4 socket listens on IPv4 only, so a public IPv6 address is not exposed.
        r = sa.reachability(cfg(nets=["0.0.0.0/0", "::/0"]), ["192.168.0.5", "2a01:4f8::1"],
                            ANY4)
        self.assertEqual(r["internet"], "port_forward_only")
        # A specific bound address serves only that address, not the other public one.
        r = sa.reachability(cfg(nets=["0.0.0.0/0"]), ["192.168.0.5", "203.0.113.9"],
                            lis("192.168.0.5"))
        self.assertEqual(r["internet"], "port_forward_only")
        # A dual-stack socket: the public IPv4 and IPv6 addresses both count.
        r = sa.reachability(cfg(nets=["0.0.0.0/0"]), ["203.0.113.9"], DUAL)
        self.assertEqual(r["internet"], "exposed")

    def test_public_address_needs_a_public_allowed_network_of_its_version(self):
        r = sa.reachability(cfg(nets=["private", "0.0.0.0/0"]),
                            ["192.168.0.5", "2a01:4f8::1", "fd00::5"], DUAL)
        self.assertEqual(r["internet"], "port_forward_only")

    def test_ipv4_listener_ignores_ipv6_allow_list(self):
        r = sa.reachability(cfg(nets=["0.0.0.0/0", "::/0"]), ["192.168.0.5"], ANY4)
        self.assertEqual(r["internet"], "port_forward_only")

    def test_lan_candidates_follow_the_listener_family(self):
        r = sa.reachability(cfg(), ["fd00::5"], ANY4)  # no IPv4 address at all
        self.assertEqual(r["lan"], {"reachable": True, "url": None})
        r = sa.reachability(cfg(nets=["fc00::/7"]), ["192.168.0.5", "fd00::5"], ANY4)
        self.assertEqual(r["lan"], {"reachable": False, "url": None})
        r = sa.reachability(cfg(), ["fd00::5"], DUAL)
        self.assertEqual(r["lan"]["url"], "https://[fd00::5]:8443")

    def test_local_ips_can_skip_the_ipv6_probe(self):
        class FakeSock:
            def __init__(self, family=None, *a, **k):
                self.family = family

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def connect(self, addr):
                pass

            def getsockname(self):
                return ("192.168.0.5", 1) if self.family == sa.socket.AF_INET \
                    else ("2a01:4f8::1", 1, 0, 0)

        with mock.patch.object(sa.socket, "socket", FakeSock), \
                mock.patch.object(sa.socket, "getaddrinfo", side_effect=OSError):
            self.assertEqual(sa.local_ips(probe_ipv6=False), ["192.168.0.5"])

    def test_certificate_addresses_leave_out_the_probe(self):
        with mock.patch.object(sa, "local_ips", return_value=["192.168.0.5"]) as fake:
            names, addresses = sa._certificate_inputs(cfg(), "host")
        fake.assert_called_once_with(probe_ipv6=False)
        self.assertIn("192.168.0.5", addresses)
        self.assertNotIn("2a01:4f8::1", addresses)

    def test_system_info_carries_reach(self):
        # the interface list is given, so the result doesn't depend on the machine running the test
        addresses = ["192.168.0.195", "10.1.0.212"]
        body = sa.system_info(cfg(), ips=["192.168.0.195"], hostname="h", addresses=addresses)
        self.assertEqual(body["reach"], sa.reachability(cfg(), addresses, None, ["192.168.0.195"]))
        self.assertEqual(body["reach"]["lan"]["url"], "https://192.168.0.195:8443")


if __name__ == "__main__":
    unittest.main()


class InterfaceAddressTests(unittest.TestCase):
    def test_parse_ifconfig_macos(self):
        self.assertEqual(sa.parse_ifconfig(fx("ifconfig_macos.txt")), [
            "127.0.0.1", "::1", "fe80::1", "fe80::1c2a:3b4c:5d6e:7f80", "192.168.0.195",
            "2001:db8:1::5", "2001:db8:1::a1b2", "10.0.0.5", "100.72.1.9", "fd7a:115c:a1e0::1"])

    def test_parse_ifconfig_linux_both_formats(self):
        self.assertEqual(sa.parse_ifconfig(fx("ifconfig_linux.txt")), [
            "203.0.113.7", "fe80::216:3eff:fe00:1", "10.0.0.5", "2001:db8:3::9",
            "127.0.0.1", "::1"])

    def test_parse_ip_addr(self):
        self.assertEqual(sa.parse_ip_addr(fx("ip_addr_linux.txt")), [
            "127.0.0.1", "::1", "203.0.113.7", "2001:db8:2::7", "fe80::216:3eff:fe00:1",
            "10.0.0.5", "172.17.0.1"])

    def test_parse_if_inet6_skips_malformed_lines(self):
        self.assertEqual(sa.parse_if_inet6(fx("if_inet6.txt")),
                         ["::1", "2001:db8:2::7", "fe80::216:3eff:fe00:1"])

    def fake(self, outputs, tools=("ifconfig", "ip")):
        calls = []

        def run(argv, timeout=None):
            calls.append(argv)
            out = outputs.get(argv[0])
            if isinstance(out, Exception):
                raise out
            return (0, out, "") if out is not None else (1, "", "error")

        def which(name):
            return "/sbin/" + name if name in tools else None
        return run, which, calls

    def test_macos_uses_ifconfig_and_drops_loopback(self):
        run, which, calls = self.fake({"/sbin/ifconfig": fx("ifconfig_macos.txt")})
        got = sa.interface_addresses(run=run, which=which, system="darwin")
        self.assertEqual(calls, [["/sbin/ifconfig", "-a"]])
        # fe80::1 on lo0 is link-local, not loopback; link-local addresses never make a URL
        self.assertEqual(got, ["fe80::1", "fe80::1c2a:3b4c:5d6e:7f80", "192.168.0.195",
                               "2001:db8:1::5",
                               "2001:db8:1::a1b2", "10.0.0.5", "100.72.1.9",
                               "fd7a:115c:a1e0::1"])

    def test_unrecognised_output_is_unreadable_not_empty(self):
        # A tool that exits 0 but prints a format the parser doesn't know must not count as a
        # complete list with no addresses: that would hide exposure behind "port forward only".
        run, which, _ = self.fake({"/sbin/ifconfig": "something else entirely\n"})
        self.assertIsNone(sa.interface_addresses(run=run, which=which, system="darwin"))
        run, which, _ = self.fake({"/sbin/ip": "busybox says hi\n", "/sbin/ifconfig": "nope\n"})
        self.assertIsNone(sa.interface_addresses(run=run, which=which, system="linux",
                                                 if_inet6="/nonexistent"))

    def test_only_loopback_is_unreadable(self):
        lo_only = "lo0: flags=8049<UP,LOOPBACK>\n\tinet 127.0.0.1 netmask 0xff000000\n"
        run, which, _ = self.fake({"/sbin/ifconfig": lo_only})
        self.assertIsNone(sa.interface_addresses(run=run, which=which, system="darwin"))

    def test_linux_prefers_ip(self):
        run, which, calls = self.fake({"/sbin/ip": fx("ip_addr_linux.txt")})
        got = sa.interface_addresses(run=run, which=which, system="linux", if_inet6="/nonexistent")
        self.assertEqual(calls, [["/sbin/ip", "-o", "addr", "show"]])
        self.assertEqual(got, ["203.0.113.7", "2001:db8:2::7", "fe80::216:3eff:fe00:1",
                               "10.0.0.5", "172.17.0.1"])

    def test_linux_falls_back_to_proc_and_ifconfig(self):
        run, which, _ = self.fake({"/sbin/ifconfig": fx("ifconfig_linux.txt")}, tools=("ifconfig",))
        got = sa.interface_addresses(run=run, which=which, system="linux",
                                     if_inet6=str(FIX / "if_inet6.txt"))
        self.assertEqual(got, ["2001:db8:2::7", "fe80::216:3eff:fe00:1", "203.0.113.7",
                               "10.0.0.5", "2001:db8:3::9"])

    def test_nothing_readable_is_none(self):
        run, which, _ = self.fake({}, tools=())
        self.assertIsNone(sa.interface_addresses(run=run, which=which, system="darwin"))
        self.assertIsNone(sa.interface_addresses(run=run, which=which, system="linux",
                                                 if_inet6=str(FIX / "if_inet6.txt")))
        run, which, _ = self.fake({"/sbin/ifconfig": OSError("boom")})
        self.assertIsNone(sa.interface_addresses(run=run, which=which, system="darwin"))
        run, which, _ = self.fake({"/sbin/ifconfig": subprocess.TimeoutExpired("x", 5)})
        self.assertIsNone(sa.interface_addresses(run=run, which=which, system="darwin"))


class ReachabilityAddressSetTests(unittest.TestCase):
    def test_multi_nic_wildcard_finds_the_allowed_interface(self):
        r = sa.reachability(cfg(), ["203.0.113.7", "10.0.0.5"], ANY4)
        self.assertEqual(r["lan"], {"reachable": True, "url": "https://10.0.0.5:8443"})
        r = sa.reachability(cfg(nets=["0.0.0.0/0"]), ["192.168.0.5", "203.0.113.9"], ANY4)
        self.assertEqual(r["internet"], "exposed")

    def test_url_prefers_the_displayed_address(self):
        r = sa.reachability(cfg(), ["172.17.0.1", "192.168.0.5"], ANY4, ips=["192.168.0.5"])
        self.assertEqual(r["lan"]["url"], "https://192.168.0.5:8443")

    def test_cgnat_served_address_admitted_by_allow_list_is_exposed(self):
        r = sa.reachability(cfg(nets=["private", "100.64.0.0/10"]), ["100.72.1.9"], ANY4)
        self.assertEqual(r["internet"], "exposed")

    def test_no_address_of_a_served_family_gets_benefit_of_the_doubt(self):
        r = sa.reachability(cfg(), ["2001:db8:1::5"], ANY4)
        self.assertEqual(r["lan"], {"reachable": True, "url": None})

    def test_unknown_address_set_gives_benefit_of_the_doubt(self):
        r = sa.reachability(cfg(), None, ANY4, ips=["192.168.0.5"])
        self.assertEqual(r, {"lan": {"reachable": True, "url": "https://192.168.0.5:8443"},
                             "internet": "blocked"})
        r = sa.reachability(cfg(nets=["10.0.0.0/8", "100.64.0.0/10"]), None, ANY4,
                            ips=["192.168.0.5"])
        self.assertEqual(r, {"lan": {"reachable": True, "url": None}, "internet": "exposed"})
        self.assertEqual(sa.reachability(cfg(nets=["0.0.0.0/0"]), None, lis("127.0.0.1"),
                                         ips=["192.168.0.5"]), NO_LAN)
        self.assertEqual(sa.reachability(cfg(nets=["127.0.0.0/8"]), None, ANY4), NO_LAN)

    def test_system_info_uses_the_address_set_only_for_reach(self):
        body = sa.system_info(cfg(nets=["0.0.0.0/0"]), ips=["192.168.0.5"], hostname="h",
                              listener=ANY4, addresses=["192.168.0.5", "203.0.113.7"])
        self.assertEqual(body["ips"], ["192.168.0.5"])
        self.assertEqual(body["reach"]["internet"], "exposed")
        self.assertEqual(body["reach"]["lan"]["url"], "https://192.168.0.5:8443")
