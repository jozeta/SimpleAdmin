# Security section: read-only checks of this computer's basic protections and of SimpleAdmin's
# own settings. Nothing here changes anything. Tools run as argument lists with a short timeout;
# a missing tool, a refusal or odd output is "unknown", never an error.
import glob as _glob
import os
import re
import stat
import subprocess
import sys
import threading
import time

CHECK_TIMEOUT_S = 3
CHECKS_TTL_S = 10  # opening the page again within this reuses the last answer
_DETAIL_MAX = 300


def parse_socketfilterfw(text):
    """macOS application firewall: True on (State 1 or 2), False off, None unreadable."""
    m = re.search(r"State = (\d)", text)
    return None if not m else m.group(1) != "0"


def parse_fdesetup(text):
    """FileVault: "on", "off", "pending" (turns on at the next restart) or None."""
    if re.search(r"FileVault is Off, but will be enabled", text):
        return "pending"
    m = re.search(r"FileVault is (On|Off)\b", text)
    return m.group(1).lower() if m else None


def parse_spctl(text):
    """Gatekeeper: True, False or None."""
    m = re.search(r"assessments (enabled|disabled)", text)
    return None if not m else m.group(1) == "enabled"


def parse_csrutil(text):
    """System Integrity Protection: "on", "off", "custom" (partly off) or None."""
    m = re.search(r"System Integrity Protection status: (enabled|disabled|unknown)", text)
    if not m:
        return None
    if "(Custom Configuration)" in text:  # macOS 10.x says "enabled (Custom Configuration)"
        return "custom"
    return {"enabled": "on", "disabled": "off", "unknown": "custom"}[m.group(1)]


def parse_defaults_ints(text):
    """The integer keys of `defaults read` output: {"AutomaticDownload": 1, ...}."""
    return {k: int(v) for k, v in re.findall(r"^\s*(\w+) = (-?\d+);", text, re.M)}


def parse_ufw(text):
    """`ufw status`: True active, False inactive, None (not root, or unreadable)."""
    m = re.search(r"^Status: (active|inactive)", text, re.M)
    return None if not m else m.group(1) == "active"


def parse_apt_periodic(text):
    """True if APT's periodic Unattended-Upgrade is switched on in this apt.conf text."""
    on = False
    for line in text.splitlines():
        line = line.split("//", 1)[0].strip()
        m = re.fullmatch(r'APT::Periodic::Unattended-Upgrade\s+"([^"]*)"\s*;?', line)
        if m:  # a count of days, or an interval such as "1d" or "always"
            on = m.group(1).strip() not in ("", "0", "never")
    return on


_SSHD_MAX_FILES = 64


def sshd_settings(path, read, glob):
    """(settings, complete): the global sshd keywords (lower case) as sshd reads them, the first
    value winning, Include expanded in place, stopping at the first Match block (what follows is
    conditional). complete is False when a file couldn't be read (often: only root may) or there
    were more than _SSHD_MAX_FILES files, so the settings may not be what sshd uses."""
    state = {"out": {}, "seen": set(), "complete": True}
    _sshd_into(state, path, read, glob, top=True)
    return state["out"], state["complete"]


def _sshd_into(state, path, read, glob, top=False):
    """Returns False when reading must stop altogether: a Match in the top file (everything after
    it is conditional) or too many files. A Match in an included file ends only that file, as in
    sshd."""
    if path in state["seen"]:
        return True
    if len(state["seen"]) >= _SSHD_MAX_FILES:
        state["complete"] = False
        return False
    state["seen"].add(path)
    try:
        text = read(path)
    except (OSError, KeyError, UnicodeDecodeError):
        state["complete"] = False
        return True
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = re.split(r"\s*=\s*|\s+", line, maxsplit=1)
        key = parts[0].lower()
        value = parts[1].strip() if len(parts) > 1 else ""
        if key == "match":
            return not top
        if key == "include":
            for pattern in value.split():
                if not pattern.startswith("/"):
                    pattern = "/etc/ssh/" + pattern
                for name in glob(pattern):
                    if not _sshd_into(state, name, read, glob):
                        return False
            continue
        state["out"].setdefault(key, value.split()[0].lower() if value else "")
    return True


