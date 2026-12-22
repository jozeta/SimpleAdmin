"""Live test of the users backend on this machine. Never runs by itself.

It creates and deletes a real account, so it needs root and an explicit opt-in:

    sudo SA_USERS_LIVE=1 python3 -m unittest tests.live.test_users_live

Everything it makes is named ``sa-test-<6 letters>``, chosen so that no user or group by that name
exists yet; its cleanup deletes only the exact user and group this run created. Locking with
"end sessions" runs ``pkill -KILL -u`` / ``loginctl terminate-user`` on the test user only.
"""

import sys
import unittest

if sys.platform == "win32":
    raise unittest.SkipTest("the macOS/Linux server needs pwd and grp, which Windows lacks")

import datetime
import grp
import os
import pwd
import random
import shutil
import string
import subprocess
import sys
import tempfile
import unittest

from tests.helpers import load_built_python

PREFIX = "sa-test-"
_SKIP = "live account test: run as root with SA_USERS_LIVE=1 (it creates a real user)"
_ENABLED = os.environ.get("SA_USERS_LIVE") == "1" and hasattr(os, "geteuid") and os.geteuid() == 0


def _tool(name):
    for d in ("/usr/sbin", "/usr/bin", "/sbin", "/bin"):
        path = os.path.join(d, name)
        if os.path.exists(path):
            return path
    raise unittest.SkipTest(f"{name} not found")


def _random(n=6):
    return "".join(random.SystemRandom().choice(string.ascii_lowercase) for _ in range(n))


@unittest.skipUnless(_ENABLED, _SKIP)
@unittest.skipUnless(sys.platform == "darwin" or sys.platform.startswith("linux"),
                     "no users backend for this system yet")
class UsersLive(unittest.TestCase):
    def setUp(self):
        sa = load_built_python()
        self.state_dir = tempfile.mkdtemp(prefix="sa-live-state-")
        self.addCleanup(shutil.rmtree, self.state_dir, True)
        self.accounts = sa.make_accounts(state_dir=self.state_dir)
        self.assertIsNotNone(self.accounts)
        while True:
            self.name, self.group = PREFIX + _random(), PREFIX + _random()
            if self.name != self.group and not self._taken(self.name) \
                    and not self._taken(self.group):
                break
        self.password = "Pw-" + _random(12) + "-1"
        self._user_made = False
        self._group_made = False
        self._group_cmd = None
        self.addCleanup(self._cleanup)

    @staticmethod
    def _taken(name):
        for lookup in (pwd.getpwnam, grp.getgrnam):
            try:
                lookup(name)
                return True
            except KeyError:
                pass
        return False

    def _cleanup(self):
        # Only ever the exact accounts this run created; each step on its own.
        if self._user_made:
            try:
                assert self.name.startswith(PREFIX)
                try:
                    pwd.getpwnam(self.name)
                except KeyError:
                    pass
                else:
                    self.accounts.backend.delete_user(self.name, keep_home=False)
            except Exception as e:
                print(f"LEFTOVER user {self.name}: {e}", file=sys.stderr)
        if self._group_made:
            try:
                assert self.group.startswith(PREFIX)
                subprocess.run(self._group_cmd, capture_output=True, timeout=30, check=True)
            except Exception as e:
                print(f"LEFTOVER group {self.group}: {e}", file=sys.stderr)

    def _make_group(self):
        if sys.platform == "darwin":
            make = [_tool("dseditgroup"), "-o", "create", self.group]
            self._group_cmd = [_tool("dseditgroup"), "-o", "delete", self.group]
        else:
            make = [_tool("groupadd"), self.group]
            self._group_cmd = [_tool("groupdel"), self.group]
        subprocess.run(make, check=True, capture_output=True, timeout=30)
        self._group_made = True

    def _user(self):
        for u in self.accounts.snapshot()["users"]:
            if u["name"] == self.name:
                return u
        self.fail(f"{self.name} is not listed")

    def _shadow(self):
        """(hash, expire) of the test user from `getent shadow` (Linux only)."""
        out = subprocess.run([_tool("getent"), "shadow", self.name], check=True,
                             capture_output=True, text=True, timeout=30).stdout
        f = out.strip().split(":")
        return f[1], f[7]

    def test_lifecycle(self):
        a = self.accounts
        self._make_group()
        self._user_made = True  # set first: a half-made user must still be cleaned up
        a.create(self.name, "SA Test User", self.password, [])
        user = self._user()
        self.assertEqual(user["full_name"], "SA Test User")
        self.assertFalse(user["locked"])
        home = pwd.getpwnam(self.name).pw_dir

        a.change_groups(self.name, [self.group], [])
        self.assertIn(self.group, self._user()["groups"])
        a.change_groups(self.name, [], [self.group])
        self.assertNotIn(self.group, self._user()["groups"])

        a.reset_password(self.name, "New-" + _random(12) + "-2")

        linux = sys.platform.startswith("linux")
        hash_before = self._shadow()[0] if linux else None
        self.assertEqual(a.set_locked(self.name, True, True), {"sessions_ended": True})
        self.assertIs(self._user()["locked"], True)
        if linux:  # lock is expiry only: the password hash is untouched
            self.assertEqual(self._shadow(), (hash_before, "1"))
        a.set_locked(self.name, False, False)
        self.assertIs(self._user()["locked"], False)
        if linux:  # no expiry before the lock: none after the unlock
            self.assertEqual(self._shadow(), (hash_before, ""))
            # an expiry set before the lock comes back on unlock
            subprocess.run([_tool("usermod"), "-e", "2099-01-01", self.name], check=True,
                           capture_output=True, timeout=30)
            a.set_locked(self.name, True, False)
            self.assertIs(self._user()["locked"], True)
            a.set_locked(self.name, False, False)
            day = (datetime.date(2099, 1, 1) - datetime.date(1970, 1, 1)).days
            self.assertEqual(self._shadow(), (hash_before, str(day)))

        a.delete(self.name, False)
        self.assertNotIn(self.name, [u["name"] for u in a.snapshot()["users"]])
        self.assertFalse(os.path.exists(home), f"home folder still exists: {home}")


if __name__ == "__main__":
    unittest.main()
