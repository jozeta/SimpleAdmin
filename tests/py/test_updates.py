"""Updates step 1: the parsers for each tool, the sources found, the background check and the
Security section's item. No real tool runs: every command is faked."""
import os
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import load_built_python

sa = load_built_python()
FIX = Path(__file__).parent / "fixtures"

APT = """Listing...
WARNING: apt does not have a stable CLI interface. Use with caution in scripts.

libssl3/jammy-updates,jammy-security 3.0.2-0ubuntu1.18 amd64 [upgradable from: 3.0.2-0ubuntu1.15]
tzdata/jammy-updates 2024a-0ubuntu0.22.04.1 all [upgradable from: 2023c-0ubuntu0.22.04.2]
"""

DNF = """
kernel.x86_64                        6.8.9-300.fc40          updates
openssl-libs.x86_64                  1:3.2.1-2.fc40          updates
openssl-libs.i686                    1:3.2.1-2.fc40          updates
Obsoleting Packages
grub2-tools.x86_64                   1:2.06-121.fc40         updates
"""

PACMAN = """linux 6.8.9.arch1-1 -> 6.9.1.arch1-1
firefox 125.0.3-1 -> 126.0-1 [ignored]
"""

ZYPPER = """S | Repository | Name   | Current Version | Available Version | Arch
--+------------+--------+-----------------+-------------------+-------
v | Main       | bash   | 5.2.15-1.1      | 5.2.21-1.1        | x86_64
v | Main       | curl   | 8.6.0-1.1       | 8.7.1-1.1         | x86_64
"""

BREW = """{"formulae": [
  {"name": "bash", "installed_versions": ["5.3.15"], "current_version": "5.3.20",
   "pinned": false, "pinned_version": null},
  {"name": "node", "installed_versions": ["22.1"], "current_version": "23.0",
   "pinned": true, "pinned_version": "22.1"}],
 "casks": [{"name": "firefox", "installed_versions": ["125.0"], "current_version": "126.0"}]}
"""


class ParserTests(unittest.TestCase):
    def test_softwareupdate_real_output(self):
        got = sa.parse_softwareupdate((FIX / "softwareupdate_list.txt").read_text())
        self.assertEqual([u["id"] for u in got],
                         ["Command Line Tools for Xcode 27.3-27.3", "macOS 27.3-26C62"])
        self.assertEqual(got[1]["name"], "macOS 27.3")
        self.assertEqual(got[1]["available"], "27.3")
        self.assertEqual([u["restart"] for u in got], [False, True])
        self.assertEqual(sa.parse_softwareupdate("Software Update Tool\n\nNo new software "
                                                 "available.\n"), [])

    def test_apt(self):
        got = sa.parse_apt(APT)
        self.assertEqual([(u["name"], u["current"], u["available"], u["security"]) for u in got],
                         [("libssl3", "3.0.2-0ubuntu1.15", "3.0.2-0ubuntu1.18", True),
                          ("tzdata", "2023c-0ubuntu0.22.04.2", "2024a-0ubuntu0.22.04.1",
                           False)])

    def test_dnf_joins_a_long_name_wrapped_onto_its_own_line(self):
        text = ("kernel-modules-extra-matched-long.x86_64\n"
                "                                     6.8.9-300.fc40          updates\n"
                "bash.x86_64                          5.2.26-3.fc40           updates\n")
        self.assertEqual([(u["name"], u["available"]) for u in sa.parse_dnf(text)],
                         [("kernel-modules-extra-matched-long", "6.8.9-300.fc40"),
                          ("bash", "5.2.26-3.fc40")])

    def test_dnf_stops_at_obsoleting_and_lists_a_name_once(self):
        got = sa.parse_dnf(DNF)
        self.assertEqual([(u["name"], u["available"]) for u in got],
                         [("kernel", "6.8.9-300.fc40"), ("openssl-libs", "1:3.2.1-2.fc40")])

    def test_pacman_leaves_out_ignored(self):
        got = sa.parse_pacman(PACMAN)
        self.assertEqual([(u["name"], u["current"], u["available"]) for u in got],
                         [("linux", "6.8.9.arch1-1", "6.9.1.arch1-1")])

    def test_zypper(self):
        got = sa.parse_zypper(ZYPPER)
        self.assertEqual([(u["name"], u["current"], u["available"]) for u in got],
                         [("bash", "5.2.15-1.1", "5.2.21-1.1"), ("curl", "8.6.0-1.1", "8.7.1-1.1")])

    def test_brew_leaves_out_pinned(self):
        got = sa.parse_brew_outdated(BREW)
        self.assertEqual([(u["name"], u["current"], u["available"]) for u in got],
                         [("bash", "5.3.15", "5.3.20"), ("firefox", "125.0", "126.0")])
        for bad in ("not json", "[]", '{"formulae": 3}'):
            if bad == '{"formulae": 3}':
                self.assertEqual(sa.parse_brew_outdated(bad), [])
            else:
                with self.assertRaises(sa.UpdatesError):
                    sa.parse_brew_outdated(bad)


class Tools:
    """A fake runner: argv[0] basename (and argv[1]) -> (code, out, err), or an exception."""

    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def __call__(self, argv, env, timeout):
        self.calls.append((argv, env))
        key = argv[0].rsplit("/", 1)[-1] + " " + (argv[1] if len(argv) > 1 else "x")
        answer = self.answers.get(key, (0, "", ""))
        if isinstance(answer, Exception):
            raise answer
        return answer


class InlineThread:
    def __init__(self, target, daemon=None, name=None):
        self.target = target

    def start(self):
        self.target()


