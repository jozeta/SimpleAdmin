"""The Files section's file area (src/py/52-files.py): confinement, listing, changes, text."""
import os
import shutil
import tempfile
import unittest

from tests.helpers import load_built_python

sa = load_built_python()


class Tree(unittest.TestCase):
    """A temp folder `root` (the FILE_ROOT) beside a folder `outside` it must never reach."""

    def setUp(self):
        base = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, base, True)
        self.root = os.path.join(base, "root")
        self.outside = os.path.join(base, "outside")
        os.makedirs(os.path.join(self.root, "docs", "deep"))
        os.makedirs(self.outside)
        self.write("docs/a.txt", "hello\n")
        self.write("b.bin", b"\x00\x01")
        with open(os.path.join(self.outside, "secret.txt"), "w") as f:
            f.write("secret")
        os.symlink(self.outside, os.path.join(self.root, "out-link"))
        os.symlink(os.path.join(self.root, "docs"), os.path.join(self.root, "docs-link"))
        self.area = sa.FileArea(self.root)

    def write(self, rel, data):
        path = os.path.join(self.root, rel)
        with open(path, "wb" if isinstance(data, bytes) else "w") as f:
            f.write(data)
        return path

    def refused(self, fn, *args, codes=("outside_root", "bad_path")):
        with self.assertRaises(sa.FilesError) as cm:
            fn(*args)
        self.assertIn(cm.exception.code, codes, args)
        return cm.exception


class NameAndPathTests(Tree):
    def test_bad_names(self):
        for name in ("", ".", "..", "a/b", "a\x00b", "x" * 256, "é" * 128):
            self.refused(sa.check_name, name, codes=("bad_name",))
        for name in ("a.txt", ".hidden", "with space", "é" * 127, "x" * 255):
            self.assertEqual(sa.check_name(name), name)

    def test_paths_that_leave_the_root(self):
        for rel in ("..", "../outside", "docs/../../outside", "/etc", "docs//a.txt", "./docs",
                    "docs/./a.txt", "out-link", "out-link/secret.txt", "a\x00b"):
            self.refused(self.area.inside, rel)

    def test_paths_inside(self):
        self.assertEqual(self.area.inside(""), os.path.realpath(self.root))
        self.assertEqual(self.area.inside("docs/a.txt"),
                         os.path.realpath(os.path.join(self.root, "docs", "a.txt")))
        self.assertEqual(self.area.inside("docs-link/a.txt"),
                         os.path.realpath(os.path.join(self.root, "docs", "a.txt")))

    def test_entry_resolves_the_parent_only(self):
        parent, name = self.area.entry("out-link")
        self.assertEqual((parent, name), (os.path.realpath(self.root), "out-link"))
        self.refused(self.area.entry, "out-link/secret.txt")
        self.refused(self.area.entry, "", codes=("bad_path",))


class ListingTests(Tree):
    def test_listing_shape_and_order(self):
        body = self.area.listing("")
        self.assertEqual(body["path"], "")
        names = [e["name"] for e in body["entries"]]
        self.assertEqual(names, ["docs", "docs-link", "b.bin", "out-link"])
        by = {e["name"]: e for e in body["entries"]}
        self.assertEqual(by["docs"]["type"], "dir")
        self.assertEqual(by["b.bin"]["type"], "file")
        self.assertEqual(by["b.bin"]["size"], 2)
        self.assertEqual(by["docs-link"]["type"], "dir")  # a link inside acts as its target
        self.assertEqual(by["out-link"]["type"], "link")  # one that leaves it can't be opened
        self.assertIsInstance(by["b.bin"]["mtime"], (int, float))
        for e in body["entries"]:
            self.assertEqual(set(e), {"name", "type", "size", "mtime", "link", "link_to",
                                      "hidden"})

    def test_listing_a_subfolder_and_refusals(self):
        self.assertEqual([e["name"] for e in self.area.listing("docs")["entries"]],
                         ["deep", "a.txt"])
        self.refused(self.area.listing, "out-link")
        self.refused(self.area.listing, "docs/a.txt", codes=("not_a_folder",))
        self.refused(self.area.listing, "nope", codes=("not_found",))

    def test_no_absolute_path_in_the_listing(self):
        text = repr(self.area.listing("docs"))
        self.assertNotIn(self.root, text)

    def test_listing_stops_at_its_limit_and_says_so(self):
        self.assertIs(self.area.listing("")["truncated"], False)
        for i in range(5):
            self.write(f"docs/deep/f{i}", "x")
        old = sa.MAX_LIST_ENTRIES
        sa.MAX_LIST_ENTRIES = 3
        self.addCleanup(setattr, sa, "MAX_LIST_ENTRIES", old)
        body = self.area.listing("docs/deep")
        self.assertIs(body["truncated"], True)
        self.assertEqual(len(body["entries"]), 3)

    def test_links_are_shown_unresolved_once_the_time_for_them_is_spent(self):
        old = sa.LIST_LINK_SECONDS
        sa.LIST_LINK_SECONDS = 0
        self.addCleanup(setattr, sa, "LIST_LINK_SECONDS", old)
        body = self.area.listing("")
        by = {e["name"]: e for e in body["entries"]}
        link = by["docs-link"]
        self.assertEqual((link["type"], link["link"], link["link_to"]), ("link", True, None))
        self.assertEqual(by["docs"]["type"], "dir")

    def test_root_name_is_the_roots_own_name_only(self):
        self.assertEqual(self.area.listing("docs")["root_name"], "root")
        self.assertEqual(sa.FileArea("/").listing("")["root_name"], "/")


