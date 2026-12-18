"""Live test of the users backend on this machine. Never runs by itself.

It creates and deletes a real account, so it needs root and an explicit opt-in:

    sudo SA_USERS_LIVE=1 python3 -m unittest tests.live.test_users_live

Everything it makes is named ``sa-test-<6 letters>``; its cleanup deletes only those exact names.
"""

import os
import pwd
import random
import string
import subprocess
import sys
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
        self.accounts = sa.make_accounts()
        self.assertIsNotNone(self.accounts)
        self.name = PREFIX + _random()
        self.group = PREFIX + _random()
        self.password = "Pw-" + _random(12) + "-1"
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        # Only ever the exact accounts this test made.
        for name in (self.name,):
            assert name.startswith(PREFIX)
            try:
                pwd.getpwnam(name)
            except KeyError:
                continue
            self.accounts.backend.delete_user(name, keep_home=False)
        assert self.group.startswith(PREFIX)
        if sys.platform == "darwin":
            cmd = [_tool("dseditgroup"), "-o", "delete", self.group]
        else:
            cmd = [_tool("groupdel"), self.group]
        subprocess.run(cmd, capture_output=True, timeout=30)

    def _make_group(self):
        if sys.platform == "darwin":
            cmd = [_tool("dseditgroup"), "-o", "create", self.group]
        else:
            cmd = [_tool("groupadd"), self.group]
        subprocess.run(cmd, check=True, capture_output=True, timeout=30)

    def _user(self):
        for u in self.accounts.snapshot()["users"]:
            if u["name"] == self.name:
                return u
        self.fail(f"{self.name} is not listed")

    def test_lifecycle(self):
        a = self.accounts
        self._make_group()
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

        a.set_locked(self.name, True, True)
        self.assertIs(self._user()["locked"], True)
        a.set_locked(self.name, False, False)
        self.assertIs(self._user()["locked"], False)

        a.delete(self.name, False)
        self.assertNotIn(self.name, [u["name"] for u in a.snapshot()["users"]])
        self.assertFalse(os.path.exists(home), f"home folder still exists: {home}")


if __name__ == "__main__":
    unittest.main()