class SourceTests(unittest.TestCase):
    def test_linux_sources(self):
        tools = {"apt-get", "apt", "dnf", "pacman", "zypper"}
        got = sa.update_sources("linux", False, lambda n: n if n in tools else None, "/home/me")
        self.assertEqual([s["id"] for s in got], ["apt", "dnf", "pacman", "zypper"])
        apt = got[0]
        self.assertIsNone(apt["refresh"])  # refreshing needs root
        self.assertIn("weren't refreshed", apt["note"])
        self.assertEqual(sa.update_sources("linux", True, lambda n: n if n in tools else None,
                                           "/root")[0]["refresh"], ["apt-get", "update", "-q"])
        self.assertEqual(got[2]["list"], ["pacman", "-Qu"])
        with_cu = sa.update_sources("linux", False,
                                    lambda n: n if n in tools | {"checkupdates"} else None, "/")
        self.assertEqual(with_cu[2]["list"], ["checkupdates"])

    def test_another_users_homebrew_isnt_run(self):
        have = {"/usr/local/bin/brew"}
        got = sa.update_sources("darwin", False, lambda n: n if n in have else None, "/Users/a",
                                trusted=lambda path, uid: False, uid=501)
        self.assertTrue(got[0]["skip"])
        self.assertIn("another user", got[0]["note"])

    def test_this_users_homebrew_is_found_after_another_users(self):
        have = {"/opt/homebrew/bin/brew", "/usr/local/bin/brew"}
        got = sa.update_sources("darwin", False, lambda n: n if n in have else None, "/Users/b",
                                trusted=lambda path, uid: not path.startswith("/opt"),
                                uid=502)
        self.assertFalse(got[0]["skip"])
        self.assertEqual(got[0]["list"][0], "/usr/local/bin/brew")

    def test_mac_sources_and_brew(self):
        have = {"softwareupdate", "/opt/homebrew/bin/brew"}
        got = sa.update_sources("darwin", False, lambda n: n if n in have else None, "/Users/me",
                                trusted=lambda path, uid: uid == 501, uid=501)
        self.assertEqual([s["id"] for s in got], ["softwareupdate", "brew"])
        brew = got[1]
        self.assertEqual(brew["env"]["HOME"], "/Users/me")
        self.assertEqual(brew["env"]["HOMEBREW_NO_AUTO_UPDATE"], "1")
        self.assertTrue(brew["env"]["PATH"].startswith("/opt/homebrew/bin:"))
        self.assertFalse(brew["skip"])
        as_root = sa.update_sources("darwin", True, lambda n: n if n in have else None, "/var/root")
        self.assertTrue(as_root[1]["skip"])
        self.assertIn("root", as_root[1]["note"])


def st(kind, mode, uid, gid=20):
    return os.stat_result((kind | mode, 0, 0, 1, uid, gid, 0, 0, 0, 0))


DIR, REG, LNK = 0o040000, 0o100000, 0o120000