class DownloadTests(Tree):
    def test_download_opens_the_file(self):
        f, size, name = self.area.open_download("docs/a.txt")
        self.addCleanup(f.close)
        self.assertEqual((f.read(), size, name), (b"hello\n", 6, "a.txt"))

    def test_download_refusals(self):
        self.refused(self.area.open_download, "docs", codes=("not_a_file",))
        self.refused(self.area.open_download, "out-link/secret.txt")
        self.refused(self.area.open_download, "nope", codes=("not_found",))

    def on_fs(self, fs):
        """Makes every file look as if it were on the Linux filesystem fs."""
        real = sa._fs_type
        sa._fs_type = lambda dev: fs
        self.addCleanup(setattr, sa, "_fs_type", real)

    def fake_size(self, size):
        """Makes docs/a.txt report size (like /sys files, which say 4096 whatever they hold)."""
        real_fd = self.area._file_fd

        def sized(real, doing):
            fd, st = real_fd(real, doing)
            return fd, os.stat_result((*st[:6], size, *st[7:]))
        self.area._file_fd = sized

    def test_a_system_file_is_read_to_its_end_whatever_size_it_reports(self):
        self.on_fs("sysfs")
        for size in (0, 4096):
            with self.subTest(size=size):
                self.fake_size(size)
                f, got, _ = self.area.open_download("docs/a.txt")
                self.addCleanup(f.close)
                self.assertEqual((f.read(), got), (b"hello\n", 6))
                self.assertEqual(self.area.read_text("docs/a.txt")["text"], "hello\n")

    def test_any_file_that_reports_size_0_is_read_to_its_end(self):
        self.on_fs("fuse.lxcfs")  # lxcfs over /proc/cpuinfo in a container
        self.fake_size(0)
        f, got, _ = self.area.open_download("docs/a.txt")
        self.addCleanup(f.close)
        self.assertEqual((f.read(), got), (b"hello\n", 6))
        self.assertEqual(self.area.read_text("docs/a.txt")["text"], "hello\n")

    def test_an_ordinary_file_keeps_its_stat_size(self):
        self.on_fs("ext4")
        f, got, _ = self.area.open_download("docs/a.txt")
        self.addCleanup(f.close)
        self.assertEqual(got, 6)

    def test_a_system_file_has_a_cap(self):
        self.on_fs("proc")
        with open(os.path.join(self.root, "docs", "a.txt"), "wb") as f:
            f.write(b"x" * (sa.MAX_UNSIZED_DOWNLOAD + 1))
        self.refused(self.area.open_download, "docs/a.txt", codes=("too_large",))
        self.refused(self.area.read_text, "docs/a.txt", codes=("too_large",))

    def test_reading_that_would_take_data_from_the_system_is_refused(self):
        with open(os.path.join(self.root, "docs", "kmsg"), "w") as f:
            f.write("kernel line\n")
        self.on_fs("proc")
        self.refused(self.area.open_download, "docs/kmsg", codes=("not_a_file",))
        self.refused(self.area.read_text, "docs/kmsg", codes=("not_a_file",))
        self.on_fs("tracefs")
        self.refused(self.area.open_download, "docs/a.txt", codes=("not_a_file",))
        self.refused(self.area.read_text, "docs/a.txt", codes=("not_a_file",))

    def test_a_system_file_that_waits_for_data_is_refused_not_waited_on(self):
        self.on_fs("proc")
        r, w = os.pipe()
        self.addCleanup(os.close, w)
        st = os.stat(os.path.join(self.root, "docs", "a.txt"))
        self.area._file_fd = lambda real, doing: (r, st)
        self.refused(self.area.open_download, "docs/a.txt", codes=("not_a_file",))
        with self.assertRaises(OSError):
            os.fstat(r)  # closed

    def test_system_files_are_not_copied(self):
        self.on_fs("proc")
        self.refused(self.area.copy, "docs/a.txt", "", None, codes=("not_a_file",))
        self.refused(self.area.copy, "docs", "", "docs2", codes=("not_a_file",))
        self.assertFalse(os.path.exists(os.path.join(self.root, "docs2")))

    def test_mountinfo_names_the_filesystem(self):
        lines = ["22 1 8:1 / / rw,relatime - ext4 /dev/sda1 rw\n",
                 "36 22 0:22 / /sys rw,nosuid - sysfs sysfs rw\n",
                 "37 22 0:5 / /proc rw shared:12 - proc proc rw\n"]
        self.assertEqual(sa._mount_fs_type(lines, os.makedev(0, 5)), "proc")
        self.assertEqual(sa._mount_fs_type(lines, os.makedev(8, 1)), "ext4")
        self.assertIsNone(sa._mount_fs_type(lines, os.makedev(9, 9)))

    def test_attachment_header(self):
        self.assertEqual(sa.attachment_header("a.txt"),
                         "attachment; filename=\"a.txt\"; filename*=UTF-8''a.txt")
        self.assertEqual(sa.attachment_header('r\u00e9"s\\u\r\nm\u00e9.txt'),
                         "attachment; filename=\"r__s_u__m_.txt\"; "
                         "filename*=UTF-8''r%C3%A9%22s%5Cu%0D%0Am%C3%A9.txt")