class LocalSystem:
    """The real computer, for security_checks. Tests pass a fake with the same four methods."""

    def __init__(self, elevated):
        self.elevated = elevated

    def run(self, cmd):
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              stdin=subprocess.DEVNULL, timeout=CHECK_TIMEOUT_S)
        return proc.stdout.decode("utf-8", "replace")

    def read(self, path):
        """At most 64 KiB of a regular file. Anything else (a FIFO, a device, a folder) raises
        OSError at once instead of blocking."""
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise OSError("not a regular file: %s" % path)
            with os.fdopen(fd, "rb") as f:
                fd = None
                return f.read(65536).decode("utf-8", "replace")
        finally:
            if fd is not None:
                os.close(fd)

    def exists(self, path):
        return os.path.exists(path)

    def glob(self, pattern):
        return sorted(_glob.glob(pattern))


def _short(text):
    text = "".join(ch if ch.isprintable() else " " for ch in str(text))
    text = " ".join(text.split())
    return text if len(text) <= _DETAIL_MAX else text[:_DETAIL_MAX - 1] + "…"


def _check(cid, title, state, detail, how=""):
    return {"id": cid, "title": title, "state": state, "detail": _short(detail), "how": how}


def _try(system, cmd):
    """The command's output, or None when it is missing, fails to start or takes too long."""
    try:
        return system.run(cmd)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def _read(system, path):
    try:
        return system.read(path)
    except (OSError, UnicodeDecodeError):
        return None


# ---- SimpleAdmin's own settings --------------------------------------------------------------

def _own_checks(settings, reach):
    out = []
    if settings.https:
        out.append(_check("https", "HTTPS", "ok", "Traffic to SimpleAdmin is encrypted."))
    else:
        out.append(_check("https", "HTTPS", "attention",
                          "HTTPS is off: the password and everything on these pages cross the "
                          "network unencrypted.",
                          "Set HTTPS = True in the settings at the top of the SimpleAdmin file "
                          "and start it again."))
    if settings.password:
        out.append(_check("password", "Password", "ok", "Signing in needs a password."))
    else:
        out.append(_check("password", "Password", "attention",
                          "The password is empty: anyone who can open this page can sign in.",
                          "Set PASSWORD in the settings at the top of the SimpleAdmin file and "
                          "start it again."))
    internet = (reach or {}).get("internet")
    if internet == "blocked":
        out.append(_check("network", "Who can connect", "ok",
                          "Only devices on private networks can reach SimpleAdmin."))
    elif internet == "exposed":
        out.append(_check("network", "Who can connect", "attention",
                          "SimpleAdmin can be reached from the internet: this computer has a "
                          "public address and ALLOWED_NETWORKS admits it.",
                          'Set ALLOWED_NETWORKS = ["private"] in the settings and start it '
                          "again."))
    else:
        out.append(_check("network", "Who can connect", "attention",
                          "ALLOWED_NETWORKS admits public addresses, so a port forward on your "
                          "router would make SimpleAdmin reachable from the internet.",
                          'Set ALLOWED_NETWORKS = ["private"] unless you need this.'))
    return out


# ---- macOS -----------------------------------------------------------------------------------

_MAC_FIREWALL = ["/usr/libexec/ApplicationFirewall/socketfilterfw", "--getglobalstate"]
_MAC_UPDATES = ["/usr/bin/defaults", "read", "/Library/Preferences/com.apple.SoftwareUpdate"]