class BrewTrustTests(unittest.TestCase):
    """Homebrew runs as this user only when no other account (bar root and administrators) can
    change what runs: the file, its link, and every folder above either."""

    def tree(self, **changes):
        t = {"/": st(DIR, 0o755, 0, 0), "/opt": st(DIR, 0o755, 0, 0),
             "/opt/homebrew": st(DIR, 0o755, 501, 80),
             "/opt/homebrew/bin": st(DIR, 0o775, 501, 80),  # group admin may write: as installed
             "/opt/homebrew/bin/brew": st(REG, 0o755, 501, 80),
             "/usr": st(DIR, 0o755, 0, 0), "/usr/local": st(DIR, 0o755, 0, 0),
             "/usr/local/bin": st(DIR, 0o755, 0, 0),
             "/usr/local/bin/brew": st(LNK, 0o777, 501, 80),  # a link's own mode means nothing
             "/usr/local/Homebrew": st(DIR, 0o755, 501, 80),
             "/usr/local/Homebrew/bin": st(DIR, 0o755, 501, 80),
             "/usr/local/Homebrew/bin/brew": st(REG, 0o755, 501, 80)}
        for repo in ("/opt/homebrew", "/usr/local/Homebrew"):  # the code brew runs
            t[repo + "/Library"] = st(DIR, 0o755, 501, 80)
            t[repo + "/Library/Homebrew"] = st(DIR, 0o755, 501, 80)
            t[repo + "/Library/Homebrew/brew.sh"] = st(REG, 0o644, 501, 80)
        t.update(changes)
        return t

    def ok(self, path, tree, uid=501, links=None, own_gids=frozenset()):
        links = links or {"/usr/local/bin/brew": "../Homebrew/bin/brew"}

        def lstat(p):
            if p not in tree:
                raise FileNotFoundError(p)
            return tree[p]

        def readlink(p):
            if p not in links:
                raise OSError(22, "not a link")
            return links[p]
        return sa.brew_trusted(path, uid, lstat=lstat, readlink=readlink, admin_gids={0, 80},
                               own_gids=own_gids)

    def test_this_users_homebrew(self):
        self.assertTrue(self.ok("/opt/homebrew/bin/brew", self.tree()))
        self.assertTrue(self.ok("/usr/local/bin/brew", self.tree()))

    def test_another_users_file_or_folder(self):
        self.assertFalse(self.ok("/opt/homebrew/bin/brew", self.tree(), uid=502))
        self.assertFalse(self.ok("/opt/homebrew/bin/brew", self.tree(
            **{"/opt/homebrew": st(DIR, 0o755, 502, 20)})))

    def test_a_link_another_user_owns_or_can_swap(self):
        # bob's link to a file alice owns: he can point it elsewhere after the check
        self.assertFalse(self.ok("/usr/local/bin/brew", self.tree(
            **{"/usr/local/bin/brew": st(LNK, 0o777, 502, 20)})))
        self.assertFalse(self.ok("/usr/local/bin/brew", self.tree(
            **{"/usr/local/bin": st(DIR, 0o775, 502, 20)})))
        # the link is alice's, its target bob's
        self.assertFalse(self.ok("/usr/local/bin/brew", self.tree(
            **{"/usr/local/Homebrew/bin": st(DIR, 0o755, 502, 20)})))

    def test_every_link_on_the_way_is_checked(self):
        # /usr/local/Homebrew is itself a link, owned by bob: he could point it elsewhere
        links = {"/usr/local/bin/brew": "../Homebrew/bin/brew", "/usr/local/Homebrew": "/srv/hb"}
        tree = self.tree(**{"/usr/local/Homebrew": st(LNK, 0o755, 502, 20),
                            "/srv": st(DIR, 0o755, 0, 0), "/srv/hb": st(DIR, 0o755, 501, 80),
                            "/srv/hb/bin": st(DIR, 0o755, 501, 80),
                            "/srv/hb/bin/brew": st(REG, 0o755, 501, 80),
                            "/srv/hb/Library": st(DIR, 0o755, 501, 80),
                            "/srv/hb/Library/Homebrew": st(DIR, 0o755, 501, 80),
                            "/srv/hb/Library/Homebrew/brew.sh": st(REG, 0o644, 501, 80)})
        self.assertFalse(self.ok("/usr/local/bin/brew", tree, links=links))
        tree["/usr/local/Homebrew"] = st(LNK, 0o755, 501, 20)  # alice's own link: fine
        self.assertTrue(self.ok("/usr/local/bin/brew", tree, links=links))
        # a loop of links is refused, not followed for ever
        self.assertFalse(self.ok("/usr/local/bin/brew", self.tree(**{
            "/usr/local/bin/brew": st(LNK, 0o755, 501, 80)}),
            links={"/usr/local/bin/brew": "brew"}))

    def test_the_homebrew_code_it_runs_is_checked(self):
        for rel in ("/Library", "/Library/Homebrew", "/Library/Homebrew/brew.sh"):
            kind = REG if rel.endswith(".sh") else DIR
            self.assertFalse(self.ok("/opt/homebrew/bin/brew", self.tree(
                **{"/opt/homebrew" + rel: st(kind, 0o755, 502, 20)})), rel)
            self.assertFalse(self.ok("/opt/homebrew/bin/brew", self.tree(
                **{"/opt/homebrew" + rel: st(kind, 0o757, 501, 80)})), rel)
        t = self.tree()
        del t["/opt/homebrew/Library/Homebrew/brew.sh"]
        self.assertFalse(self.ok("/opt/homebrew/bin/brew", t))  # not Homebrew as it should be

    def test_taps_and_brew_env_are_checked_when_there(self):
        brew = "/opt/homebrew/bin/brew"
        taps = "/opt/homebrew/Library/Taps"
        env = "/opt/homebrew/etc/homebrew/brew.env"
        self.assertTrue(self.ok(brew, self.tree()))  # neither there: fine
        self.assertTrue(self.ok(brew, self.tree(**{taps: st(DIR, 0o755, 501, 80)})))
        self.assertFalse(self.ok(brew, self.tree(**{taps: st(DIR, 0o755, 502, 20)})))
        there = {"/opt/homebrew/etc": st(DIR, 0o755, 501, 80),
                 "/opt/homebrew/etc/homebrew": st(DIR, 0o755, 501, 80)}
        self.assertTrue(self.ok(brew, self.tree(**there, **{env: st(REG, 0o644, 501, 80)})))
        self.assertFalse(self.ok(brew, self.tree(**there, **{env: st(REG, 0o666, 501, 80)})))
        self.assertFalse(self.ok(brew, self.tree(**there, **{env: st(REG, 0o644, 502, 20)})))
        # missing, but its folder is another user's: they could put one there
        self.assertFalse(self.ok(brew, self.tree(**dict(
            there, **{"/opt/homebrew/etc/homebrew": st(DIR, 0o755, 502, 20)}))))

    def test_the_prefix_of_the_path_as_given_counts_too(self):
        # /usr/local/bin/brew's prefix is /usr/local, whatever the link leads to
        self.assertFalse(self.ok("/usr/local/bin/brew", self.tree(
            **{"/usr/local/etc": st(DIR, 0o777, 0, 0)})))
        self.assertTrue(self.ok("/usr/local/bin/brew", self.tree(
            **{"/usr/local/etc": st(DIR, 0o755, 0, 0)})))

    def test_an_error_other_than_missing_refuses(self):
        tree = self.tree()

        def lstat(p):
            if p == "/opt/homebrew/Library/Taps":
                raise PermissionError(13, "denied")
            if p not in tree:
                raise FileNotFoundError(p)
            return tree[p]
        self.assertFalse(sa.brew_trusted("/opt/homebrew/bin/brew", 501, lstat=lstat,
                                         readlink=lambda p: "", admin_gids={0, 80}))

    def test_folders_others_or_a_plain_group_can_write(self):
        self.assertFalse(self.ok("/opt/homebrew/bin/brew", self.tree(
            **{"/opt/homebrew/bin": st(DIR, 0o1777, 0, 0)})))  # sticky, like /tmp: still not
        self.assertFalse(self.ok("/opt/homebrew/bin/brew", self.tree(
            **{"/opt/homebrew/bin": st(DIR, 0o775, 501, 20)})))  # staff, not admin
        self.assertFalse(self.ok("/opt/homebrew/bin/brew", self.tree(
            **{"/opt/homebrew/bin/brew": st(REG, 0o757, 501, 80)})))

    def test_not_a_program_or_gone(self):
        self.assertFalse(self.ok("/opt/homebrew/bin/brew", self.tree(
            **{"/opt/homebrew/bin/brew": st(REG, 0o644, 501, 80)})))
        self.assertFalse(self.ok("/opt/homebrew/bin/brew", self.tree(
            **{"/opt/homebrew/bin/brew": st(DIR, 0o755, 501, 80)})))
        t = self.tree()
        del t["/opt/homebrew/bin/brew"]
        self.assertFalse(self.ok("/opt/homebrew/bin/brew", t))

    def test_a_private_group_of_this_user_may_write(self):
        # Linuxbrew's installer makes its folders ug=rwx with the user's own group
        brew = "/opt/homebrew/bin/brew"
        tree = self.tree(**{"/opt/homebrew/bin": st(DIR, 0o775, 501, 1001)})
        self.assertFalse(self.ok(brew, tree))
        self.assertTrue(self.ok(brew, tree, own_gids={1001}))

    def test_which_groups_are_this_users_own(self):
        # only a user private group in the local files themselves (never a directory's): named
        # after the user, their primary group there, one line for it, no other member, and
        # nobody else's primary group
        passwd = ("root:x:0:0:root:/root:/bin/bash\n"
                  "alice:x:1001:1001:Alice:/home/alice:/bin/bash\n"
                  "bob:x:1002:1002::/home/bob:/bin/bash\n"
                  "carol:x:1003:100::/home/carol:/bin/bash\n"
                  "erin:x:1005:1005::/home/erin:/bin/bash\n"
                  "frank:x:1006:1006::/home/frank:/bin/bash\n"
                  "gina:x:1007:1007::/home/gina:/bin/bash\n"
                  "hal:x:1008:1007::/home/hal:/bin/bash\n")
        group = ("root:x:0:\nalice:x:1001:\nbob:x:1002:bob,alice\nusers:x:100:\n"
                 "devs:x:1005:\nfrank:x:1006:\nfrank2:x:1006:\ngina:x:1007:\n")
        nss = "# local only\npasswd: files\ngroup:  files [SUCCESS=merge]\n"
        files = {"/etc/passwd": passwd, "/etc/group": group, "/etc/nsswitch.conf": nss}

        def nss_group(gid):  # what the system's lookup says: here the same as the file
            for line in files["/etc/group"].split("\n"):
                f = line.split(":")
                if len(f) >= 3 and f[2] == str(gid):
                    return mock.Mock(gr_name=f[0], gr_mem=[m for m in (f[3:] or [""])[0]
                                                           .split(",") if m])
            raise KeyError(gid)

        def own(uid, platform="linux", files=files, getgrgid=nss_group):
            def read(path):
                if path not in files:
                    raise FileNotFoundError(path)
                return files[path]
            return sa.brew_own_gids(uid, read=read, platform=platform, getgrgid=getgrgid)
        self.assertEqual(own(1001), {1001})  # alice's own group, in the local files
        self.assertEqual(own(1001, "darwin"), set())  # macOS: only the admin-group rule
        self.assertEqual(own(1002), set())   # alice is a member too
        self.assertEqual(own(1003), set())   # "users": not named after carol
        self.assertEqual(own(1005), set())   # "devs": not named after erin
        self.assertEqual(own(1006), set())   # two lines with that number
        self.assertEqual(own(1007), set())   # hal's primary group as well
        self.assertEqual(own(4242), set())   # a directory account: not in /etc/passwd
        # alice's group not in /etc/group (from a directory): no
        self.assertEqual(own(1001, files={"/etc/passwd": passwd,
                                          "/etc/group": "root:x:0:\n"}), set())
        self.assertEqual(own(1001, files={"/etc/passwd": passwd,
                                          "/etc/nsswitch.conf": nss}), set())  # no /etc/group
        # lines end at \n only: U+2028 inside a field doesn't make a second line
        split = "alice:x:1001:\nbob:x:1009:a\u2028alice:x:1001:\n"
        self.assertEqual(own(1001, files={"/etc/passwd": passwd, "/etc/nsswitch.conf": nss,
                                          "/etc/group": split},
                             getgrgid=lambda g: mock.Mock(gr_name="alice", gr_mem=[])), {1001})

    def test_the_private_group_rule_needs_local_accounts_only(self):
        passwd = "alice:x:1001:1001::/home/alice:/bin/bash\n"
        group = "alice:x:1001\n"  # no members field: no members

        def P(name, uid, gid):
            return mock.Mock(pw_name=name, pw_uid=uid, pw_gid=gid)

        def G(name, gid, mem=()):
            return mock.Mock(gr_name=name, gr_gid=gid, gr_mem=list(mem))

        def not_asked():
            raise AssertionError("enumerated without systemd")

        def own(nss=None, passwd=passwd, group=group,
                nss_group=lambda g: mock.Mock(gr_name="alice", gr_mem=[]),
                getpwall=not_asked, getgrall=not_asked):
            files = {"/etc/passwd": passwd, "/etc/group": group}
            if nss is not None:
                files["/etc/nsswitch.conf"] = nss

            def read(path):
                if path not in files:
                    raise FileNotFoundError(path)
                return files[path]
            return sa.brew_own_gids(1001, read=read, platform="linux", getgrgid=nss_group,
                                    getpwall=getpwall, getgrall=getgrall)
        local = "passwd: files\ngroup: files\n"
        self.assertEqual(own(local), {1001})
        self.assertEqual(own(local + "initgroups: files\n"), {1001})
        self.assertEqual(own("passwd: files [NOTFOUND=return]\ngroup: files\n"), {1001})
        for nss in (None, "passwd: files sss\ngroup: files sss\n",
                    "passwd: files\ngroup: files ldap\n", "passwd: compat\ngroup: compat\n",
                    "passwd: files\n", "passwd: files nis\ngroup: files\n",
                    local + "initgroups: files sss\n",
                    # systemd alone, or before files
                    local + "initgroups: systemd\n", "passwd: systemd files\ngroup: files\n",
                    "passwd: files systemd sss\ngroup: files\n",
                    # a second line: which one counts isn't ours to guess
                    local + "passwd: files\n", local + "group: files\n",
                    local + "initgroups: files\ninitgroups: files\n"):
            self.assertEqual(own(nss), set(), nss)
        # files systemd (as Debian, Ubuntu and Arch ship): the userdb accounts are enumerated too
        stock = ("passwd: files systemd\ngroup: files [SUCCESS=merge] systemd\n"
                 "initgroups: files systemd\n")
        users = [P("alice", 1001, 1001), P("root", 0, 0)]
        groups = [G("alice", 1001), G("root", 0)]
        self.assertEqual(own(stock, getpwall=lambda: users, getgrall=lambda: groups), {1001})
        self.assertEqual(own(stock, getpwall=lambda: users + [P("svc", 61000, 1001)],
                             getgrall=lambda: groups), set())  # a userdb account shares it
        self.assertEqual(own(stock, getpwall=lambda: users,
                             getgrall=lambda: groups + [G("alice-ext", 1001)]), set())
        self.assertEqual(own(stock, getpwall=lambda: users,
                             getgrall=lambda: [G("alice", 1001, ["bob"]), G("root", 0)]), set())

        def broken():
            raise OSError("userdb unreachable")
        self.assertEqual(own(stock, getpwall=broken, getgrall=lambda: groups), set())
        # numbers: ASCII digits only, 0 to 4294967294
        for bad in ("１００１", "+1001", " 1001", "1001 ", "-1", "4294967295",
                    str(2 ** 32 + 1000)):
            self.assertEqual(own(local, passwd=passwd + f"zed:x:{bad}:1001::/:/bin/sh\n"),
                             set(), bad)
            self.assertEqual(own(local, passwd=passwd + f"zed:x:1009:{bad}::/:/bin/sh\n"),
                             set(), bad)
            self.assertEqual(own(local, group=group + f"zed:x:{bad}:\n"), set(), bad)
        self.assertEqual(own(local, passwd=passwd + "zed:x:4294967294:0::/:/bin/sh\n"),
                         {1001})
        # fail closed on a line that can't be read, or a NIS +/- line
        self.assertEqual(own(local, passwd=passwd + "bad:x:5\n"), set())
        self.assertEqual(own(local, group=group + "bad:x\n"), set())
        self.assertEqual(own(local, passwd=passwd + "+@netgroup::::::\n"), set())
        self.assertEqual(own(local, group=group + "-staff\n"), set())
        self.assertEqual(own(local, passwd="# comment\n\n" + passwd), {1001})
        # the system's own lookup must agree: same name, no other members
        self.assertEqual(own(local, nss_group=lambda g: mock.Mock(gr_name="staff", gr_mem=[])),
                         set())
        self.assertEqual(own(local, nss_group=lambda g: mock.Mock(gr_name="alice",
                                                                  gr_mem=["bob"])), set())

        def missing(g):
            raise KeyError(g)
        self.assertEqual(own(local, nss_group=missing), set())

    def test_a_broken_ownership_check_never_stops_the_check(self):
        def lstat(p):
            raise OverflowError("an odd number")
        self.assertFalse(sa.brew_trusted("/opt/homebrew/bin/brew", 501, lstat=lstat,
                                         readlink=lambda p: "", admin_gids={0}, own_gids=set()))
        # a gid past 32 bits in /etc/passwd: no exception, nothing accepted
        huge = str(2 ** 32 + 1000)
        files = {"/etc/nsswitch.conf": "passwd: files\ngroup: files\n",
                 "/etc/passwd": f"alice:x:1001:{huge}::/home/alice:/bin/sh\n",
                 "/etc/group": f"alice:x:{huge}:\n"}
        self.assertEqual(sa.brew_own_gids(1001, read=files.__getitem__, platform="linux"), set())

        def boom(path, uid):
            raise OverflowError("signed integer is greater than maximum")
        got = sa.update_sources("linux", False, lambda n: n if n in ("apt-get", "apt")
                                or n.endswith("/brew") else None, "/home/me", trusted=boom,
                                uid=1001)
        self.assertEqual([s["id"] for s in got], ["apt", "brew"])
        self.assertTrue(got[1]["skip"])

    def test_admin_groups(self):
        gids = sa.brew_admin_gids()
        self.assertIn(0, gids)


