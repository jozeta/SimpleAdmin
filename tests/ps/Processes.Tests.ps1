# Unit tests for the Windows processes backend (src/cs/28-processes.cs). They only end programs
# they started themselves.
BeforeAll {
    . (Join-Path $PSScriptRoot 'Common.ps1')
    $script:procs = [SimpleAdmin.Processes]::new()
    $script:mine = New-Object Collections.ArrayList

    function Get-Row([int]$Id) { $procs.Listing()['processes'] | Where-Object { $_['pid'] -eq $Id } }
    # A program with no window, started as the page starts one.
    function Start-Quiet([string]$Command = 'ping -n 60 127.0.0.1') {
        $id = $procs.Start($Command)
        [void]$mine.Add($id)
        $id
    }
    # The code of the refusal a call gives, or 'none'.
    function Get-Refusal([scriptblock]$Call) {
        try { & $Call | Out-Null; 'none' } catch {
            $e = $_.Exception
            while ($e.InnerException) { $e = $e.InnerException }
            "$($e.Status) $($e.Code)"
        }
    }
    function Wait-Gone([int]$Id) {
        foreach ($i in 1..50) { if (-not (Get-Process -Id $Id -ErrorAction SilentlyContinue)) { return $true }; Start-Sleep -Milliseconds 100 }
        $false
    }
}
AfterAll { foreach ($id in $mine) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue } }

Describe 'The process list' {
    It 'has every process Windows lists, without the idle one' {
        $rows = $procs.Listing()['processes']
        $ids = @($rows | ForEach-Object { $_['pid'] })
        $ids | Should -Not -Contain 0
        $ids | Should -Contain 4
        $missing = @(Get-Process | Where-Object { $_.Id -ne 0 -and $ids -notcontains $_.Id -and (Get-Process -Id $_.Id -ErrorAction SilentlyContinue) })
        $missing.Count | Should -BeLessThan 5  # started between the two lists
    }
    It 'says who runs this one, from what program, with which command line and start' {
        $row = Get-Row $PID
        $me = [Diagnostics.Process]::GetCurrentProcess()
        $row['path'] | Should -Be $me.MainModule.FileName
        $row['name'] | Should -Be ([IO.Path]::GetFileName($me.MainModule.FileName))
        $row['user'] | Should -BeExactly $procs.Listing()['me']
        $row['user'] | Should -Be $env:USERNAME
        $row['command'] | Should -Be (Get-CimInstance Win32_Process -Filter "ProcessId=$PID").CommandLine
        $row['start'] | Should -BeExactly ([string]$me.StartTime.ToFileTimeUtc())
        $row['mem'] | Should -BeGreaterThan 10MB
        $row['ppid'] | Should -Be (Get-CimInstance Win32_Process -Filter "ProcessId=$PID").ParentProcessId
        $procs.Listing()['total_mem'] | Should -BeGreaterThan 500MB
    }
    It 'counts CPU in percent of one core' {
        $null = $procs.Listing()
        $watch = [Diagnostics.Stopwatch]::StartNew()
        while ($watch.ElapsedMilliseconds -lt 1500) { $null = [math]::Sqrt(2) }
        (Get-Row $PID)['cpu_pct'] | Should -BeGreaterThan 50
    }
    It 'names no parent when the number now belongs to a younger process' {
        foreach ($row in $procs.Listing()['processes']) {
            if ($row['ppid'] -eq 0) { continue }
            $parent = Get-Row $row['ppid']
            if ($parent) { [long]$parent['start'] | Should -BeLessOrEqual ([long]$row['start']) }
        }
    }
    It 'cuts a very long command line and marks it' {
        $id = Start-Quiet ('ping -n 60 127.0.0.1' + (' ' * 3900) + '-w 1000')
        (Get-Row $id)['command'].Length | Should -BeLessOrEqual 4100
        [SimpleAdmin.Processes]::Cut(('x' * 5000), 4096) | Should -BeExactly (('x' * 4096) + ' ' + [char]0x2026)
        [SimpleAdmin.Processes]::Cut(('x' * 4096), 4096) | Should -BeExactly ('x' * 4096)
        [SimpleAdmin.Processes]::Cut(('a' + ([string][char]0xE9 * 10)), 4) | Should -BeExactly ('a' + [char]0xE9 + ' ' + [char]0x2026)
    }
}

