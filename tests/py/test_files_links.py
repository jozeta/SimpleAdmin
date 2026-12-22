"""Files and links planted by other local users (src/py/52-files.py): a change never goes through
a link on the way, a temp file never shows what it is being filled with, a root copy keeps the
hard-link rule, the editor never saves through a link, and a file is opened only relative to a
checked folder."""
import contextlib
import os
import stat
import sys
import unittest
from unittest import mock

from tests.py.test_files import Tree, reader, sa  # the same module copy Tree's FileArea uses


def read(path):
    with open(path, "rb") as f:
        return f.read()


class SwappedFolder(Tree):
    """home/proj/bin is a user's folder; sys/bin a system one. The user swaps proj for a link to
    sys between the admin's listing and the change."""

    def setUp(self):
        super().setUp()
        for d in ("home/proj/bin", "sys/bin"):
            os.makedirs(os.path.join(self.root, d))
        self.write("home/proj/bin/tool", "user's")
        self.write("sys/bin/tool", "system")
        os.chmod(os.path.join(self.root, "sys", "bin"), 0o755)
        os.chmod(os.path.join(self.root, "sys", "bin", "tool"), 0o755)

    def swap(self):
        proj = os.path.join(self.root, "home", "proj")
        if not os.path.islink(proj):
            os.rename(proj, proj + "-old")
            os.symlink(os.path.join(self.root, "sys"), proj)

    def system_untouched(self):
        sys_bin = os.path.join(self.root, "sys", "bin")
        self.assertEqual(sorted(os.listdir(sys_bin)), ["tool"])
        self.assertEqual(read(os.path.join(sys_bin, "tool")), b"system")
        self.assertEqual(os.stat(sys_bin).st_mode & 0o777, 0o755)
        self.assertEqual(os.stat(os.path.join(sys_bin, "tool")).st_mode & 0o777, 0o755)

    def calls(self):
        return (lambda a: a.chmod("home/proj/bin", "0700", True),
                lambda a: a.chmod("home/proj/bin/tool", "0600", False),
                lambda a: a.delete("home/proj/bin/tool"),
                lambda a: a.delete("home/proj/bin"),
                lambda a: a.rename("home/proj/bin/tool", "gone"),
                lambda a: a.write_text("home/proj/bin/tool", "mine", None),
                lambda a: a.upload("home/proj/bin", "tool", 1, reader(b"z"), True),
                lambda a: a.mkdir("home/proj/bin", "x"),
                lambda a: a.new_file("home/proj/bin", "x"),
                lambda a: a.move("home/proj/bin/tool", "", None),
                lambda a: a.move("b.bin", "home/proj/bin", None),
                lambda a: a.copy("b.bin", "home/proj/bin", None),
                lambda a: a.info("home/proj/bin/tool"))


class ThroughALinkTests(SwappedFolder):
    """F4: a path whose folders are resolved again with links followed would let the swap move a
    change onto the system folder. The path must name the folder itself."""

    def test_a_path_through_a_link_is_refused_for_every_change(self):
        self.swap()
        for call in self.calls():
            self.refused(call, self.area, codes=("through_link",))
            self.system_untouched()

    def test_a_swap_after_the_path_check_is_caught_on_the_descriptor(self):
        root, swap = self.root, self.swap

        class Swapping(sa.FileArea):
            def inside(self, rel):
                real = super().inside(rel)
                if rel.startswith("home/proj"):
                    swap()  # after the check, before the folder is opened
                return real
        for call in self.calls():
            proj = os.path.join(root, "home", "proj")
            if os.path.islink(proj):
                os.unlink(proj)
                os.rename(proj + "-old", proj)
            # the swapped folder itself is refused as a link (outside_root, as in RaceTests); a
            # folder below it is caught on its descriptor (changed)
            self.refused(call, Swapping(root), codes=("through_link", "outside_root"))
            self.system_untouched()

    def test_real_paths_still_work(self):
        self.area.chmod("home/proj/bin/tool", "0600", False)
        self.area.write_text("home/proj/bin/tool", "edited", None)
        self.assertEqual(read(os.path.join(self.root, "home", "proj", "bin", "tool")), b"edited")
        self.area.delete("home/proj/bin/tool")

    def test_reading_still_follows_an_inside_link(self):
        self.assertEqual(self.area.listing("docs-link")["path"], "docs")
        self.assertEqual(self.area.read_text("docs-link/a.txt")["text"], "hello\n")