class CheckTests(unittest.TestCase):
    def updates(self, answers, platform="linux", have=("apt-get", "apt"), elevated=False,
                reboot=False, checked=True):
        self.tools = Tools(answers)
        u = sa.Updates(elevated=lambda: elevated, run=self.tools,
                       which=lambda n: n if n in have else None, platform=platform,
                       exists=lambda p: reboot and p == "/var/run/reboot-required",
                       home="/home/me", clock=lambda: 1700000000.0, thread=InlineThread)
        if checked:
            u.check()
        return u

    def test_only_check_starts_a_check(self):
        u = self.updates({"apt list": (0, APT, "")}, checked=False)
        self.assertIsNone(u.state()["checked_at"])  # a look never runs a tool
        self.assertEqual(self.tools.calls, [])
        u.check()
        body = u.state()
        self.assertFalse(body["checking"])
        self.assertEqual(body["checked_at"], 1700000000.0)
        self.assertEqual(len(body["sources"][0]["updates"]), 2)
        self.assertIsNone(body["sources"][0]["error"])

    def test_a_failing_tool_is_said_per_source(self):
        u = self.updates({"apt list": (100, "", "E: Could not open lock file\n"),
                          "dnf -q": subprocess.TimeoutExpired(["dnf"], 300)},
                         have=("apt-get", "apt", "dnf"))
        sources = u.state()["sources"]
        self.assertEqual(sources[0]["error"], "E: Could not open lock file")
        self.assertIn("didn't answer within 300 s", sources[1]["error"])

    def test_exit_codes_per_tool(self):
        failed = self.updates({"checkupdates x": (1, "", "==> ERROR: Cannot fetch updates")},
                              have=("pacman", "checkupdates"))
        self.assertIn("Cannot fetch updates", failed.state()["sources"][0]["error"])
        none = self.updates({"checkupdates x": (2, "", "")}, have=("pacman", "checkupdates"))
        self.assertIsNone(none.state()["sources"][0]["error"])
        qu = self.updates({"pacman -Qu": (1, "", "")}, have=("pacman",))
        self.assertIsNone(qu.state()["sources"][0]["error"])  # -Qu: 1 is "nothing to list"
        cut = self.updates({"zypper --non-interactive": (105, "", "")}, have=("zypper",))
        self.assertIsNotNone(cut.state()["sources"][0]["error"])  # 105: stopped by a signal
        z = self.updates({"zypper --non-interactive": (106, ZYPPER, "Repository 'x' is out of"
                                                       " date")}, have=("zypper",))
        self.assertIsNone(z.state()["sources"][0]["error"])
        self.assertEqual(len(z.state()["sources"][0]["updates"]), 2)

    def test_checkupdates_gets_a_private_database_folder(self):
        # its default, /tmp/checkup-db-<uid>, is a name another local user can take first
        seen = []

        def run(argv, env, timeout):
            folder = env.get("CHECKUPDATES_DB")
            info = os.lstat(folder)
            seen.append((folder, oct(info.st_mode & 0o777), info.st_uid,
                         os.path.isdir(folder) and not os.path.islink(folder)))
            with open(os.path.join(folder, "left"), "w"):
                pass  # checkupdates fills it: all of it goes afterwards
            if len(seen) == 2:
                raise subprocess.TimeoutExpired(argv, timeout)
            return (2, "", "")
        source = next(x for x in sa.update_sources(
            "linux", True, lambda n: n if n in ("pacman", "checkupdates") else None, "/root")
            if x["id"] == "pacman")
        self.assertNotIn("CHECKUPDATES_DB", source["env"])
        for _ in range(2):
            result = sa.check_source(source, run)
        self.assertIn("didn't answer", result["error"])
        self.assertEqual([s[1:] for s in seen], [("0o700", os.geteuid(), True)] * 2)
        self.assertNotEqual(seen[0][0], seen[1][0])  # a new one each time
        for folder, *_ in seen:
            self.assertFalse(os.path.lexists(folder))
        # pacman -Qu, without checkupdates, needs none
        qu = sa.update_sources("linux", True, lambda n: n if n == "pacman" else None, "/root")
        calls = []
        sa.check_source(qu[0], lambda argv, env, timeout: calls.append(env) or (1, "", ""))
        self.assertNotIn("CHECKUPDATES_DB", calls[0])

    def test_a_refresh_that_hangs_is_a_note_and_the_list_still_runs(self):
        for failure in (subprocess.TimeoutExpired(["apt-get"], 300), OSError(2, "No such file")):
            u = self.updates({"apt-get update": failure, "apt list": (0, APT, "")},
                             elevated=True)
            source = u.state()["sources"][0]
            self.assertIsNone(source["error"])
            self.assertEqual(len(source["updates"]), 2)
            self.assertIn("Refreshing the list failed", source["note"])

    def test_a_skipped_source_is_marked_and_not_counted(self):
        u = self.updates({}, platform="darwin", have=("/opt/homebrew/bin/brew",), elevated=True)
        source = u.state()["sources"][0]
        self.assertTrue(source["skipped"])
        self.assertEqual(self.tools.calls, [])
        item = u.summary_check()
        self.assertEqual(item["state"], "unknown")  # nothing was checked: not "up to date"
        self.assertIn("Homebrew", item["detail"])

    def test_dnf_exit_100_means_updates(self):
        u = self.updates({"dnf -q": (100, DNF, "")}, have=("dnf",))
        self.assertEqual(len(u.state()["sources"][0]["updates"]), 2)

    def test_a_failed_refresh_is_a_note(self):
        u = self.updates({"apt-get update": (100, "", "E: network unreachable"),
                          "apt list": (0, APT, "")}, elevated=True)
        source = u.state()["sources"][0]
        self.assertIsNone(source["error"])
        self.assertIn("network unreachable", source["note"])

    def test_restart_needed(self):
        self.assertTrue(self.updates({}, reboot=True).state()["restart_needed"])
        mac = self.updates({"softwareupdate -l": (0, (FIX / "softwareupdate_list.txt")
                                                  .read_text(), "")},
                           platform="darwin", have=("softwareupdate",))
        # an update that will restart isn't one waiting for a restart
        self.assertFalse(mac.state()["restart_needed"])
        item = mac.summary_check()
        self.assertIn("2 updates are waiting. 1 of them restarts the computer.", item["detail"])
        self.assertNotIn("finish installing", item["detail"])

    def test_a_check_while_one_runs_doesnt_start_another(self):
        started = []

        class Held:
            def __init__(self, target, daemon=None, name=None):
                started.append(target)

            def start(self):
                pass
        u = sa.Updates(elevated=lambda: False, run=Tools({}), which=lambda n: None,
                       platform="linux", exists=lambda p: False, home="/", thread=Held)
        self.assertTrue(u.check()["checking"])
        u.check()
        self.assertEqual(len(started), 1)


