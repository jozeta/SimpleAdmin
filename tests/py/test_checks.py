"""The Security section's checks (src/py/48-checks.py): parsers, then the check list."""
import fnmatch
import unittest

from tests.helpers import load_built_python

sa = load_built_python()


class MacParserTests(unittest.TestCase):
    def test_firewall(self):
        self.assertIs(sa.parse_socketfilterfw("Firewall is enabled. (State = 1)\n"), True)
        self.assertIs(sa.parse_socketfilterfw("Firewall is blocking all non-essential incoming "
                                              "connections. (State = 2)\n"), True)
        self.assertIs(sa.parse_socketfilterfw("Firewall is disabled. (State = 0)\n"), False)
        self.assertIsNone(sa.parse_socketfilterfw(""))

    def test_filevault(self):
        self.assertEqual(sa.parse_fdesetup("FileVault is On.\n"), "on")
        self.assertEqual(sa.parse_fdesetup("FileVault is Off.\n"), "off")
        self.assertEqual(sa.parse_fdesetup(
            "FileVault is Off, but will be enabled after the next restart.\n"), "pending")
        self.assertEqual(sa.parse_fdesetup("Encryption in progress: Percent completed = 40\n"
                                           "FileVault is On.\n"), "on")
        self.assertIsNone(sa.parse_fdesetup("garbage"))

    def test_gatekeeper(self):
        self.assertIs(sa.parse_spctl("assessments enabled\n"), True)
        self.assertIs(sa.parse_spctl("assessments disabled\n"), False)
        self.assertIsNone(sa.parse_spctl(""))

    def test_sip(self):
        self.assertEqual(sa.parse_csrutil("System Integrity Protection status: enabled.\n"), "on")
        self.assertEqual(sa.parse_csrutil("System Integrity Protection status: disabled.\n"), "off")
        self.assertEqual(sa.parse_csrutil(
            "System Integrity Protection status: unknown (Custom Configuration).\n"), "custom")
        self.assertIsNone(sa.parse_csrutil(""))
        self.assertEqual(sa.parse_csrutil(  # macOS 10.x wording
            "System Integrity Protection status: enabled (Custom Configuration).\n"), "custom")

    def test_update_defaults(self):
        text = ("{\n    AutomaticCheckEnabled = 1;\n    AutomaticDownload = 0;\n"
                "    CriticalUpdateInstall = 1;\n    LastResultCode = 2;\n}\n")
        self.assertEqual(sa.parse_defaults_ints(text), {
            "AutomaticCheckEnabled": 1, "AutomaticDownload": 0, "CriticalUpdateInstall": 1,
            "LastResultCode": 2})
        self.assertEqual(sa.parse_defaults_ints(""), {})


    def test_stealth(self):
        self.assertIs(sa.parse_stealth("Firewall stealth mode is on\n"), True)
        self.assertIs(sa.parse_stealth("Stealth mode enabled\n"), True)
        self.assertIs(sa.parse_stealth("Firewall stealth mode is off\n"), False)
        self.assertIs(sa.parse_stealth("Stealth mode disabled\n"), False)
        self.assertIsNone(sa.parse_stealth(""))
        self.assertIsNone(sa.parse_stealth("Must be root to change settings.\n"))

    def test_launchd_services(self):
        self.assertEqual(sa.parse_launchd_system_services(LAUNCHD_SHARING),
                         {"com.openssh.sshd", "com.apple.screensharing", "com.apple.rpmuxd"})
        self.assertIsNone(sa.parse_launchd_system_services(""))
        self.assertIsNone(sa.parse_launchd_system_services("Bad request.\n"))


