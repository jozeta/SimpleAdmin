# Windows Defender Firewall: a temporary inbound rule for the port (private profile only) while
# SimpleAdmin runs as administrator. Without admin rights the caller prints guidance instead.
$SaFirewallRuleName = 'SimpleAdmin (temporary)'
# Test-SaElevated is in 40-stats.ps1 (the stats runspaces need it too).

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
