# Start-up: settings, certificate, the core server, the firewall rule, Ctrl+C and clean-up.

# One console line. The core's Log keeps lines from its threads and from here in one order.
function Write-SaLine {
    param([string]$Line)
    if ('SimpleAdmin.Log' -as [type]) { [SimpleAdmin.Log]::Say($Line) } else { [Console]::Out.WriteLine($Line) }
}

# Windows PowerShell 5.1 started from inside PowerShell 7 inherits PowerShell 7's module paths and
# then loads the wrong built-in modules (the Cert: drive goes missing). Keep only its own paths.
function Repair-SaModulePath {
    if ($PSVersionTable.PSEdition -eq 'Core') { return }
    $kept = @($env:PSModulePath -split ';' | Where-Object { $_ -and $_ -notmatch '\\PowerShell\\' })
    $env:PSModulePath = $kept -join ';'
}

function Get-SaInnermostMessage {
    param($ErrorRecord)
    $e = $ErrorRecord.Exception
    while ($null -ne $e.InnerException) { $e = $e.InnerException }
    $e.Message
}

# Runs the server until it is stopped; returns the exit code.
function Invoke-SaMain {
    param([string]$ScriptPath, [hashtable]$Config)
    Repair-SaModulePath
    try {
        Import-SaCore -Source $SaCoreSource
    } catch {
        Write-SaLine ('Error: the network core could not be compiled: ' + (Get-SaInnermostMessage $_))
        return 1
    }
    if ($ScriptPath -and $PSVersionTable.PSEdition -ne 'Core') {
        $utf8 = Read-SaUtf8TextSettings -Path $ScriptPath
        foreach ($key in $utf8.Keys) { $Config[$key] = $utf8[$key] }
    }
    try {
        $settings = Get-SaSettings -Config $Config
    } catch {
        Write-SaLine ('Error: ' + $_.Exception.Message)
        return 1
    }
    [SimpleAdmin.Log]::SetFile($settings.LogFile)
    try {
        # STATE_DIR is made private if missing; one another account could change is refused.
        [SimpleAdmin.StateFolder]::Prepare($settings.StateDir)
    } catch {
        Write-SaLine ('Error: ' + (Get-SaInnermostMessage $_))
        return 1
    }
    if ($settings.Password -eq '') {
        Write-SaLine 'Warning: PASSWORD is empty. Anyone on the allowed networks can log in.'
    }
    $hostname = [Net.Dns]::GetHostName()
    $ips = [SimpleAdmin.Addresses]::LocalIps($hostname)
    $names = [SimpleAdmin.Addresses]::ServerNames($hostname, $settings.ExtraHosts)
    $addresses = [SimpleAdmin.Addresses]::ServerAddresses($settings.Bind, $ips, $settings.ExtraHosts)
    $cert = $null
    if ($settings.Https) {
        try {
            $cert = Get-SaCertificate -StateDir $settings.StateDir -Hostnames $names -IPs $addresses
        } catch {
            Write-SaLine ('Error: ' + $_.Exception.Message)
            return 1
        }
    }

    $options = New-Object SimpleAdmin.ServerOptions
    $options.Password = $settings.Password
    $options.Port = $settings.Port
    $options.Bind = $settings.Bind
    $options.Certificate = $cert
    $options.IdleTimeoutSeconds = $settings.IdleTimeoutSeconds
    $options.SessionTimeoutSeconds = $settings.SessionTimeoutSeconds
    $options.DashboardRefreshSeconds = $settings.DashboardRefreshSeconds
    $options.ProcessesRefreshSeconds = $settings.ProcessesRefreshSeconds
    $options.ReadOnly = $settings.ReadOnly
    $options.Shell = $settings.Shell
    $options.MaxTerminals = $settings.MaxTerminals
    $options.StateDir = $settings.StateDir
    $options.FileRoot = $settings.FileRoot
    $options.UpdateScripts = Get-SaUpdateScript
    $options.Networks = $settings.Networks
    $options.Version = $SaVersion
    $options.Hostname = $hostname
    $options.Ips = $ips
    $options.HostNames = $names
    $options.HostAddresses = $addresses
    foreach ($name in $settings.Features.Keys) { $options.SetFeature($name, $settings.Features[$name]) }
    foreach ($url in $SaAssets.Keys) { $options.AddAsset($url, $SaAssets[$url].Type, $SaAssets[$url].Base64) }

    $actions = New-SaActions
    $server = New-Object SimpleAdmin.Server($options, $actions)
    try {
        $server.Start()
    } catch {
        Write-SaLine ('Error: ' + (Get-SaInnermostMessage $_))
        return 1
    }

    $firewall = $false
    $keys = $false
    try {
        $loopback = $settings.Bind -match '^127\.' -or $settings.Bind -eq '::1'
        if (-not $loopback) {
            if (Test-SaElevated) {
                try { $firewall = Add-SaFirewallRule -Port $settings.Port -Networks $settings.Networks }
                catch { Write-SaLine ('Warning: the temporary firewall rule could not be added (' + $_.Exception.Message + '). Other devices may be blocked.') }
            } else {
                Write-SaLine (Get-SaNotElevatedWarning -Port $settings.Port)
            }
            foreach ($line in @(Get-SaPublicNetworkWarning)) { Write-SaLine $line }
        }
        foreach ($ip in [SimpleAdmin.Addresses]::ListenAddresses($settings.Bind, $ips)) {
            Write-SaLine ('Listening on ' + $server.Scheme + '://' + [SimpleAdmin.Addresses]::UrlHost($ip) + ':' + $settings.Port)
        }
        foreach ($extra in $settings.ExtraHosts) {
            Write-SaLine ('Also answers at ' + $server.Scheme + '://' + [SimpleAdmin.Addresses]::UrlHost($extra) + ':' + $settings.Port)
        }
        if ($null -ne $cert) {
            Write-SaLine ('Certificate fingerprint (SHA-256): ' + [SimpleAdmin.Addresses]::Fingerprint($cert.RawData))
        }
        Write-SaLine 'Ctrl+C to stop'
        try {
            if (-not [Console]::IsInputRedirected) {
                [Console]::TreatControlCAsInput = $true
                $keys = $true
            }
        } catch {
            $keys = $false
        }
        $stop = $false
        while (-not $stop -and -not $server.WaitForStop(250)) {
            while ($keys -and [Console]::KeyAvailable) {
                $key = [Console]::ReadKey($true)
                if ($key.Key -eq [ConsoleKey]::C -and ($key.Modifiers -band [ConsoleModifiers]::Control)) { $stop = $true }
            }
        }
    } finally {
        $server.Stop()
        if ($keys) { try { [Console]::TreatControlCAsInput = $false } catch { $keys = $false } }
        if ($firewall) { Remove-SaFirewallRule; [SimpleAdmin.ConsoleClose]::Forget() }
        Write-SaLine 'SimpleAdmin stopped.'
    }
    return 0
}