class LinuxParserTests(unittest.TestCase):
    def test_ufw(self):
        self.assertIs(sa.parse_ufw("Status: active\n\nTo Action From\n"), True)
        self.assertIs(sa.parse_ufw("Status: inactive\n"), False)
        self.assertIsNone(sa.parse_ufw("ERROR: You need to be root to run this script\n"))

    def test_apt_auto_upgrades(self):
        on = 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n'
        self.assertIs(sa.parse_apt_periodic(on), True)
        self.assertIs(sa.parse_apt_periodic(on.replace('Upgrade "1"', 'Upgrade "0"')), False)
        self.assertIs(sa.parse_apt_periodic('// APT::Periodic::Unattended-Upgrade "1";\n'), False)
        self.assertIs(sa.parse_apt_periodic(""), False)
        self.assertIs(sa.parse_apt_periodic('APT::Periodic::Unattended-Upgrade "always";'), True)
        self.assertIs(sa.parse_apt_periodic('APT::Periodic::Unattended-Upgrade "1d";'), True)

    def test_uid0_accounts(self):
        text = ("root:x:0:0:root:/root:/bin/bash\n#toor:x:0:0::/:/bin/sh\n"
                "daemon:x:1:1::/:/usr/sbin/nologin\nbackdoor:x:0:100::/:/bin/sh\n"
                "+::::::\n")
        self.assertEqual(sa.parse_passwd_uid0(text), ["backdoor"])
        self.assertEqual(sa.parse_passwd_uid0("root:x:0:0::/root:/bin/sh\n"), [])
        # the C library reads the number, so these are root too
        self.assertEqual(sa.parse_passwd_uid0("a:x:00:0::/:/bin/sh\nb:x:+0:0::/:/bin/sh\n"
                                              "c:x: 0:0::/:/bin/sh\nd:x:abc:0::/:/bin/sh\n"),
                         ["a", "b", "c"])

    def test_passwd_and_shadow_rows_end_only_at_a_newline(self):
        text = "ba\u2028ck:x:0:0:a\u2029b:/:/bin/sh\n"
        self.assertEqual(sa.parse_passwd_uid0(text), ["ba\u2028ck"])
        self.assertEqual(sa.parse_shadow_empty("gu\x85est::19000:0:99999:7:::\n"), ["gu\x85est"])

    def test_empty_passwords(self):
        text = ("root:$6$abc:19000:0:99999:7:::\nguest::19000:0:99999:7:::\n"
                "daemon:*:19000:0:99999:7:::\nlocked:!:19000::::::\n")
        self.assertEqual(sa.parse_shadow_empty(text), ["guest"])
        self.assertEqual(sa.parse_shadow_empty("+::::::::\n-x::::::::\n"), [])  # NIS lines

    def test_sshd_first_value_wins_and_includes_expand_in_place(self):
        files = {
            "/etc/ssh/sshd_config": "Include /etc/ssh/sshd_config.d/*.conf\n"
                                    "#PasswordAuthentication no\nPasswordAuthentication yes\n"
                                    "PermitRootLogin prohibit-password\n",
            "/etc/ssh/sshd_config.d/50-cloud.conf": "passwordauthentication  no\n",
        }
        got, complete = sa.sshd_settings(
            "/etc/ssh/sshd_config", files.__getitem__,
            lambda pattern: sorted(p for p in files if p.endswith(".conf")))
        self.assertTrue(complete)
        self.assertEqual(got, {"passwordauthentication": "no",
                               "permitrootlogin": "prohibit-password"})

    def test_sshd_stops_at_match(self):
        files = {"/c": "Match User bob\n    PasswordAuthentication no\n"}
        self.assertEqual(sa.sshd_settings("/c", files.__getitem__, lambda p: [])[0], {})

    def test_sshd_match_in_an_include_ends_only_that_file(self):
        files = {"/c": "Include /d/a.conf\nPermitRootLogin yes\n",
                 "/d/a.conf": "PasswordAuthentication no\nMatch Group sftp\n  X y\n"}
        got, complete = sa.sshd_settings("/c", files.__getitem__, lambda p: [p])
        self.assertTrue(complete)
        self.assertEqual(got, {"passwordauthentication": "no", "permitrootlogin": "yes"})

    def test_sshd_equals_form(self):
        files = {"/c": "PasswordAuthentication=no\n"}
        self.assertEqual(sa.sshd_settings("/c", files.__getitem__, lambda p: [])[0],
                         {"passwordauthentication": "no"})

    def test_sshd_unreadable_include_is_incomplete(self):
        def read(path):
            if path.endswith(".conf"):
                raise PermissionError(path)
            return "Include /d/*.conf\nPasswordAuthentication no\n"
        got, complete = sa.sshd_settings("/c", read, lambda p: ["/d/50-cloud-init.conf"])
        self.assertFalse(complete)

    def test_sshd_include_folder_that_cant_be_listed_is_incomplete(self):
        files = {"/c": "Include /d/*.conf\nPasswordAuthentication no\n"}
        _, complete = sa.sshd_settings("/c", files.__getitem__, lambda p: [],
                                       listable=lambda folder: folder != "/d")
        self.assertFalse(complete)
        _, complete = sa.sshd_settings("/c", files.__getitem__, lambda p: [],
                                       listable=lambda folder: True)
        self.assertTrue(complete)

    def test_sshd_self_include_reads_each_file_once(self):
        reads = []

        def read(path):
            reads.append(path)
            return "Include /c /c /c\n"
        sa.sshd_settings("/c", read, lambda p: [p])
        self.assertEqual(reads, ["/c"])

    def test_sshd_file_count_is_capped(self):
        reads = []

        def read(path):
            reads.append(path)
            return f"Include /n{len(reads)}\n"
        _, complete = sa.sshd_settings("/n0", read, lambda p: [p])
        self.assertLessEqual(len(reads), 64)
        self.assertFalse(complete)


def _settings(**over):
    ns = {"PASSWORD": "pw", "PORT": 8443, "BIND": "0.0.0.0", "HTTPS": True, "FILE_ROOT": "~",
          "IDLE_TIMEOUT_MINUTES": 30, "ALLOWED_NETWORKS": ["private"], "SHELL": "",
          "FEATURES": {}, "STATE_DIR": "~/.sa"}
    ns.update(over)
    return sa.load_settings(ns)


class FakeSystem:
    """Commands and files of a pretend computer. A missing entry is a missing tool or file."""

    def __init__(self, commands=None, files=None, elevated=False, unreadable=()):
        self.commands = commands or {}
        self.files = files or {}
        self.elevated = elevated
        self.unreadable = set(unreadable)  # files and folders that exist but can't be read
        self.ran = []

    def run(self, cmd):
        self.ran.append(cmd)
        key = " ".join(cmd)
        if key not in self.commands:
            raise FileNotFoundError(cmd[0])
        return self.commands[key]

    def read(self, path, whole=False):
        if path in self.unreadable:
            raise PermissionError(path)
        if path not in self.files:
            raise FileNotFoundError(path)
        if whole and len(self.files[path]) > 1_000_000:
            raise OSError(f"too large to read whole: {path}")
        return self.files[path]

    def exists(self, path):
        # like os.path.exists under a folder that can't be searched: an unreadable path
        # looks missing, so a check must judge it by the error it gets when reading
        return path in self.files or any(c.split(" ")[0] == path for c in self.commands)

    def listable(self, folder):
        return folder not in self.unreadable

    def glob(self, pattern):
        return sorted(p for p in self.files if fnmatch.fnmatchcase(p, pattern)
                      and not any(p.startswith(u + "/") for u in self.unreadable))


