"""Files as a file manager (src/py/52-files.py): new file, move, copy and properties."""
import os
import stat
import unittest
from unittest import mock

from tests.py.test_files import Tree, sa  # the same module copy Tree's FileArea comes from


def read(path):
    with open(path, "rb") as f:
        return f.read()


class NewFileTests(Tree):
    def test_creates_an_empty_file(self):
        self.area.new_file("docs", "new.txt")
        path = os.path.join(self.root, "docs", "new.txt")
        self.assertEqual(read(path), b"")
        self.assertTrue(stat.S_ISREG(os.lstat(path).st_mode))

    def test_refuses_an_existing_name_of_any_kind(self):
        for name in ("a.txt", "deep"):
            err = self.refused(self.area.new_file, "docs", name, codes=("exists",))
            self.assertEqual(err.status, 409)
        self.assertEqual(read(os.path.join(self.root, "docs", "a.txt")), b"hello\n")

    def test_never_writes_through_a_link(self):
        os.symlink(os.path.join(self.outside, "made.txt"), os.path.join(self.root, "dangling"))
        self.refused(self.area.new_file, "", "dangling", codes=("exists",))
        self.assertFalse(os.path.exists(os.path.join(self.outside, "made.txt")))

    def test_bad_names_and_places(self):
        self.refused(self.area.new_file, "docs", "a/b", codes=("bad_name",))
        self.refused(self.area.new_file, "out-link", "x.txt")
        self.refused(self.area.new_file, "docs/a.txt", "x.txt", codes=("not_a_folder",))


class MoveTests(Tree):
    def test_moves_a_file_into_another_folder(self):
        self.area.move("docs/a.txt", "", None)
        self.assertFalse(os.path.exists(os.path.join(self.root, "docs", "a.txt")))
        self.assertEqual(read(os.path.join(self.root, "a.txt")), b"hello\n")

    def test_moves_under_a_new_name(self):
        self.area.move("b.bin", "docs/deep", "c.bin")
        self.assertEqual(read(os.path.join(self.root, "docs", "deep", "c.bin")), b"\x00\x01")

    def test_moves_a_folder_with_everything_in_it(self):
        os.makedirs(os.path.join(self.root, "dest"))
        self.area.move("docs", "dest", None)
        self.assertEqual(read(os.path.join(self.root, "dest", "docs", "a.txt")), b"hello\n")

    def test_never_replaces(self):
        self.write("a.txt", "other")
        self.refused(self.area.move, "docs/a.txt", "", None, codes=("exists",))
        self.assertEqual(read(os.path.join(self.root, "a.txt")), b"other")
        self.assertEqual(read(os.path.join(self.root, "docs", "a.txt")), b"hello\n")

    def test_a_folder_never_goes_into_itself(self):
        for to in ("docs", "docs/deep", "docs-link/deep"):
            err = self.refused(self.area.move, "docs", to, None, codes=("into_itself",))
            self.assertEqual(err.status, 400)
        self.assertTrue(os.path.isdir(os.path.join(self.root, "docs", "deep")))

    def test_same_place_same_name_does_nothing(self):
        self.area.move("docs/a.txt", "docs", None)
        self.assertEqual(read(os.path.join(self.root, "docs", "a.txt")), b"hello\n")

    def test_a_link_moves_as_a_link(self):
        os.makedirs(os.path.join(self.root, "dest"))
        self.area.move("out-link", "dest", None)
        moved = os.path.join(self.root, "dest", "out-link")
        self.assertTrue(os.path.islink(moved))
        self.assertTrue(os.path.isfile(os.path.join(self.outside, "secret.txt")))

    def test_nothing_leaves_the_root(self):
        self.refused(self.area.move, "docs/a.txt", "out-link", None)
        self.refused(self.area.move, "out-link/secret.txt", "", None)
        self.refused(self.area.move, "", "docs", None)
        self.assertTrue(os.path.isfile(os.path.join(self.root, "docs", "a.txt")))

    def test_another_disk_is_refused_clearly(self):
        with mock.patch.object(sa.os, "rename", side_effect=OSError(18, "Cross-device link")):
            err = self.refused(self.area.move, "docs/a.txt", "", None, codes=("other_disk",))
        self.assertEqual(err.status, 400)
        self.assertIn("copy", str(err).lower())