def _mac_checks(system):
    out = []
    on = parse_socketfilterfw(_try(system, _MAC_FIREWALL) or "")
    how = "System Settings → Network → Firewall."
    if on is None:
        out.append(_check("firewall", "Firewall", "unknown", "The firewall's state couldn't be "
                          "read.", how))
    elif on:
        out.append(_check("firewall", "Firewall", "ok", "The macOS firewall is on."))
    else:
        out.append(_check("firewall", "Firewall", "attention", "The macOS firewall is off.", how))

    fv = parse_fdesetup(_try(system, ["/usr/bin/fdesetup", "status"]) or "")
    how = "System Settings → Privacy & Security → FileVault."
    if fv == "on":
        out.append(_check("disk_encryption", "FileVault", "ok", "The startup disk is encrypted."))
    elif fv == "pending":
        out.append(_check("disk_encryption", "FileVault", "attention",
                          "FileVault turns on at the next restart.", "Restart this Mac."))
    elif fv == "off":
        out.append(_check("disk_encryption", "FileVault", "attention",
                          "The startup disk isn't encrypted: anyone with the Mac can read it.",
                          how))
    else:
        out.append(_check("disk_encryption", "FileVault", "unknown",
                          "FileVault's state couldn't be read.", how))

    gk = parse_spctl(_try(system, ["/usr/sbin/spctl", "--status"]) or "")
    how = "System Settings → Privacy & Security → Security."
    if gk is None:
        out.append(_check("gatekeeper", "Gatekeeper", "unknown",
                          "Gatekeeper's state couldn't be read.", how))
    elif gk:
        out.append(_check("gatekeeper", "Gatekeeper", "ok",
                          "Apps are checked before they open."))
    else:
        out.append(_check("gatekeeper", "Gatekeeper", "attention",
                          "Gatekeeper is off: apps open without being checked.",
                          "In Terminal: sudo spctl --global-enable"))

    sip = parse_csrutil(_try(system, ["/usr/bin/csrutil", "status"]) or "")
    how = "Start up in macOS Recovery and run: csrutil enable"
    if sip == "on":
        out.append(_check("sip", "System Integrity Protection", "ok",
                          "System files are protected from changes."))
    elif sip in ("off", "custom"):
        out.append(_check("sip", "System Integrity Protection", "attention",
                          "System Integrity Protection is off." if sip == "off" else
                          "System Integrity Protection is partly off.", how))
    else:
        out.append(_check("sip", "System Integrity Protection", "unknown",
                          "Its state couldn't be read.", how))

    # Missing keys mean macOS's defaults, which download updates and install security responses.
    # A missing domain prints nothing; a tool that fails to run or hangs gives None.
    text = _try(system, _MAC_UPDATES)
    how = "System Settings → General → Software Update → Automatic updates (ⓘ)."
    if text is None:
        out.append(_check("auto_updates", "Automatic updates", "unknown",
                          "The update settings couldn't be read.", how))
        return out
    prefs = parse_defaults_ints(text)
    checking = prefs.get("AutomaticCheckEnabled", 1) != 0
    download = checking and prefs.get("AutomaticDownload", 1) != 0
    critical = prefs.get("CriticalUpdateInstall", 1) != 0
    if not checking:
        out.append(_check("auto_updates", "Automatic updates", "attention",
                          "This Mac doesn't check for updates.", how))
    elif download and critical:
        out.append(_check("auto_updates", "Automatic updates", "ok",
                          "Updates download automatically and security responses install "
                          "themselves."))
    else:
        missing = [name for name, on in (("downloading updates", download),
                                         ("installing security responses", critical)) if not on]
        out.append(_check("auto_updates", "Automatic updates", "attention",
                          "Turned off: " + " and ".join(missing) + ".", how))
    return out


# ---- Linux -----------------------------------------------------------------------------------

def _linux_firewall(system):
    title = "Firewall"
    firewalld = None  # True running, False installed but stopped, None not installed
    if system.exists("/usr/bin/firewall-cmd"):
        active = (_try(system, ["/usr/bin/systemctl", "is-active", "firewalld.service"]) or "")
        # Only a clear answer counts; no systemd, a timeout or "activating" can't tell.
        firewalld = {"active": True, "inactive": False, "failed": False}.get(active.strip())
        if firewalld:
            return _check("firewall", title, "ok", "firewalld is running.")
    ufw = None  # True active, False inactive, None not installed or unreadable
    ufw_installed = system.exists("/usr/sbin/ufw")
    if ufw_installed:
        ufw = parse_ufw(_try(system, ["/usr/sbin/ufw", "status"]) or "")
        if ufw:
            return _check("firewall", title, "ok", "ufw is active.")
    if ufw_installed and ufw is None:
        prefix = "firewalld isn't running, and " if firewalld is False else ""
        return _check("firewall", title, "unknown", prefix + "ufw's state can only be read as "
                      "root.", "Run SimpleAdmin as root to check.")
    if firewalld is False:
        return _check("firewall", title, "attention", "firewalld is installed but not running.",
                      "sudo systemctl enable --now firewalld")
    if ufw is False:
        return _check("firewall", title, "attention", "ufw is installed but inactive.",
                      "sudo ufw enable (allow SSH first if you use it: sudo ufw allow ssh)")
    if system.exists("/usr/bin/firewall-cmd"):
        return _check("firewall", title, "unknown", "firewalld is installed, but whether it "
                      "runs couldn't be read.", "sudo firewall-cmd --state")
    return _check("firewall", title, "unknown",
                  "No firewall tool found (firewalld or ufw); nftables rules can only be read "
                  "as root.")