REACH_OK = {"lan": {"reachable": True, "url": "https://192.168.0.5:8443"}, "internet": "blocked"}

MAC_GOOD = {
    "/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate":
        "Firewall is enabled. (State = 1)\n",
    "/usr/bin/fdesetup status": "FileVault is On.\n",
    "/usr/sbin/spctl --status": "assessments enabled\n",
    "/usr/bin/csrutil status": "System Integrity Protection status: enabled.\n",
    "/usr/bin/defaults read /Library/Preferences/com.apple.SoftwareUpdate":
        "{\n    AutomaticDownload = 1;\n    CriticalUpdateInstall = 1;\n}\n",
    # a missing key: defaults prints nothing on stdout
    "/usr/bin/defaults read /Library/Preferences/com.apple.loginwindow autoLoginUser": "",
    "/usr/bin/defaults read /Library/Preferences/com.apple.loginwindow GuestEnabled": "0\n",
    "/usr/libexec/ApplicationFirewall/socketfilterfw --getstealthmode":
        "Firewall stealth mode is on\n",
    "/bin/launchctl print system":
        "system = {\n\ttype = System\n\tservices = {\n"
        "\t\t     950      - \tcom.apple.mDNSResponder.reloaded\n"
        "\t\t       0      - \tcom.apple.rpmuxd\n\t}\n}\n",
}

LAUNCHD_SHARING = ("system = {\n\tservices = {\n\t\t       0      - \tcom.openssh.sshd\n"
                   "\t\t     612      - \tcom.apple.screensharing\n"
                   "\t\t       0      - \tcom.apple.rpmuxd\n\t}\n"
                   "\tendpoints = {\n\t\t\"com.apple.smbd\" = {\n\t\t}\n\t}\n}\n")


def by_id(checks):
    return {c["id"]: c for c in checks}


class CheckListTests(unittest.TestCase):
    def run_checks(self, system, platform="darwin", settings=None, reach=REACH_OK):
        return sa.security_checks(settings or _settings(), reach, platform=platform,
                                  system=system)

    def test_every_check_has_the_fields_and_a_known_state(self):
        for check in self.run_checks(FakeSystem(MAC_GOOD)):
            self.assertEqual(set(check), {"id", "title", "state", "detail", "how"}, check)
            self.assertIn(check["state"], ("ok", "attention", "unknown"))
            for key in ("title", "detail"):
                self.assertTrue(check[key], (check["id"], key))

    def test_good_mac_is_all_ok_in_a_fixed_order(self):
        checks = self.run_checks(FakeSystem(MAC_GOOD))
        self.assertEqual([c["id"] for c in checks], [
            "https", "password", "network", "firewall", "disk_encryption", "gatekeeper", "sip",
            "auto_updates", "auto_login", "guest", "stealth", "sharing"])
        self.assertEqual({c["state"] for c in checks}, {"ok"})

    def test_bad_mac_needs_attention_everywhere(self):
        bad = {
            "/usr/bin/defaults read /Library/Preferences/com.apple.loginwindow autoLoginUser":
                "zeta\n",
            "/usr/bin/defaults read /Library/Preferences/com.apple.loginwindow GuestEnabled":
                "1\n",
            "/usr/libexec/ApplicationFirewall/socketfilterfw --getstealthmode":
                "Firewall stealth mode is off\n",
            "/bin/launchctl print system": LAUNCHD_SHARING,
            "/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate":
                "Firewall is disabled. (State = 0)\n",
            "/usr/bin/fdesetup status": "FileVault is Off.\n",
            "/usr/sbin/spctl --status": "assessments disabled\n",
            "/usr/bin/csrutil status": "System Integrity Protection status: disabled.\n",
            "/usr/bin/defaults read /Library/Preferences/com.apple.SoftwareUpdate":
                "{\n    CriticalUpdateInstall = 0;\n}\n",
        }
        settings = _settings(PASSWORD="", ALLOW_EMPTY_PASSWORD=True, HTTPS=False)
        checks = by_id(self.run_checks(FakeSystem(bad), settings=settings, reach={
            "lan": {"reachable": True, "url": None}, "internet": "exposed"}))
        for cid in ("https", "password", "network", "firewall", "disk_encryption", "gatekeeper",
                    "sip", "auto_updates", "auto_login", "guest", "stealth", "sharing"):
            self.assertEqual(checks[cid]["state"], "attention", cid)
            self.assertTrue(checks[cid]["how"], cid)
        self.assertIn("zeta", checks["auto_login"]["detail"])
        # only what is loaded counts: an endpoint named smbd isn't the service
        self.assertIn("Remote Login (SSH), Screen Sharing", checks["sharing"]["detail"])
        self.assertNotIn("File Sharing", checks["sharing"]["detail"])

    def test_stealth_needs_the_firewall_on(self):
        system = dict(MAC_GOOD)
        system["/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate"] = \
            "Firewall is disabled. (State = 0)\n"
        check = by_id(self.run_checks(FakeSystem(system)))["stealth"]
        self.assertEqual(check["state"], "attention")
        self.assertIn("only works while the firewall is on", check["detail"])
        self.assertIn("firewall on first", check["how"])

    def test_missing_mac_tools_cannot_tell(self):
        checks = by_id(self.run_checks(FakeSystem({})))
        for cid in ("firewall", "disk_encryption", "gatekeeper", "sip", "auto_login", "guest",
                    "stealth", "sharing"):
            self.assertEqual(checks[cid]["state"], "unknown", cid)

    def test_mac_update_defaults_missing_means_the_macos_defaults(self):
        system = dict(MAC_GOOD)  # `defaults read` of a missing domain prints nothing on stdout
        system["/usr/bin/defaults read /Library/Preferences/com.apple.SoftwareUpdate"] = ""
        self.assertEqual(by_id(self.run_checks(FakeSystem(system)))["auto_updates"]["state"], "ok")

    def test_mac_update_checking_off_needs_attention(self):
        system = dict(MAC_GOOD)
        system["/usr/bin/defaults read /Library/Preferences/com.apple.SoftwareUpdate"] = \
            "{\n    AutomaticCheckEnabled = 0;\n}\n"
        self.assertEqual(by_id(self.run_checks(FakeSystem(system)))["auto_updates"]["state"],
                         "attention")

    def test_mac_update_defaults_unreadable_cannot_tell(self):
        class Slow(FakeSystem):
            def run(self, cmd):
                if cmd[0] == "/usr/bin/defaults":
                    raise sa.subprocess.TimeoutExpired(cmd, 3)
                return super().run(cmd)
        self.assertEqual(by_id(self.run_checks(Slow(MAC_GOOD)))["auto_updates"]["state"],
                         "unknown")

    def test_port_forward_only_needs_attention(self):
        reach = {"lan": {"reachable": True, "url": None}, "internet": "port_forward_only"}
        self.assertEqual(by_id(self.run_checks(FakeSystem(MAC_GOOD), reach=reach))
                         ["network"]["state"], "attention")

    def test_a_tool_that_hangs_or_fails_cannot_tell(self):
        class Hanging(FakeSystem):
            def run(self, cmd):
                raise sa.subprocess.TimeoutExpired(cmd, 3)
        checks = by_id(self.run_checks(Hanging(MAC_GOOD)))
        self.assertEqual(checks["firewall"]["state"], "unknown")

    def test_details_are_short_and_printable(self):
        noisy = dict(MAC_GOOD)
        noisy["/usr/bin/fdesetup status"] = "\x1b[31m" + "x" * 5000
        for check in self.run_checks(FakeSystem(noisy)):
            self.assertLessEqual(len(check["detail"]), 300)
            self.assertTrue(check["detail"].isprintable(), check["id"])


