# SimpleAdmin - a simple web admin interface for this computer.
# Edit the settings below, then run:  powershell -ExecutionPolicy Bypass -File simpleadmin.ps1
param([switch]$Version)

# ---- SimpleAdmin settings ----

# ---- Signing in ----
# Login password, in plain text. Set one: SimpleAdmin won't start with an empty password
# unless ALLOW_EMPTY_PASSWORD is $true.
# It sits in single quotes, so double any ' you use (write it''s for it's).
$PASSWORD = ''
# $true = start even when PASSWORD is empty. Then anyone on the allowed networks can log in
# without a password (a warning is printed at start). Leave it $false.
$ALLOW_EMPTY_PASSWORD = $false
# Log a browser out after this many minutes without activity; it must log in again. Activity is
# anything you do that reaches SimpleAdmin: opening sections, actions, saving, typing in the
# terminal or editor. Graphs and lists that refresh by themselves don't count. Two minutes before,
# the page counts down with "Stay logged in". 0 = stay logged in until the server stops (at most
# 10080, a week).
$SESSION_TIMEOUT_MINUTES = 30
# Stop the whole server after this many minutes with no activity from anyone. 0 = never.
# Two minutes before, the page shows a countdown with "Keep running".
$IDLE_TIMEOUT_MINUTES = 30
# $true = every section can be viewed, nothing can be changed, and the terminal is off.
$READ_ONLY = $false

# ---- Network ----
# Port to listen on.
$PORT = 8443
# Address to listen on. '0.0.0.0' = all network interfaces, '127.0.0.1' = this computer only.
$BIND = '0.0.0.0'
# Who may connect. 'private' = this computer, home/office networks (RFC 1918),
# link-local and IPv6 unique-local addresses. You can also list CIDRs, e.g. @('192.168.1.0/24').
$ALLOWED_NETWORKS = @('private')
# Serve HTTPS with a self-signed certificate. Set to $false only on a network you fully trust.
$HTTPS = $true
# Extra host names or IP addresses SimpleAdmin answers to and puts in its certificate, e.g.
# @('server.home.arpa', 'studio.tail1234.ts.net'). List only names you control. No wildcards.
$EXTRA_HOSTS = @()

# ---- Sections in the menu ----
# Set a section to $false to remove it from the menu and switch off everything behind it.
$FEATURES = @{
    dashboard = $true   # Dashboard: CPU, memory and GPU graphs, disks, system information
    files     = $true   # Files: browse, upload, download, rename, move, delete
    editor    = $true   # Files: open text files in the editor (needs files)
    processes = $true   # Processes: list, end and start programs
    terminal  = $true   # Terminal: PowerShell in the browser (also needed to start programs)
    services  = $true   # Services: start, stop and restart Windows services
    logs      = $true   # Logs: read the Windows event logs
    users     = $true   # Users: accounts and groups
    security  = $true   # Security: read-only checks of this computer's protections
    updates   = $true   # Updates: see and install Windows updates
    power     = $true   # Power: restart and shut down this computer
}

# ---- Refresh ----
# How often the dashboard graphs get new figures, in seconds (1 to 60).
$DASHBOARD_REFRESH_SECONDS = 2
# How often the Processes list refreshes by itself, in seconds (1 to 60).
$PROCESSES_REFRESH_SECONDS = 3

# ---- Files and terminal ----
# Folder where the file browser starts and is confined to. '%SystemDrive%\' = the Windows drive
# (normally C:\). Empty = your home folder.
$FILE_ROOT = '%SystemDrive%\'
# Shell for the terminal. Empty = powershell.exe.
$SHELL = ''
# How many terminals may be open at once (1 to 64).
$MAX_TERMINALS = 8

# ---- Advanced ----
# Also write the console log (start, refused connections, actions and who did them) to this file,
# with date and time. It is only ever a regular file of this account, readable by it alone.
# Empty = only the console. Example: '%USERPROFILE%\simpleadmin.log'.
$LOG_FILE = ''
# Where the generated certificate is kept. Empty = %LOCALAPPDATA%\SimpleAdmin. Only this account and
# administrators may be able to change it: a new folder is made that way, and any other is refused.
$STATE_DIR = ''
# ---- end of settings ----

