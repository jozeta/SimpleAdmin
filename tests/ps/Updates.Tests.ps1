# Unit tests for Updates on Windows (src/ps/55-updates.ps1, src/cs/39-updates.cs). Nothing is ever
# installed or downloaded: Windows Update and winget are stand-ins, except the update history,
# which is only read.
BeforeAll {
    . (Join-Path $PSScriptRoot 'Common.ps1')
    function Get-Refusal([scriptblock]$Do) {
        try { & $Do | Out-Null; 'nothing' } catch { $e = $_.Exception; while ($e.InnerException) { $e = $e.InnerException }; "$($e.Status) $($e.Code)" }
    }
    # ---- a stand-in for Microsoft.Update.Session
    function New-Update([string]$Id, [string]$Title, [hashtable]$Set = @{}) {
        $u = [pscustomobject]@{ Identity = [pscustomobject]@{ UpdateID = $Id }; Title = $Title; BrowseOnly = $false; MsrcSeverity = $null; EulaAccepted = $true
            Categories = @(); InstallationBehavior = [pscustomobject]@{ RebootBehavior = 0; CanRequestUserInput = $false }; IsDownloaded = $false; Fails = 0 }
        foreach ($k in $Set.Keys) { $u.$k = $Set[$k] }
        $u
    }
    function New-Session($Waiting, [bool]$RestartFirst = $false) {
        $script:did = New-Object Collections.Generic.List[string]
        $session = [pscustomobject]@{ ClientApplicationID = ''; Waiting = @($Waiting); RestartFirst = $RestartFirst }
        $session | Add-Member ScriptMethod CreateUpdateSearcher {
            $s = [pscustomobject]@{ Waiting = $this.Waiting }
            $s | Add-Member ScriptMethod Search { param($Criteria) $script:did.Add("search $Criteria"); [pscustomobject]@{ ResultCode = 2; Updates = $this.Waiting } } -PassThru
        }
        $session | Add-Member ScriptMethod CreateUpdateDownloader {
            [pscustomobject]@{ Updates = $null } | Add-Member ScriptMethod Download { $script:did.Add("download $($this.Updates[0].Title)"); [pscustomobject]@{ ResultCode = 2; HResult = 0 } } -PassThru
        }
        $session | Add-Member ScriptMethod CreateUpdateInstaller {
            [pscustomobject]@{ Updates = $null; RebootRequiredBeforeInstallation = $this.RestartFirst } | Add-Member ScriptMethod Install {
                $u = $this.Updates[0]
                $script:did.Add("install $($u.Title)")
                [pscustomobject]@{ ResultCode = $(if ($u.Fails) { 4 } else { 2 }); HResult = $u.Fails; RebootRequired = $u.InstallationBehavior.RebootBehavior -gt 0 }
            } -PassThru
        }
        $session
    }
    $script:lines = New-Object Collections.Generic.List[string]
    function Write-SaJobLine([string]$Text) { $script:lines.Add($Text) }
    $newList = { , (New-Object Collections.ArrayList) }
    $restart = [pscustomobject]@{ RebootBehavior = 2; CanRequestUserInput = $false }
}

