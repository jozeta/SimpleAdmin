import unittest

from tests.helpers import load_built_python

sa = load_built_python()


def base(**over):
    ns = {
        "PASSWORD": "pw", "PORT": 8080, "BIND": "127.0.0.1", "HTTPS": False,
        "FILE_ROOT": "~", "IDLE_TIMEOUT_MINUTES": 30, "ALLOWED_NETWORKS": ["private"],
        "SHELL": "", "FEATURES": {}, "STATE_DIR": "~/.simpleadmin",
    }
    ns.update(over)
    return ns


class SettingsTests(unittest.TestCase):
    def test_private_expands(self):
        s = sa.load_settings(base())
        texts = {str(n) for n in s.allowed_networks}
        for want in ("127.0.0.0/8", "::1/128", "10.0.0.0/8", "172.16.0.0/12",
                     "192.168.0.0/16", "169.254.0.0/16", "fe80::/10", "fc00::/7"):
            self.assertIn(want, texts)

    def test_bad_cidr_raises(self):
        with self.assertRaises(sa.SettingsError) as cm:
            sa.load_settings(base(ALLOWED_NETWORKS=["not-a-cidr"]))
        self.assertIn("ALLOWED_NETWORKS", str(cm.exception))

    def test_fractional_idle(self):
        self.assertEqual(sa.load_settings(base(IDLE_TIMEOUT_MINUTES=0.1)).idle_timeout_s, 6.0)

    def test_zero_idle_means_never(self):
        self.assertEqual(sa.load_settings(base(IDLE_TIMEOUT_MINUTES=0)).idle_timeout_s, 0)

    def test_bad_type_raises(self):
        with self.assertRaises(sa.SettingsError):
            sa.load_settings(base(PORT="80"))

    def test_features_default_and_unknown(self):
        s = sa.load_settings(base(FEATURES={"terminal": False}))
        self.assertFalse(s.features["terminal"])
        self.assertTrue(s.features["files"])
        with self.assertRaises(sa.SettingsError) as cm:
            sa.load_settings(base(FEATURES={"bogus": True}))
        self.assertIn("FEATURES", str(cm.exception))

    def test_host_bits_refused(self):
        with self.assertRaises(sa.SettingsError) as cm:
            sa.load_settings(base(ALLOWED_NETWORKS=["192.168.1.5/24"]))
        self.assertIn("ALLOWED_NETWORKS", str(cm.exception))
        self.assertIn("192.168.1.0/24", str(cm.exception))

    def test_empty_paths_default(self):
        s = sa.load_settings(base(FILE_ROOT="", STATE_DIR=""))
        self.assertEqual(s.file_root, sa.Path("~").expanduser())
        self.assertEqual(s.state_dir, sa.Path("~/.simpleadmin").expanduser())

    def test_port_range(self):
        for bad in (0, -1, 65536):
            with self.assertRaises(sa.SettingsError) as cm:
                sa.load_settings(base(PORT=bad))
            self.assertEqual(str(cm.exception), "PORT must be between 1 and 65535")
        for good in (1, 65535):
            self.assertEqual(sa.load_settings(base(PORT=good)).port, good)

    def test_paths_expanded(self):
        s = sa.load_settings(base())
        self.assertNotIn("~", str(s.file_root))
        self.assertNotIn("~", str(s.state_dir))


if __name__ == "__main__":
    unittest.main()


class UsersFeatureTests(unittest.TestCase):
    def test_settings_has_users_feature(self):
        self.assertTrue(sa.load_settings(base()).features["users"])
        self.assertFalse(sa.load_settings(base(FEATURES={"users": False})).features["users"])
