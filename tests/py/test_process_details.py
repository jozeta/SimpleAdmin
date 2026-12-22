"""Ports and connections, and one process's details (src/py/54-processes.py): the Linux /proc
parsing against fixture text and a fake /proc tree, the macOS lsof parsing against fixture text,
and both against this machine's real processes."""
import sys
import unittest

if sys.platform == "win32":
    raise unittest.SkipTest("the macOS/Linux server needs pwd and grp, which Windows lacks")

import os
import pwd
import socket
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import load_built_python

sa = load_built_python()
FIX = Path(__file__).parent / "fixtures"
ME = pwd.getpwuid(os.geteuid()).pw_name


def fixture(name):
    return (FIX / name).read_text()


class ProcNetTests(unittest.TestCase):
    def test_tcp_ipv4(self):
        rows = sa.parse_proc_net(fixture("proc_net_tcp.txt"), "tcp", 4, little=True)
        self.assertEqual(rows[0], {"proto": "tcp", "family": 4, "local": "0.0.0.0",
                                   "local_port": 22, "remote": None, "remote_port": None,
                                   "state": "listen", "uid": 0, "inode": 12345})
        self.assertEqual(rows[1], {"proto": "tcp", "family": 4, "local": "127.0.0.1",
                                   "local_port": 8443, "remote": "127.0.0.1",
                                   "remote_port": 50000, "state": "established", "uid": 1000,
                                   "inode": 23456})
        self.assertEqual(rows[2]["state"], "time_wait")
        self.assertEqual(rows[2]["inode"], 0)

    def test_tcp_ipv6_words_are_each_little_endian(self):
        rows = sa.parse_proc_net(fixture("proc_net_tcp6.txt"), "tcp", 6, little=True)
        self.assertEqual([(r["local"], r["local_port"]) for r in rows],
                         [("::", 80), ("::1", 631), ("::ffff:127.0.0.1", 8443)])
        self.assertEqual((rows[2]["remote"], rows[2]["remote_port"]), ("::ffff:10.0.0.10", 54321))
        self.assertTrue(all(r["family"] == 6 for r in rows))

    def test_udp_bound_is_listening_and_an_unbound_socket_is_left_out(self):
        rows = sa.parse_proc_net(fixture("proc_net_udp.txt"), "udp", 4, little=True)
        self.assertEqual(len(rows), 2)  # port 0: not bound to anything
        self.assertEqual((rows[0]["local_port"], rows[0]["state"], rows[0]["remote"]),
                         (68, "listen", None))
        self.assertEqual((rows[1]["local"], rows[1]["local_port"], rows[1]["remote"],
                          rows[1]["remote_port"], rows[1]["state"]),
                         ("10.0.0.10", 58097, "8.8.8.8", 53, "established"))

    def test_bad_lines_are_skipped(self):
        text = "header\n  0: zz:0016 00000000:0000 0A\n  1: 00000000:0016\n\n"
        self.assertEqual(sa.parse_proc_net(text, "tcp", 4, little=True), [])

    def test_socket_inode_of_an_fd_link(self):
        self.assertEqual(sa.socket_inode("socket:[23456]"), 23456)
        for other in ("pipe:[1]", "/dev/null", "socket:[x]", "anon_inode:[eventfd]"):
            self.assertIsNone(sa.socket_inode(other))