def _linux_disk(system):
    title = "Disk encryption"
    # -v (--nofsroot) leaves out a btrfs subvolume's "[/root]"; strip it anyway for old findmnt.
    source = (_try(system, ["/usr/bin/findmnt", "-nvo", "SOURCE", "/"]) or "").strip()
    source = source.split("[", 1)[0]
    if not source.startswith("/dev/"):
        return _check("disk_encryption", title, "unknown",
                      "The system disk couldn't be identified.")
    types = (_try(system, ["/usr/bin/lsblk", "-nso", "TYPE", source]) or "").split()
    if not types:
        return _check("disk_encryption", title, "unknown",
                      "The system disk's layers couldn't be read.")
    if "crypt" in types:
        return _check("disk_encryption", title, "ok", "The system disk is encrypted (LUKS).")
    return _check("disk_encryption", title, "attention",
                  "No encrypted (LUKS) layer under the system disk: anyone with the disk can "
                  "read it.", "Encryption is chosen when the system is installed.")


# apt reads only names of these characters with no extension or ".conf" (not .dpkg-old, ~, ...).
_APT_PART = re.compile(r"[A-Za-z0-9_-]+(\.conf)?")


def _apt_unattended(system):
    """APT::Periodic::Unattended-Upgrade as apt reads it: every apt.conf.d file in name order,
    the last value winning."""
    paths = [path for path in system.glob("/etc/apt/apt.conf.d/*")
             if _APT_PART.fullmatch(os.path.basename(path))]
    text = "\n".join(_read(system, path) or "" for path in paths)
    return parse_apt_periodic(text)


def _dnf_applies(system):
    """True if dnf-automatic is set to install updates, not only download them."""
    for path in ("/etc/dnf/automatic.conf", "/etc/dnf/dnf5-plugins/automatic.conf"):
        text = _read(system, path) or ""
        if re.search(r"^\s*apply_updates\s*=\s*(yes|true|1|on)\s*$", text, re.M | re.I):
            return True
    return False


def _linux_updates(system):
    title = "Automatic updates"
    is_apt = system.exists("/usr/bin/apt-get") or system.exists("/etc/apt/sources.list") or \
        bool(system.glob("/etc/apt/apt.conf.d/*"))
    if is_apt:
        if _apt_unattended(system) and system.exists("/usr/bin/unattended-upgrade"):
            return _check("auto_updates", title, "ok",
                          "Security updates install automatically (unattended-upgrades).")
        return _check("auto_updates", title, "attention",
                      "Security updates don't install automatically.",
                      "sudo apt install unattended-upgrades && "
                      "sudo dpkg-reconfigure -plow unattended-upgrades")
    if system.exists("/etc/dnf/dnf.conf"):
        how = ("sudo dnf install dnf-automatic && "
               "sudo systemctl enable --now dnf-automatic-install.timer")

        def enabled(timer):
            state = _try(system, ["/usr/bin/systemctl", "is-enabled", timer]) or ""
            return state.strip() == "enabled"
        if enabled("dnf-automatic-install.timer"):
            return _check("auto_updates", title, "ok",
                          "Updates install automatically (dnf-automatic-install.timer).")
        for timer in ("dnf-automatic.timer", "dnf5-automatic.timer"):
            if enabled(timer):
                if _dnf_applies(system):
                    return _check("auto_updates", title, "ok",
                                  "Updates install automatically (%s)." % timer)
                return _check("auto_updates", title, "attention",
                              "Updates are downloaded automatically but not installed "
                              "(apply_updates is off).", how)
        return _check("auto_updates", title, "attention",
                      "Updates aren't installed automatically.", how)
    return _check("auto_updates", title, "unknown",
                  "This system's update tool isn't one SimpleAdmin knows (apt or dnf).")