class TempFileTests(Tree):
    """F5: the temp file a save or upload fills is never readable by more than the file it
    replaces."""

    def test_replacing_a_private_file_never_shows_its_content(self):
        path = self.write("docs/secret.conf", "old")
        os.chmod(path, 0o600)
        old_umask = os.umask(0o022)
        self.addCleanup(os.umask, old_umask)
        seen = []
        docs = os.path.join(self.root, "docs")
        upload_read = reader(b"new")

        def spying(n):  # the temp file's mode while the content arrives
            if not seen:
                temps = [t for t in os.listdir(docs) if t.startswith(".sa-")]
                seen.extend(os.stat(os.path.join(docs, t)).st_mode & 0o777 for t in temps)
            return upload_read(n)
        self.area.upload("docs", "secret.conf", 3, spying, True)
        self.assertEqual(seen, [0o600])
        self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)
        self.assertEqual(read(path), b"new")

    def test_a_new_file_still_gets_the_usual_mode(self):
        old_umask = os.umask(0o022)
        self.addCleanup(os.umask, old_umask)
        self.area.upload("docs", "fresh.txt", 1, reader(b"z"), False)
        self.area.write_text("docs/fresh2.txt", "z", None)
        for name in ("fresh.txt", "fresh2.txt"):
            self.assertEqual(os.stat(os.path.join(self.root, "docs", name)).st_mode & 0o777,
                             0o644)


class RootCopyHardLinkTests(Tree):
    """F8: as root, a file with other names may be a system file linked into a user's folder;
    a copy would hand it over as an ordinary file with one name."""

    def setUp(self):
        super().setUp()
        os.link(os.path.join(self.root, "docs", "a.txt"), os.path.join(self.root, "docs", "a2"))
        os.makedirs(os.path.join(self.root, "dest"))

    def as_root(self):
        return mock.patch.object(sa.os, "geteuid", return_value=0)

    def test_refused_at_the_top(self):
        with self.as_root():
            err = self.refused(self.area.copy, "docs/a.txt", "dest", None, codes=("hard_link",))
        self.assertEqual(err.status, 409)
        self.assertEqual(os.listdir(os.path.join(self.root, "dest")), [])

    def test_skipped_and_counted_inside(self):
        with self.as_root():
            result = self.area.copy("docs", "dest", None)
        self.assertEqual(result, {"hard_links": 2})
        copied = os.path.join(self.root, "dest", "docs")
        self.assertEqual(sorted(os.listdir(copied)), ["deep"])

    def test_not_root_copies_them(self):
        if os.geteuid() == 0:
            self.skipTest("runs as root")
        self.assertEqual(self.area.copy("docs", "dest", None), {"hard_links": 0})
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, "dest", "docs"))),
                         ["a.txt", "a2", "deep"])


class LinkListingTests(Tree):
    """F9: a link is listed as a link (its type stays the target's, for opening a folder), and
    the editor never saves through one."""

    def setUp(self):
        super().setUp()
        os.symlink(os.path.join(self.root, "docs", "a.txt"), os.path.join(self.root, "a-link"))

    def test_listing_marks_links_and_says_where_they_point(self):
        by = {e["name"]: e for e in self.area.listing("")["entries"]}
        self.assertEqual((by["a-link"]["type"], by["a-link"]["link"], by["a-link"]["link_to"]),
                         ("file", True, "docs/a.txt"))
        self.assertEqual((by["docs-link"]["type"], by["docs-link"]["link"],
                          by["docs-link"]["link_to"]), ("dir", True, "docs"))
        self.assertEqual((by["out-link"]["type"], by["out-link"]["link"],
                          by["out-link"]["link_to"]), ("link", True, None))
        self.assertEqual((by["b.bin"]["link"], by["b.bin"]["link_to"]), (False, None))

    def test_search_marks_links_too(self):
        found = self.area.search("", "a-link", False)["results"]
        self.assertEqual([(r["path"], r["link"], r["link_to"]) for r in found],
                         [("a-link", True, "docs/a.txt")])

    def test_the_editor_never_saves_through_a_link(self):
        body = self.area.read_text("docs/a.txt")
        expect = {"mtime_ns": body["mtime_ns"], "size": body["size"]}
        for exp in (expect, None):
            err = self.refused(self.area.write_text, "a-link", "via link\n", exp,
                               codes=("is_link",))
            self.assertEqual(err.status, 400)
        self.assertEqual(read(os.path.join(self.root, "docs", "a.txt")), b"hello\n")
        self.assertTrue(os.path.islink(os.path.join(self.root, "a-link")))