LINUX_GOOD = FakeSystem(
    commands={
        "/usr/sbin/ufw status": "Status: active\n",
        "/usr/bin/findmnt -nvo SOURCE /": "/dev/mapper/vg-root\n",
        "/usr/bin/lsblk -nso TYPE /dev/mapper/vg-root": "lvm\ncrypt\npart\ndisk\n",
        "/usr/bin/timedatectl show -p NTPSynchronized --value": "yes\n",
    },
    files={
        "/etc/passwd": "root:x:0:0:root:/root:/bin/bash\nme:x:1000:1000::/home/me:/bin/bash\n",
        "/etc/shadow": "root:!:19000::::::\nme:$y$j9T$abc:19000:0:99999:7:::\n",
        "/etc/gdm3/custom.conf": "[daemon]\n# AutomaticLoginEnable = true\n",
        "/proc/sys/kernel/randomize_va_space": "2\n",
        "/proc/sys/kernel/kptr_restrict": "1\n",
        "/proc/sys/kernel/dmesg_restrict": "1\n",
        "/etc/apt/apt.conf.d/20auto-upgrades": 'APT::Periodic::Unattended-Upgrade "1";\n',
        "/usr/bin/unattended-upgrade": "",
        "/etc/ssh/sshd_config": "PasswordAuthentication no\nPermitRootLogin no\n",
        "/sys/module/apparmor/parameters/enabled": "Y\n",
    },
    elevated=True,
)


