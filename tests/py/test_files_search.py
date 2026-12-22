"""File search (src/py/52-files.py, FileArea.search): names and contents below a folder, never
through a link, never out of the root, with result, depth and time limits."""
import os
import threading
import unittest
from unittest import mock

from tests.py.test_files import Tree, sa


class SearchTests(Tree):
    def paths(self, body):
        return [r["path"] for r in body["results"]]

    def test_name_match_is_a_case_insensitive_substring(self):
        self.write("docs/Report-A.TXT", "x")
        body = self.area.search("", "report", False)
        self.assertEqual(self.paths(body), ["docs/Report-A.TXT"])
        self.assertEqual(body["truncated"], False)
        self.assertIsNone(body["reason"])
        self.assertEqual(body["skipped"], 0)
        hit = body["results"][0]
        self.assertEqual(hit["kind"], "file")
        self.assertEqual(hit["size"], 1)
        self.assertIsInstance(hit["mtime"], float)
        self.assertIsNone(hit["line"])
        self.assertIsNone(hit["snippet"])

    def test_wildcards(self):
        self.write("docs/one.log", "")
        self.write("docs/two.log.gz", "")
        self.assertEqual(self.paths(self.area.search("", "*.log", False)), ["docs/one.log"])
        self.assertEqual(self.paths(self.area.search("", "?.txt", False)), ["docs/a.txt"])
        # other pattern characters are plain text
        self.write("docs/[x].txt", "")
        self.assertEqual(self.paths(self.area.search("", "[x]*", False)), ["docs/[x].txt"])

    def test_wildcards_take_linear_time(self):
        import time
        match = sa._name_matcher("*a*a*a*a*a*a*a*a*a*a*b")
        started = time.monotonic()
        self.assertFalse(match("a" * 250))
        self.assertFalse(sa.glob_match("*a*a*a*a*a*a*a*a*a*a*b", "a" * 5000))
        self.assertLess(time.monotonic() - started, 1.0)
        self.assertTrue(sa.glob_match("**a***b?", "xxaYYbz"))
        self.assertTrue(sa.glob_match("*", ""))
        self.assertFalse(sa.glob_match("a?", "a"))
        self.assertTrue(sa.glob_match("a*", "a"))

    def test_folders_match_too_and_the_search_starts_below_path(self):
        body = self.area.search("docs", "deep", False)
        self.assertEqual(self.paths(body), ["docs/deep"])
        self.assertEqual(body["results"][0]["kind"], "dir")
        self.assertEqual(self.paths(self.area.search("docs", "docs", False)), [])

    def test_never_follows_a_link(self):
        # out-link leads outside, docs-link back into docs: neither is walked
        body = self.area.search("", "a.txt", False)
        self.assertEqual(self.paths(body), ["docs/a.txt"])
        self.assertEqual(self.paths(self.area.search("", "secret", True)), [])
        # a link's own name is found, as a link
        hit = self.area.search("", "out-link", False)["results"]
        self.assertEqual([(r["path"], r["kind"]) for r in hit], [("out-link", "link")])

    def test_the_start_must_be_inside_and_a_folder(self):
        self.refused(self.area.search, "out-link", "x", False)
        self.refused(self.area.search, "..", "x", False)
        self.refused(self.area.search, "docs/a.txt", "x", False, codes=("not_a_folder",))

    def test_bad_queries(self):
        for q in ("", "   ", "a\x00b", "a\nb", "x" * 201, 5):
            self.refused(self.area.search, "", q, False, codes=("bad_request",))

    def test_content_match_gives_the_first_matching_line(self):
        self.write("docs/conf.ini", "first\nname = Value here\nvalue again\n")
        body = self.area.search("", "VALUE", True)
        hit = [r for r in body["results"] if r["path"] == "docs/conf.ini"]
        self.assertEqual(len(hit), 1)
        self.assertEqual(hit[0]["line"], 2)
        self.assertEqual(hit[0]["snippet"], "name = Value here")

    def test_content_search_skips_binary_and_big_files(self):
        self.write("bin.dat", b"needle\x00rest")
        self.write("big.txt", b"x" * (sa.MAX_SEARCH_FILE_BYTES - 5) + b"needle\n")
        self.write("small.txt", "a needle\n")
        with mock.patch.object(sa, "MAX_SEARCH_FILE_BYTES", sa.MAX_SEARCH_FILE_BYTES - 10):
            body = self.area.search("", "needle", True)
        self.assertEqual(self.paths(body), ["small.txt"])

    def test_a_long_line_gives_a_short_snippet_around_the_match(self):
        self.write("long.txt", "a" * 500 + "needle" + "b" * 500)
        hit = self.area.search("", "needle", True)["results"][0]
        self.assertLessEqual(len(hit["snippet"]), 200)
        self.assertIn("needle", hit["snippet"])

    def test_content_never_reads_a_fifo(self):
        os.mkfifo(os.path.join(self.root, "pipe-needle"))
        body = self.area.search("", "needle", True)  # would hang if the FIFO were opened
        self.assertEqual([(r["path"], r["kind"], r["line"]) for r in body["results"]],
                         [("pipe-needle", "other", None)])

    def test_stops_at_the_result_limit(self):
        for i in range(7):
            self.write(f"hit{i}.txt", "")
        with mock.patch.object(sa, "MAX_SEARCH_RESULTS", 5):
            body = self.area.search("", "hit", False)
        self.assertEqual(len(body["results"]), 5)
        self.assertEqual((body["truncated"], body["reason"]), (True, "limit"))

    def test_stops_after_the_time_limit(self):
        with mock.patch.object(sa, "SEARCH_SECONDS", -1):
            body = self.area.search("", "a", False)
        self.assertEqual((body["truncated"], body["reason"]), (True, "time"))

    def test_depth_limit(self):
        deep = os.path.join(self.root, *(["d"] * 5))
        os.makedirs(deep)
        self.write("d/d/d/d/d/found.txt", "")
        with mock.patch.object(sa, "MAX_SEARCH_DEPTH", 3):
            self.assertEqual(self.paths(self.area.search("", "found", False)), [])
        self.assertEqual(self.paths(self.area.search("", "found", False)),
                         ["d/d/d/d/d/found.txt"])

    def other_disk(self, name="deep"):
        """Mocks: the folder name looks like a disk mounted there (another st_dev)."""
        real_fstat, real_stat = os.fstat, os.stat
        other = os.stat(self.root).st_dev + 12345

        def moved(st):
            return os.stat_result((st.st_mode, st.st_ino, other) + tuple(st)[3:])

        def fstat(fd):
            st = real_fstat(fd)
            return moved(st) if (sa.fd_path(fd) or "").endswith(os.sep + name) else st

        def stat_(path, *a, **kw):
            st = real_stat(path, *a, **kw)
            return moved(st) if path == name and kw.get("dir_fd") is not None else st
        return other, mock.patch.object(sa.os, "fstat", side_effect=fstat), \
            mock.patch.object(sa.os, "stat", side_effect=stat_)

    def test_crosses_only_onto_known_local_disks(self):
        self.write("docs/deep/inner.txt", "inner needle")
        other, p1, p2 = self.other_disk()
        for kind in ("ext4", "xfs", "btrfs", "zfs", "apfs", "hfs", "f2fs"):
            with p1, p2, mock.patch.object(sa, "_mount_table", return_value={other: kind}):
                body = self.area.search("", "needle", True)  # contents read there too
            self.assertEqual(self.paths(body), ["docs/deep/inner.txt"], kind)
            self.assertEqual(body["skipped"], 0, kind)

    def test_never_onto_a_listed_disk_of_another_type(self):
        self.write("docs/deep/inner.txt", "")
        other, p1, p2 = self.other_disk()
        for kind in ("nfs", "cifs", "proc", "sysfs", "devfs", "smbfs", "overlay", "squashfs",
                     "tmpfs", "fuse.sshfs", "fuse", "macfuse", "osxfuse", "autofs", "vfat",
                     "exfat", "ntfs", "msdos", "unknownfs"):
            with p1, p2, mock.patch.object(sa, "_mount_table", return_value={other: kind}):
                body = self.area.search("", "inner", False)
            self.assertEqual((self.paths(body), body["skipped"]), ([], 1), kind)

    def test_an_unlisted_device_is_part_of_its_parent_disk(self):
        # a btrfs subvolume or ZFS snapshot folder: its own st_dev, no mount table entry
        self.write("docs/deep/inner.txt", "inner needle")
        other, p1, p2 = self.other_disk()
        linux = mock.patch.object(sa, "_unlisted_is_parent", return_value=True)
        with p1, p2, linux, mock.patch.object(sa, "_mount_table", return_value={}):
            body = self.area.search("", "needle", True)
        self.assertEqual((self.paths(body), body["skipped"]), (["docs/deep/inner.txt"], 0))
        # ... with the parent's rule for contents: none where the parent's aren't read
        with p1, p2, linux, mock.patch.object(sa, "_mount_table", return_value={}), \
                mock.patch.object(sa, "_fs_type", return_value="proc"):
            body = self.area.search("", "needle", True)
        self.assertEqual(self.paths(body), [])

    def test_on_macos_an_unlisted_device_is_never_entered(self):
        # macOS lists only local mounts: an SMB share, autofs or a FAT stick is "unlisted"
        self.write("docs/deep/inner.txt", "inner")
        other, p1, p2 = self.other_disk()
        with p1, p2, mock.patch.object(sa, "_unlisted_is_parent", return_value=False), \
                mock.patch.object(sa, "_mount_table", return_value={}):
            body = self.area.search("", "inner", False)
        self.assertEqual((self.paths(body), body["skipped"]), ([], 1))
        with mock.patch.object(sa.sys, "platform", "darwin"):
            self.assertFalse(sa._unlisted_is_parent())
        with mock.patch.object(sa.sys, "platform", "linux"):
            self.assertTrue(sa._unlisted_is_parent())

    def test_an_unreadable_mount_table_never_crosses(self):
        self.write("docs/deep/inner.txt", "")
        other, p1, p2 = self.other_disk()
        with p1, p2, mock.patch.object(sa, "_mount_table", return_value=None):
            body = self.area.search("", "inner", False)
        self.assertEqual((self.paths(body), body["skipped"]), ([], 1))

    def test_skips_container_and_snap_trees_by_the_path_entered(self):
        self.write("docs/deep/inner.txt", "")
        tree = os.path.join(os.path.realpath(self.root), "docs", "deep")
        # on the same disk
        with mock.patch.object(sa, "CONTAINER_TREES", (tree,)):
            body = self.area.search("", "inner", False)
        self.assertEqual((self.paths(body), body["skipped"]), ([], 1))
        # a local disk mounted elsewhere too (its last table line a bind in the tree): entered
        # where it really is, left out only at a path inside the tree
        other, p1, p2 = self.other_disk()
        with p1, p2, mock.patch.object(sa, "_mount_table", return_value={other: "btrfs"}), \
                mock.patch.object(sa, "CONTAINER_TREES", (tree + "-elsewhere",)):
            body = self.area.search("", "inner", False)
        self.assertEqual(self.paths(body), ["docs/deep/inner.txt"])
        # searching from inside such a tree on purpose still works there
        with mock.patch.object(sa, "CONTAINER_TREES", (tree,)):
            body = self.area.search("docs/deep", "inner", False)
        self.assertEqual(self.paths(body), ["docs/deep/inner.txt"])
        for top in ("/var/lib/docker", "/var/lib/containers", "/var/snap", "/snap"):
            self.assertIn(top, sa.CONTAINER_TREES)

    def test_mount_table_never_stats_a_non_local_mount_on_macos(self):
        listing = ("/dev/disk3s1 on / (apfs, local, read-only)\n"
                   "//guest@nas/share on /Volumes/share (smbfs, nodev, nosuid)\n"
                   "map auto_home on /System/Volumes/Data/home (autofs, automounted)\n"
                   "nas:/export on /Volumes/nfs (nfs)\n")
        stated = []
        real_stat = os.stat

        def stat_(path, *a, **kw):
            stated.append(path)
            return real_stat("/", *a, **kw)
        done = mock.Mock(stdout=listing, returncode=0)
        with mock.patch.object(sa.sys, "platform", "darwin"), \
                mock.patch("subprocess.run", return_value=done), \
                mock.patch.object(sa.os, "stat", side_effect=stat_):
            table = sa._mount_table()
        self.assertEqual(stated, ["/"])
        self.assertEqual(list(table.values()), ["apfs"])
        with mock.patch.object(sa.sys, "platform", "darwin"), \
                mock.patch("subprocess.run", side_effect=OSError(2, "gone")):
            self.assertIsNone(sa._mount_table())  # can't be read: None, never {}
        for broken in (mock.Mock(stdout="", returncode=0), mock.Mock(stdout=listing, returncode=1)):
            with mock.patch.object(sa.sys, "platform", "darwin"), \
                    mock.patch("subprocess.run", return_value=broken):
                self.assertIsNone(sa._mount_table())

    def test_linux_mount_table_reads_devices_and_mount_points(self):
        lines = ("36 25 0:22 / /sys rw - sysfs sysfs rw\n"
                 "40 1 0:45 / /home/my\\040disk rw - btrfs /dev/sda2 rw\n"
                 "41 1 0:45 /x /var/lib/docker/btrfs rw - btrfs /dev/sda2 rw\n")  # a bind
        with mock.patch.object(sa.sys, "platform", "linux"), \
                mock.patch("builtins.open", mock.mock_open(read_data=lines)):
            table = sa._mount_table()
        self.assertEqual(table[os.makedev(0, 22)], "sysfs")
        self.assertEqual(table[os.makedev(0, 45)], "btrfs")
        with mock.patch.object(sa.sys, "platform", "linux"), \
                mock.patch("builtins.open", side_effect=OSError(13, "denied")):
            self.assertIsNone(sa._mount_table())
        for empty in ("", "garbage without the separator\n"):  # readable, but nothing in it
            with mock.patch.object(sa.sys, "platform", "linux"), \
                    mock.patch("builtins.open", mock.mock_open(read_data=empty)):
                self.assertIsNone(sa._mount_table())

    def test_a_cancelled_search_stops(self):
        cancel = threading.Event()
        cancel.set()
        body = self.area.search("", "a", False, cancel)
        self.assertEqual((body["truncated"], body["reason"]), (True, "cancelled"))
        self.assertEqual(body["results"], [])

    def test_a_huge_folder_is_read_only_in_part(self):
        for i in range(5):
            self.write(f"many{i}.txt", "")
        with mock.patch.object(sa, "MAX_SEARCH_FOLDER_ENTRIES", 3):
            body = self.area.search("", "many", False)
        self.assertLessEqual(len(body["results"]), 3)
        self.assertEqual((body["truncated"], body["reason"]), (True, "limit"))

    def test_unreadable_folders_are_skipped(self):
        if os.geteuid() == 0:
            self.skipTest("root reads every folder")
        self.write("docs/deep/x.txt", "")
        os.chmod(os.path.join(self.root, "docs", "deep"), 0)
        self.addCleanup(os.chmod, os.path.join(self.root, "docs", "deep"), 0o755)
        body = self.area.search("", "x", False)
        self.assertNotIn("docs/deep/x.txt", self.paths(body))


class SearchSlotTests(unittest.TestCase):
    def test_one_search_per_session_and_a_global_cap(self):
        slots = sa.SearchSlots(limit=2)
        first = slots.start("s1")
        again = slots.start("s1")  # the same session again: the first one is told to stop
        self.assertTrue(first.is_set())
        self.assertFalse(again.is_set())
        self.assertIsNotNone(slots.start("s2"))
        self.assertIsNone(slots.start("s3"))  # two sessions already searching: busy
        slots.done("s1", first)  # the stopped one finishing doesn't free the new one's place
        self.assertIsNone(slots.start("s3"))
        slots.done("s1", again)
        self.assertIsNotNone(slots.start("s3"))

    def test_cancel_stops_only_the_named_search_of_that_session(self):
        slots = sa.SearchSlots()
        one = slots.start("s1", "id-1")
        slots.cancel("s2", "id-1")  # another session: nothing
        slots.cancel("s1", "id-old")  # an older search's id: nothing
        self.assertFalse(one.is_set())
        slots.cancel("s1", "id-1")
        self.assertTrue(one.is_set())
        slots.cancel("s9", "x")  # nothing running: fine


if __name__ == "__main__":
    unittest.main()
