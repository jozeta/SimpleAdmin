# Settings: reads the config block globals and validates them.
import ipaddress
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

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


def load_settings(ns):
    password = _need(ns, "PASSWORD", (str,), "text")
    port = _need(ns, "PORT", (int,), "a whole number")
    if not 1 <= port <= 65535:
        raise SettingsError("PORT must be between 1 and 65535")
    bind = _need(ns, "BIND", (str,), "text")
    https = _need(ns, "HTTPS", (bool,), "true or false")
    file_root = _need(ns, "FILE_ROOT", (str,), "text")
    idle = _need(ns, "IDLE_TIMEOUT_MINUTES", (int, float), "a number")
    if idle < 0:
        raise SettingsError("IDLE_TIMEOUT_MINUTES must not be negative")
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

    return Settings(
        password=password, port=port, bind=bind, https=https,
        file_root=Path(file_root or "~").expanduser(),
        idle_timeout_s=float(idle) * 60 if idle else 0,
        allowed_networks=networks, shell=shell, features=features,
        state_dir=Path(state_dir or DEFAULT_STATE_DIR).expanduser(),
        extra_hosts=tuple(extra_hosts),
    )
