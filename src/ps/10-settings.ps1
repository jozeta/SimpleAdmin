# Settings: validates the config block values (same rules and messages as the Python server).
$SaFeatureNames = @('dashboard', 'files', 'editor', 'processes', 'terminal', 'services', 'logs', 'updates', 'power', 'users', 'security')
$SaSettingNames = @('PASSWORD', 'ALLOW_EMPTY_PASSWORD', 'PORT', 'BIND', 'HTTPS', 'FILE_ROOT', 'IDLE_TIMEOUT_MINUTES', 'ALLOWED_NETWORKS', 'SHELL', 'FEATURES', 'STATE_DIR',
    'SESSION_TIMEOUT_MINUTES', 'DASHBOARD_REFRESH_SECONDS', 'PROCESSES_REFRESH_SECONDS', 'MAX_TERMINALS', 'LOG_FILE', 'READ_ONLY', 'EXTRA_HOSTS')

function Test-SaWholeNumber($Value) {
    return $Value -is [int] -or $Value -is [long] -or $Value -is [int16] -or $Value -is [byte]
}

function Test-SaNumber($Value) {
    return (Test-SaWholeNumber $Value) -or $Value -is [double] -or $Value -is [single] -or $Value -is [decimal]
}

# Takes the config values (name -> value) and returns the checked settings, or throws with the
# message to print after "Error: ".
# One EXTRA_HOSTS entry as a lower-case name or an address; an error if it is neither.
function ConvertTo-SaExtraHost($Item) {
    if ($Item -isnot [string]) { throw "EXTRA_HOSTS entries must be text, got $Item" }
    $address = $null
    if ($Item -match '\A(\d{1,3}(\.\d{1,3}){3}|[0-9A-Fa-f:.]*:[0-9A-Fa-f:.]*)\z' -and [Net.IPAddress]::TryParse($Item, [ref]$address)) { return $address.ToString() }
    $name = $Item.ToLowerInvariant()
    if ($name.EndsWith('.')) { $name = $name.Substring(0, $name.Length - 1) }
    $label = '[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?'
    if ($name.Length -le 253 -and $name -cmatch "\A$label(\.$label)*\z") { return $name }
    throw "EXTRA_HOSTS has an invalid entry '$Item': use a host name such as server.home.arpa or an IP address, without wildcards, ports or https://"
}