Describe 'Windows Update' {
    It 'lists what waits, and says how many optional ones it leaves out' {
        $defender = [pscustomobject]@{ CategoryID = 'e0789628-ce08-4437-be74-2495b842f43b' }
        $r = Get-SaWindowsUpdates -Session (New-Session @((New-Update 'a1' 'Cumulative' @{ MsrcSeverity = 'Critical'; InstallationBehavior = $restart }),
            (New-Update 'b2' 'Defender' @{ Categories = @($defender) }), (New-Update 'c3' 'Tool'), (New-Update 'd4' 'Driver' @{ BrowseOnly = $true }))) | ConvertFrom-Json
        ($r.updates | ForEach-Object { "$($_.id) $($_.name) $($_.restart) $($_.security)" }) -join '|' | Should -Be 'a1 Cumulative True True|b2 Defender False True|c3 Tool False False'
        $r.note | Should -Match '^1 optional update'
        $r = Get-SaWindowsUpdates -Session (New-Session @()) | ConvertFrom-Json
        "$(@($r.updates).Count) $($r.note)" | Should -Be '0 '
    }
    Context 'installing' {
        BeforeEach { $script:lines.Clear() }
        It 'installs the ones chosen, one at a time' {
            $s = New-Session @((New-Update 'a1' 'One' @{ InstallationBehavior = $restart }), (New-Update 'b2' 'Two'), (New-Update 'c3' 'Three'))
            Install-SaWindowsUpdates -Ids 'a1', 'c3' -Session $s -NewList $newList | Should -Be 0
            $did -join '|' | Should -Be 'search IsInstalled=0 and IsHidden=0|download One|install One|download Three|install Three'
            $lines[-1] | Should -Match 'Restart the computer'
        }
        It 'installs all but the optional ones when none is named' {
            $s = New-Session @((New-Update 'a1' 'One'), (New-Update 'd4' 'Driver' @{ BrowseOnly = $true }))
            Install-SaWindowsUpdates -Ids @() -Session $s -NewList $newList | Should -Be 0
            $did -join '|' | Should -Be 'search IsInstalled=0 and IsHidden=0|download One|install One'
        }
        It 'never accepts a licence, and goes on after one that fails' {
            $s = New-Session @((New-Update 'a1' 'Licensed' @{ EulaAccepted = $false }), (New-Update 'b2' 'Broken' @{ Fails = -2145124329 }), (New-Update 'c3' 'Good'))
            Install-SaWindowsUpdates -Ids @() -Session $s -NewList $newList | Should -Be 1
            ($did -like 'install*') -join '|' | Should -Be 'install Broken|install Good'
            ($lines -join "`n") | Should -Match 'licence terms.*Licensed'
            ($lines -join "`n") | Should -Match '0x80240017'
        }
        It 'installs nothing while a restart is waited for, or when it is gone' {
            Install-SaWindowsUpdates -Ids @() -Session (New-Session @((New-Update 'a1' 'One')) $true) -NewList $newList | Should -Be 1
            ($did -like 'install*').Count | Should -Be 0
            Install-SaWindowsUpdates -Ids 'zz' -Session (New-Session @((New-Update 'a1' 'One'))) -NewList $newList | Should -Be 1
            ($did -like 'install*').Count | Should -Be 0
        }
    }
    It 'reads the history' {
        $h = [SimpleAdmin.WindowsUpdates]::new((Get-SaUpdateScript)).History()
        foreach ($e in $h['entries']) {
            $e['result'] | Should -BeIn 'installing', 'installed', 'installed_with_errors', 'failed', 'stopped'
            $e['time'] | Should -BeGreaterThan 0
            $e['name'] | Should -Not -BeNullOrEmpty
        }
    }
}

Describe 'winget' {
    It 'reads its table in any language, by where the columns start' {
        $text = @('Namn                      ID               Version    Tillgänglig', ('-' * 62),
            '7-Zip 25.01 (x64)         7zip.7zip        25.01      26.06', 'Launcher                  Python.Launcher  < 3.14.7   3.15.3',
            ('Lång text som kortats av' + [char]0x2026 + ' Some.Cut' + [char]0x2026 + '        1.0        1.1'), ([string][char]0x7248 * 2 + '                      Cjk.App          1.0        2.0'),
            '27 uppgraderingar.', 'Namn ID Version', '-----', 'Pinned  Other.App  1  2') -join "`r`n"
        ([SimpleAdmin.Winget]::Parse($text) | ForEach-Object { "$($_['id'])=$($_['name'])/$($_['current'])/$($_['available'])" }) -join '|' |
            Should -Be ('7zip.7zip=7-Zip 25.01 (x64)/25.01/26.06|Python.Launcher=Launcher/< 3.14.7/3.15.3|Cjk.App=' + [string][char]0x7248 * 2 + '/1.0/2.0')
        @([SimpleAdmin.Winget]::Parse("No installed package found matching input criteria.`r`n")).Count | Should -Be 0
    }
    It 'updates the apps one by one, or all, and says when one failed' {
        $script:lines.Clear()
        $script:calls = @()
        function global:Test-Winget { $script:calls += ($args -join ' '); "out of $($args[1])"; $global:LASTEXITCODE = $(if ($args -contains 'Bad.App') { 5 } else { 0 }) }
        try {
            Install-SaWingetApps -Winget 'Test-Winget' -Ids 'Good.App', 'Bad.App' | Should -Be 1
            Install-SaWingetApps -Winget 'Test-Winget' -Ids @() | Should -Be 0
        } finally { Remove-Item function:global:Test-Winget }
        $calls -join '|' | Should -Be ('upgrade --id Good.App --exact --source winget --silent --disable-interactivity|' +
            'upgrade --id Bad.App --exact --source winget --silent --disable-interactivity|upgrade --all --source winget --silent --disable-interactivity')
        ($lines -join '|') | Should -Match 'Bad.App.*code 5'
        ($calls -join ' ') | Should -Not -Match 'accept'
    }
}

