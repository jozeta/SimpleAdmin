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
READ_WHOLE_MAX = 1 << 20  # /etc/passwd and /etc/shadow, read whole: 1 MiB is ~15 000 accounts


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


def sshd_settings(path, read, glob, listable=None):
    """(settings, complete): the global sshd keywords (lower case) as sshd reads them, the first
    value winning, Include expanded in place, stopping at the first Match block (what follows is
    conditional). complete is False when a file couldn't be read (often: only root may) or there
    were more than _SSHD_MAX_FILES files, or an Include folder couldn't be listed, so the
    settings may not be what sshd uses."""
    state = {"out": {}, "seen": set(), "complete": True,
             "listable": listable or (lambda folder: True)}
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
                if not state["listable"](os.path.dirname(pattern)):
                    state["complete"] = False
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

    def read(self, path, whole=False):
        """At most 64 KiB of a regular file; with whole, all of it (up to READ_WHOLE_MAX, else
        OSError: a check must not judge a file it read only part of). Anything else (a FIFO, a
        device, a folder) raises OSError at once instead of blocking."""
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise OSError("not a regular file: %s" % path)
            with os.fdopen(fd, "rb") as f:
                fd = None
                if not whole:
                    return f.read(65536).decode("utf-8", "replace")
                data = f.read(READ_WHOLE_MAX + 1)
                if len(data) > READ_WHOLE_MAX:
                    raise OSError("too large to read whole: %s" % path)
                return data.decode("utf-8", "replace")
        finally:
            if fd is not None:
                os.close(fd)

    def exists(self, path):
        return os.path.exists(path)

    def listable(self, folder):
        """False for a folder that exists, or may, but can't be listed (its files are
        unknown). True when it is missing: there is nothing to list."""
        try:
            st = os.stat(folder)
        except (FileNotFoundError, NotADirectoryError):
            return True
        except OSError:  # e.g. a parent that can't be searched
            return False
        return not stat.S_ISDIR(st.st_mode) or os.access(folder, os.R_OK | os.X_OK)

    def glob(self, pattern):
        """Matching regular files, sorted. A link whose target can't be looked at (no
        permission, or gone) stays, so reading it says which."""
        return sorted(p for p in _glob.glob(pattern)
                      if os.path.isfile(p) or (os.path.islink(p) and not os.path.exists(p)))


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


def _read_judged(system, path):
    """(text, blind): a file read whole, or None with blind True when it may exist but
    couldn't be read (no permission, too large, not a regular file). Only a missing file is
    not blind: os.path.exists can't tell missing from unsearchable, the error can."""
    try:
        return system.read(path, whole=True), False
    except (FileNotFoundError, NotADirectoryError):
        return None, False
    except (OSError, UnicodeDecodeError):
        return None, True


def _read(system, path, whole=False):
    try:
        return system.read(path, whole=True) if whole else system.read(path)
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


_MAC_LOGINWINDOW = "/Library/Preferences/com.apple.loginwindow"
# launchd loads these only while they are on in System Settings → General → Sharing
_MAC_SHARING = (("com.openssh.sshd", "Remote Login (SSH)"),
                ("com.apple.screensharing", "Screen Sharing"),
                ("com.apple.smbd", "File Sharing"))


def parse_stealth(text):
    """socketfilterfw --getstealthmode: 'Firewall stealth mode is on' (older: 'Stealth mode
    enabled'). True, False or None."""
    low = (text or "").lower()
    if "stealth" not in low:
        return None
    if re.search(r"\b(on|enabled)\b", low):
        return True
    if re.search(r"\b(off|disabled)\b", low):
        return False
    return None


def parse_launchd_system_services(text):
    """The labels in the services block of `launchctl print system` (readable without root),
    or None when there is no such block."""
    labels, inside, seen = set(), False, False
    for line in (text or "").splitlines():
        stripped = line.strip()
        if not inside:
            if stripped == "services = {":
                inside = seen = True
            continue
        if stripped == "}":
            inside = False
            continue
        parts = stripped.split()
        if len(parts) >= 3:
            labels.add(parts[-1])
    return labels if seen else None


