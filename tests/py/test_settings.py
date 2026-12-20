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

    def test_shipped_file_root_is_the_filesystem_root(self):
        from pathlib import Path
        head = (Path(__file__).resolve().parents[2] / "src/templates/head.py").read_text()
        self.assertIn('\nFILE_ROOT = "/"\n', head)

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


class ExtraHostsTests(unittest.TestCase):
    def test_missing_line_means_none(self):
        self.assertEqual(sa.load_settings(base()).extra_hosts, ())

    def test_names_and_addresses_are_normalised(self):
        s = sa.load_settings(base(EXTRA_HOSTS=[
            "Server.Home.ARPA.", "studio.tail1234.ts.net", "nas", "10.8.0.1", "FD00::0:5"]))
        self.assertEqual(s.extra_hosts, (
            "server.home.arpa", "studio.tail1234.ts.net", "nas", "10.8.0.1", "fd00::5"))

    def test_duplicates_kept_once(self):
        s = sa.load_settings(base(EXTRA_HOSTS=["nas", "NAS", "nas."]))
        self.assertEqual(s.extra_hosts, ("nas",))

    def test_invalid_entries_refused(self):
        for bad in ("nas\n", "10.0.0.1\n", " nas", "*.example.com", "host:8443", "https://host",
                    "a,b", "bad name", "-x.com",
                    "x-.com", "", "a..b", "fe80::1%en0", "[fd00::5]", "a" * 64 + ".com",
                    ("a." * 127) + "com", "host/path", "é.com", 5, None):
            with self.assertRaises(sa.SettingsError, msg=repr(bad)) as cm:
                sa.load_settings(base(EXTRA_HOSTS=[bad]))
            self.assertIn("EXTRA_HOSTS", str(cm.exception))

    def test_not_a_list_refused(self):
        with self.assertRaises(sa.SettingsError):
            sa.load_settings(base(EXTRA_HOSTS="nas"))