class LsofTests(unittest.TestCase):
    def test_ports(self):
        rows = sa.parse_lsof_ports(fixture("lsof_ports.txt"))
        self.assertEqual(rows[0], {"proto": "tcp", "family": 4, "local": "0.0.0.0",
                                   "local_port": 22, "remote": None, "remote_port": None,
                                   "state": "listen", "pid": 812, "name": "sshd",
                                   "user": "root"})
        self.assertEqual((rows[1]["family"], rows[1]["local"]), (6, "::"))
        self.assertEqual(rows[2], {"proto": "tcp", "family": 4, "local": "10.0.0.5",
                                   "local_port": 8443, "remote": "10.0.0.9",
                                   "remote_port": 54321, "state": "established", "pid": 1301,
                                   "name": "Simple Admin", "user": "zeta"})
        self.assertEqual((rows[3]["local"], rows[3]["local_port"]), ("::1", 631))
        # "*:*" (UDP bound to nothing) is left out; "*:5353" is a bound, listening socket
        self.assertEqual((rows[4]["proto"], rows[4]["local_port"], rows[4]["state"]),
                         ("udp", 5353, "listen"))
        self.assertEqual((rows[5]["local"], rows[5]["remote"], rows[5]["remote_port"],
                          rows[5]["state"]), ("fe80:18::1", "fe80:18::2", 1025, "fin_wait2"))
        self.assertEqual(len(rows), 6)

    def test_files(self):
        cwd, files = sa.parse_lsof_files(fixture("lsof_files.txt"))
        self.assertEqual(cwd, "/home/zeta/work")
        self.assertEqual(files, [{"fd": 0, "path": "/dev/null"},
                                 {"fd": 1, "path": "/tmp/out file.log"},
                                 {"fd": 3, "path": "->0x177dc010e874c0"},
                                 {"fd": 4, "path": "127.0.0.1:8443"}])
        self.assertEqual(sa.parse_lsof_files(""), (None, []))

    def test_lstart_to_seconds(self):
        want = time.mktime((2026, 11, 6, 8, 15, 49, 0, 0, -1))
        self.assertEqual(sa.macos_started("Fri Nov  6 08:15:49 2026"), int(want))
        self.assertIsNone(sa.macos_started("garbage"))


def stat_line(pid, name, ppid, start):
    f = ["S", str(ppid)] + ["0"] * 17 + [str(start), "1000", "50"]
    return f"{pid} ({name}) {' '.join(f)} 0 0 0\n"