class SecurityItemTests(CheckTests):
    def test_waiting_updates_need_attention(self):
        item = self.updates({"apt list": (0, APT, "")}).summary_check()
        self.assertEqual((item["id"], item["state"]), ("updates", "attention"))
        self.assertIn("2 updates are waiting (1 for security).", item["detail"])
        self.assertIn("Updates page", item["how"])

    def test_up_to_date(self):
        item = self.updates({"apt list": (0, "Listing...\n", "")}).summary_check()
        self.assertEqual(item["state"], "ok")
        self.assertEqual(item["detail"], "No updates are waiting.")

    def test_a_restart_waiting(self):
        item = self.updates({"apt list": (0, "", "")}, reboot=True).summary_check()
        self.assertEqual(item["state"], "attention")
        self.assertIn("restart", item["detail"])

    def test_not_yet_checked_is_pending(self):
        u = sa.Updates(elevated=lambda: False, run=Tools({}), which=lambda n: None,
                       platform="linux", exists=lambda p: False, home="/",
                       thread=lambda target, daemon, name: type(
                           "T", (), {"start": lambda s: None})())
        self.assertIn("haven't been checked", u.summary_check()["detail"])
        u.check()
        item = u.summary_check()
        self.assertEqual(item["state"], "unknown")
        self.assertIn("Checking for updates", item["detail"])

    def test_a_skipped_tool_is_said_but_doesnt_lower_the_state(self):
        # As root Homebrew is always skipped: a fully updated Mac must still be able to be ok,
        # and the detail must not claim more than was checked.
        u = self.updates({"softwareupdate -l": (0, "No new software available.\n", "")},
                         platform="darwin", have=("softwareupdate", "/opt/homebrew/bin/brew"),
                         elevated=True)
        item = u.summary_check()
        self.assertEqual(item["state"], "ok")
        self.assertIn("No updates are waiting in what was checked.", item["detail"])
        self.assertIn("Homebrew wasn't checked: Homebrew refuses to run as root",
                      item["detail"])

    def test_no_tool(self):
        item = self.updates({}, have=()).summary_check()
        self.assertEqual(item["state"], "unknown")
        self.assertIn("No update tool", item["detail"])

    def test_every_tool_failed(self):
        item = self.updates({"apt list": (1, "", "E: broken")}).summary_check()
        self.assertEqual(item["state"], "unknown")
        self.assertIn("E: broken", item["detail"])


