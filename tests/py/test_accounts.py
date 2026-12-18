import os
import unittest
from unittest import mock

from tests.helpers import load_built_python

sa = load_built_python()


class ValidationTests(unittest.TestCase):
    def test_validate_name(self):
        for ok in ("alice", "_svc", "a-b_1", "a" * 32):
            self.assertEqual(sa.validate_name(ok), ok)
        for bad in ("Alice", "1abc", "a b", "a" * 33, "", "root;rm", "alice\n", "a" * 32 + "\n"):
            with self.assertRaises(sa.AccountError) as cm:
                sa.validate_name(bad)
            self.assertEqual((cm.exception.status, cm.exception.code), (400, "bad_request"))

    def test_validate_full_name(self):
        self.assertEqual(sa.validate_full_name("Åsa Öberg"), "Åsa Öberg")
        self.assertEqual(sa.validate_full_name("a" * 64), "a" * 64)
        for bad in ("a" * 65, "a:b", "a,b", "a\nb"):
            with self.assertRaises(sa.AccountError) as cm:
                sa.validate_full_name(bad)
            self.assertEqual(cm.exception.status, 400)

    def test_validate_password(self):
        for ok in ("x", "x" * 256, "pa ss:wörd"):
            self.assertEqual(sa.validate_password(ok), ok)
        for bad in ("", "x" * 257, "a\nb", "a\x00b"):
            with self.assertRaises(sa.AccountError) as cm:
                sa.validate_password(bad)
            self.assertEqual((cm.exception.status, cm.exception.code), (400, "bad_request"))

    def test_error_messages_never_echo_password(self):
        for bad in ("secret\nvalue", "s3cret\x00pw", "Zq9" * 100):
            with self.assertRaises(sa.AccountError) as cm:
                sa.validate_password(bad)
            self.assertNotIn(bad, str(cm.exception))
            self.assertNotIn(bad, cm.exception.message)
            self.assertNotIn("s3cret", cm.exception.message)


class RecordTests(unittest.TestCase):
    def test_admin_groups(self):
        self.assertEqual(sa.ADMIN_GROUPS["linux"], ("sudo", "wheel", "admin"))
        self.assertEqual(sa.ADMIN_GROUPS["darwin"], ("admin",))

    def test_to_json(self):
        u = sa.User("a", "A", 501, ["staff"], None, False, False, True)
        self.assertEqual(u.to_json(), {
            "name": "a", "full_name": "A", "id": 501, "groups": ["staff"], "locked": None,
            "admin": False, "system": False, "current": True,
        })
        g = sa.Group("staff", 20, ["a"], False, False)
        self.assertEqual(g.to_json(), {
            "name": "staff", "id": 20, "members": ["a"], "admin": False, "system": False,
        })


class CurrentUserTests(unittest.TestCase):
    def test_current_user_names_includes_sudo_user(self):
        with mock.patch.dict(os.environ, {"SUDO_USER": "alice"}), \
                mock.patch("pwd.getpwuid") as pw:
            pw.return_value.pw_name = "root"
            self.assertEqual(sa.current_user_names(), {"root", "alice"})

    def test_current_user_names_without_sudo_user(self):
        env = {k: v for k, v in os.environ.items() if k != "SUDO_USER"}
        with mock.patch.dict(os.environ, env, clear=True), mock.patch("pwd.getpwuid") as pw:
            pw.return_value.pw_name = "bob"
            self.assertEqual(sa.current_user_names(), {"bob"})
        with mock.patch.dict(os.environ, {"SUDO_USER": ""}), mock.patch("pwd.getpwuid") as pw:
            pw.return_value.pw_name = "bob"
            self.assertEqual(sa.current_user_names(), {"bob"})
