# Unit tests for restart and shut down (src/cs/29-power.cs). No command ever runs here: a script
# block stands in for it.
BeforeAll {
    . (Join-Path $PSScriptRoot 'Common.ps1')
    function New-Power([bool]$Elevated = $true) {
        $script:now = 100.0; $script:ran = @(); $script:said = @(); $script:busy = $null
        $script:answer = New-Object SimpleAdmin.ToolResult
        [SimpleAdmin.Power]::new([Func[bool]] { $Elevated }.GetNewClosure(), [Func[string]] { $script:busy },
            [Func[string, SimpleAdmin.ToolResult]] { param($a) $script:ran += $a; $script:answer },
            [Action[Action]] { param($go) $script:go = $go }, [Action[string]] { param($l) $script:said += $l }, [Func[double]] { $script:now })
    }
    function Get-Refusal([scriptblock]$Do) {
        try { & $Do | Out-Null; 'nothing' } catch { $e = $_.Exception; while ($e.InnerException) { $e = $e.InnerException }; "$($e.Status) $($e.Code)" }
    }
}

Describe 'Restart and shut down' {
    It 'shows the commands and what it can do' {
        $s = (New-Power $false).Status()
        "$($s.elevated)|$($s.actions -join ',')|$($s.how.restart)|$($s.how.shutdown)|$($s.busy)" |
            Should -BeExactly 'False|restart,shutdown|shutdown.exe /r /f /t 0|shutdown.exe /s /f /t 0|'
    }
    It 'runs the command once, after the answer' {
        $p = New-Power
        $p.Request('shutdown')
        $ran.Count | Should -Be 0
        $p.Status().busy | Should -BeExactly 'This computer is already going to shut down.'
        Get-Refusal { $p.Request('restart') } | Should -BeExactly '409 busy'
        $go.Invoke()
        $ran -join ',' | Should -BeExactly '/s /f /t 0'
        $p.Pending() | Should -BeExactly 'shutdown'
    }
    It 'refuses another action, no rights and a running update' {
        $p = New-Power
        Get-Refusal { $p.Request('reboot') } | Should -BeExactly '400 bad_request'
        $script:busy = 'Updates are being installed.'
        Get-Refusal { $p.Request('restart') } | Should -BeExactly '409 busy'
        $p.Pending() | Should -BeNullOrEmpty
        $p = New-Power $false
        Get-Refusal { $p.Request('restart') } | Should -BeExactly '403 not_elevated'
        $ran.Count | Should -Be 0
    }
    It 'says why when the command fails, and can be asked again' {
        $p = New-Power
        $answer.ExitCode = 5; $answer.Output = "Access is denied.(5)`r`nmore"
        $p.Request('restart'); $go.Invoke()
        $said -join '|' | Should -BeExactly 'Error: the restart couldn''t be started (shutdown.exe /r /f /t 0): Access is denied.(5)'
        $p.Pending() | Should -BeNullOrEmpty
    }
    It 'stays pending after a time-out, and gives up with a warning ten minutes later' {
        $p = New-Power
        $answer.TimedOut = $true
        $p.Request('restart'); $go.Invoke()
        $p.Pending() | Should -BeExactly 'restart'
        $script:now += 700
        $p.Pending() | Should -BeNullOrEmpty
        $said[-1] | Should -BeLike 'Warning: the restart was asked for 700 s ago*'
    }
}

Describe 'Running a tool' {
    It 'gives its exit code and both outputs' {
        $r = [SimpleAdmin.Tool]::Run("$env:SystemRoot\System32\cmd.exe", '/c echo out& echo err 1>&2& exit 3', 20000)
        "$($r.ExitCode) $($r.TimedOut)" | Should -BeExactly '3 False'
        $r.Output | Should -Match 'out'
        $r.Output | Should -Match 'err'
    }
    It 'ends one that takes too long' {
        $watch = [Diagnostics.Stopwatch]::StartNew()
        [SimpleAdmin.Tool]::Run("$env:SystemRoot\System32\ping.exe", '-n 30 127.0.0.1', 500).TimedOut | Should -BeTrue
        $watch.Elapsed.TotalSeconds | Should -BeLessThan 10
    }
    It 'quotes <in> as one argument' -ForEach @(
        @{ in = 'plain'; out = 'plain' }, @{ in = ''; out = '""' }, @{ in = 'a b'; out = '"a b"' }
        @{ in = 'a"b'; out = '"a\"b"' }, @{ in = 'c:\x y\'; out = '"c:\x y\\"' }
    ) { [SimpleAdmin.Tool]::Quote($in) | Should -BeExactly $out }
}