if __name__ == "__main__":
    unittest.main()


# ---- step 2: installing ------------------------------------------------------------------------

class FakeProc:
    """A started install: writes its output to the file it was given, ends with code."""

    def __init__(self, out_fd, text, code, polls=0):
        import os
        os.write(out_fd, text.encode())
        self.code, self.polls = code, polls

    def poll(self):
        if self.polls > 0:
            self.polls -= 1
            return None
        return self.code


class InstallSourceTests(unittest.TestCase):
    def sources(self, platform="linux", have=("apt-get", "apt", "dnf", "pacman", "zypper"),
                elevated=True):
        return {s["id"]: s for s in sa.update_sources(
            platform, elevated, lambda n: n if n in have or n.endswith("/brew") else None,
            "/home/me", trusted=lambda p, u: True, uid=501)}

    def test_commands(self):
        s = self.sources()
        argv, env = sa.install_command(s["apt"], ["libssl3", "tzdata"])
        self.assertEqual(argv[:4], ["apt-get", "install", "--only-upgrade", "-y"])
        self.assertEqual(argv[-2:], ["libssl3", "tzdata"])
        self.assertIn("Dpkg::Options::=--force-confold", argv)  # never asks about a file
        self.assertEqual(env["DEBIAN_FRONTEND"], "noninteractive")
        self.assertEqual(sa.install_command(s["apt"], [])[0][:3], ["apt-get", "upgrade", "-y"])
        self.assertEqual(sa.install_command(s["dnf"], ["kernel"])[0], ["dnf", "upgrade", "-y",
                                                                        "kernel"])
        self.assertEqual(sa.install_command(s["dnf"], [])[0], ["dnf", "upgrade", "-y"])
        self.assertEqual(sa.install_command(s["pacman"], [])[0],
                         ["pacman", "-Syu", "--noconfirm"])
        self.assertEqual(sa.install_command(s["zypper"], ["bash"])[0],
                         ["zypper", "--non-interactive", "update", "bash"])
        mac = self.sources("darwin", have=("softwareupdate",), elevated=False)
        self.assertEqual(sa.install_command(mac["softwareupdate"], ["macOS 27.3-27D60"])[0],
                         ["softwareupdate", "-i", "macOS 27.3-27D60"])
        self.assertEqual(sa.install_command(mac["softwareupdate"], [])[0],
                         ["softwareupdate", "-i", "-a"])
        argv, env = sa.install_command(mac["brew"], ["bash"])
        self.assertEqual(argv[1:], ["upgrade", "bash"])
        self.assertEqual(env["HOMEBREW_NO_AUTO_UPDATE"], "1")

    def test_what_each_source_allows(self):
        s = self.sources()
        self.assertEqual((s["apt"]["can_select"], s["apt"]["needs_root"]), (True, True))
        self.assertEqual((s["pacman"]["can_select"], s["pacman"]["needs_root"]), (False, True))
        mac = self.sources("darwin", have=("softwareupdate",), elevated=False)
        self.assertEqual((mac["brew"]["can_select"], mac["brew"]["needs_root"]), (True, False))


