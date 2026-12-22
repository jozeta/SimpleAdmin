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

    def test_skips_network_and_system_disks_and_says_how_many(self):
        self.write("docs/deep/inner.txt", "")
        other, p1, p2 = self.other_disk()
        for kind in ("nfs", "cifs", "proc", "sysfs", "devfs", "smbfs"):
            with p1, p2, mock.patch.object(sa, "_mount_types", return_value={other: kind}):
                body = self.area.search("", "inner", False)
            self.assertEqual(self.paths(body), [], kind)
            self.assertEqual(body["skipped"], 1, kind)

    def test_searches_other_local_disks_such_as_subvolumes(self):
        self.write("docs/deep/inner.txt", "")
        other, p1, p2 = self.other_disk()
        for types in ({other: "btrfs"}, {other: "apfs"}, {}):  # {}: a btrfs subvolume not mounted
            with p1, p2, mock.patch.object(sa, "_mount_types", return_value=types):
                body = self.area.search("", "inner", False)
            self.assertEqual(self.paths(body), ["docs/deep/inner.txt"], types)
            self.assertEqual(body["skipped"], 0)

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


if __name__ == "__main__":
    unittest.main()