Describe 'Ports' {
    It 'shows a listening port and a connection with their program' {
        $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0)
        $listener.Start()
        $client = [Net.Sockets.TcpClient]::new()
        $udp = [Net.Sockets.UdpClient]::new([Net.IPEndPoint]::new([Net.IPAddress]::IPv6Loopback, 0))
        try {
            $port = $listener.LocalEndpoint.Port
            $client.Connect('127.0.0.1', $port)
            $answer = $procs.Ports()
            $answer['complete'] | Should -BeTrue
            $rows = @($answer['ports'] | Where-Object { $_['pid'] -eq $PID })
            $l = @($rows | Where-Object { $_['state'] -eq 'listen' -and $_['proto'] -eq 'tcp' -and $_['local_port'] -eq $port })
            $l.Count | Should -Be 1
            "$($l[0]['family']) $($l[0]['local']) [$($l[0]['remote'])] [$($l[0]['remote_port'])]" | Should -BeExactly '4 127.0.0.1 [] []'
            $l[0]['name'] | Should -Be (Get-Row $PID)['name']
            $l[0]['user'] | Should -Be $env:USERNAME
            $c = @($rows | Where-Object { $_['state'] -eq 'established' -and $_['remote_port'] -eq $port })
            $c.Count | Should -Be 1
            $c[0]['remote'] | Should -BeExactly '127.0.0.1'
            $u = @($rows | Where-Object { $_['proto'] -eq 'udp' -and $_['local_port'] -eq $udp.Client.LocalEndPoint.Port })
            "$($u.Count) $($u[0]['family']) $($u[0]['local']) $($u[0]['state'])" | Should -BeExactly '1 6 ::1 listen'
            $states = @($answer['ports'] | ForEach-Object { $_['state'] -ne 'listen' })
            ($states -join ',') | Should -BeExactly (($states | Sort-Object) -join ',')  # listening ones first
        } finally { $client.Close(); $listener.Stop(); $udp.Close() }
    }
}