def _mac_more(system):
    out = []
    user = _try(system, ["/usr/bin/defaults", "read", _MAC_LOGINWINDOW, "autoLoginUser"])
    how = "System Settings → Users & Groups → Automatically log in as: Off."
    if user is None:
        out.append(_check("auto_login", "Automatic login", "unknown",
                          "The login settings couldn't be read.", how))
    elif user.strip():
        out.append(_check("auto_login", "Automatic login", "attention",
                          "This Mac logs in as %s by itself when it starts: anyone who turns "
                          "it on gets that account." % user.strip(), how))
    else:
        out.append(_check("auto_login", "Automatic login", "ok",
                          "Starting this Mac asks for a password."))
    guest = _try(system, ["/usr/bin/defaults", "read", _MAC_LOGINWINDOW, "GuestEnabled"])
    how = "System Settings → Users & Groups → Guest User: off."
    if guest is None:
        out.append(_check("guest", "Guest account", "unknown",
                          "The guest account's state couldn't be read.", how))
    elif guest.strip() == "1":
        out.append(_check("guest", "Guest account", "attention",
                          "The guest account is on: anyone can log in without a password.",
                          how))
    else:  # 0, or the key missing (off)
        out.append(_check("guest", "Guest account", "ok", "The guest account is off."))
    stealth = parse_stealth(_try(system, [_MAC_FIREWALL[0], "--getstealthmode"]))
    how = "System Settings → Network → Firewall → Options → Enable stealth mode."
    firewall = parse_socketfilterfw(_try(system, _MAC_FIREWALL) or "")
    if firewall is False:  # stealth mode is part of the firewall: off with it
        out.append(_check("stealth", "Stealth mode", "attention",
                          "Stealth mode only works while the firewall is on, and the firewall "
                          "is off: this Mac answers pings and probes of closed ports.",
                          "Turn the firewall on first (System Settings → Network → Firewall), "
                          "then Options → Enable stealth mode."))
    elif stealth is None:
        out.append(_check("stealth", "Stealth mode", "unknown",
                          "Stealth mode's state couldn't be read.", how))
    elif stealth:
        out.append(_check("stealth", "Stealth mode", "ok",
                          "This Mac doesn't answer pings or probes of closed ports."))
    else:
        out.append(_check("stealth", "Stealth mode", "attention",
                          "This Mac answers pings and probes of closed ports, so it is easy to "
                          "find on a network.", how))
    labels = parse_launchd_system_services(_try(system, ["/bin/launchctl", "print", "system"]))
    how = "Turn off what you don't use in System Settings → General → Sharing."
    if labels is None:
        out.append(_check("sharing", "Sharing", "unknown",
                          "Which sharing services are on couldn't be read.", how))
    else:
        on = [name for label, name in _MAC_SHARING if label in labels]
        if on:
            out.append(_check("sharing", "Sharing", "attention",
                              "On: %s. Each lets others on the network connect to this Mac."
                              % ", ".join(on), how))
        else:
            out.append(_check("sharing", "Sharing", "ok",
                              "Remote Login, Screen Sharing and File Sharing are off."))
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
    text, unread = _read_judged(system, path)
    if text is None and not unread:  # sshd isn't installed
        return None
    conf, complete = sshd_settings(path, system.read, system.glob, system.listable)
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
    out.extend(_linux_more(system))
    return out


def parse_passwd_uid0(text):
    """Account names other than root with user ID 0 in /etc/passwd."""
    names = []
    for line in (text or "").split("\n"):  # \n only, as the C library reads it
        if line.lstrip().startswith(("#", "+", "-")):
            continue
        fields = line.split(":")
        if len(fields) < 4 or fields[0] in ("root", ""):
            continue
        try:  # the C library reads the number: 00 and +0 are root too
            uid = int(fields[2].strip(), 10)
        except ValueError:
            continue
        if uid == 0:
            names.append(fields[0])
    return names


def parse_shadow_empty(text):
    """Accounts whose password field in /etc/shadow is empty: they sign in with none."""
    return [f[0] for f in (line.split(":") for line in (text or "").split("\n"))
            if len(f) >= 2 and f[0] and not f[0].startswith(("#", "+", "-")) and f[1] == ""]


