# Windows Defender Firewall: a temporary inbound rule for the port (private profile only) while
# SimpleAdmin runs as administrator. Without admin rights the caller prints guidance instead.
$SaFirewallRuleName = 'SimpleAdmin (temporary)'
# Test-SaElevated is in 40-stats.ps1 (the stats runspaces need it too).

# The line for active networks that Windows has set to Public, where the rule doesn't apply; nothing
# when there is none or Windows can't tell.
function Get-SaPublicNetworkWarning {
    try { $networks = @(Get-NetConnectionProfile -ErrorAction Stop) } catch { return }
    # A network's name comes from outside (a Wi-Fi name): no control characters in the console.
    $names = @($networks | Where-Object { [string]$_.NetworkCategory -eq 'Public' } |
        ForEach-Object { [SimpleAdmin.Log]::Printable([string]$_.Name, 100) })
    if ($names.Count -eq 0) { return }
    $settings = 'set to Private in Windows Settings (Network & internet).'
    if ($names.Count -eq 1) {
        "Warning: Windows has the network $($names[0]) set to Public. Other devices on it can't reach SimpleAdmin until it is $settings"
    } else {
        "Warning: Windows has these networks set to Public: $($names -join ', '). Other devices on them can't reach SimpleAdmin until they are $settings"
    }
}

function Get-SaNotElevatedWarning {
    param([Parameter(Mandatory = $true)][int]$Port)
    $why = 'Warning: SimpleAdmin is not running as administrator, so Windows Firewall may block other devices.'
    "$why Started as administrator, it adds a temporary firewall rule for port $Port, for networks set to Private only, and removes it on stop."
}

# Removes every rule with the temporary rule's name (also ones left by a run that was killed).
function Remove-SaFirewallRule {
    if (-not (Test-SaElevated)) { return }
    Get-NetFirewallRule -DisplayName $SaFirewallRuleName -ErrorAction SilentlyContinue |
        Remove-NetFirewallRule -ErrorAction SilentlyContinue
}

# Adds the rule; returns $true when it was added. Leftover rules are removed first.
function Add-SaFirewallRule {
    param([Parameter(Mandatory = $true)][int]$Port)
    if (-not (Test-SaElevated)) { return $false }
    Remove-SaFirewallRule
    New-NetFirewallRule -DisplayName $SaFirewallRuleName -Direction Inbound -Protocol TCP -LocalPort $Port `
        -Profile Private -Action Allow -ErrorAction Stop | Out-Null
    $true
}
