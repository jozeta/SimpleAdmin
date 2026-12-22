# Settings: reads the config block globals and validates them.
import ipaddress
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

DEFAULT_STATE_DIR = "~/.simpleadmin"

PRIVATE_NETWORKS = (
    "127.0.0.0/8", "::1/128", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
    "169.254.0.0/16", "fe80::/10", "fc00::/7",
)
FEATURE_NAMES = (
    "dashboard", "files", "editor", "processes", "terminal", "services", "logs", "updates", "power",
    "users", "security",
)


def _suggest(text):
    try:
        return str(ipaddress.ip_network(text, strict=False))
    except ValueError:
        return text


class SettingsError(Exception):
    """A setting in the config block is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    password: str
    port: int
    bind: str
    https: bool
    file_root: Path
    idle_timeout_s: float
    allowed_networks: List[object]
    shell: str
    features: Dict[str, bool]
    state_dir: Path
    extra_hosts: Tuple[str, ...] = ()
    session_timeout_s: float = 1800.0
    dashboard_refresh_s: float = 2.0
    processes_refresh_s: float = 3.0
    max_terminals: int = 8
    log_file: Optional[Path] = None
    read_only: bool = False


_LABEL = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")


def _extra_host(item):
    """One EXTRA_HOSTS entry as a case-folded name or a compressed address; SettingsError if not."""
    if not isinstance(item, str):
        raise SettingsError("EXTRA_HOSTS entries must be text, got %r" % (item,))
    if "%" not in item and item == item.strip():
        try:
            return ipaddress.ip_address(item).compressed
        except ValueError:
            pass
    name = item.lower()
    if name.endswith("."):
        name = name[:-1]
    if name and len(name) <= 253 and all(_LABEL.fullmatch(label) for label in name.split(".")):
        return name
    raise SettingsError(
        "EXTRA_HOSTS has an invalid entry %r: use a host name such as server.home.arpa or an IP "
        "address, without wildcards, ports or https://" % (item,))


def _need(ns, name, types, label):
    value = ns.get(name)
    if isinstance(value, bool) and bool not in types:
        raise SettingsError("%s must be %s" % (name, label))
    if not isinstance(value, types):
        raise SettingsError("%s must be %s" % (name, label))
    return value


def _optional(ns, name, default, types, label, low=None, high=None):
    """A setting newer than some config files: the default when the line is missing."""
    if name not in ns:
        return default
    value = _need(ns, name, types, label)
    number = isinstance(value, (int, float))
    if number and (not math.isfinite(value) or (low is not None and value < low) or (
            high is not None and value > high)):
        raise SettingsError("%s must be %s" % (name, label))
    return value


def load_settings(ns):
    password = _need(ns, "PASSWORD", (str,), "text")
    port = _need(ns, "PORT", (int,), "a whole number")
    if not 1 <= port <= 65535:
        raise SettingsError("PORT must be between 1 and 65535")
    bind = _need(ns, "BIND", (str,), "text")
    https = _need(ns, "HTTPS", (bool,), "true or false")
    file_root = _need(ns, "FILE_ROOT", (str,), "text")
    idle = _need(ns, "IDLE_TIMEOUT_MINUTES", (int, float), "a number")
    if idle < 0 or not math.isfinite(idle):
        raise SettingsError("IDLE_TIMEOUT_MINUTES must be a number of minutes, 0 or more")
    nets_in = _need(ns, "ALLOWED_NETWORKS", (list, tuple), "a list of CIDR strings")
    shell = _need(ns, "SHELL", (str,), "text")
    feats_in = _need(ns, "FEATURES", (dict,), "a dictionary")
    state_dir = _need(ns, "STATE_DIR", (str,), "text")
    extra_in = ns.get("EXTRA_HOSTS", [])  # older config files don't have the line
    if not isinstance(extra_in, (list, tuple)):
        raise SettingsError("EXTRA_HOSTS must be a list of host names or IP addresses")
    extra_hosts = []
    for item in extra_in:
        host = _extra_host(item)
        if host not in extra_hosts:
            extra_hosts.append(host)

    networks = []
    for item in nets_in:
        if not isinstance(item, str):
            raise SettingsError("ALLOWED_NETWORKS entries must be text, got %r" % (item,))
        for text in (PRIVATE_NETWORKS if item == "private" else (item,)):
            try:
                networks.append(ipaddress.ip_network(text, strict=True))
            except ValueError as err:
                msg = "ALLOWED_NETWORKS has an invalid network %r (%s)" % (text, err)
                if "host bits" in str(err):
                    msg += "; use the network address, e.g. %s" % _suggest(text)
                raise SettingsError(msg) from None

    unknown = sorted(set(feats_in) - set(FEATURE_NAMES))
    if unknown:
        raise SettingsError("FEATURES has unknown keys: %s" % ", ".join(map(str, unknown)))
    features = {}
    for name in FEATURE_NAMES:
        value = feats_in.get(name, True)
        if not isinstance(value, bool):
            raise SettingsError("FEATURES[%r] must be true or false" % name)
        features[name] = value

    session = _optional(ns, "SESSION_TIMEOUT_MINUTES", 30, (int, float),
                        "a number of minutes from 0 to 10080 (a week)", low=0, high=10080)
    dash = _optional(ns, "DASHBOARD_REFRESH_SECONDS", 2, (int, float),
                     "a number of seconds from 1 to 60", low=1, high=60)
    procs = _optional(ns, "PROCESSES_REFRESH_SECONDS", 3, (int, float),
                      "a number of seconds from 1 to 60", low=1, high=60)
    terminals = _optional(ns, "MAX_TERMINALS", 8, (int,), "a whole number from 1 to 64",
                          low=1, high=64)
    log_file = _optional(ns, "LOG_FILE", "", (str,), "text (a file path, or empty)")
    read_only = _optional(ns, "READ_ONLY", False, (bool,), "True or False")
    allow_empty = _optional(ns, "ALLOW_EMPTY_PASSWORD", False, (bool,), "True or False")
    if password == "" and not allow_empty:
        raise SettingsError(
            "PASSWORD is empty, so anyone on the allowed networks could log in. Set PASSWORD in "
            "the settings at the top of this file, or set ALLOW_EMPTY_PASSWORD = True to start "
            "without one.")

    return Settings(
        password=password, port=port, bind=bind, https=https,
        file_root=Path(file_root or "~").expanduser(),
        idle_timeout_s=float(idle) * 60 if idle else 0,
        allowed_networks=networks, shell=shell, features=features,
        state_dir=Path(state_dir or DEFAULT_STATE_DIR).expanduser(),
        extra_hosts=tuple(extra_hosts),
        session_timeout_s=float(session) * 60, dashboard_refresh_s=float(dash),
        processes_refresh_s=float(procs), max_terminals=terminals,
        log_file=Path(log_file).expanduser() if log_file else None,
        read_only=read_only,
    )
