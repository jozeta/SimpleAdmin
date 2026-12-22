# The apps installed on this computer (GET /api/updates/apps, Windows only): what Settings > Installed
# apps lists, from the uninstall keys in the registry, without Store apps. Read-only. They run in the
# pooled runspaces: name every function in $SaAppFunctions.
$SaAppFunctions = 'ConvertTo-SaApps', 'Get-SaInstalledApps'

# The apps under one uninstall key. Scope: 'computer' (everyone) or 'user' (only this account).
function ConvertTo-SaApps {
    param([Microsoft.Win32.RegistryKey]$Key, [string]$Scope)
    $line = { param($v) $t = ([string]$v -replace '[\p{C}\s]+', ' ').Trim(); if ($t.Length -gt 200) { $t.Substring(0, 200) } elseif ($t) { $t } else { $null } }
    foreach ($id in $Key.GetSubKeyNames()) {
        try { $app = $Key.OpenSubKey($id) } catch { continue }  # not readable for this account
        if ($null -eq $app) { continue }
        try {
            $name = & $line $app.GetValue('DisplayName')
            # parts of another app, and updates, aren't apps of their own
            if (-not $name -or $app.GetValue('SystemComponent') -eq 1 -or $app.GetValue('ParentKeyName') -or $app.GetValue('ReleaseType')) { continue }
            $date = [DateTime]::MinValue
            $dated = [DateTime]::TryParseExact([string]$app.GetValue('InstallDate'), 'yyyyMMdd', [Globalization.CultureInfo]::InvariantCulture, 'None', [ref]$date)
            $size = $app.GetValue('EstimatedSize')
            [ordered]@{
                name = $name; version = & $line $app.GetValue('DisplayVersion'); publisher = & $line $app.GetValue('Publisher')
                installed = $(if ($dated) { $date.ToString('yyyy-MM-dd', [Globalization.CultureInfo]::InvariantCulture) } else { $null })
                size = $(if ($size -is [int] -and $size -gt 0) { [long]$size * 1024 } else { $null })
                scope = $Scope
            }
        } finally { $app.Close() }
    }
}

function Get-SaInstalledApps {
    $path = 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall'
    $places = @(, @('LocalMachine', 'Default', 'computer'))
    if ([Environment]::Is64BitOperatingSystem) { $places = @('LocalMachine', 'Registry64', 'computer'), @('LocalMachine', 'Registry32', 'computer') }
    $places += , @('CurrentUser', 'Default', 'user')
    $seen = @{}
    $list = New-Object Collections.ArrayList
    foreach ($place in $places) {
        $hive = [Microsoft.Win32.RegistryKey]::OpenBaseKey([Microsoft.Win32.RegistryHive]$place[0], [Microsoft.Win32.RegistryView]$place[1])
        try {
            $key = $hive.OpenSubKey($path)
            if ($null -eq $key) { continue }
            try {
                foreach ($app in ConvertTo-SaApps -Key $key -Scope $place[2]) {
                    $same = "$($app.name)|$($app.version)|$($app.scope)"
                    if (-not $seen.ContainsKey($same)) { $seen[$same] = $true; [void]$list.Add($app) }
                }
            } finally { $key.Close() }
        } finally { $hive.Close() }
    }
    @{ apps = @($list | Sort-Object { $_.name }) }
}
