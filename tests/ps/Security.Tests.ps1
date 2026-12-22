# Unit tests for the Security section's Windows checks (src/ps/60-security.ps1) and the parts the
# core adds (src/cs/41-security-http.cs). Only reads; every source is replaced here.
BeforeAll {
    . (Join-Path $PSScriptRoot 'Common.ps1')
    function Get-Check([string]$Id) { @((Get-SaSecurityChecks)['checks'] | Where-Object { $_.id -eq $Id })[0] }
    function Get-Short([string]$Id) { $c = Get-Check $Id; if ($c) { "$($c.state): $($c.detail)" } else { 'left out' } }
}

Describe 'Security checks' {
    BeforeEach {
        # A computer with everything in order
        $script:reg = @{ 'Policies\System|EnableLUA' = 1; 'Policies\System|ConsentPromptBehaviorAdmin' = 5; 'SecureBoot\State|UEFISecureBootEnabled' = 1; 'Terminal Server|fDenyTSConnections' = 1 }
        $script:defender = [pscustomobject]@{ AntivirusEnabled = $true; RealTimeProtectionEnabled = $true; AntivirusSignatureAge = 0 }
        $script:others = @(); $script:profiles = @{ 1 = $true; 2 = $true; 4 = $true }; $script:lock = 1; $script:guest = [pscustomobject]@{ Name = 'Guest'; Disabled = $true }; $script:running = @()
        Mock Get-SaRegistryValue { foreach ($k in $script:reg.Keys) { $p, $n = $k -split '\|'; if ($Path.EndsWith($p) -and $Name -eq $n) { return $script:reg[$k] } } }
        Mock Get-SaDefenderStatus { $script:defender }
        Mock Get-SaAntivirusProducts { $script:others }
        Mock Get-SaFirewallProfile { $script:profiles[$Number] }
        Mock Get-SaDriveProtection { $script:lock }
        Mock Get-SaGuestAccount { $script:guest }
        Mock Test-SaServiceRunning { $script:running -contains $Name }
    }
    It 'says OK when everything is in order, in a fixed order' {
        $checks = (Get-SaSecurityChecks)['checks']
        ($checks | ForEach-Object { $_.id }) -join ' ' | Should -Be 'firewall antivirus disk_encryption auto_updates uac smb1 secure_boot auto_login guest sharing'
        ($checks | Where-Object { $_.state -ne 'ok' } | ForEach-Object { $_.id }) -join ' ' | Should -Be ''
        foreach ($c in $checks) { ($c.Keys | Sort-Object) -join ',' | Should -Be 'detail,how,id,state,title'; $c.how | Should -Be '' }
    }
    It 'names the networks without a firewall' {
        $script:profiles[4] = $false
        Get-Short 'firewall' | Should -Match '^attention: .*public networks'
        (Get-Check 'firewall').how | Should -Not -BeNullOrEmpty
    }
    It 'judges the virus protection, also another program''s' {
        $script:defender.RealTimeProtectionEnabled = $false
        Get-Short 'antivirus' | Should -Match '^attention: '
        $script:others = @([pscustomobject]@{ displayName = 'Other AV'; productState = 0x41000 })
        Get-Short 'antivirus' | Should -Match '^ok: Other AV'
        $script:others = @([pscustomobject]@{ displayName = 'Other AV'; productState = 0x40000 })
        Get-Short 'antivirus' | Should -Match '^attention: '
        $script:others = @(); $script:defender.RealTimeProtectionEnabled = $true; $script:defender.AntivirusSignatureAge = 12
        Get-Short 'antivirus' | Should -Match '^attention: .*12 days'
        $script:defender = $null
        Get-Short 'antivirus' | Should -Match '^unknown: '
    }
    It 'reads the disk''s protection' {
        Mock Test-SaElevated { $false }   # as administrator, 0 asks BitLocker itself (the next test)
        foreach ($pair in @(1, 'ok'), @(2, 'attention'), @(3, 'attention'), @(5, 'attention'), @(0, 'unknown'), @($null, 'unknown')) {
            $script:lock = $pair[0]
            (Get-Check 'disk_encryption').state | Should -Be $pair[1] -Because "$($pair[0])"
        }
    }
    It 'asks Windows itself about the disk as administrator, when Explorer doesn''t know' {
        $script:lock = 0; $script:admin = $true
        Mock Test-SaElevated { $script:admin }
        Mock Get-SaEncryptableVolume { $script:volume }
        # conversion (0 not encrypted, 1 encrypted, 2 and 4 on the way, 3 and 5 on the way back), protection
        foreach ($case in @(0, 0, 'attention: .*isn''t encrypted'), @(1, 1, 'ok: '), @(1, 0, 'attention: .*suspended'), @(2, 0, 'attention: .*being encrypted'),
            @(4, 0, 'attention: .*being encrypted'), @(3, 0, 'attention: .*being decrypted'), @(5, 0, 'attention: .*being decrypted'), @($null, 1, 'ok: '), @($null, 0, 'unknown: ')) {
            $script:volume = [pscustomobject]@{ ConversionStatus = $case[0]; ProtectionStatus = $case[1] }
            Get-Short 'disk_encryption' | Should -Match "^$($case[2])" -Because "$($case[0]) $($case[1])"
        }
        $script:volume = $null
        Get-Short 'disk_encryption' | Should -Match '^unknown: '
        (Get-Check 'disk_encryption').how | Should -Not -Match 'as administrator'
        $script:admin = $false; $script:volume = [pscustomobject]@{ ConversionStatus = 0; ProtectionStatus = 0 }
        Get-Short 'disk_encryption' | Should -Match '^unknown: .*only tells administrators'
        (Get-Check 'disk_encryption').how | Should -Match 'as administrator'
        Should -Invoke Get-SaEncryptableVolume -Times 11 -Exactly -Because 'only an administrator is told'
    }
    It 'sees updates turned off or paused' {
        $script:reg['WindowsUpdate\AU|NoAutoUpdate'] = 1
        Get-Short 'auto_updates' | Should -Match '^attention: .*policy'
        $script:reg.Remove('WindowsUpdate\AU|NoAutoUpdate')
        $script:reg['Services\wuauserv|Start'] = 4
        Get-Short 'auto_updates' | Should -Match '^attention: .*service'
        $script:reg.Remove('Services\wuauserv|Start')
        $script:reg['UX\Settings|PauseUpdatesExpiryTime'] = [DateTime]::UtcNow.AddDays(3).ToString('yyyy-MM-ddTHH:mm:ssZ')
        Get-Short 'auto_updates' | Should -Match '^attention: .*paused until \d{4}-\d\d-\d\d'
        $script:reg['UX\Settings|PauseUpdatesExpiryTime'] = '2020-01-01T00:00:00Z'
        Get-Short 'auto_updates' | Should -Match '^ok'
    }
    It 'sees asking before changes, SMB 1, Secure Boot and signing in by itself' {
        $script:reg['Policies\System|ConsentPromptBehaviorAdmin'] = 0
        Get-Short 'uac' | Should -Match '^attention'
        $script:reg['Policies\System|EnableLUA'] = 0
        Get-Short 'uac' | Should -Match '^attention'
        $script:reg['Services\mrxsmb10|Start'] = 2
        Get-Short 'smb1' | Should -Match '^attention'
        $script:reg['Services\mrxsmb10|Start'] = 4
        Get-Short 'smb1' | Should -Match '^ok'
        $script:reg['Services\srv|Start'] = 3
        Get-Short 'smb1' | Should -Match '^attention'
        $script:reg['LanmanServer\Parameters|SMB1'] = 0
        Get-Short 'smb1' | Should -Match '^ok'
        $script:reg['SecureBoot\State|UEFISecureBootEnabled'] = 0
        Get-Short 'secure_boot' | Should -Match '^attention'
        $script:reg.Remove('SecureBoot\State|UEFISecureBootEnabled')
        Get-Short 'secure_boot' | Should -Be 'left out'
        $script:reg['CurrentVersion\Winlogon|AutoAdminLogon'] = '1'
        $script:reg['CurrentVersion\Winlogon|DefaultUserName'] = 'alex'
        Get-Short 'auto_login' | Should -Match '^attention: .*alex'
    }
    It 'sees the guest account and what lets others in' {
        $script:guest.Disabled = $false
        Get-Short 'guest' | Should -Match '^attention'
        $script:reg['Terminal Server|fDenyTSConnections'] = 0
        $script:running = @('sshd')
        Get-Short 'sharing' | Should -Match '^attention: On: Remote Desktop, OpenSSH Server\.'
    }
    It 'says it can''t tell when a source fails, and goes on' {
        Mock Get-SaFirewallProfile { throw 'denied' }
        Mock Get-SaGuestAccount { throw 'denied' }
        Get-Short 'firewall' | Should -Match '^unknown'
        Get-Short 'guest' | Should -Match '^unknown'
        Get-Short 'uac' | Should -Match '^ok'
    }
}