def ini_value(text, section, key):
    """The last value of key in [section] of an INI-style file (section "*" = any), or None."""
    current, value = None, None
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip()
            continue
        if "=" in line and (section == "*" or current == section):
            k, v = line.split("=", 1)
            if k.strip().lower() == key.lower():
                value = v.strip()
    return value


def ini_sections(text, aliases=None):
    """{section: {key (lowercase): last value}} of an INI-style file. aliases maps a section
    name to the one it stands for, so the last value of either wins."""
    aliases = aliases or {}
    out, current = {}, ""
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip()
            current = aliases.get(current, current)
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            out.setdefault(current, {})[k.strip().lower()] = v.strip()
    return out


def lightdm_autologin(text):
    """True if any seat logs in by itself. [Seat:*] (or the old [SeatDefaults]) is the default
    each [Seat:name] inherits unless it sets the key itself."""
    sections = ini_sections(text, aliases={"SeatDefaults": "Seat:*"})
    default = sections.get("Seat:*", {})

    def auto(values):
        return bool(values.get("autologin-user")) or _truthy(values.get("autologin-guest"))
    seats = [dict(default, **values) for name, values in sections.items()
             if name.startswith("Seat:") and name != "Seat:*"]
    return auto(default) or any(auto(seat) for seat in seats)


def _truthy(value):
    return (value or "").strip().lower() in ("true", "1", "yes")


def _settings_in_order(system, folders, pattern, main):
    """The files of a display manager's drop-in folders (each sorted) and then its main file,
    in the order it reads them (later wins), read whole. Returns (files, blind): files is
    [(path, text)] of those read; blind the files or folders that exist but couldn't be read,
    so their settings are unknown."""
    paths, blind = [], []
    for folder in folders:
        if not system.listable(folder):
            blind.append(folder)
        paths.extend(system.glob(folder + "/" + pattern))
    files = []
    for path in paths + [main]:
        text, unread = _read_judged(system, path)
        if text is not None:
            files.append((path, text))
        elif unread:
            blind.append(path)
    return files, blind


def _settings_text(files):
    # each file starts a fresh section: one a file left open doesn't run into the next
    return "\n".join("[]\n" + text for _, text in files)


def _gdm_on(text):
    return (_truthy(ini_value(text, "daemon", "AutomaticLoginEnable"))
            or _truthy(ini_value(text, "daemon", "TimedLoginEnable")))


def _sddm_on(text):
    return bool(ini_value(text, "Autologin", "User"))


def _autologin_files(system):
    """(on, blind, seen): the settings that turn automatic login on, the ones that couldn't
    be read, and whether any display manager's settings exist at all. GDM: automatic or timed
    login; LightDM: a user or the guest, per seat; SDDM: a user in [Autologin]. LightDM and
    SDDM read their drop-ins first and the main file last (later wins)."""
    on, blind, seen = [], [], False
    for path in ("/etc/gdm3/custom.conf", "/etc/gdm3/daemon.conf", "/etc/gdm/custom.conf"):
        text, unread = _read_judged(system, path)
        if text is not None:
            seen = True
            if _gdm_on(text):
                on.append(path)
        elif unread:
            seen = True
            blind.append(path)
    for files, folder_blind, judge, name in (
            # LightDM's own order: system, local, xdg and /etc drop-ins, then lightdm.conf.
            # It reads only *.conf; SDDM every file in its folders.
            (*_settings_in_order(system, ["/usr/share/lightdm/lightdm.conf.d",
                                          "/usr/local/share/lightdm/lightdm.conf.d",
                                          "/etc/xdg/lightdm/lightdm.conf.d",
                                          "/etc/lightdm/lightdm.conf.d"],
                                 "*.conf", "/etc/lightdm/lightdm.conf"),
             lightdm_autologin, "LightDM"),
            (*_settings_in_order(system, ["/usr/lib/sddm/sddm.conf.d", "/etc/sddm.conf.d"],
                                 "*", "/etc/sddm.conf"),
             _sddm_on, "SDDM")):
        blind.extend(folder_blind)
        seen = seen or bool(files) or bool(folder_blind)
        if files and judge(_settings_text(files)):
            # name the files that set it, not every file read
            on.extend([path for path, text in files if judge(text)] or [name])
    return on, blind, seen