def reader(data, chunk=3):
    """A read(n) over data that hands out at most `chunk` bytes at a time, like a socket."""
    pos = [0]

    def read(n):
        piece = data[pos[0]:pos[0] + min(n, chunk)]
        pos[0] += len(piece)
        return piece
    return read


class ChangeTests(Tree):
    def test_mkdir(self):
        self.area.mkdir("docs", "new")
        self.assertTrue(os.path.isdir(os.path.join(self.root, "docs", "new")))
        self.refused(self.area.mkdir, "docs", "new", codes=("exists",))
        self.refused(self.area.mkdir, "docs", "../x", codes=("bad_name",))
        self.refused(self.area.mkdir, "out-link", "x")
        self.assertFalse(os.path.exists(os.path.join(self.outside, "x")))

    def test_rename_in_place(self):
        self.area.rename("docs/a.txt", "c.txt")
        self.assertTrue(os.path.exists(os.path.join(self.root, "docs", "c.txt")))
        self.refused(self.area.rename, "docs/c.txt", "deep", codes=("exists",))
        self.refused(self.area.rename, "docs/c.txt", "../c.txt", codes=("bad_name",))
        self.refused(self.area.rename, "docs/missing", "x", codes=("not_found",))

    def test_rename_a_link_renames_the_link(self):
        self.area.rename("out-link", "moved-link")
        self.assertTrue(os.path.islink(os.path.join(self.root, "moved-link")))
        self.assertTrue(os.path.isdir(self.outside))

    def test_delete_file_folder_and_link(self):
        self.area.delete("docs/a.txt")
        self.assertFalse(os.path.exists(os.path.join(self.root, "docs", "a.txt")))
        self.area.delete("out-link")
        self.assertFalse(os.path.lexists(os.path.join(self.root, "out-link")))
        self.assertTrue(os.path.exists(os.path.join(self.outside, "secret.txt")))
        self.area.delete("docs")
        self.assertFalse(os.path.exists(os.path.join(self.root, "docs")))
        self.refused(self.area.delete, "", codes=("bad_path",))
        self.refused(self.area.delete, "nope", codes=("not_found",))

    def test_delete_folder_with_a_link_inside_keeps_the_target(self):
        os.symlink(self.outside, os.path.join(self.root, "docs", "deep", "escape"))
        self.area.delete("docs")
        self.assertTrue(os.path.exists(os.path.join(self.outside, "secret.txt")))

    def test_upload(self):
        data = b"x" * 100
        self.area.upload("docs", "up.bin", len(data), reader(data), overwrite=False)
        with open(os.path.join(self.root, "docs", "up.bin"), "rb") as f:
            self.assertEqual(f.read(), data)
        self.refused(self.area.upload, "docs", "up.bin", 1, reader(b"y"), False,
                     codes=("exists",))
        self.area.upload("docs", "up.bin", 1, reader(b"y"), overwrite=True)
        with open(os.path.join(self.root, "docs", "up.bin"), "rb") as f:
            self.assertEqual(f.read(), b"y")
        self.assertEqual([n for n in os.listdir(os.path.join(self.root, "docs"))
                          if n.startswith(".sa-")], [])

    def test_upload_cut_short_leaves_nothing(self):
        self.refused(self.area.upload, "docs", "short.bin", 10, reader(b"abc"), False,
                     codes=("cut_short",))
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, "docs"))),
                         ["a.txt", "deep"])

    def test_upload_never_writes_through_a_link(self):
        os.symlink(os.path.join(self.outside, "secret.txt"), os.path.join(self.root, "evil"))
        self.refused(self.area.upload, "", "evil", 1, reader(b"z"), False, codes=("exists",))
        self.area.upload("", "evil", 1, reader(b"z"), overwrite=True)
        with open(os.path.join(self.outside, "secret.txt")) as f:
            self.assertEqual(f.read(), "secret")
        self.assertFalse(os.path.islink(os.path.join(self.root, "evil")))

    def test_upload_over_a_folder_is_refused(self):
        self.refused(self.area.upload, "", "docs", 1, reader(b"z"), True, codes=("is_folder",))

    def test_upload_into_outside_link(self):
        self.refused(self.area.upload, "out-link", "x", 1, reader(b"z"), False)
        self.assertFalse(os.path.exists(os.path.join(self.outside, "x")))

    def test_upload_needs_space(self):
        self.refused(self.area.upload, "docs", "huge", 1 << 62, reader(b""), False,
                     codes=("no_space",))