class LinuxCheckTests(unittest.TestCase):
    def run_checks(self, system):
        return by_id(sa.security_checks(_settings(), REACH_OK, platform="linux", system=system))

    def test_good_linux(self):
        checks = sa.security_checks(_settings(), REACH_OK, platform="linux", system=LINUX_GOOD)
        self.assertEqual([c["id"] for c in checks], [
            "https", "password", "network", "firewall", "disk_encryption", "auto_updates", "ssh",
            "mac", "uid0", "empty_passwords", "auto_login", "kernel", "time_sync"])
        self.assertEqual({c["id"]: c["state"] for c in checks if c["state"] != "ok"}, {})

    def test_ufw_needs_root(self):
        system = FakeSystem(commands={"/usr/sbin/ufw status": "ERROR: You need to be root\n"})
        check = self.run_checks(system)["firewall"]
        self.assertEqual(check["state"], "unknown")
        self.assertIn("root", check["detail"])

    FIREWALLD = "/usr/bin/systemctl is-active firewalld.service"

    def test_firewalld_as_a_standard_user(self):
        system = FakeSystem(commands={self.FIREWALLD: "active\n"},
                            files={"/usr/bin/firewall-cmd": ""})
        self.assertEqual(self.run_checks(system)["firewall"]["state"], "ok")
        system = FakeSystem(commands={self.FIREWALLD: "inactive\n"},
                            files={"/usr/bin/firewall-cmd": ""})
        check = self.run_checks(system)["firewall"]
        self.assertEqual(check["state"], "attention")
        self.assertIn("firewalld", check["detail"])

    def test_firewalld_state_unreadable_is_not_stopped(self):
        for answer in (None, "activating\n"):
            commands = {} if answer is None else {self.FIREWALLD: answer}
            system = FakeSystem(commands=commands, files={"/usr/bin/firewall-cmd": ""})
            check = self.run_checks(system)["firewall"]
            self.assertEqual(check["state"], "unknown", answer)
            self.assertIn("firewalld is installed", check["detail"])
        system = FakeSystem(commands={self.FIREWALLD: "failed\n"},
                            files={"/usr/bin/firewall-cmd": ""})
        self.assertEqual(self.run_checks(system)["firewall"]["state"], "attention")

    def test_stopped_firewalld_with_active_ufw(self):
        system = FakeSystem(commands={self.FIREWALLD: "inactive\n",
                                      "/usr/sbin/ufw status": "Status: active\n"},
                            files={"/usr/bin/firewall-cmd": ""})
        self.assertEqual(self.run_checks(system)["firewall"]["state"], "ok")
        system = FakeSystem(commands={self.FIREWALLD: "inactive\n", "/usr/sbin/ufw status": ""},
                            files={"/usr/bin/firewall-cmd": ""})
        self.assertEqual(self.run_checks(system)["firewall"]["state"], "unknown")

    def test_no_firewall_tool(self):
        self.assertEqual(self.run_checks(FakeSystem())["firewall"]["state"], "unknown")

    def test_unencrypted_root(self):
        system = FakeSystem(commands={
            "/usr/bin/findmnt -nvo SOURCE /": "/dev/sda2\n",
            "/usr/bin/lsblk -nso TYPE /dev/sda2": "part\ndisk\n"})
        self.assertEqual(self.run_checks(system)["disk_encryption"]["state"], "attention")

    def test_dnf_automatic_install_timer(self):
        system = FakeSystem(commands={
            "/usr/bin/systemctl is-enabled dnf-automatic-install.timer": "enabled\n"},
            files={"/etc/dnf/dnf.conf": ""})
        self.assertEqual(self.run_checks(system)["auto_updates"]["state"], "ok")

    def test_dnf_automatic_timer_only_downloads_by_default(self):
        timer = {"/usr/bin/systemctl is-enabled dnf-automatic.timer": "enabled\n"}
        system = FakeSystem(commands=timer, files={"/etc/dnf/dnf.conf": "",
                                                   "/etc/dnf/automatic.conf": "[commands]\n"})
        check = self.run_checks(system)["auto_updates"]
        self.assertEqual(check["state"], "attention")
        self.assertIn("dnf-automatic-install.timer", check["how"])
        system = FakeSystem(commands=timer, files={
            "/etc/dnf/dnf.conf": "",
            "/etc/dnf/automatic.conf": "[commands]\napply_updates = yes\n"})
        self.assertEqual(self.run_checks(system)["auto_updates"]["state"], "ok")

    def test_btrfs_subvolume_source(self):
        system = FakeSystem(commands={
            "/usr/bin/findmnt -nvo SOURCE /": "/dev/mapper/luks-abc\n",
            "/usr/bin/lsblk -nso TYPE /dev/mapper/luks-abc": "crypt\npart\ndisk\n"})
        self.assertEqual(self.run_checks(system)["disk_encryption"]["state"], "ok")

    def test_lsblk_failing_cannot_tell(self):
        system = FakeSystem(commands={
            "/usr/bin/findmnt -nvo SOURCE /": "/dev/mapper/x[/root]\n",
            "/usr/bin/lsblk -nso TYPE /dev/mapper/x": ""})
        self.assertEqual(self.run_checks(system)["disk_encryption"]["state"], "unknown")

    def test_apt_found_without_sources_list_and_any_conf_file(self):
        system = FakeSystem(files={
            "/usr/bin/apt-get": "", "/usr/bin/unattended-upgrade": "",
            "/etc/apt/apt.conf.d/02periodic": 'APT::Periodic::Unattended-Upgrade "1";\n'})
        self.assertEqual(self.run_checks(system)["auto_updates"]["state"], "ok")
        system = FakeSystem(files={"/usr/bin/apt-get": ""})
        self.assertEqual(self.run_checks(system)["auto_updates"]["state"], "attention")

    def test_apt_skips_files_apt_ignores(self):
        system = FakeSystem(files={
            "/usr/bin/apt-get": "", "/usr/bin/unattended-upgrade": "",
            "/etc/apt/apt.conf.d/20auto-upgrades": 'APT::Periodic::Unattended-Upgrade "0";\n',
            "/etc/apt/apt.conf.d/20auto-upgrades.dpkg-old":
                'APT::Periodic::Unattended-Upgrade "1";\n',
            "/etc/apt/apt.conf.d/20auto-upgrades~": 'APT::Periodic::Unattended-Upgrade "1";\n'})
        self.assertEqual(self.run_checks(system)["auto_updates"]["state"], "attention")
        system.files["/etc/apt/apt.conf.d/99on.conf"] = 'APT::Periodic::Unattended-Upgrade "1";'
        self.assertEqual(self.run_checks(system)["auto_updates"]["state"], "ok")

    def test_apt_later_file_wins(self):
        system = FakeSystem(files={
            "/usr/bin/apt-get": "", "/usr/bin/unattended-upgrade": "",
            "/etc/apt/apt.conf.d/20auto-upgrades": 'APT::Periodic::Unattended-Upgrade "1";\n',
            "/etc/apt/apt.conf.d/99off": 'APT::Periodic::Unattended-Upgrade "0";\n'})
        self.assertEqual(self.run_checks(system)["auto_updates"]["state"], "attention")

    def test_apt_without_unattended_upgrades(self):
        system = FakeSystem(files={"/etc/apt/apt.conf.d/20auto-upgrades":
                                   'APT::Periodic::Unattended-Upgrade "1";\n',
                                   "/etc/apt/sources.list": ""})
        self.assertEqual(self.run_checks(system)["auto_updates"]["state"], "attention")

    def test_ssh_check_only_when_sshd_is_installed(self):
        self.assertNotIn("ssh", self.run_checks(FakeSystem()))

    def test_ssh_defaults_accept_passwords(self):
        system = FakeSystem(files={"/etc/ssh/sshd_config": "# all defaults\n"})
        check = self.run_checks(system)["ssh"]
        self.assertEqual(check["state"], "attention")
        self.assertIn("password", check["detail"].lower())

    def test_ssh_config_that_cant_be_read_cannot_tell(self):
        system = FakeSystem(unreadable=["/etc/ssh/sshd_config"])
        self.assertEqual(self.run_checks(system)["ssh"]["state"], "unknown")

    def test_ssh_drop_in_folder_that_cant_be_listed_cannot_tell(self):
        system = FakeSystem(files={"/etc/ssh/sshd_config":
                                   "Include /etc/ssh/sshd_config.d/*.conf\n"
                                   "PasswordAuthentication no\nKbdInteractiveAuthentication no\n"
                                   "PermitRootLogin no\n"},
                            unreadable=["/etc/ssh/sshd_config.d"])
        self.assertEqual(self.run_checks(system)["ssh"]["state"], "unknown")

    def test_ssh_unreadable_drop_in_cannot_tell(self):
        class Locked(FakeSystem):
            def read(self, path, whole=False):
                if path.endswith(".conf"):
                    raise PermissionError(path)
                return super().read(path)
        system = Locked(files={
            "/etc/ssh/sshd_config": "Include /etc/ssh/sshd_config.d/*.conf\n"
                                    "PasswordAuthentication no\n",
            "/etc/ssh/sshd_config.d/50-cloud-init.conf": "PasswordAuthentication yes\n"})
        check = self.run_checks(system)["ssh"]
        self.assertEqual(check["state"], "unknown")
        self.assertIn("root", check["detail"])

    def test_ssh_keyboard_interactive_with_pam_takes_passwords(self):
        system = FakeSystem(files={"/etc/ssh/sshd_config":
                                   "PasswordAuthentication no\nUsePAM yes\n"})
        check = self.run_checks(system)["ssh"]
        self.assertEqual(check["state"], "attention")
        self.assertIn("KbdInteractiveAuthentication no", check["how"])
        self.assertIn("keyboard", check["detail"].lower())
        system = FakeSystem(files={"/etc/ssh/sshd_config":
                                   "PasswordAuthentication no\nUsePAM yes\n"
                                   "ChallengeResponseAuthentication no\n"})
        self.assertEqual(self.run_checks(system)["ssh"]["state"], "ok")

    def test_ssh_root_login_with_password(self):
        system = FakeSystem(files={"/etc/ssh/sshd_config":
                                   "PasswordAuthentication no\nPermitRootLogin yes\n"})
        self.assertEqual(self.run_checks(system)["ssh"]["state"], "attention")

    def bad(self, unreadable=(), **changes):
        files = dict(LINUX_GOOD.files)
        commands = dict(LINUX_GOOD.commands)
        for key, value in changes.items():
            target = commands if key.startswith("/usr/bin/timedatectl") else files
            if value is None:
                target.pop(key, None)
            else:
                target[key] = value
        return self.run_checks(FakeSystem(commands, files, elevated=True, unreadable=unreadable))

    def test_an_unreadable_display_manager_setting_cannot_tell(self):
        drop_in = {"/usr/share/lightdm/lightdm.conf.d/50-ubuntu.conf": "[Seat:*]\nuser-session=x\n"}
        for unreadable in (["/etc/lightdm/lightdm.conf"], ["/etc/sddm.conf.d"],
                           ["/etc/gdm3/custom.conf"]):
            checks = self.bad(unreadable=unreadable, **{"/etc/gdm3/custom.conf": None}, **drop_in)
            self.assertEqual(checks["auto_login"]["state"], "unknown", unreadable)
            self.assertIn(unreadable[0], checks["auto_login"]["detail"])
        # what is readable and on still says so
        checks = self.bad(unreadable=["/etc/sddm.conf.d"], **{
            "/etc/gdm3/custom.conf": "[daemon]\nAutomaticLoginEnable=true\n"})
        self.assertEqual(checks["auto_login"]["state"], "attention")

    def test_display_manager_settings_read_whole_and_any_sddm_name(self):
        checks = self.bad(**{"/etc/gdm3/custom.conf": "#" * 70000
                             + "\n[daemon]\nAutomaticLoginEnable=true\n"})
        self.assertEqual(checks["auto_login"]["state"], "attention")
        checks = self.bad(**{"/etc/gdm3/custom.conf": None,
                             "/etc/sddm.conf.d/autologin": "[Autologin]\nUser=me\n"})
        self.assertEqual(checks["auto_login"]["state"], "attention")

    def test_the_detail_names_the_file_that_turns_it_on(self):
        files = {f"/usr/share/lightdm/lightdm.conf.d/{i:02d}-a-long-name-for-padding.conf":
                 "[Seat:*]\n" for i in range(20)}
        files["/etc/lightdm/lightdm.conf"] = "[Seat:*]\nautologin-user=me\n"
        checks = self.bad(**{"/etc/gdm3/custom.conf": None}, **files)
        self.assertIn("/etc/lightdm/lightdm.conf", checks["auto_login"]["detail"])
        self.assertNotIn("padding", checks["auto_login"]["detail"])

    def test_more_linux_checks_need_attention(self):
        checks = self.bad(**{
            "/etc/passwd": "root:x:0:0::/root:/bin/sh\ntoor:x:0:0::/root:/bin/sh\n",
            "/etc/shadow": "root:!:1::::::\nguest::1::::::\n",
            "/etc/gdm3/custom.conf": "[daemon]\nAutomaticLoginEnable=True\nAutomaticLogin=me\n",
            "/proc/sys/kernel/randomize_va_space": "0\n",
            "/proc/sys/kernel/kptr_restrict": "0\n",
            "/usr/bin/timedatectl show -p NTPSynchronized --value": "no\n"})
        for cid in ("uid0", "empty_passwords", "auto_login", "kernel", "time_sync"):
            self.assertEqual(checks[cid]["state"], "attention", cid)
            self.assertTrue(checks[cid]["how"], cid)
        self.assertIn("toor", checks["uid0"]["detail"])
        self.assertIn("guest", checks["empty_passwords"]["detail"])
        self.assertIn("Address randomization is 0", checks["kernel"]["detail"])
        self.assertIn("kptr_restrict", checks["kernel"]["detail"])
        self.assertNotIn("dmesg", checks["kernel"]["detail"])

    def test_more_linux_checks_left_out_when_they_cant_apply(self):
        checks = self.bad(**{"/etc/gdm3/custom.conf": None,
                             "/proc/sys/kernel/randomize_va_space": None,
                             "/usr/bin/timedatectl show -p NTPSynchronized --value": None})
        for cid in ("auto_login", "kernel", "time_sync"):
            self.assertNotIn(cid, checks)
        # /etc/shadow only as root
        plain = FakeSystem(dict(LINUX_GOOD.commands), dict(LINUX_GOOD.files), elevated=False)
        self.assertNotIn("empty_passwords", self.run_checks(plain))
        unreadable = self.bad(**{"/etc/passwd": None})
        self.assertEqual(unreadable["uid0"]["state"], "unknown")

    def test_big_account_files_are_read_whole(self):
        many = "".join(f"user{i}:x:{1000 + i}:100::/home/u:/bin/sh\n" for i in range(3000))
        checks = self.bad(**{"/etc/passwd": "root:x:0:0::/:/bin/sh\n" + many
                             + "backdoor:x:0:0::/:/bin/sh\n"})
        self.assertEqual(checks["uid0"]["state"], "attention")
        huge = self.bad(**{"/etc/passwd": "x" * 2_000_000})
        self.assertEqual(huge["uid0"]["state"], "unknown")

    def test_timed_and_guest_login(self):
        checks = self.bad(**{"/etc/gdm3/custom.conf":
                             "[daemon]\nTimedLoginEnable=true\nTimedLogin=me\n"})
        self.assertEqual(checks["auto_login"]["state"], "attention")
        checks = self.bad(**{"/etc/gdm3/custom.conf": None,
                             "/etc/lightdm/lightdm.conf": "[Seat:*]\nautologin-guest=true\n"})
        self.assertEqual(checks["auto_login"]["state"], "attention")

    def test_display_manager_drop_ins_last_wins(self):
        checks = self.bad(**{"/etc/gdm3/custom.conf": None,
                             "/etc/lightdm/lightdm.conf": "[Seat:*]\n",
                             "/etc/lightdm/lightdm.conf.d/70-linuxmint.conf":
                                 "[Seat:*]\nautologin-user=me\n"})
        self.assertEqual(checks["auto_login"]["state"], "attention")
        # lightdm.conf is read after the drop-ins: it turns it off again
        checks = self.bad(**{"/etc/gdm3/custom.conf": None,
                             "/etc/lightdm/lightdm.conf": "[Seat:*]\nautologin-user=\n",
                             "/etc/lightdm/lightdm.conf.d/70-linuxmint.conf":
                                 "[Seat:*]\nautologin-user=me\n"})
        self.assertEqual(checks["auto_login"]["state"], "ok")
        checks = self.bad(**{"/etc/gdm3/custom.conf": None,
                             "/etc/gdm3/daemon.conf": "[daemon]\nAutomaticLoginEnable=true\n"})
        self.assertEqual(checks["auto_login"]["state"], "attention")

    def test_lightdm_every_folder_and_each_seat(self):
        for folder in ("/etc/xdg/lightdm/lightdm.conf.d",
                       "/usr/local/share/lightdm/lightdm.conf.d"):
            checks = self.bad(**{"/etc/gdm3/custom.conf": None,
                                 f"{folder}/50-auto.conf": "[Seat:*]\nautologin-user=kiosk\n"})
            self.assertEqual(checks["auto_login"]["state"], "attention", folder)
        # one seat logs in by itself; an empty default later doesn't hide it
        checks = self.bad(**{"/etc/gdm3/custom.conf": None,
                             "/etc/lightdm/lightdm.conf.d/10-seat0.conf":
                                 "[Seat:seat0]\nautologin-user=me\n",
                             "/etc/lightdm/lightdm.conf": "[Seat:*]\nautologin-user=\n"})
        self.assertEqual(checks["auto_login"]["state"], "attention")
        # a seat that clears what the default sets
        checks = self.bad(**{"/etc/gdm3/custom.conf": None,
                             "/etc/lightdm/lightdm.conf":
                                 "[Seat:*]\nautologin-user=me\n[Seat:seat0]\nautologin-user=\n"})
        self.assertEqual(checks["auto_login"]["state"], "attention")  # other seats still do
        checks = self.bad(**{"/etc/gdm3/custom.conf": None,
                             "/etc/lightdm/lightdm.conf":
                                 "[SeatDefaults]\nautologin-user=me\n"})
        self.assertEqual(checks["auto_login"]["state"], "attention")

    def test_lightdm_old_and_new_default_names_are_one_section(self):
        checks = self.bad(**{"/etc/gdm3/custom.conf": None,
                             "/usr/share/lightdm/lightdm.conf.d/50-x.conf":
                                 "[Seat:*]\nautologin-user=\n",
                             "/etc/lightdm/lightdm.conf": "[SeatDefaults]\nautologin-user=kiosk\n"})
        self.assertEqual(checks["auto_login"]["state"], "attention")
        checks = self.bad(**{"/etc/gdm3/custom.conf": None,
                             "/usr/share/lightdm/lightdm.conf.d/50-x.conf":
                                 "[SeatDefaults]\nautologin-user=kiosk\n",
                             "/etc/lightdm/lightdm.conf": "[Seat:*]\nautologin-user=\n"})
        self.assertEqual(checks["auto_login"]["state"], "ok")

    def test_a_shadow_too_big_to_read_cannot_tell(self):
        checks = self.bad(**{"/etc/shadow": "x" * 2_000_000})
        self.assertEqual(checks["empty_passwords"]["state"], "unknown")

    def test_other_display_managers(self):
        for path, text in (("/etc/lightdm/lightdm.conf", "[Seat:*]\nautologin-user=me\n"),
                           ("/etc/sddm.conf", "[Autologin]\nUser=me\nSession=plasma\n"),
                           ("/etc/sddm.conf.d/autologin.conf", "[Autologin]\nUser=me\n")):
            checks = self.bad(**{"/etc/gdm3/custom.conf": None, path: text})
            self.assertEqual(checks["auto_login"]["state"], "attention", path)
        checks = self.bad(**{"/etc/gdm3/custom.conf": None,
                             "/etc/sddm.conf": "[Autologin]\nUser=\n[Users]\nMaximumUid=60000\n"})
        self.assertEqual(checks["auto_login"]["state"], "ok")

    def test_selinux_permissive_and_none(self):
        system = FakeSystem(files={"/sys/fs/selinux/enforce": "0"})
        self.assertEqual(self.run_checks(system)["mac"]["state"], "attention")
        system = FakeSystem(files={"/sys/fs/selinux/enforce": "1"})
        self.assertEqual(self.run_checks(system)["mac"]["state"], "ok")
        self.assertEqual(self.run_checks(FakeSystem())["mac"]["state"], "attention")