function Get-SaSettings {
    param([Parameter(Mandatory = $true)][hashtable]$Config)
    $need = {
        param($Name, $Test, $Label)
        $value = $Config[$Name]
        if ($null -eq $value -or -not (& $Test $value)) { throw "$Name must be $Label" }
        $value
    }
    # A setting newer than some settings blocks: the default when the line is missing.
    $optional = {
        param($Name, $Default, $Test, $Label)
        $value = $Config[$Name]
        if ($null -eq $value) { return $Default }
        if (-not (& $Test $value)) { throw "$Name must be $Label" }
        $value
    }
    $text = { param($v) $v -is [string] }
    $password = & $need 'PASSWORD' $text 'text'
    $port = & $need 'PORT' { param($v) Test-SaWholeNumber $v } 'a whole number'
    if ($port -lt 1 -or $port -gt 65535) { throw 'PORT must be between 1 and 65535' }
    $bind = & $need 'BIND' $text 'text'
    $https = & $need 'HTTPS' { param($v) $v -is [bool] } 'true or false ($true or $false)'
    $fileRoot = & $need 'FILE_ROOT' $text 'text'
    $idle = & $need 'IDLE_TIMEOUT_MINUTES' { param($v) Test-SaNumber $v } 'a number'
    if ($idle -lt 0) { throw 'IDLE_TIMEOUT_MINUTES must not be negative' }
    $networksIn = $Config['ALLOWED_NETWORKS']
    if ($null -eq $networksIn -or -not ($networksIn -is [array] -or $networksIn -is [Collections.IList])) {
        throw "ALLOWED_NETWORKS must be a list of CIDR strings, such as @('private')"
    }
    foreach ($item in $networksIn) {
        if ($item -isnot [string]) { throw "ALLOWED_NETWORKS entries must be text, got $item" }
    }
    try { $networks = [SimpleAdmin.Net]::ParseNetworks([string[]]@($networksIn)) }
    catch { throw $_.Exception.InnerException.Message }
    $extraHosts = New-Object Collections.Generic.List[string]
    $extraIn = $Config['EXTRA_HOSTS']  # older settings blocks don't have the line
    if ($null -ne $extraIn) {
        if ($extraIn -isnot [Collections.IList]) { throw "EXTRA_HOSTS must be a list of host names or IP addresses, such as @('server.home.arpa')" }
        foreach ($item in $extraIn) {
            $extra = ConvertTo-SaExtraHost $item
            if (-not $extraHosts.Contains($extra)) { $extraHosts.Add($extra) }
        }
    }
    $shell = & $need 'SHELL' $text 'text'
    $featuresIn = & $need 'FEATURES' { param($v) $v -is [Collections.IDictionary] } 'a hashtable, such as @{ dashboard = $true }'
    $stateDir = & $need 'STATE_DIR' $text 'text'

    $unknown = @($featuresIn.Keys | Where-Object { $SaFeatureNames -notcontains [string]$_ } | Sort-Object)
    if ($unknown.Count -gt 0) { throw ('FEATURES has unknown keys: ' + ($unknown -join ', ')) }
    $features = [ordered]@{}
    foreach ($name in $SaFeatureNames) {
        $value = $true
        foreach ($key in $featuresIn.Keys) { if ([string]$key -eq $name) { $value = $featuresIn[$key] } }
        if ($value -isnot [bool]) { throw "FEATURES['$name'] must be true or false (`$true or `$false)" }
        $features[$name] = $value
    }

    $minutes = { param($v) (Test-SaNumber $v) -and $v -ge 0 -and $v -le 10080 }
    $seconds = { param($v) (Test-SaNumber $v) -and $v -ge 1 -and $v -le 60 }
    $session = & $optional 'SESSION_TIMEOUT_MINUTES' 30 $minutes 'a number of minutes from 0 to 10080 (a week)'
    $dashboard = & $optional 'DASHBOARD_REFRESH_SECONDS' 2 $seconds 'a number of seconds from 1 to 60'
    $processes = & $optional 'PROCESSES_REFRESH_SECONDS' 3 $seconds 'a number of seconds from 1 to 60'
    $terminals = & $optional 'MAX_TERMINALS' 8 { param($v) (Test-SaWholeNumber $v) -and $v -ge 1 -and $v -le 64 } 'a whole number from 1 to 64'
    $logFile = & $optional 'LOG_FILE' '' $text 'text (a file path, or empty)'
    $readOnly = & $optional 'READ_ONLY' $false { param($v) $v -is [bool] } 'True or False ($true or $false)'
    $allowEmpty = & $optional 'ALLOW_EMPTY_PASSWORD' $false { param($v) $v -is [bool] } 'True or False ($true or $false)'
    if ($password -eq '' -and -not $allowEmpty) {
        $why = 'PASSWORD is empty, so anyone on the allowed networks could log in.'
        throw "$why Set PASSWORD in the settings at the top of this file, or set ALLOW_EMPTY_PASSWORD = True to start without one."
    }

    if ($fileRoot -match '^~(?:[\\/]|$)') {
        $fileRoot = Join-Path ([Environment]::GetFolderPath('UserProfile')) $fileRoot.Substring(1)
    }
    if ($fileRoot -eq '') { $fileRoot = [Environment]::GetFolderPath('UserProfile') }
    if ($stateDir -eq '') { $stateDir = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'SimpleAdmin' }
    if ($logFile -ne '') {
        $logFile = [Environment]::ExpandEnvironmentVariables($logFile)
        if (-not [IO.Path]::IsPathRooted($logFile)) {
            $logFile = Join-Path (Get-Location -PSProvider FileSystem).ProviderPath $logFile
        }
    }
    @{
        Password                = $password
        Port                    = [int]$port
        Bind                    = $bind
        Https                   = $https
        FileRoot                = [Environment]::ExpandEnvironmentVariables($fileRoot)
        IdleTimeoutSeconds      = [double]$idle * 60
        Networks                = $networks
        ExtraHosts              = $extraHosts.ToArray()
        Shell                   = $shell
        Features                = $features
        StateDir                = [Environment]::ExpandEnvironmentVariables($stateDir)
        SessionTimeoutSeconds   = [double]$session * 60
        DashboardRefreshSeconds = [double]$dashboard
        ProcessesRefreshSeconds = [double]$processes
        MaxTerminals            = [int]$terminals
        LogFile                 = $logFile
        ReadOnly                = $readOnly
    }
}

# Windows PowerShell 5.1 reads a script without a byte order mark in the ANSI code page, so a
# password with an a-ring saved as UTF-8 by Notepad would arrive garbled. If the file is UTF-8
# without a BOM, read the text settings again from its UTF-8 text. Returns name -> value for the
# text settings assigned in the settings block (the last assignment wins), or an empty table.
function Read-SaUtf8TextSettings {
    param([Parameter(Mandatory = $true)][string]$Path)
    $found = @{}
    $bytes = [IO.File]::ReadAllBytes($Path)
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) { return $found }
    $ascii = $true
    foreach ($b in $bytes) { if ($b -gt 0x7F) { $ascii = $false; break } }
    if ($ascii) { return $found }
    try { $text = (New-Object Text.UTF8Encoding($false, $true)).GetString($bytes) }
    catch { return $found }  # not UTF-8: the ANSI reading was right
    $begin = $text.IndexOf('# ---- SimpleAdmin settings ----')
    $end = $text.IndexOf('# ---- end of settings ----')
    if ($begin -lt 0 -or $end -lt $begin) { return $found }
    $tokens = $null; $errors = $null
    $ast = [Management.Automation.Language.Parser]::ParseInput($text.Substring($begin, $end - $begin), [ref]$tokens, [ref]$errors)
    $assignments = $ast.FindAll({ param($n) $n -is [Management.Automation.Language.AssignmentStatementAst] }, $false)
    foreach ($a in $assignments) {
        $left = $a.Left -as [Management.Automation.Language.VariableExpressionAst]
        $right = $a.Right -as [Management.Automation.Language.CommandExpressionAst]
        if ($null -eq $left -or $null -eq $right) { continue }
        $name = $left.VariablePath.UserPath.ToUpperInvariant()
        $value = $right.Expression -as [Management.Automation.Language.StringConstantExpressionAst]
        if ($null -ne $value -and @('PASSWORD', 'BIND', 'FILE_ROOT', 'SHELL', 'STATE_DIR', 'LOG_FILE') -contains $name) {
            $found[$name] = $value.Value
        }
    }
    $found
}