class TextTests(Tree):
    def test_read(self):
        body = self.area.read_text("docs/a.txt")
        self.assertEqual(body["text"], "hello\n")
        self.assertEqual(body["size"], 6)
        self.assertRegex(body["mtime_ns"], r"^\d+$")
        st = os.stat(os.path.join(self.root, "docs", "a.txt"))
        self.assertEqual(body["file_id"], f"{st.st_dev}:{st.st_ino}")

    def test_not_text_and_too_large(self):
        self.refused(self.area.read_text, "b.bin", codes=("not_text",))
        self.write("latin.txt", b"caf\xe9")
        self.refused(self.area.read_text, "latin.txt", codes=("not_text",))
        self.write("big.txt", b"a" * (sa.MAX_TEXT_BYTES + 1))
        self.refused(self.area.read_text, "big.txt", codes=("too_large",))
        self.refused(self.area.read_text, "docs", codes=("not_a_file",))
        self.refused(self.area.read_text, "out-link/secret.txt")

    def test_save_checks_for_changes(self):
        body = self.area.read_text("docs/a.txt")
        expect = {"mtime_ns": body["mtime_ns"], "size": body["size"]}
        path = os.path.join(self.root, "docs", "a.txt")
        os.chmod(path, 0o640)
        saved = self.area.write_text("docs/a.txt", "bye\n", expect)
        self.assertEqual(saved["size"], 4)
        self.assertEqual(os.stat(path).st_mode & 0o777, 0o640)
        self.refused(self.area.write_text, "docs/a.txt", "again", expect, codes=("changed",))
        self.area.write_text("docs/a.txt", "forced\n", None)
        with open(path) as f:
            self.assertEqual(f.read(), "forced\n")

    def test_save_refuses_another_file_with_the_same_size_and_time(self):
        body = self.area.read_text("docs/a.txt")
        expect = {"mtime_ns": body["mtime_ns"], "size": body["size"], "file_id": body["file_id"]}
        path = os.path.join(self.root, "docs", "a.txt")
        st = os.stat(path)
        os.rename(path, path + ".old")
        self.write("docs/a.txt", "HELLO\n")  # as long as the old one, with its time
        os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))
        self.refused(self.area.write_text, "docs/a.txt", "mine\n", expect, codes=("changed",))
        with open(path) as f:
            self.assertEqual(f.read(), "HELLO\n")
        saved = self.area.write_text("docs/a.txt", "x\n", None)
        st = os.stat(path)
        self.assertEqual(saved["file_id"], f"{st.st_dev}:{st.st_ino}")

    def test_save_new_file_and_limits(self):
        self.area.write_text("docs/new.txt", "n\n", None)
        self.assertTrue(os.path.exists(os.path.join(self.root, "docs", "new.txt")))
        self.refused(self.area.write_text, "docs/x.txt", "a" * (sa.MAX_TEXT_BYTES + 1), None,
                     codes=("too_large",))
        self.refused(self.area.write_text, "out-link/x.txt", "a", None)
        self.refused(self.area.write_text, "docs/x.txt", "a",
                     {"mtime_ns": 1, "size": 1}, codes=("changed",))

    def test_never_saves_through_an_inside_link(self):
        os.symlink(os.path.join(self.root, "docs", "a.txt"), os.path.join(self.root, "a-link"))
        self.refused(self.area.write_text, "a-link", "via link\n", None, codes=("is_link",))
        self.assertTrue(os.path.islink(os.path.join(self.root, "a-link")))
        with open(os.path.join(self.root, "docs", "a.txt")) as f:
            self.assertEqual(f.read(), "hello\n")


