"""The permissions editor's backend (src/py/52-files.py, FileArea.chmod and chown): through
folder descriptors, never changing or following a link, special bits kept."""
import sys
import unittest

if sys.platform == "win32":
    raise unittest.SkipTest("the macOS/Linux server needs pwd and grp, which Windows lacks")

import grp
import os
import pwd
import stat
import sys
import unittest
from unittest import mock

from tests.py.test_files import Tree, sa


def counts(changed, skipped=0, hard_links=0):
    return {"changed": changed, "skipped": skipped, "hard_links": hard_links}


def mode(path):
    return stat.S_IMODE(os.lstat(path).st_mode)


class ChmodTests(Tree):
    def test_changes_a_file(self):
        path = os.path.join(self.root, "docs", "a.txt")
        self.assertEqual(self.area.chmod("docs/a.txt", "0640", False), counts(1))
        self.assertEqual(mode(path), 0o640)
        self.area.chmod("docs/a.txt", "755", False)  # three digits work too
        self.assertEqual(mode(path), 0o755)

    def test_changes_a_file_it_cannot_read(self):
        path = os.path.join(self.root, "docs", "a.txt")
        os.chmod(path, 0)
        self.area.chmod("docs/a.txt", "0600", False)
        self.assertEqual(mode(path), 0o600)

    def test_bad_modes(self):
        for bad in ("", "8", "77", "07777x", "12345", "rwx", 755, None, "0o755", " 755"):
            self.refused(self.area.chmod, "docs/a.txt", bad, False, codes=("bad_mode",))

    def test_special_bits_must_stay_as_they_are(self):
        path = os.path.join(self.root, "docs", "a.txt")
        self.refused(self.area.chmod, "docs/a.txt", "4755", False, codes=("special_bits",))
        os.chmod(path, 0o1644)
        self.refused(self.area.chmod, "docs/a.txt", "0644", False, codes=("special_bits",))
        self.area.chmod("docs/a.txt", "1600", False)
        self.assertEqual(mode(path), 0o1600)

    def test_a_link_is_refused_and_its_target_untouched(self):
        before = mode(os.path.join(self.outside, "secret.txt"))
        self.refused(self.area.chmod, "out-link", "0777", False, codes=("is_link",))
        self.refused(self.area.chmod, "docs-link", "0777", True, codes=("is_link",))
        self.assertEqual(mode(os.path.join(self.outside, "secret.txt")), before)
        self.assertNotEqual(mode(os.path.join(self.root, "docs")), 0o777)

    def test_nothing_outside_the_root(self):
        self.refused(self.area.chmod, "out-link/secret.txt", "0777", False)
        self.refused(self.area.chmod, "", "0777", False, codes=("bad_path",))
        self.refused(self.area.chmod, "../outside", "0777", False)

    def test_devices_and_fifos_are_refused(self):
        os.mkfifo(os.path.join(self.root, "pipe"))
        self.refused(self.area.chmod, "pipe", "0600", False, codes=("not_a_file",))

    def test_recursive_changes_everything_inside_and_skips_links(self):
        os.symlink(os.path.join(self.outside, "secret.txt"), os.path.join(self.root, "docs", "s"))
        self.write("docs/deep/x.txt", "x")
        os.mkfifo(os.path.join(self.root, "docs", "deep", "pipe"))
        before = mode(os.path.join(self.outside, "secret.txt"))
        result = self.area.chmod("docs", "0700", True)
        # docs, a.txt, deep, x.txt changed; the link and the FIFO skipped
        self.assertEqual(result, {"changed": 4, "skipped": 2, "hard_links": 0})
        for rel in ("docs", "docs/deep"):
            self.assertEqual(mode(os.path.join(self.root, rel)), 0o700, rel)
        for rel in ("docs/a.txt", "docs/deep/x.txt"):  # files without execute stay without
            self.assertEqual(mode(os.path.join(self.root, rel)), 0o600, rel)
        self.assertEqual(mode(os.path.join(self.outside, "secret.txt")), before)

    def test_recursive_can_take_away_its_own_way_in(self):
        self.write("docs/deep/x.txt", "x")
        result = self.area.chmod("docs", "0600", True)
        self.assertEqual(result["changed"], 4)
        os.chmod(os.path.join(self.root, "docs"), 0o700)
        os.chmod(os.path.join(self.root, "docs", "deep"), 0o700)
        self.assertEqual(mode(os.path.join(self.root, "docs", "deep", "x.txt")), 0o600)

    def test_recursive_can_open_a_folder_it_could_not_read(self):
        if os.geteuid() == 0:
            self.skipTest("root reads every folder")
        self.write("docs/deep/x.txt", "x")
        os.chmod(os.path.join(self.root, "docs", "deep"), 0)
        self.area.chmod("docs", "0750", True)
        self.assertEqual(mode(os.path.join(self.root, "docs", "deep", "x.txt")), 0o640)

    def test_recursive_keeps_each_items_own_special_bits(self):
        self.write("docs/deep/x.txt", "x")
        os.chmod(os.path.join(self.root, "docs", "deep"), 0o1777)
        self.area.chmod("docs", "0755", True)
        self.assertEqual(mode(os.path.join(self.root, "docs", "deep")), 0o1755)

    def test_recursive_refuses_too_many_items_and_changes_nothing(self):
        with mock.patch.object(sa, "MAX_COPY_ENTRIES", 1):
            self.refused(self.area.chmod, "docs", "0700", True, codes=("too_many",))
        self.assertNotEqual(mode(os.path.join(self.root, "docs", "a.txt")), 0o700)

    def test_recursive_stops_at_the_depth_limit(self):
        os.makedirs(os.path.join(self.root, "docs", "deep", "d2", "d3"))
        with mock.patch.object(sa, "MAX_DELETE_DEPTH", 2):
            result = self.area.chmod("docs", "0700", True)
        self.assertEqual(mode(os.path.join(self.root, "docs", "deep")), 0o700)
        self.assertNotEqual(mode(os.path.join(self.root, "docs", "deep", "d2", "d3")), 0o700)
        self.assertGreaterEqual(result["skipped"], 1)

    def test_recursive_files_keep_execute_only_where_they_had_it(self):
        self.write("docs/run.sh", "#!/bin/sh\n")
        os.chmod(os.path.join(self.root, "docs", "run.sh"), 0o700)
        os.chmod(os.path.join(self.root, "docs", "a.txt"), 0o666)
        self.area.chmod("docs", "0751", True)
        self.assertEqual(mode(os.path.join(self.root, "docs")), 0o751)
        self.assertEqual(mode(os.path.join(self.root, "docs", "deep")), 0o751)
        self.assertEqual(mode(os.path.join(self.root, "docs", "run.sh")), 0o751)
        self.assertEqual(mode(os.path.join(self.root, "docs", "a.txt")), 0o640)
        self.area.chmod("docs/a.txt", "0755", False)  # the top item: exactly as chosen
        self.assertEqual(mode(os.path.join(self.root, "docs", "a.txt")), 0o755)

    def test_errors_inside_are_skipped_and_the_walk_goes_on(self):
        self.write("docs/b.txt", "b")
        self.write("docs/deep/x.txt", "x")
        real_stat, real_open = os.stat, os.open

        def stat_(path, *a, **kw):
            if path == "a.txt" and kw.get("dir_fd") is not None:
                raise OSError(5, "Input/output error")
            return real_stat(path, *a, **kw)

        def open_(path, flags, *a, **kw):
            if path == "deep" and kw.get("dir_fd") is not None and flags & sa._O_DIRECTORY:
                raise OSError(40 if sys.platform.startswith("linux") else 62, "Too many links")
            return real_open(path, flags, *a, **kw)
        with mock.patch.object(sa.os, "stat", side_effect=stat_), \
                mock.patch.object(sa.os, "open", side_effect=open_):
            result = self.area.chmod("docs", "0700", True)
        self.assertEqual(result["skipped"], 2)  # a.txt (stat failed), deep (open failed)
        self.assertEqual(mode(os.path.join(self.root, "docs", "b.txt")), 0o600)
        self.assertEqual(mode(os.path.join(self.root, "docs")), 0o700)

    def test_as_root_a_folder_that_wont_open_is_never_changed_by_name(self):
        self.write("docs/deep/x.txt", "x")
        os.chmod(os.path.join(self.root, "docs", "deep"), 0o755)
        real_open = os.open

        def open_(path, flags, *a, **kw):
            if path == "deep" and kw.get("dir_fd") is not None and flags & sa._O_DIRECTORY:
                raise PermissionError(13, "Permission denied")
            return real_open(path, flags, *a, **kw)
        with mock.patch.object(sa.os, "geteuid", return_value=0), \
                mock.patch.object(sa.os, "open", side_effect=open_), \
                mock.patch.object(sa, "_chmod_entry") as by_name:
            result = self.area.chmod("docs", "0700", True)
        by_name.assert_not_called()
        self.assertEqual(mode(os.path.join(self.root, "docs", "deep")), 0o755)
        self.assertGreaterEqual(result["skipped"], 1)

    def test_recursive_never_crosses_onto_another_disk(self):
        self.write("docs/deep/x.txt", "x")
        os.chmod(os.path.join(self.root, "docs", "deep"), 0o755)
        real_stat = os.stat

        def stat_(path, *a, **kw):
            st = real_stat(path, *a, **kw)
            if path == "deep" and kw.get("dir_fd") is not None:
                return os.stat_result((st.st_mode, st.st_ino, st.st_dev + 1) + tuple(st)[3:])
            return st
        with mock.patch.object(sa.os, "stat", side_effect=stat_):
            result = self.area.chmod("docs", "0700", True)
        self.assertEqual(mode(os.path.join(self.root, "docs", "deep")), 0o755)
        self.assertEqual(mode(os.path.join(self.root, "docs", "deep", "x.txt")), 0o644)
        self.assertEqual(result["skipped"], 1)

    def test_a_file_with_recursive_is_just_the_file(self):
        self.assertEqual(self.area.chmod("docs/a.txt", "0600", True), counts(1))