Describe 'Process details' {
    It 'has the working folder, open files, children and start of this one' {
        $file = Join-Path $TestDrive 'open here.txt'
        $stream = [IO.File]::Create($file)
        try {
            $child = Start-Quiet
            $info = $procs.Info([string]$PID, (Get-Row $PID)['start'])
            $info['cwd'] | Should -Be ([Environment]::CurrentDirectory.TrimEnd('\'))
            $info['files_note'] | Should -BeNullOrEmpty
            $info['files_total'] | Should -BeGreaterThan 0
            @($info['files']).Count | Should -BeLessOrEqual 200
            (@($info['files'] | ForEach-Object { $_['path'] }) -join "`n") | Should -BeLike '*open here.txt*'
            @($info['children'] | ForEach-Object { $_['pid'] }) | Should -Contain $child
            $info['threads'] | Should -BeGreaterThan 1
            [math]::Abs($info['started'] - [DateTimeOffset]::new([Diagnostics.Process]::GetCurrentProcess().StartTime).ToUnixTimeSeconds()) | Should -BeLessOrEqual 1
            $info['command'] | Should -Be (Get-CimInstance Win32_Process -Filter "ProcessId=$PID").CommandLine
        } finally { $stream.Close() }
    }
    It 'answers in time about a program that waits on a pipe' {
        $start = [Diagnostics.ProcessStartInfo]::new("$env:SystemRoot\System32\more.com")
        $start.UseShellExecute = $false; $start.RedirectStandardInput = $true; $start.RedirectStandardOutput = $true; $start.CreateNoWindow = $true
        $p = [Diagnostics.Process]::Start($start)
        [void]$mine.Add($p.Id)
        Start-Sleep -Milliseconds 300
        $watch = [Diagnostics.Stopwatch]::StartNew()
        $info = $procs.Info([string]$p.Id, (Get-Row $p.Id)['start'])
        $watch.ElapsedMilliseconds | Should -BeLessThan 5000
        $info['cwd'] | Should -Not -BeNullOrEmpty
        $p.Kill()
    }
    It 'reads the working folder of a 32-bit program' -Skip:(-not (Test-Path "$env:SystemRoot\SysWOW64\ping.exe")) {
        $id = Start-Quiet "$env:SystemRoot\SysWOW64\ping.exe -n 60 127.0.0.1"
        Start-Sleep -Milliseconds 300
        $procs.Info([string]$id, (Get-Row $id)['start'])['cwd'] | Should -Be $env:USERPROFILE
    }
    It 'refuses a bad, ended or changed one' {
        Get-Refusal { $procs.Info('x', '1') } | Should -Be '400 bad_request'
        Get-Refusal { $procs.Info([string]$PID, $null) } | Should -Be '400 bad_request'
        Get-Refusal { $procs.Info('999999', '1') } | Should -Be '404 not_found'
        Get-Refusal { $procs.Info([string]$PID, '1') } | Should -Be '409 changed'
    }
    It 'says why the open files of a system process can''t be read' {
        $row = @($procs.Listing()['processes'] | Where-Object { $_['name'] -eq 'csrss.exe' })[0]
        $info = $procs.Info([string]$row['pid'], $row['start'])
        $info['files_note'] | Should -Not -BeNullOrEmpty
        $info['files_total'] | Should -BeNullOrEmpty
        $info['cwd'] | Should -BeNullOrEmpty
    }
}

Describe 'Ending a process' {
    It 'never ends what keeps Windows or SimpleAdmin running' {
        $rows = $procs.Listing()['processes']
        $parent = (Get-Row $PID)['ppid']
        foreach ($id in 0, 4, $PID, $parent) { Get-Refusal { $procs.End($id, 'x', $true) } | Should -Be '400 protected' -Because "$id" }
        # Asked with the wrong start, so nothing could be ended even if the check were missing.
        foreach ($name in 'csrss.exe', 'wininit.exe', 'services.exe', 'lsass.exe', 'smss.exe', 'winlogon.exe') {
            $row = @($rows | Where-Object { $_['name'] -eq $name })[0]
            Get-Refusal { $procs.End($row['pid'], 'x', $true) } | Should -Be '400 protected' -Because $name
        }
    }
    It 'checks the start before it ends anything' {
        $id = Start-Quiet
        Get-Refusal { $procs.End($id, '1', $true) } | Should -Be '409 changed'
        Get-Refusal { $procs.End(999999, '1', $true) } | Should -Be '404 not_found'
        Get-Process -Id $id | Should -Not -BeNullOrEmpty
    }
    It 'can''t ask a program without a window, and ends it by force' {
        $id = Start-Quiet
        $start = (Get-Row $id)['start']
        Get-Refusal { $procs.End($id, $start, $false) } | Should -Be '409 needs_force'
        Get-Process -Id $id | Should -Not -BeNullOrEmpty
        $procs.End($id, $start, $true)
        Wait-Gone $id | Should -BeTrue
        Get-Refusal { $procs.End($id, $start, $true) } | Should -Be '404 not_found'
    }
    It 'asks a program with a window to close, and it may tidy up' {
        $done = Join-Path $TestDrive 'closed.txt'
        $code = "Add-Type -AssemblyName System.Windows.Forms; `$f = New-Object Windows.Forms.Form; `$f.Text = 'SimpleAdmin test'; `$f.ShowInTaskbar = `$false; `$f.Opacity = 0; `$f.Add_FormClosing({ Set-Content -LiteralPath '$done' 'tidy' }); [void]`$f.ShowDialog()"
        $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($code))
        $id = Start-Quiet "powershell -NoProfile -EncodedCommand $encoded"
        $start = (Get-Row $id)['start']
        $answer = '409 needs_force'
        foreach ($i in 1..60) {  # until its window is up
            $answer = Get-Refusal { $procs.End($id, $start, $false) }
            if ($answer -ne '409 needs_force') { break }
            Start-Sleep -Milliseconds 250
        }
        $answer | Should -Be 'none'
        Wait-Gone $id | Should -BeTrue
        Get-Content -LiteralPath $done | Should -Be 'tidy'
    }
    It 'leaves another account''s process alone without administrator rights' -Skip:([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole('Administrators')) {
        $row = @($procs.Listing()['processes'] | Where-Object { $_['name'] -eq 'spoolsv.exe' -or $_['name'] -eq 'WmiPrvSE.exe' })[0]
        Get-Refusal { $procs.End($row['pid'], $row['start'], $true) } | Should -Be '403 not_elevated'
    }
}

Describe 'Starting a command' {
    It 'runs in the home folder with nothing to read and its output thrown away' {
        $out = Join-Path $TestDrive 'where.txt'
        $id = Start-Quiet "cmd /c `"cd > `"$out`" & set /p x= & echo read [%x%] >> `"$out`"`""
        Wait-Gone $id | Should -BeTrue
        (Get-Content -LiteralPath $out)[0] | Should -Be $env:USERPROFILE
    }
    It 'passes the words on as Windows programs read them, never through a shell' {
        $id = Start-Quiet 'ping -n 60 127.0.0.1 "a b" & calc | more > x'
        # ping refuses those words and ends; nothing else was started
        Wait-Gone $id | Should -BeTrue
        Test-Path (Join-Path $env:USERPROFILE 'x') | Should -BeFalse
    }
    It 'finds a program by name, by full path and from the home folder' {
        $sys = "$env:SystemRoot\System32"
        [SimpleAdmin.Processes]::FindProgram('ping', 'C:\home', "relative;.;;$sys") | Should -Be "$sys\ping.exe"
        [SimpleAdmin.Processes]::FindProgram('PING.EXE', 'C:\home', $sys) | Should -Be "$sys\ping.exe"
        [SimpleAdmin.Processes]::FindProgram('more', 'C:\home', $sys) | Should -Be "$sys\more.com"
        [SimpleAdmin.Processes]::FindProgram("$sys/ping", 'C:\home', '') | Should -Be "$sys\ping.exe"
        [SimpleAdmin.Processes]::FindProgram('.\ping.exe', $sys, '') | Should -Be "$sys\ping.exe"
        [SimpleAdmin.Processes]::FindProgram('~\ping', $sys, '') | Should -Be "$sys\ping.exe"
        [SimpleAdmin.Processes]::FindProgram('ping', $sys, 'relative;.') | Should -BeNullOrEmpty
        [SimpleAdmin.Processes]::FindProgram('C:ping', $sys, $sys) | Should -BeNullOrEmpty
    }
    It 'refuses what it can''t run, with the reason' {
        $bat = Join-Path $TestDrive 'do it.bat'
        Set-Content -LiteralPath $bat '@echo off'
        Get-Refusal { $procs.Start('') } | Should -Be '400 bad_command'
        Get-Refusal { $procs.Start('   ') } | Should -Be '400 bad_command'
        Get-Refusal { $procs.Start("ping`nx") } | Should -Be '400 bad_command'
        Get-Refusal { $procs.Start('"ping') } | Should -Be '400 bad_command'
        Get-Refusal { $procs.Start('ping ' + ('x' * 4096)) } | Should -Be '400 bad_command'
        Get-Refusal { $procs.Start('no-such-program-sa') } | Should -Be '404 not_found'
        Get-Refusal { $procs.Start("`"$bat`"") } | Should -Be '400 bad_command'
        Get-Refusal { $procs.Start("`"$bat.`"") } | Should -Be '400 bad_command'
        Get-Refusal { $procs.Start('a|b') } | Should -Be '404 not_found'
    }
    It 'gives the program none of SimpleAdmin''s open handles' {
        $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0)
        $listener.Start()
        $port = $listener.LocalEndpoint.Port
        $id = Start-Quiet
        $listener.Stop()
        # the port is free again while the program still runs
        $again = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, $port)
        { $again.Start() } | Should -Not -Throw
        $again.Stop()
        Get-Process -Id $id | Should -Not -BeNullOrEmpty
    }
}
