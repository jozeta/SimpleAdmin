# SimpleAdmin - a simple web admin interface for this computer.
# Edit the settings below, then run:  powershell -ExecutionPolicy Bypass -File simpleadmin.ps1
param([switch]$Version)

# ---- SimpleAdmin settings ----
# Login password, in plain text. Set one.
# If it is empty, anyone on the allowed networks can log in (a warning is printed at start).
# It sits in single quotes, so double any ' you use (write it''s for it's).
$PASSWORD = ''
# Port to listen on.
$PORT = 8443
# Address to listen on. '0.0.0.0' = all network interfaces, '127.0.0.1' = this computer only.
$BIND = '0.0.0.0'
# Serve HTTPS with a self-signed certificate. Set to $false only on a network you fully trust.
$HTTPS = $true
# Folder where the file browser starts and is confined to. '%SystemDrive%\' = the Windows drive
# (normally C:\). Empty = your home folder.
$FILE_ROOT = '%SystemDrive%\'
# Stop the server after this many minutes with no activity. 0 = never.
$IDLE_TIMEOUT_MINUTES = 30
# Who may connect. 'private' = this computer, home/office networks (RFC 1918),
# link-local and IPv6 unique-local addresses. You can also list CIDRs, e.g. @('192.168.1.0/24').
$ALLOWED_NETWORKS = @('private')
# Shell for the terminal. Empty = powershell.exe.
$SHELL = ''
# Turn individual features off by setting them to $false.
$FEATURES = @{
    dashboard = $true
    files     = $true
    editor    = $true
    processes = $true
    terminal  = $true
    services  = $true
    logs      = $true
    updates   = $true
    power     = $true
    users     = $true
}
# Where the generated certificate is kept. Empty = %LOCALAPPDATA%\SimpleAdmin.
$STATE_DIR = ''
# ---- end of settings ----