def _linux_more(system):
    out = []
    passwd = _read(system, "/etc/passwd", whole=True)
    title = "Accounts with root rights"
    if passwd is None:
        out.append(_check("uid0", title, "unknown", "/etc/passwd couldn't be read whole."))
    else:
        uid0 = parse_passwd_uid0(passwd)
        if uid0:
            out.append(_check("uid0", title, "attention",
                              "Besides root, these accounts have user ID 0, so they are root: "
                              "%s." % ", ".join(uid0),
                              "Give them another user ID, or remove them if you don't know "
                              "them."))
        else:
            out.append(_check("uid0", title, "ok", "Only root has user ID 0."))
    if system.elevated:  # /etc/shadow is readable by root only
        shadow, unread = _read_judged(system, "/etc/shadow")
        if unread:
            out.append(_check("empty_passwords", "Empty passwords", "unknown",
                              "/etc/shadow couldn't be read whole."))
        elif shadow is not None:
            empty = parse_shadow_empty(shadow)
            if empty:
                out.append(_check("empty_passwords", "Empty passwords", "attention",
                                  "These accounts sign in with no password: %s."
                                  % ", ".join(empty),
                                  "sudo passwd <name> to set one, or sudo passwd -l <name> to "
                                  "lock the account."))
            else:
                out.append(_check("empty_passwords", "Empty passwords", "ok",
                                  "No account signs in without a password."))
    on, blind, seen = _autologin_files(system)
    if on:
        out.append(_check("auto_login", "Automatic login", "attention",
                          "The desktop logs in by itself when the computer starts (%s): "
                          "anyone who turns it on gets that account." % ", ".join(on),
                          "Turn automatic login off in the desktop's user settings."))
    elif blind:
        out.append(_check("auto_login", "Automatic login", "unknown",
                          "These display manager settings couldn't be read: %s. Run "
                          "SimpleAdmin as root to check them." % ", ".join(blind)))
    elif seen:
        out.append(_check("auto_login", "Automatic login", "ok",
                          "The desktop asks for a password when the computer starts."))
    aslr = (_read(system, "/proc/sys/kernel/randomize_va_space") or "").strip()
    if aslr:
        kptr = (_read(system, "/proc/sys/kernel/kptr_restrict") or "").strip()
        dmesg = (_read(system, "/proc/sys/kernel/dmesg_restrict") or "").strip()
        weak = []
        if aslr != "2":
            weak.append("Address randomization is %s (2 is full)" % aslr)
        if kptr == "0":
            weak.append("kernel addresses are shown to every user (kptr_restrict 0)")
        if dmesg == "0":
            weak.append("every user can read the kernel log (dmesg_restrict 0)")
        if weak:
            text = "; ".join(weak) + "."
            out.append(_check("kernel", "Kernel hardening", "attention",
                              text[0].upper() + text[1:],
                              "Set kernel.randomize_va_space = 2, kernel.kptr_restrict = 1 and "
                              "kernel.dmesg_restrict = 1 in a file in /etc/sysctl.d/, then: "
                              "sudo sysctl --system"))
        else:
            out.append(_check("kernel", "Kernel hardening", "ok",
                              "Full address randomization; kernel addresses and the kernel log "
                              "are kept from other users."))
    sync = (_try(system, ["/usr/bin/timedatectl", "show", "-p", "NTPSynchronized",
                          "--value"]) or "").strip()
    if sync == "yes":
        out.append(_check("time_sync", "Time sync", "ok",
                          "The clock is kept in sync, so log times can be trusted."))
    elif sync == "no":
        out.append(_check("time_sync", "Time sync", "attention",
                          "The clock isn't synchronized: log times may be off, which makes an "
                          "incident hard to follow.",
                          "sudo timedatectl set-ntp true"))
    return out


def security_checks(settings, reach, platform=None, system=None):
    """The Security section's list: SimpleAdmin's own settings, then this computer's protections.
    Each item is {id, title, state: ok|attention|unknown, detail, how}."""
    platform = platform or sys.platform
    system = system or LocalSystem(os.geteuid() == 0)
    out = _own_checks(settings, reach)
    if platform == "darwin":
        out.extend(_mac_checks(system))
        out.extend(_mac_more(system))
    else:
        out.extend(_linux_checks(system))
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