class RaceTests(Tree):
    """The folder is swapped for a link to the outside after the path check, before the change:
    nothing may happen outside the root."""

    def swapping_area(self):
        root, outside = self.root, self.outside

        class Swapping(sa.FileArea):
            def inside(self, rel):
                real = super().inside(rel)
                docs = os.path.join(root, "docs")
                if rel == "docs" and not os.path.islink(docs):
                    os.rename(docs, docs + "-old")
                    os.symlink(outside, docs)
                return real
        return Swapping(self.root)

    def test_mkdir_upload_and_delete_stay_inside(self):
        with open(os.path.join(self.outside, "keep.txt"), "w") as f:
            f.write("keep")
        for call in (lambda a: a.mkdir("docs", "x"),
                     lambda a: a.upload("docs", "x", 1, reader(b"z"), False),
                     lambda a: a.delete("docs/keep.txt"),
                     lambda a: a.listing("docs")):
            shutil.rmtree(os.path.join(self.root, "docs-old"), True)
            if os.path.islink(os.path.join(self.root, "docs")):
                os.unlink(os.path.join(self.root, "docs"))
                os.makedirs(os.path.join(self.root, "docs"))
            self.refused(call, self.swapping_area(), codes=("outside_root",))
        self.assertEqual(sorted(os.listdir(self.outside)), ["keep.txt", "secret.txt"])

    def test_fd_path_names_an_open_folder(self):
        fd = os.open(self.root, os.O_RDONLY)
        self.addCleanup(os.close, fd)
        self.assertEqual(os.path.realpath(sa.fd_path(fd)), os.path.realpath(self.root))


class FailClosedTests(Tree):
    def test_no_way_to_name_a_descriptor_refuses(self):
        real = sa.fd_path
        sa.fd_path = lambda fd: None
        self.addCleanup(setattr, sa, "fd_path", real)
        self.refused(self.area.mkdir, "docs", "x", codes=("cannot_verify",))
        self.refused(self.area.listing, "docs", codes=("cannot_verify",))
        self.assertFalse(os.path.exists(os.path.join(self.root, "docs", "x")))


class ReviewTests(Tree):
    def test_replacing_never_keeps_setuid_setgid_or_sticky(self):
        target = os.path.join(self.root, "tool")
        with open(target, "w") as f:
            f.write("old")
        os.chmod(target, 0o6755)
        self.area.upload("", "tool", 3, reader(b"new"), True)
        self.assertEqual(os.stat(target).st_mode & 0o7777, 0o755)
        os.chmod(target, 0o4700)
        self.area.write_text("tool", "text", None)
        self.assertEqual(os.stat(target).st_mode & 0o7777, 0o700)

    def test_something_not_a_regular_file_is_never_opened(self):
        fifo = os.path.join(self.root, "pipe")
        os.mkfifo(fifo)
        from unittest import mock
        with mock.patch.object(os, "open", wraps=os.open) as opened:
            for fn in (self.area.open_download, self.area.read_text):
                self.refused(fn, "pipe", codes=("not_a_file",))
        self.assertFalse([c for c in opened.call_args_list
                          if c.args and os.path.basename(str(c.args[0])) == "pipe"])

    def test_deep_folders_stop_at_64_levels(self):
        deep = os.path.join(self.root, "deep")
        os.makedirs(os.path.join(deep, *(["d"] * 70)))
        self.refused(self.area.delete, "deep", codes=("too_deep",))
        shallow = os.path.join(self.root, "shallow")
        os.makedirs(os.path.join(shallow, *(["d"] * 60)))
        self.area.delete("shallow")
        self.assertFalse(os.path.exists(shallow))

    def test_system_errors_become_answers(self):
        import errno
        cases = {errno.ENOTEMPTY: (409, "not_empty"), errno.EROFS: (403, "read_only"),
                 errno.ENOSPC: (507, "no_space"), errno.EIO: (500, "io_error")}
        for code, (status, name) in cases.items():
            err = sa.files_os_error(OSError(code, os.strerror(code), "/secret/path"))
            self.assertEqual((err.status, err.code), (status, name))
            self.assertNotIn("/secret", str(err))