class HardLinkTests(Tree):
    """As root, a file with other names (hard links) could be a system file a user linked into
    their own folder: it is refused at the top and skipped inside, never changed."""

    def setUp(self):
        super().setUp()
        os.link(os.path.join(self.root, "docs", "a.txt"), os.path.join(self.root, "docs", "twin"))
        os.chmod(os.path.join(self.root, "docs", "a.txt"), 0o644)

    def as_root(self):
        return mock.patch.object(sa.os, "geteuid", return_value=0)

    def test_refused_at_the_top_as_root(self):
        with self.as_root():
            err = self.refused(self.area.chmod, "docs/a.txt", "0600", False, codes=("hard_link",))
            self.refused(self.area.chown, "docs/twin", "", grp.getgrgid(os.getgid()).gr_name,
                         False, codes=("hard_link",))
        self.assertEqual(err.status, 409)
        self.assertEqual(mode(os.path.join(self.root, "docs", "a.txt")), 0o644)

    def test_skipped_inside_as_root(self):
        with self.as_root():
            result = self.area.chmod("docs", "0700", True)
        self.assertEqual(result, {"changed": 2, "skipped": 2, "hard_links": 2})  # docs, deep
        self.assertEqual(mode(os.path.join(self.root, "docs", "a.txt")), 0o644)
        self.assertEqual(mode(os.path.join(self.root, "docs", "deep")), 0o700)

    def test_no_restriction_without_root(self):
        if os.geteuid() == 0:
            self.skipTest("runs as root")
        self.area.chmod("docs/a.txt", "0600", False)
        self.assertEqual(mode(os.path.join(self.root, "docs", "a.txt")), 0o600)
        self.assertEqual(self.area.chmod("docs", "0700", True)["hard_links"], 0)


