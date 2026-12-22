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
        for to in ("docs", "docs/deep"):
            err = self.refused(self.area.move, "docs", to, None, codes=("into_itself",))
            self.assertEqual(err.status, 400)
        # a destination named through a link is refused before that question comes up
        self.refused(self.area.move, "docs", "docs-link/deep", None, codes=("through_link",))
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
        exdev = OSError(18, "Cross-device link")
        with mock.patch.object(sa.os, "rename", side_effect=exdev), \
                mock.patch.object(sa.os, "link", side_effect=exdev):
            err = self.refused(self.area.move, "docs/a.txt", "", None, codes=("other_disk",))
            self.refused(self.area.move, "docs/deep", "", None, codes=("other_disk",))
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


class SecurityReviewTests(Tree):
    def test_into_itself_is_by_identity_not_spelling(self):
        # On a disk that ignores case "Docs" is "docs"; elsewhere it doesn't exist.
        for fn in (self.area.copy, self.area.move):
            self.refused(fn, "Docs", "docs/deep", None, codes=("into_itself", "not_found"))
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, "docs", "deep"))), [])

    def test_into_itself_through_a_link_inside(self):
        # a destination named through a link is refused outright, before into_itself
        self.refused(self.area.copy, "docs", "docs-link/deep", None, codes=("through_link",))
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, "docs", "deep"))), [])

    def test_a_failed_copy_of_read_only_folders_leaves_nothing_behind(self):
        os.makedirs(os.path.join(self.root, "src", "ro"))
        self.write("src/ro/f.txt", "f")
        self.write("src/zz.txt", "z")
        os.chmod(os.path.join(self.root, "src", "ro"), 0o555)
        self.addCleanup(os.chmod, os.path.join(self.root, "src", "ro"), 0o755)
        os.makedirs(os.path.join(self.root, "dest"))
        real = sa._copy_file_at

        def failing(sfd, sname, dfd, dname):
            if sname == "zz.txt":
                raise OSError(28, "No space left on device")
            return real(sfd, sname, dfd, dname)
        listdir = os.listdir
        with mock.patch.object(sa, "_copy_file_at", side_effect=failing), \
                mock.patch.object(sa.os, "listdir", side_effect=lambda d: sorted(listdir(d))):
            with self.assertRaises(OSError):  # "ro" is copied (and made read-only) first
                self.area.copy("src", "dest", None)
        self.assertEqual(os.listdir(os.path.join(self.root, "dest")), [])

    def test_a_copied_read_only_folder_keeps_its_mode(self):
        os.makedirs(os.path.join(self.root, "src", "ro"))
        self.write("src/ro/f.txt", "f")
        os.chmod(os.path.join(self.root, "src", "ro"), 0o555)
        self.addCleanup(os.chmod, os.path.join(self.root, "src", "ro"), 0o755)
        self.area.copy("src", "", "copy")
        made = os.path.join(self.root, "copy", "ro")
        self.addCleanup(os.chmod, made, 0o755)
        self.assertEqual(stat.S_IMODE(os.stat(made).st_mode), 0o555)
        self.assertEqual(read(os.path.join(made, "f.txt")), b"f")

    def test_info_of_a_link_outside_says_nothing_about_its_target(self):
        info = self.area.info("out-link")
        self.assertEqual(info["size"], 0)

    def test_move_never_replaces_a_file_that_appears_at_the_last_moment(self):
        self.write("late.txt", "theirs")
        real = sa._lexists_at

        def says_free(dfd, name):
            return False if name == "a.txt" else real(dfd, name)
        self.write("a.txt", "already here")
        with mock.patch.object(sa, "_lexists_at", side_effect=says_free):
            self.refused(self.area.move, "docs/a.txt", "", None, codes=("exists",))
        self.assertEqual(read(os.path.join(self.root, "a.txt")), b"already here")
        self.assertEqual(read(os.path.join(self.root, "docs", "a.txt")), b"hello\n")

    def test_a_copy_too_large_to_do_here_is_refused(self):
        with mock.patch.object(sa, "MAX_COPY_ENTRIES", 1):
            self.refused(self.area.copy, "docs", "", "docs2", codes=("too_many",))
        self.assertFalse(os.path.exists(os.path.join(self.root, "docs2")))

    def test_one_copy_at_a_time(self):
        self.assertTrue(sa._COPYING.acquire(blocking=False))
        try:
            err = self.refused(self.area.copy, "docs/a.txt", "", None, codes=("busy",))
            self.assertEqual(err.status, 409)
        finally:
            sa._COPYING.release()