class InstallTests(unittest.TestCase):
    def updates(self, elevated=True, have=("apt-get", "apt"), answers=None, text="Done.\n",
                code=0, polls=0, platform="linux", power=None, say=None, trusted=None):
        self.tools = Tools(answers or {"apt list": (0, APT, "")})
        self.spawned, self.said = [], []

        def spawn(argv, env, out_fd):
            self.spawned.append((argv, env))
            if isinstance(text, Exception):
                raise text
            return FakeProc(out_fd, text, code, polls)
        u = sa.Updates(elevated=lambda: elevated, run=self.tools,
                       which=lambda n: n if n in have else None, platform=platform,
                       exists=lambda p: False, home="/home/me", clock=lambda: 1700000000.0,
                       thread=InlineThread, spawn=spawn, sleep=lambda s: None,
                       say=say or self.said.append,
                       power_pending=power or (lambda: None),
                       brew_trusted=trusted or sa.brew_trusted)
        u.check()
        return u

    def refused(self, u, source, ids, status, code):
        with self.assertRaises(sa.UpdatesError) as cm:
            u.install(source, ids)
        self.assertEqual((cm.exception.status, cm.exception.code), (status, code))
        self.assertEqual(self.spawned, [])

    def test_install_selected_runs_and_records(self):
        u = self.updates(text="Reading package lists...\nSetting up tzdata\n")
        job = u.install("apt", ["tzdata"])
        self.assertEqual(self.spawned[0][0][-1], "tzdata")
        self.assertEqual(job["source"], "apt")
        got = u.job_since(0)
        self.assertEqual(got["job"]["state"], "done")
        self.assertEqual(got["job"]["code"], 0)
        self.assertEqual(got["job"]["ids"], ["tzdata"])
        self.assertEqual([line["text"] for line in got["lines"]],
                         ["Reading package lists...", "Setting up tzdata"])
        self.assertEqual(u.job_since(got["next"])["lines"], [])
        self.assertTrue(any("Installing updates from APT packages: tzdata" in s
                            for s in self.said), self.said)
        self.assertTrue(any("Updates from APT packages installed" in s for s in self.said))
        # the list is checked again afterwards
        self.assertEqual(sum(1 for argv, _ in self.tools.calls if argv[:2] == ["apt", "list"]),
                         2)
        self.assertFalse(u.installing())

    def test_a_failing_install_is_said(self):
        u = self.updates(text="E: Could not get lock\n", code=100)
        u.install("apt", [])
        job = u.job_since(0)["job"]
        self.assertEqual((job["state"], job["code"]), ("failed", 100))
        self.assertTrue(any(s.startswith("Error: installing updates from APT packages")
                            for s in self.said), self.said)

    def test_a_tool_that_cant_start_fails_with_why(self):
        u = self.updates(text=FileNotFoundError(2, "No such file or directory"))
        u.install("apt", [])
        got = u.job_since(0)
        self.assertEqual(got["job"]["state"], "failed")
        self.assertIn("couldn't be started", got["lines"][-1]["text"])

    def test_refusals(self):
        u = self.updates()
        self.refused(u, "dnf", [], 400, "unknown_source")
        self.refused(u, "apt", ["not-listed"], 400, "unknown_update")
        self.refused(u, "apt", "tzdata", 400, "bad_request")
        self.refused(u, "apt", [1], 400, "bad_request")
        self.refused(self.updates(elevated=False), "apt", [], 403, "not_elevated")
        pac = self.updates(have=("pacman",), answers={"pacman -Qu": (0, PACMAN, "")})
        self.refused(pac, "pacman", ["linux"], 400, "select_not_supported")

    def test_before_a_check_and_while_checking(self):
        u = self.updates()
        u._checked_at, u._sources = None, None
        self.refused(u, "apt", [], 409, "not_checked")
        u = self.updates()
        u._checking = True
        self.refused(u, "apt", [], 409, "busy")

    def test_one_job_at_a_time_and_what_it_blocks(self):
        u = self.updates(polls=10 ** 9)  # never ends on its own

        class Later:  # the job thread starts but isn't run
            def __init__(self, target, daemon=None, name=None):
                pass

            def start(self):
                pass
        u._thread = Later
        u.install("apt", [])
        self.assertTrue(u.installing())
        self.assertIn("APT packages", u.busy_reason())
        self.refused(u, "apt", [], 409, "busy")
        calls = len(self.tools.calls)
        body = u.check()  # no check alongside an install: one follows it
        self.assertEqual(len(self.tools.calls), calls)
        self.assertFalse(body["checking"])
        self.assertEqual(body["job"]["state"], "running")

    def test_a_skipped_homebrew_cant_be_installed(self):
        u = self.updates(platform="darwin", have=("/opt/homebrew/bin/brew",), elevated=True)
        self.refused(u, "brew", [], 400, "unknown_source")

    def test_output_is_kept_to_the_newest_lines_and_cleaned(self):
        many = "".join(f"line {i}\n" for i in range(sa.UPDATES_JOB_LINES + 10))
        u = self.updates(text="\x1b[1mbold\x1b[0m\rprogress 50%\n" + many)
        u.install("apt", [])
        got = u.job_since(0)
        self.assertEqual(len(got["lines"]), sa.UPDATES_JOB_LINES)
        self.assertEqual(got["lines"][-1]["text"], f"line {sa.UPDATES_JOB_LINES + 9}")
        self.assertGreater(got["dropped"], 0)
        u = self.updates(text="\x1b[1mbold\x1b[0m\rprogress 50%\n")
        u.install("apt", [])
        self.assertEqual([x["text"] for x in u.job_since(0)["lines"]], ["bold", "progress 50%"])

    def test_not_while_the_computer_is_going_down(self):
        seen = []
        u = None

        def power():
            seen.append(u.installing())  # the job is claimed before Power is asked
            return "restart"
        u = self.updates(power=power)
        self.refused(u, "apt", [], 409, "busy")
        self.assertEqual(seen, [True])
        self.assertFalse(u.installing())
        self.assertIsNone(u.state()["job"])

    def test_a_refusal_keeps_the_last_install_and_its_output(self):
        going = []
        u = self.updates(text="E: broken\n", code=100, power=lambda: going[0] if going else None)
        u.install("apt", [])
        going.append("restart")
        with self.assertRaises(sa.UpdatesError):
            u.install("apt", [])
        got = u.job_since(0)
        self.assertEqual((got["job"]["id"], got["job"]["state"]), (1, "failed"))
        self.assertEqual([x["text"] for x in got["lines"]], ["E: broken"])
        going.clear()
        u.install("apt", [])
        self.assertEqual(u.job_since(0)["job"]["id"], 2)

    def test_a_log_that_fails_doesnt_leave_the_job_running(self):
        def broken(line):
            raise OSError(5, "Input/output error")
        u = self.updates(say=broken)
        u.install("apt", [])
        self.assertEqual(u.job_since(0)["job"]["state"], "done")
        self.assertFalse(u.installing())

    def test_the_idle_timeout_waits_only_so_long(self):
        u = self.updates(polls=10 ** 9)

        class Later:
            def __init__(self, target, daemon=None, name=None):
                pass

            def start(self):
                pass
        u._thread = Later
        u.install("apt", [])
        self.assertTrue(u.holds_idle())
        u._clock = lambda: 1700000000.0 + sa.UPDATES_IDLE_HOLD_S + 1
        self.assertFalse(u.holds_idle())
        self.assertTrue(u.installing())  # still running: Power and Stop still wait

    def test_a_line_without_an_end_is_cut_into_pieces(self):
        u = self.updates(text="x" * (sa.UPDATES_LINE_MAX * 3 + 5) + "\nend\n")
        u.install("apt", [])
        lines = [x["text"] for x in u.job_since(0)["lines"]]
        self.assertEqual([len(x) for x in lines], [sa.UPDATES_LINE_MAX] * 3 + [5, 3])

    def test_ids_are_cleaned_in_the_record(self):
        brew = '{"formulae": [{"name": "a\\nError: forged", "installed_versions": ["1"], ' \
               '"current_version": "2", "pinned": false}], "casks": []}'
        u = self.updates(platform="darwin", have=("/opt/homebrew/bin/brew",), elevated=False,
                         answers={"brew outdated": (0, brew, "")},
                         trusted=lambda path, uid: True)  # this user's brew, also without one
        u._home = "/home/me"
        u.install("brew", ["a\nError: forged"])
        self.assertTrue(self.said)
        self.assertFalse(any("\n" in s for s in self.said), self.said)

    def test_homebrew_is_checked_again_before_an_install(self):
        brew = '{"formulae": [{"name": "a", "installed_versions": ["1"], ' \
               '"current_version": "2", "pinned": false}], "casks": []}'
        mine = [True]
        u = self.updates(platform="darwin", have=("/opt/homebrew/bin/brew",), elevated=False,
                         answers={"brew outdated": (0, brew, "")},
                         trusted=lambda path, uid: mine[0])
        mine[0] = False  # another user's since the check
        self.refused(u, "brew", ["a"], 409, "not_checked")
        mine[0] = True
        u.install("brew", ["a"])
        self.assertEqual(self.spawned[0][0], ["/opt/homebrew/bin/brew", "upgrade", "a"])

    def test_a_second_install_doesnt_count_the_first_ones_lines_as_dropped(self):
        u = self.updates(text="one\ntwo\nthree\n")
        u.install("apt", [])
        u.install("apt", [])
        got = u.job_since(0)
        self.assertEqual(got["job"]["id"], 2)
        self.assertEqual((len(got["lines"]), got["dropped"]), (3, 0))

    def test_the_job_ends_and_the_check_starts_in_one_step(self):
        seen = []
        u = None

        def say(line):  # runs after the job is marked done: a page asking now sees this
            if "installed" in line:
                body = u.state()
                seen.append((body["job"]["state"], body["checking"]))
        u = self.updates(say=say)
        started = []

        class JobInlineCheckLater:  # the install runs at once; the check after it is held
            def __init__(self, target, daemon=None, name=None):
                self.target, self.name = target, name

            def start(self):
                if self.name == "updates-install":
                    self.target()
                else:
                    started.append(self.name)
        u._thread = JobInlineCheckLater
        u.install("apt", [])
        body = u.state()
        self.assertEqual(body["job"]["state"], "done")
        self.assertTrue(body["checking"])
        self.assertEqual(seen, [("done", True)])  # never "done" and not checking: the page stops
        self.assertEqual(started, ["updates-check"])

    def test_no_job_yet(self):
        u = self.updates()
        self.assertEqual(u.job_since(0), {"job": None, "lines": [], "next": 0, "dropped": 0})
        self.assertIsNone(u.state()["job"])
        self.assertIsNone(u.busy_reason())