class ChownTests(Tree):
    def test_refused_without_root(self):
        if os.geteuid() == 0:
            self.skipTest("runs as root")
        me = pwd.getpwuid(os.getuid()).pw_name
        err = self.refused(self.area.chown, "docs/a.txt", me, "", False, codes=("not_elevated",))
        self.assertEqual(err.status, 403)

    def test_names_resolve_with_pwd_and_grp(self):
        me = pwd.getpwuid(os.getuid())
        group = grp.getgrgid(os.getgid())
        self.assertEqual(sa.owner_ids(me.pw_name, group.gr_name), (me.pw_uid, group.gr_gid))
        self.assertEqual(sa.owner_ids(me.pw_name, ""), (me.pw_uid, -1))
        self.assertEqual(sa.owner_ids("", group.gr_name), (-1, group.gr_gid))
        self.assertEqual(sa.owner_ids(str(me.pw_uid), ""), (me.pw_uid, -1))  # a number works

    def test_unknown_names_are_refused(self):
        with self.assertRaises(sa.FilesError) as cm:
            sa.owner_ids("no-such-user-sa-test", "")
        self.assertEqual(cm.exception.code, "unknown_user")
        with self.assertRaises(sa.FilesError) as cm:
            sa.owner_ids("", "no-such-group-sa-test")
        self.assertEqual(cm.exception.code, "unknown_group")
        for owner, group in (("", ""), (5, ""), ("a\x00", ""), ("x" * 300, "")):
            with self.assertRaises(sa.FilesError) as cm:
                sa.owner_ids(owner, group)
            self.assertEqual(cm.exception.code, "bad_request")

    def test_as_root_changes_and_skips_links(self):
        # Pretend to be root: chown to our own ids is allowed for anyone, so the real call runs.
        os.symlink(os.path.join(self.outside, "secret.txt"), os.path.join(self.root, "docs", "s"))
        me = pwd.getpwuid(os.getuid()).pw_name
        calls = []
        real = os.chown

        def chown(*args, **kw):
            calls.append((args, kw))
            return real(*args, **kw)
        with mock.patch.object(sa.os, "geteuid", return_value=0), \
                mock.patch.object(sa.os, "chown", side_effect=chown):
            result = self.area.chown("docs", me, "", True)
            self.refused(self.area.chown, "out-link", me, "", False, codes=("is_link",))
        self.assertEqual(result, counts(3, 1))  # docs a.txt deep; link
        for args, kw in calls:
            # Linux changes an O_PATH descriptor through /proc/self/fd/N: the opened object itself
            if str(args[0]).startswith("/proc/self/fd/"):
                continue
            self.assertFalse(kw.get("follow_symlinks", True), args)


class SystemPathTests(unittest.TestCase):
    def test_system_paths(self):
        for p in ("/", "/etc", "/etc/hosts", "/usr/bin/ls", "/private/etc/hosts", "/System/x",
                  "/home", "/Users", "/var", "/boot/grub"):
            self.assertTrue(sa.is_system_path(p), p)
        for p in ("/home/alice/notes.txt", "/Users/bob", "/tmp/x", "/srv/www/index.html",
                  "/etcetera", "/var/www/site"):
            self.assertFalse(sa.is_system_path(p), p)


class InfoSystemFlagTests(Tree):
    def test_info_says_whether_it_is_a_system_file(self):
        self.assertIs(self.area.info("docs/a.txt")["system"], False)
        with mock.patch.object(sa, "is_system_path", return_value=True):
            self.assertIs(self.area.info("docs/a.txt")["system"], True)


if __name__ == "__main__":
    unittest.main()