class OpenRelativeTests(Tree):
    """F19: a file is opened relative to a checked descriptor of its folder, never by its full
    path after a check by path, so a folder swapped for a link can't make it open a device."""

    def setUp(self):
        super().setUp()
        if not hasattr(os, "mkfifo"):
            self.skipTest("no FIFOs here")
        os.makedirs(os.path.join(self.root, "home", "d"))
        os.makedirs(os.path.join(self.root, "dev"))
        self.write("home/d/watch", "plain")
        os.mkfifo(os.path.join(self.root, "dev", "watch"))
        self.opened_fifo = []
        real_open = os.open

        def spy(*args, **kwargs):
            fd = real_open(*args, **kwargs)
            try:
                if stat.S_ISFIFO(os.fstat(fd).st_mode):
                    self.opened_fifo.append(args[0])
            except OSError:
                pass
            return fd
        patcher = mock.patch.object(sa.os, "open", side_effect=spy)
        patcher.start()
        self.addCleanup(patcher.stop)

    def swap(self):
        d = os.path.join(self.root, "home", "d")
        if not os.path.islink(d):
            os.rename(d, d + "-old")
            os.symlink(os.path.join(self.root, "dev"), d)

    def test_a_swap_between_the_check_and_the_open(self):
        real_lstat = os.lstat
        swap = self.swap

        target = os.path.join("home", "d", "watch")
        seen = []

        def lstat(path, *args, **kwargs):
            st = real_lstat(path, *args, **kwargs)
            if isinstance(path, str) and path.endswith(target):
                seen.append(path)
            # realpath looks first; the check by path is the next look
            if len(seen) == 2 and seen[-1] == path:
                seen.append(None)
                with mock.patch.object(sa.os, "lstat", side_effect=real_lstat):
                    swap()  # right after the check by path
            return st
        with mock.patch.object(sa.os, "lstat", side_effect=lstat):
            for call in (self.area.read_text, self.area.open_download):
                seen.clear()
                d = os.path.join(self.root, "home", "d")
                if os.path.islink(d):
                    os.unlink(d)
                    os.rename(d + "-old", d)
                try:  # refused, or the plain file that was checked: never the FIFO
                    got = call("home/d/watch")
                except sa.FilesError:
                    continue
                if isinstance(got, tuple):
                    got[0].close()
        self.assertEqual(self.opened_fifo, [])

    def test_a_swap_after_the_path_was_resolved(self):
        root, swap = self.root, self.swap

        class Swapping(sa.FileArea):
            def inside(self, rel):
                real = super().inside(rel)
                swap()
                return real
        for call in ("read_text", "open_download"):
            with self.assertRaises(sa.FilesError):
                getattr(Swapping(root), call)("home/d/watch")
        self.assertEqual(self.opened_fifo, [])

    def test_a_plain_file_still_opens(self):
        self.assertEqual(self.area.read_text("home/d/watch")["text"], "plain")
        f, size, name = self.area.open_download("home/d/watch")
        with f:
            self.assertEqual((f.read(), size, name), (b"plain", 5, "watch"))


if __name__ == "__main__":
    unittest.main()


class SpellingTests(SwappedFolder):
    """A folder reached without links counts as itself, however the system spells the opened
    descriptor's path (macOS firmlinks: /System/Volumes/Data/private/etc is /private/etc)."""

    def test_another_spelling_of_the_same_folder_still_works(self):
        real_fd_path = sa.fd_path
        root = os.path.realpath(self.root)

        def respelled(fd):
            where = real_fd_path(fd)
            if where and where != root and where.startswith(root + os.sep):
                return root + os.sep + "elsewhere" + where[len(root):]  # a different name
            return where
        with mock.patch.object(sa, "fd_path", side_effect=respelled):
            self.area.write_text("home/proj/bin/tool", "saved", None)
            self.area.chmod("home/proj/bin/tool", "0600", False)
            self.area.mkdir("home/proj/bin", "made")
            self.assertEqual(self.area.read_text("home/proj/bin/tool")["text"], "saved")
        self.assertTrue(os.path.isdir(os.path.join(self.root, "home", "proj", "bin", "made")))

    @unittest.skipUnless(os.path.isdir("/System/Volumes/Data/private/tmp"), "macOS firmlinks")
    def test_a_firmlinked_path_on_macos(self):
        import tempfile
        here = tempfile.mkdtemp(dir="/private/tmp")
        self.addCleanup(__import__("shutil").rmtree, here, True)
        area = sa.FileArea("/")
        rel = "System/Volumes/Data" + here
        area.write_text(rel + "/f.txt", "firm", None)
        self.assertEqual(area.read_text(rel + "/f.txt")["text"], "firm")
        area.delete(rel + "/f.txt")