class FakeProc(unittest.TestCase):
    """A /proc tree in a temporary folder."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.proc = os.path.join(tmp.name, "proc")
        os.makedirs(os.path.join(self.proc, "net"))
        self.write("stat", "cpu  1 2 3\nbtime 1766300000\n")
        for name in ("tcp", "tcp6", "udp"):
            self.write("net/" + name, fixture(f"proc_net_{name}.txt"))
        self.write("net/udp6", fixture("proc_net_udp.txt").splitlines()[0] + "\n")
        uid = os.getuid()
        self.add(1, "init", 0, 5, uid, "/sbin/init", {})
        self.add(100, "app", 1, 1234, uid, "/usr/bin/app\x00--serve\x00",
                 {"0": "/dev/null", "3": "socket:[23456]", "4": "/var/log/app.log"},
                 cwd="/srv/app", threads=4)
        self.add(101, "worker", 100, 1300, uid, "worker\x00", {"0": "socket:[12345]"})
        os.symlink("100", os.path.join(self.proc, "self"))
        patcher = mock.patch.object(sa, "PROC", self.proc)
        patcher.start()
        self.addCleanup(patcher.stop)

    def write(self, rel, text):
        with open(os.path.join(self.proc, rel), "w") as f:
            f.write(text)

    def add(self, pid, name, ppid, start, uid, cmdline, fds, cwd=None, threads=1):
        os.makedirs(os.path.join(self.proc, str(pid), "fd"))
        self.write(f"{pid}/stat", stat_line(pid, name, ppid, start))
        self.write(f"{pid}/status", f"Name:\t{name}\nTgid:\t{pid}\nPid:\t{pid}\n"
                                    f"Uid:\t{uid}\t{uid}\t{uid}\t{uid}\nThreads:\t{threads}\n")
        self.write(f"{pid}/cmdline", cmdline)
        for fd, target in fds.items():
            os.symlink(target, os.path.join(self.proc, str(pid), "fd", fd))
        if cwd:
            os.symlink(cwd, os.path.join(self.proc, str(pid), "cwd"))

    def test_socket_owners(self):
        self.assertEqual(sa.linux_socket_owners(), {23456: 100, 12345: 101})

    def test_ports(self):
        procs = sa.Processes(elevated=lambda: False)
        body = procs._linux_ports()
        self.assertFalse(body["complete"])
        by_port = {(r["family"], r["local_port"]): r for r in body["ports"]}
        listen = by_port[(4, 22)]
        self.assertEqual((listen["pid"], listen["name"], listen["user"]), (101, "worker", "root"))
        est = by_port[(4, 8443)]
        self.assertEqual((est["pid"], est["name"]), (100, "app"))
        self.assertIsNone(by_port[(6, 80)]["pid"])  # another user's: no owner
        self.assertNotIn("inode", listen)
        self.assertNotIn("uid", listen)
        self.assertTrue(sa.Processes(elevated=lambda: True)._linux_ports()["complete"])

    def test_info(self):
        procs = sa.Processes(elevated=lambda: False)
        hz = os.sysconf("SC_CLK_TCK")
        info = procs._linux_info(100)
        cwd_here = info.pop("cwd_here")
        self.assertEqual(info, {
            "pid": 100, "ppid": 1, "parent": {"pid": 1, "name": "init"},
            "children": [{"pid": 101, "name": "worker"}], "command": "/usr/bin/app --serve",
            "cwd": "/srv/app", "started": 1766300000 + 1234 // hz, "user": ME, "threads": 4,
            "files": [{"fd": 0, "path": "/dev/null"}, {"fd": 3, "path": "socket:[23456]"},
                      {"fd": 4, "path": "/var/log/app.log"}],
            "files_total": 3, "files_note": None})
        self.assertIsNone(cwd_here)  # the fake tree has no root link: can't tell, so no Go to

    def test_info_without_access_to_the_open_files(self):
        fd = os.path.join(self.proc, "101", "fd")
        os.chmod(fd, 0)
        self.addCleanup(os.chmod, fd, 0o755)
        if os.access(fd, os.R_OK):
            self.skipTest("root reads anything")
        info = sa.Processes(elevated=lambda: False)._linux_info(101)
        self.assertEqual((info["files"], info["files_total"], info["cwd"]), ([], None, None))
        self.assertEqual(info["files_note"], "Run as root to see this program's open files.")
        self.assertEqual(info["children"], [])
        self.assertEqual(info["parent"], {"pid": 100, "name": "app"})

    def test_a_descriptor_closed_while_read_isnt_counted(self):
        # listing /proc/<pid>/fd of this very process shows the descriptor the listing used,
        # which is closed when its link is read: a plain file stands in for it here
        self.write("100/fd/7", "")
        info = sa.Processes(elevated=lambda: False)._linux_info(100)
        self.assertEqual([f["fd"] for f in info["files"]], [0, 3, 4])
        self.assertEqual(info["files_total"], 3)

    def test_a_huge_command_line_is_cut_with_a_marker(self):
        # a local user's argv can be megabytes: the listing reads a few KB of it, the details more
        self.add(200, "big", 1, 1400, os.getuid(), "/bin/big\x00" + "\x01" * 300_000 + "\x00", {})
        with mock.patch.object(sa.Processes, "_user", lambda self, uid: ME):
            rows, _ = sa.Processes(elevated=lambda: False)._linux_read()
        cmd = rows[200]["command"]
        self.assertTrue(cmd.startswith("/bin/big \x01"))
        self.assertTrue(cmd.endswith(" …"), cmd[-10:])
        self.assertLessEqual(len(cmd.encode()), sa.LIST_COMMAND_MAX + 8)
        self.assertEqual(rows[100]["command"], "/usr/bin/app --serve")  # short ones: whole
        info = sa.Processes(elevated=lambda: False)._linux_info(200)["command"]
        self.assertTrue(info.endswith(" …"))
        self.assertGreater(len(info), sa.LIST_COMMAND_MAX)
        self.assertLessEqual(len(info.encode()), sa.INFO_COMMAND_MAX + 8)

    def test_a_command_line_of_exactly_the_cap_is_whole(self):
        path = os.path.join(self.proc, "cmd")
        self.write("cmd", "a" * 10 + "\x00")
        self.assertEqual(sa.read_cmdline(path, 11), "a" * 10)
        self.assertEqual(sa.read_cmdline(path, 5), "aaaaa …")

    def test_macos_ps_lines_are_cut_while_read(self):
        # ps -axww writes whole command lines: each one is read up to a cap, the rest dropped
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        script = os.path.join(tmp.name, "ps")
        with open(script, "w") as f:
            f.write("#!/bin/sh\nprintf '    7 /bin/big '\n"
                    "head -c 200000 /dev/zero | tr '\\0' x\necho\necho '    8 /bin/small -y'\n")
        os.chmod(script, 0o755)
        with mock.patch.object(sa, "PS", script):
            text = sa.Processes(elevated=lambda: False)._ps("pid", "args", line_max=1000)
        lines = text.split("\n")
        self.assertTrue(lines[0].startswith("    7 /bin/big xxx"))
        self.assertTrue(lines[0].endswith(" …"))
        self.assertLessEqual(len(lines[0].encode()), 1008)
        self.assertEqual(lines[1], "    8 /bin/small -y")
        self.assertEqual(sa.parse_macos_ps("", text, {}.get), [])  # still parses

    def test_open_files_are_capped(self):
        fd = os.path.join(self.proc, "100", "fd")
        for n in range(10, 10 + sa.MAX_OPEN_FILES + 5):
            os.symlink(f"/tmp/f{n}", os.path.join(fd, str(n)))
        info = sa.Processes(elevated=lambda: False)._linux_info(100)
        self.assertEqual(len(info["files"]), sa.MAX_OPEN_FILES)
        self.assertEqual(info["files_total"], sa.MAX_OPEN_FILES + 8)
        self.assertEqual(info["files"][0]["fd"], 0)  # in descriptor order


class Live(unittest.TestCase):
    """Against this machine's real processes."""

    def setUp(self):
        self.procs = sa.Processes(elevated=lambda: os.geteuid() == 0)

    def start_of(self, pid):
        return next(r["start"] for r in self.procs.listing()["processes"] if r["pid"] == pid)

    def test_ports_show_a_socket_this_test_listens_on(self):
        sock = socket.socket()
        self.addCleanup(sock.close)
        sock.bind(("127.0.0.1", 0))
        sock.listen(1)
        port = sock.getsockname()[1]
        body = self.procs.ports()
        self.assertIsInstance(body["complete"], bool)
        rows = [r for r in body["ports"] if r["local_port"] == port and r["proto"] == "tcp"]
        self.assertEqual(len(rows), 1, rows)
        self.assertEqual((rows[0]["state"], rows[0]["pid"], rows[0]["user"], rows[0]["local"]),
                         ("listen", os.getpid(), ME, "127.0.0.1"))

    def test_info_of_this_test(self):
        child = subprocess.Popen(["sleep", "30"])
        self.addCleanup(lambda: (child.kill(), child.wait()))
        handle = tempfile.NamedTemporaryFile()
        self.addCleanup(handle.close)
        time.sleep(0.2)
        info = self.procs.info(str(os.getpid()), self.start_of(os.getpid()))
        self.assertEqual(info["pid"], os.getpid())
        self.assertEqual(info["ppid"], os.getppid())
        self.assertEqual(info["user"], ME)
        self.assertEqual(os.path.realpath(info["cwd"]), os.path.realpath(os.getcwd()))
        self.assertIn({"pid": child.pid, "name": "sleep"}, info["children"])
        self.assertIn(os.path.realpath(handle.name),
                      [os.path.realpath(f["path"]) for f in info["files"]])
        self.assertEqual(info["files_total"], len(info["files"]))
        self.assertIsNone(info["files_note"])
        self.assertGreaterEqual(info["threads"], 1)
        self.assertLess(abs(info["started"] - time.time()), 24 * 3600 * 30)
        self.assertIn("unittest", info["command"])
        # its own ps and lsof runs are not listed as children
        self.assertFalse([c for c in info["children"] if c["name"] in ("ps", "lsof")])

    def test_info_refusals(self):
        def refused(code, *args):
            with self.assertRaises(sa.ProcessError) as cm:
                self.procs.info(*args)
            self.assertEqual(cm.exception.code, code)
        refused("bad_request", "x", "1")
        refused("bad_request", "-1", "1")
        refused("bad_request", "5", None)
        refused("not_found", "999999", "1")
        refused("changed", str(os.getpid()), "not the start")

    @unittest.skipIf(os.geteuid() == 0, "root sees every process's files")
    def test_another_users_process_says_why_there_are_no_files(self):
        pid = 1
        info = self.procs.info(str(pid), self.start_of(pid))
        self.assertEqual(info["files"], [])
        self.assertIsNone(info["files_total"])
        self.assertIsNone(info["cwd"])
        self.assertEqual(info["files_note"], "Run as root to see this program's open files.")


if __name__ == "__main__":
    unittest.main()
