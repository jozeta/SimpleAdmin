#!/usr/bin/env python3
# SimpleAdmin - a simple web admin interface for this computer.
# Edit the settings below, then run:  python3 simpleadmin.py

# ---- SimpleAdmin settings ----
# Login password, in plain text. Set one.
# If it is empty, anyone on the allowed networks can log in (a warning is printed at start).
PASSWORD = ""
# Port to listen on.
PORT = 8443
# Address to listen on. "0.0.0.0" = all network interfaces, "127.0.0.1" = this computer only.
BIND = "0.0.0.0"
# Serve HTTPS with a self-signed certificate. Set to False only on a network you fully trust.
HTTPS = True
# Folder where the file browser starts and is confined to. "/" = the whole disk, "~" or empty =
# your home folder.
FILE_ROOT = "/"
# Stop the server after this many minutes with no activity. 0 = never.
IDLE_TIMEOUT_MINUTES = 30
# Who may connect. "private" = this computer, home/office networks (RFC 1918),
# link-local and IPv6 unique-local addresses. You can also list CIDRs, e.g. ["192.168.1.0/24"].
ALLOWED_NETWORKS = ["private"]
# Shell for the terminal. Empty = your login shell.
SHELL = ""
# Turn individual features off by setting them to False.
FEATURES = {
    "dashboard": True,
    "files": True,
    "editor": True,
    "processes": True,
    "terminal": True,
    "services": True,
    "logs": True,
    "updates": True,
    "power": True,
    "users": True,
    "security": True,
}
# Extra host names or IP addresses SimpleAdmin answers to and puts in its certificate, e.g.
# ["server.home.arpa", "studio.tail1234.ts.net"]. List only names you control. No wildcards.
EXTRA_HOSTS = []
# Where the generated certificate is kept.
STATE_DIR = "~/.simpleadmin"
# ---- end of settings ----