Describe 'This computer' {
    It 'answers from the pool too, each check with a state' {
        $actions = New-SaActions -MaxRunspaces 1
        try { $body = $actions.Invoke('security', '{}') | ConvertFrom-Json } finally { $actions.Dispose() }
        @($body.checks).Count | Should -BeGreaterThan 7
        foreach ($c in $body.checks) { $c.state | Should -BeIn 'ok', 'attention', 'unknown' }
        ($body.checks | Where-Object { $_.id -in 'firewall', 'antivirus', 'uac', 'guest' -and $_.state -eq 'unknown' }).Count | Should -Be 0
    }
}

Describe 'The updates in the Security section' {
    It 'follows the last updates check' {
        $list = [Collections.Generic.List[SimpleAdmin.UpdateSource]]::new()
        $script:listing = [SimpleAdmin.UpdateListing]::new()
        $list.Add([SimpleAdmin.UpdateSource]::new('wu', 'Windows Update', $true, [Func[SimpleAdmin.UpdateListing]] { $script:listing }, [Func[[string[]], string]] { '' }))
        $script:restart = $false
        $u = [SimpleAdmin.Updates]::new([Func[bool]] { $true }, [Func[Collections.Generic.List[SimpleAdmin.UpdateSource]]] { , $list }, $null, [Func[string]] { $null },
            [Func[bool]] { $script:restart }, [Action[Action]] { param($a) $a.Invoke() }, $null, [Func[double]] { 5.0 })
        $short = { $c = $u.SummaryCheck(); "$($c['id']) $($c['state']): $($c['detail'])" }
        & $short | Should -Be "updates unknown: Updates haven't been checked yet."
        [void]$u.Check()
        & $short | Should -Be 'updates ok: No updates are waiting.'
        $script:listing.Updates.Add([SimpleAdmin.UpdateListing]::Item('a', 'A', $null, $null, $true, $true))
        [void]$u.Check()
        & $short | Should -Be 'updates attention: 1 update is waiting (1 for security). 1 of them restarts the computer.'
        $script:listing = [SimpleAdmin.UpdateListing]::new(); $script:listing.Error = 'It broke.'
        [void]$u.Check()
        & $short | Should -Be "updates unknown: The update tools couldn't be asked: It broke."
        $script:listing = [SimpleAdmin.UpdateListing]::new(); $script:restart = $true
        [void]$u.Check()
        & $short | Should -Be 'updates attention: No updates are waiting. A restart is needed to finish installing updates.'
    }
}