class LocalReadTests(unittest.TestCase):
    def test_reads_regular_files_only(self):
        import os
        import tempfile
        d = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(d))
        fifo = os.path.join(d, "fifo")
        os.mkfifo(fifo)
        with self.assertRaises(OSError):
            sa.LocalSystem(False).read(fifo)  # must not block
        with self.assertRaises(OSError):
            sa.LocalSystem(False).read(d)
        path = os.path.join(d, "f")
        with open(path, "w") as f:
            f.write("x" * 100000)
        self.assertEqual(len(sa.LocalSystem(False).read(path)), 65536)
        self.assertEqual(len(sa.LocalSystem(False).read(path, whole=True)), 100000)
        with open(path, "w") as f:
            f.write("x" * (sa.READ_WHOLE_MAX + 1))
        with self.assertRaises(OSError):  # too large to read whole: never a cut-off answer
            sa.LocalSystem(False).read(path, whole=True)

    @unittest.skipIf(__import__("os").geteuid() == 0, "root reads everything")
    def test_what_cant_be_read_is_told_apart_from_what_is_missing(self):
        import os
        import tempfile
        d = tempfile.mkdtemp()
        locked = os.path.join(d, "locked")
        os.makedirs(os.path.join(locked, "conf.d"))
        secret = os.path.join(d, "secret.conf")
        with open(secret, "w") as f:
            f.write("[Autologin]\nUser=me\n")
        drop_ins = os.path.join(d, "drop-ins")
        os.mkdir(drop_ins)
        os.symlink(secret, os.path.join(drop_ins, "autologin.conf"))
        os.mkdir(os.path.join(drop_ins, "a-folder.conf"))
        os.symlink(d, os.path.join(drop_ins, "themes.conf"))  # a link to a folder: ignored
        os.mkfifo(os.path.join(drop_ins, "pipe.conf"))  # not a settings file: ignored
        os.chmod(secret, 0)
        os.chmod(locked, 0)

        def restore():
            os.chmod(locked, 0o700)
            os.chmod(secret, 0o600)
            __import__("shutil").rmtree(d)
        self.addCleanup(restore)
        system = sa.LocalSystem(False)
        # a folder under one that can't be searched can't be listed either
        self.assertFalse(system.listable(os.path.join(locked, "conf.d")))
        self.assertTrue(system.listable(os.path.join(d, "missing")))
        # a link to a file that can't be read is still listed, so reading it says so
        self.assertEqual(system.glob(os.path.join(drop_ins, "*.conf")),
                         [os.path.join(drop_ins, "autologin.conf")])
        self.assertEqual(sa._read_judged(system, os.path.join(drop_ins, "autologin.conf")),
                         (None, True))
        self.assertEqual(sa._read_judged(system, os.path.join(locked, "x.conf")), (None, True))
        self.assertEqual(sa._read_judged(system, os.path.join(d, "missing.conf")),
                         (None, False))


class CacheTests(unittest.TestCase):
    def test_cached_for_a_while_then_fresh(self):
        calls = []
        now = [100.0]

        def compute():
            calls.append(now[0])
            return [{"id": "x"}]

        cache = sa.ChecksCache(compute, ttl_s=10, clock=lambda: now[0], wall=lambda: now[0])
        first = cache.get()
        self.assertEqual(cache.get(), first)
        now[0] += 11
        cache.get()
        self.assertEqual(len(calls), 2)
        self.assertEqual(first["checks"], [{"id": "x"}])
        self.assertEqual(first["checked_at"], 100.0)