class SearchOnlyFolderTests(Tree):
    """A folder others may pass through but not list (0711, as many home folders): its files can
    still be read and downloaded, as by any program that knows their names."""

    def test_reads_need_no_list_permission(self):
        if os.geteuid() == 0:
            self.skipTest("root may list anything")
        self.write("docs/deep/known.txt", "known")
        deep = os.path.join(self.root, "docs", "deep")
        os.chmod(deep, 0o311)
        self.addCleanup(os.chmod, deep, 0o755)
        self.assertEqual(self.area.read_text("docs/deep/known.txt")["text"], "known")
        f, size, _ = self.area.open_download("docs/deep/known.txt")
        with f:
            self.assertEqual((f.read(), size), (b"known", 5))


@contextlib.contextmanager
def without_o_search():
    """This Python as if built with an SDK older than macOS 13: no os.O_SEARCH."""
    had = hasattr(sa.os, "O_SEARCH")
    old = getattr(sa.os, "O_SEARCH", None)
    if had:
        delattr(sa.os, "O_SEARCH")
    sa._search_flag.cache_clear()
    try:
        yield
    finally:
        if had:
            sa.os.O_SEARCH = old
        sa._search_flag.cache_clear()


class SearchFlagTests(Tree):
    """Folders on the way are opened for search only: Linux has O_PATH, macOS O_SEARCH (from os,
    or its known value where this Python's SDK left it out). CI on Ubuntu and macOS proves it."""

    def test_this_platform_can_open_a_folder_for_search_only(self):
        self.assertTrue(sa._search_flag())

    @unittest.skipUnless(sys.platform == "darwin", "macOS only")
    def test_a_python_built_with_an_older_macos_sdk_still_gets_o_search(self):
        # python.org's 3.9 lacks os.O_SEARCH; the kernel has it (sys/fcntl.h: O_EXEC|O_DIRECTORY).
        with without_o_search():
            self.assertEqual(sa._search_flag(), 0x40100000)

    @unittest.skipUnless(sys.platform == "darwin", "macOS only")
    def test_a_kernel_that_refuses_the_flag_falls_back_to_reading(self):
        real_open = os.open

        def refusing(path, flags, *a, **k):
            if flags & 0x40000000:
                raise OSError(22, "Invalid argument")
            return real_open(path, flags, *a, **k)
        with without_o_search(), mock.patch.object(sa.os, "open", refusing):
            self.assertEqual(sa._search_flag(), 0)

    @unittest.skipUnless(sys.platform == "darwin", "macOS only")
    def test_macos_12_and_older_get_no_o_search(self):
        # their kernels predate O_EXEC and ignore the bit, so a probe on "/" would pass anyway
        with without_o_search(), mock.patch.object(sa.os, "uname",
                                                   return_value=mock.Mock(release="21.6.0")):
            self.assertEqual(sa._search_flag(), 0)

    @unittest.skipUnless(sys.platform == "darwin", "macOS only")
    def test_a_passing_error_is_not_remembered(self):
        real_open = os.open
        calls = []

        def busy(path, flags, *a, **k):
            if flags & 0x40000000 and not calls:
                calls.append(1)
                raise OSError(24, "Too many open files")
            return real_open(path, flags, *a, **k)
        with without_o_search(), mock.patch.object(sa.os, "open", busy):
            with self.assertRaises(OSError):
                sa._search_flag()
            self.assertEqual(sa._search_flag(), 0x40100000)

    def test_without_it_an_unlistable_folder_is_refused_plainly(self):
        if os.geteuid() == 0:
            self.skipTest("root may list anything")
        self.write("docs/deep/known.txt", "known")
        deep = os.path.join(self.root, "docs", "deep")
        os.chmod(deep, 0o311)
        self.addCleanup(os.chmod, deep, 0o755)
        with mock.patch.object(sa, "_search_flag", return_value=0):
            for call in (self.area.read_text, self.area.open_download):
                err = self.refused(call, "docs/deep/known.txt", codes=("permission_denied",))
                self.assertIn("can be entered but not listed", str(err))
            err = self.refused(self.area.write_text, "docs/deep/known.txt", "x", None,
                               codes=("permission_denied",))
        self.assertEqual(read(os.path.join(deep, "known.txt")), b"known")