class FdLimitTests(unittest.TestCase):
    def test_the_descriptor_limit_is_raised_for_deep_copies(self):
        import resource
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        self.addCleanup(resource.setrlimit, resource.RLIMIT_NOFILE, (soft, hard))
        resource.setrlimit(resource.RLIMIT_NOFILE, (min(256, hard), hard))
        sa.FileArea(os.getcwd())
        now = resource.getrlimit(resource.RLIMIT_NOFILE)[0]
        want = sa.FD_LIMIT_WANTED if hard == resource.RLIM_INFINITY else min(hard, 4096)
        self.assertEqual(now, want)


@unittest.skipIf(os.geteuid() == 0, "root can open any folder")
class UnreadableFolderTests(Tree):
    def setUp(self):
        super().setUp()
        self.locked = os.path.join(self.root, "locked")
        os.makedirs(os.path.join(self.locked, "inner"))
        os.chmod(self.locked, 0)
        self.addCleanup(os.chmod, self.locked, 0o755)

    def test_properties_still_show_with_a_partial_count(self):
        info = self.area.info("locked")
        self.assertEqual(info["type"], "dir")
        self.assertTrue(info["partial"])
        self.assertEqual(info["mode_octal"], "0000")

    def test_copy_says_permission_denied(self):
        err = self.refused(self.area.copy, "locked", "docs", None, codes=("permission_denied",))
        self.assertEqual(err.status, 403)
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, "docs"))), ["a.txt", "deep"])


class ScopedReviewTests(Tree):
    def test_a_move_that_cant_remove_the_old_name_leaves_no_second_copy(self):
        real = os.unlink

        def refuse(name, *a, **kw):
            if name == "a.txt" and kw.get("dir_fd") is not None and not a:
                if os.path.exists(os.path.join(self.root, "a.txt")) and \
                        os.path.exists(os.path.join(self.root, "docs", "a.txt")) and \
                        not getattr(refuse, "done", False):
                    refuse.done = True
                    raise PermissionError(13, "Permission denied")
            return real(name, *a, **kw)
        with mock.patch.object(sa.os, "unlink", side_effect=refuse):
            self.refused(self.area.move, "docs/a.txt", "", None, codes=("permission_denied",))
        self.assertFalse(os.path.exists(os.path.join(self.root, "a.txt")))
        self.assertEqual(read(os.path.join(self.root, "docs", "a.txt")), b"hello\n")

    def test_folder_modes_are_set_deepest_first(self):
        os.makedirs(os.path.join(self.root, "src", "a", "b"))
        order = []
        real = sa._chmod_at
        with mock.patch.object(sa, "_chmod_at",
                               side_effect=lambda d, p, m: (order.append(len(p)), real(d, p, m))):
            self.area.copy("src", "", "copy")
        self.assertEqual(order, sorted(order, reverse=True))
        self.assertEqual(len(order), 3)

    @unittest.skipIf(os.geteuid() == 0, "root can list any folder")
    def test_a_folder_above_the_destination_that_cant_be_listed_doesnt_matter(self):
        gate = os.path.join(self.root, "gate")
        os.makedirs(os.path.join(gate, "in"))
        os.chmod(gate, 0o311)  # enter and write, not list
        self.addCleanup(os.chmod, gate, 0o755)
        self.area.copy("docs", "gate/in", None)
        self.area.move("docs", "gate/in", "moved")
        self.assertTrue(os.path.isdir(os.path.join(gate, "in", "moved")))
        self.refused(self.area.copy, "gate", "gate/in", None,
                     codes=("into_itself", "permission_denied"))