def case_insensitive(folder):
    probe = os.path.join(folder, "CaseProbe")
    open(probe, "w").close()
    try:
        return os.path.exists(os.path.join(folder, "caseprobe"))
    finally:
        os.unlink(probe)


class CodeReviewTests(Tree):
    def test_a_name_that_is_not_utf8_still_downloads(self):
        header = sa.attachment_header("caf\udce9.txt")
        self.assertIn("filename*=UTF-8''caf%E9.txt", header)

    @unittest.skipIf(os.geteuid() == 0, "root may write anything")
    def test_a_read_only_file_is_not_replaced(self):
        target = os.path.join(self.root, "locked.txt")
        with open(target, "w") as f:
            f.write("keep")
        os.chmod(target, 0o444)
        self.refused(self.area.write_text, "locked.txt", "new", None,
                     codes=("permission_denied",))
        self.refused(self.area.upload, "", "locked.txt", 3, reader(b"new"), True,
                     codes=("permission_denied",))
        with open(target) as f:
            self.assertEqual(f.read(), "keep")

    def test_rename_that_changes_only_case(self):
        if not case_insensitive(self.root):
            self.skipTest("needs a case-insensitive disk")
        open(os.path.join(self.root, "readme.txt"), "w").close()
        self.area.rename("readme.txt", "README.txt")
        self.assertIn("README.txt", os.listdir(self.root))

    def test_root_spelled_in_another_case(self):
        if not case_insensitive(self.root):
            self.skipTest("needs a case-insensitive disk")
        parent, last = os.path.split(self.root)
        area = sa.FileArea(os.path.join(parent, last.swapcase()))
        self.assertIn("docs", [e["name"] for e in area.listing("")["entries"]])
        area.mkdir("docs", "made")
        self.assertTrue(os.path.isdir(os.path.join(self.root, "docs", "made")))


class ScopedReviewTests(Tree):
    def test_a_name_ending_in_deleted_is_an_ordinary_name(self):
        os.makedirs(os.path.join(self.root, "old (deleted)"))
        with open(os.path.join(self.root, "old (deleted)", "f.txt"), "w") as f:
            f.write("hi")
        self.assertEqual([e["name"] for e in self.area.listing("old (deleted)")["entries"]],
                         ["f.txt"])
        self.assertEqual(self.area.read_text("old (deleted)/f.txt")["text"], "hi")

    def test_too_deep_deletes_nothing(self):
        proj = os.path.join(self.root, "proj")
        os.makedirs(os.path.join(proj, "a"))
        with open(os.path.join(proj, "a", "keep.txt"), "w") as f:
            f.write("k")
        os.makedirs(os.path.join(proj, "z", *(["d"] * 70)))
        from unittest import mock
        real = os.listdir
        with mock.patch.object(os, "listdir", side_effect=lambda p: sorted(real(p))):
            self.refused(self.area.delete, "proj", codes=("too_deep",))  # "a" comes first
        self.assertTrue(os.path.exists(os.path.join(proj, "a", "keep.txt")))


class ThirdReviewTests(Tree):
    def test_listing_says_whether_the_disk_ignores_case(self):
        self.assertIs(self.area.listing("")["fold_case"], case_insensitive(self.root))

    def test_a_swap_during_the_depth_walk_is_a_change(self):
        import errno
        for code in (errno.ELOOP, errno.ENOTDIR):
            err = sa.files_os_error(OSError(code, "x"))
            self.assertEqual((err.status, err.code), (409, "changed"))

    def test_zero_links_alone_is_not_refused(self):
        from unittest import mock
        real = os.fstat

        def no_links(fd):
            st = real(fd)
            return os.stat_result((st.st_mode, st.st_ino, st.st_dev, 0) + tuple(st)[4:])
        with mock.patch.object(os, "fstat", side_effect=no_links):
            self.assertIn("docs", [e["name"] for e in self.area.listing("")["entries"]])