class CopyTests(Tree):
    def test_copies_a_file_and_keeps_its_permissions_without_special_bits(self):
        src = os.path.join(self.root, "docs", "a.txt")
        os.chmod(src, 0o4750)
        self.area.copy("docs/a.txt", "", None)
        dst = os.path.join(self.root, "a.txt")
        self.assertEqual(read(dst), b"hello\n")
        self.assertEqual(stat.S_IMODE(os.stat(dst).st_mode), 0o750)
        self.assertEqual(read(src), b"hello\n")

    def test_copies_under_a_new_name_in_the_same_folder(self):
        self.area.copy("docs/a.txt", "docs", "a copy.txt")
        self.assertEqual(read(os.path.join(self.root, "docs", "a copy.txt")), b"hello\n")

    def test_copies_a_folder_with_links_as_links(self):
        os.symlink(self.outside, os.path.join(self.root, "docs", "deep", "away"))
        self.write("docs/deep/x.txt", "x")
        os.makedirs(os.path.join(self.root, "dest"))
        self.area.copy("docs", "dest", None)
        base = os.path.join(self.root, "dest", "docs")
        self.assertEqual(read(os.path.join(base, "a.txt")), b"hello\n")
        self.assertEqual(read(os.path.join(base, "deep", "x.txt")), b"x")
        away = os.path.join(base, "deep", "away")
        self.assertTrue(os.path.islink(away))
        self.assertEqual(os.readlink(away), self.outside)
        self.assertEqual(sorted(os.listdir(self.outside)), ["secret.txt"])

    def test_skips_devices_and_fifos(self):
        os.mkfifo(os.path.join(self.root, "docs", "pipe"))
        os.makedirs(os.path.join(self.root, "dest"))
        self.area.copy("docs", "dest", None)
        self.assertFalse(os.path.lexists(os.path.join(self.root, "dest", "docs", "pipe")))
        self.refused(self.area.copy, "docs/pipe", "", None, codes=("not_a_file",))

    def test_never_replaces(self):
        self.write("a.txt", "other")
        self.refused(self.area.copy, "docs/a.txt", "", None, codes=("exists",))
        self.assertEqual(read(os.path.join(self.root, "a.txt")), b"other")

    def test_a_folder_never_goes_into_itself(self):
        self.refused(self.area.copy, "docs", "docs/deep", None, codes=("into_itself",))
        self.refused(self.area.copy, "docs", "docs", "again", codes=("into_itself",))

    def test_a_failed_copy_leaves_nothing_behind(self):
        os.makedirs(os.path.join(self.root, "dest"))
        real_write = sa._copy_file_at
        calls = []

        def boom(*args):
            calls.append(args)
            if len(calls) == 2:
                raise OSError(28, "No space left on device")
            return real_write(*args)
        self.write("docs/second.txt", "2")
        with mock.patch.object(sa, "_copy_file_at", side_effect=boom):
            with self.assertRaises(OSError):
                self.area.copy("docs", "dest", None)
        self.assertEqual(os.listdir(os.path.join(self.root, "dest")), [])

    def test_too_deep_is_refused_before_anything_is_copied(self):
        path = self.root
        for _ in range(sa.MAX_DELETE_DEPTH + 1):
            path = os.path.join(path, "n")
        os.makedirs(path)
        self.refused(self.area.copy, "n", "docs", None, codes=("too_deep",))
        self.assertFalse(os.path.exists(os.path.join(self.root, "docs", "n")))

    def test_not_enough_space_is_refused_up_front(self):
        fake = mock.Mock(f_bavail=0, f_frsize=4096)
        with mock.patch.object(sa.os, "fstatvfs", return_value=fake):
            self.refused(self.area.copy, "docs", "", "docs2", codes=("no_space",))
        self.assertFalse(os.path.exists(os.path.join(self.root, "docs2")))

    def test_nothing_leaves_the_root(self):
        self.refused(self.area.copy, "out-link/secret.txt", "", None)
        self.refused(self.area.copy, "docs/a.txt", "out-link", None)
        self.assertEqual(sorted(os.listdir(self.outside)), ["secret.txt"])

    def test_each_file_counts_as_activity(self):
        seen = []
        self.area.copy("docs", "", "docs2", activity=lambda: seen.append(1))
        self.assertGreaterEqual(len(seen), 1)


class InfoTests(Tree):
    def test_a_file(self):
        os.chmod(os.path.join(self.root, "docs", "a.txt"), 0o640)
        info = self.area.info("docs/a.txt")
        self.assertEqual(info["name"], "a.txt")
        self.assertEqual(info["path"], "docs/a.txt")
        self.assertEqual(info["type"], "file")
        self.assertEqual(info["size"], 6)
        self.assertEqual(info["mode"], "rw-r-----")
        self.assertEqual(info["mode_octal"], "0640")
        self.assertIsInstance(info["owner"], str)
        self.assertIsInstance(info["group"], str)
        self.assertIsNone(info["link_inside"])
        for key in ("mtime", "ctime"):
            self.assertIsInstance(info[key], float)

    def test_a_folder_counts_what_is_inside(self):
        info = self.area.info("docs")
        self.assertEqual(info["type"], "dir")
        self.assertEqual(info["items"], 2)  # a.txt and deep
        self.assertEqual(info["size"], 6)
        self.assertFalse(info["partial"])

    def test_a_large_folder_stops_counting(self):
        with mock.patch.object(sa, "MAX_COUNT_ENTRIES", 1):
            info = self.area.info("docs")
        self.assertTrue(info["partial"])

    def test_a_link_outside_never_reveals_its_target(self):
        info = self.area.info("out-link")
        self.assertEqual(info["type"], "link")
        self.assertIsNone(info["link_inside"])
        self.assertNotIn(self.outside, repr(info))

    def test_a_link_inside_names_its_target(self):
        info = self.area.info("docs-link")
        self.assertEqual(info["type"], "link")
        self.assertEqual(info["link_inside"], "docs")

    def test_the_top_folder(self):
        info = self.area.info("")
        self.assertEqual(info["type"], "dir")
        self.assertEqual(info["path"], "")

    def test_outside_is_refused(self):
        self.refused(self.area.info, "out-link/secret.txt")


if __name__ == "__main__":
    unittest.main()