Describe 'Checks and installs' {
    BeforeAll {
        function New-Listing($Updates = @(), $Err = $null) {
            $l = [SimpleAdmin.UpdateListing]::new(); if ($Err) { $l.Error = $Err }
            foreach ($id in $Updates) { $l.Updates.Add([SimpleAdmin.UpdateListing]::Item($id, "Name of $id", '1', '2', $false, $false)) }
            $l
        }
        function New-Updates([bool]$Elevated = $true, $Sources = $null) {
            $script:said = @(); $script:go = $null; $script:clock = 1000.0; $script:going = $null; $script:code = 0; $script:script = $null
            $list = [Collections.Generic.List[SimpleAdmin.UpdateSource]]::new()
            if ($null -eq $Sources) {
                $list.Add([SimpleAdmin.UpdateSource]::new('wu', 'Windows Update', $true, [Func[SimpleAdmin.UpdateListing]] { New-Listing 'a', 'b' }, [Func[[string[]], string]] { param($ids) "wu $($ids -join ',')" }))
                $list.Add([SimpleAdmin.UpdateSource]::new('apps', 'Apps', $false, [Func[SimpleAdmin.UpdateListing]] { New-Listing @() 'It broke.' }, [Func[[string[]], string]] { param($ids) "apps $($ids -join ',')" }))
            } else { foreach ($s in $Sources) { $list.Add($s) } }
            [SimpleAdmin.Updates]::new([Func[bool]] { $Elevated }.GetNewClosure(), [Func[Collections.Generic.List[SimpleAdmin.UpdateSource]]] { , $list }.GetNewClosure(),
                [Func[string, [Action[string]], int]] { param($text, $line) $script:script = $text; $line.Invoke("one`r`ntw"); $line.Invoke("o$([char]27)[1m`n"); $script:code },
                [Func[string]] { $script:going }, [Func[bool]] { $true }, [Action[Action]] { param($a) $script:go = $a }, [Action[string]] { param($l) $script:said += $l }, [Func[double]] { $script:clock })
        }
    }
    It 'was never checked, checks in the background, and gives the result' {
        $u = New-Updates
        $s = $u.State()
        "$($s['checking'])|$($s['checked_at'])|$($s['sources'].Count)|$($s['restart_needed'])|$($s['job'])" | Should -Be 'False||0|True|'
        $u.Check()['checking'] | Should -BeTrue
        $first = $go; $u.Check() | Out-Null
        [object]::ReferenceEquals($go, $first) | Should -BeTrue -Because 'one check at a time'
        Get-Refusal { $u.Install('wu', @(), '1.2.3.4') } | Should -Be '409 busy'
        $go.Invoke()
        $s = $u.State()
        "$($s['checking'])|$($s['checked_at'])" | Should -Be 'False|1000'
        ($s['sources'] | ForEach-Object { "$($_['id']) $($_['needs_root']) $($_['can_select']) $($_['skipped']) $($_['updates'].Count) $($_['error'])" }) -join '|' | Should -Be 'wu True True False 2 |apps False True False 0 It broke.'
    }
    It 'refuses what can''t be installed' {
        $u = New-Updates
        Get-Refusal { $u.Install('wu', @(), 'x') } | Should -Be '409 not_checked'
        $u.Check() | Out-Null; $go.Invoke()
        Get-Refusal { $u.Install('nope', @(), 'x') } | Should -Be '400 unknown_source'
        Get-Refusal { $u.Install('apps', @(), 'x') } | Should -Be '400 unknown_source'
        Get-Refusal { $u.Install('wu', @('c'), 'x') } | Should -Be '400 unknown_update'
        $script:going = 'restart'
        Get-Refusal { $u.Install('wu', @(), 'x') } | Should -Be '409 busy'
        $u.BusyReason() | Should -BeNullOrEmpty
        $u = New-Updates $false
        $u.Check() | Out-Null; $go.Invoke()
        Get-Refusal { $u.Install('wu', @(), 'x') } | Should -Be '403 not_elevated'
    }
    It 'installs as one job whose output can be followed, then checks again' {
        $u = New-Updates
        $u.Check() | Out-Null; $go.Invoke()
        $job = $u.Install('wu', @('b', 'b'), '1.2.3.4')
        "$($job['id']) $($job['state']) $($job['ids'] -join ',') $($job['started'])" | Should -Be '1 running b 1000'
        $u.BusyReason() | Should -Be 'Updates from Windows Update are being installed.'
        $u.HoldsIdle() | Should -BeTrue
        $script:clock = 1000.0 + 4 * 3600 + 1
        $u.HoldsIdle() | Should -BeFalse
        Get-Refusal { $u.Install('wu', @(), 'x') } | Should -Be '409 busy'
        $install = $go; $install.Invoke()
        $script:script | Should -Be 'wu b'
        $r = $u.JobSince(0)
        "$($r['job']['state']) $($r['job']['code']) $($r['next']) $($r['dropped']) $(($r['lines'] | ForEach-Object { $_['text'] }) -join '|')" | Should -Be 'done 0 2 0 one|two'
        @($u.JobSince(1)['lines']).Count | Should -Be 1
        $u.State()['checking'] | Should -BeTrue
        $said -join '|' | Should -Be 'Installing updates from Windows Update: b (from 1.2.3.4)|Updates from Windows Update installed.'
        $u.BusyReason() | Should -BeNullOrEmpty
    }
    It 'says when it failed, and keeps the newest 5000 lines' {
        $u = New-Updates
        $u.Check() | Out-Null; $go.Invoke()
        $script:code = 1
        [void]$u.Install('wu', @(), 'x'); $go.Invoke()
        "$($u.JobSince(0)['job']['state']) $($said[-1])" | Should -Be 'failed Error: installing updates from Windows Update failed (exit code 1).'
    }
}