def _linux_ssh(system):
    path = "/etc/ssh/sshd_config"
    if not system.exists(path):
        return None
    conf, complete = sshd_settings(path, system.read, system.glob)
    # Passwords also work through keyboard-interactive sign-in when PAM is on.
    kbd = conf.get("kbdinteractiveauthentication", conf.get("challengeresponseauthentication",
                                                            "yes"))
    plain = conf.get("passwordauthentication", "yes") != "no"
    keyboard = conf.get("usepam", "no") == "yes" and kbd != "no"
    passwords = plain or keyboard
    root = conf.get("permitrootlogin", "prohibit-password") == "yes"
    title = "SSH sign-in"
    how = ("In /etc/ssh/sshd_config set PasswordAuthentication no, KbdInteractiveAuthentication no "
           "and PermitRootLogin no, after adding your SSH key, then restart sshd.")
    if not complete:
        return _check("ssh", title, "unknown",
                      "Some SSH settings can only be read as root.",
                      "Run SimpleAdmin as root to check.")
    if root and passwords:
        return _check("ssh", title, "attention",
                      "SSH accepts passwords, also for root.", how)
    if root:
        return _check("ssh", title, "attention", "SSH lets root sign in.", how)
    if plain:
        return _check("ssh", title, "attention",
                      "SSH accepts passwords, which can be guessed; keys are safer.", how)
    if keyboard:
        return _check("ssh", title, "attention",
                      "SSH still accepts passwords through keyboard-interactive sign-in (PAM).",
                      how)
    return _check("ssh", title, "ok", "SSH accepts keys only.")


def _linux_mac(system):
    title = "AppArmor / SELinux"
    apparmor = (_read(system, "/sys/module/apparmor/parameters/enabled") or "").strip()
    if apparmor == "Y":
        return _check("mac", title, "ok", "AppArmor is on.")
    enforce = (_read(system, "/sys/fs/selinux/enforce") or "").strip()
    if enforce == "1":
        return _check("mac", title, "ok", "SELinux is enforcing.")
    if enforce == "0":
        return _check("mac", title, "attention", "SELinux is permissive: it logs but doesn't "
                      "block.", "sudo setenforce 1, and SELINUX=enforcing in /etc/selinux/config")
    return _check("mac", title, "attention",
                  "Neither AppArmor nor SELinux is active, so programs aren't confined.",
                  "Your distribution's documentation says how to turn one on.")


def _linux_checks(system):
    out = [_linux_firewall(system), _linux_disk(system), _linux_updates(system)]
    ssh = _linux_ssh(system)
    if ssh:
        out.append(ssh)
    out.append(_linux_mac(system))
    return out


def security_checks(settings, reach, platform=None, system=None):
    """The Security section's list: SimpleAdmin's own settings, then this computer's protections.
    Each item is {id, title, state: ok|attention|unknown, detail, how}."""
    platform = platform or sys.platform
    system = system or LocalSystem(os.geteuid() == 0)
    out = _own_checks(settings, reach)
    out.extend(_mac_checks(system) if platform == "darwin" else _linux_checks(system))
    return out


class ChecksCache:
    """Runs the checks at most once per ttl_s, and one run at a time."""

    def __init__(self, compute, ttl_s=CHECKS_TTL_S, clock=time.monotonic, wall=time.time):
        self._compute = compute
        self._ttl = ttl_s
        self._clock = clock
        self._wall = wall
        self._lock = threading.Lock()
        self._at = None
        self._body = None

    def get(self):
        with self._lock:
            if self._body is None or self._clock() - self._at >= self._ttl:
                checks = self._compute()
                self._at = self._clock()
                self._body = {"checks": checks, "checked_at": self._wall()}
            return self._body