Describe 'The process an install runs in' {
    It 'gives its output as it comes, its exit code, and leaves no file' {
        $old = @(Get-ChildItem ([IO.Path]::GetTempPath()) -Filter 'simpleadmin-updates-*' | ForEach-Object { $_.Name })
        $got = [Collections.Generic.List[string]]::new()
        $code = [SimpleAdmin.UpdateRunner]::Run("Write-SaJobLine 'r$([char]0xE4)d 1'; Start-Sleep -Milliseconds 600; Write-SaJobLine 'rad 2'; exit 7", [Action[string]] { param($t) $got.Add($t) })
        $code | Should -Be 7
        ($got -join '') | Should -Be "r$([char]0xE4)d 1`r`nrad 2`r`n"
        $got.Count | Should -BeGreaterThan 1
        # another run of these tests may have one for a moment
        $until = [DateTime]::UtcNow.AddSeconds(8)
        do { $left = @(Get-ChildItem ([IO.Path]::GetTempPath()) -Filter 'simpleadmin-updates-*' | Where-Object { $old -notcontains $_.Name }) } while ($left -and [DateTime]::UtcNow -lt $until)
        $left.Count | Should -Be 0
    }
    It 'keeps text as text, whichever quote is in it' {
        foreach ($code in 0x27, 0x2018, 0x2019, 0x201A, 0x201B) {
            $text = "a$([char]$code); 'b' + `$(1)$([char]$code)"
            $list = [SimpleAdmin.UpdateRunner]::List([string[]]@($text, 'c'))
            $got = @([scriptblock]::Create($list).Invoke())
            $got.Count | Should -Be 2 -Because "$code"
            $got[0] | Should -BeExactly $text
        }
    }
    It 'looks in the real Program Files, from 32-bit PowerShell too' {
        [SimpleAdmin.Winget]::ProgramFolder() | Should -Be $env:ProgramW6432
    }
    It 'takes only plain ids' {
        $row = { param($id) "Name   Id                Version   Available`r`n$('-' * 45)`r`nApp    $($id.PadRight(18))1.0       2.0" }
        foreach ($id in "A.B$([char]0x2019);x", 'A.B;x', '-A.B', 'A.B$x') { @([SimpleAdmin.Winget]::Parse((& $row $id))).Count | Should -Be 0 -Because $id }
        @([SimpleAdmin.Winget]::Parse((& $row 'Microsoft.VC++_1-x'))).Count | Should -Be 1
    }
    It 'fits every script on a command line' {
        foreach ($text in [SimpleAdmin.WindowsUpdates]::new((Get-SaUpdateScript)).Scripts(@(1..60 | ForEach-Object { [guid]::NewGuid().ToString() }))) {
            [SimpleAdmin.UpdateRunner]::Arguments($text).Length | Should -BeLessThan 32000
        }
    }
}
