# Unit tests for the Windows services backend (src/ps/50-services.ps1). No real service is started
# or stopped: the actions run against a stand-in.
BeforeAll {
    . (Join-Path $PSScriptRoot 'Common.ps1')

    function New-Service([hashtable]$With = @{}) {
        $s = @{
            Name = 'Demo'; DisplayName = 'Demo Service'; State = 'Running'; StartMode = 'Auto'; DelayedAutoStart = $false
            ProcessId = 42; ExitCode = 0; ServiceSpecificExitCode = 0; PathName = 'C:\demo.exe -x'
        }
        foreach ($k in $With.Keys) { $s[$k] = $With[$k] }
        [pscustomobject]$s
    }
    function Get-Trigger([string]$Xml) {
        $doc = New-Object Xml.XmlDocument
        $doc.LoadXml($Xml)
        ConvertTo-SaTaskTrigger $doc.DocumentElement
    }
    # Stands in for a ServiceController; it notes what was asked of it.
    function New-Controller([string]$Status, [string]$Fail, [string[]]$Dependents = @()) {
        $c = [pscustomobject]@{
            Status = $Status; Fail = $Fail; Asked = (New-Object Collections.ArrayList)
            DependentServices = @($Dependents | ForEach-Object { [pscustomobject]@{ ServiceName = $_; Status = 'Running' } })
        }
        $c | Add-Member ScriptMethod Stop { [void]$this.Asked.Add('stop'); if ($this.Fail) { throw [InvalidOperationException]::new('outer', [ComponentModel.Win32Exception]::new($this.Fail)) }; $this.Status = 'Stopped' }
        $c | Add-Member ScriptMethod Start { [void]$this.Asked.Add('start'); if ($this.Fail) { throw [InvalidOperationException]::new('outer', [ComponentModel.Win32Exception]::new($this.Fail)) }; $this.Status = 'Running' }
        $c | Add-Member ScriptMethod WaitForStatus { param($Want, $Time) if ("$($this.Status)" -ne "$Want") { throw [TimeoutException]::new('late') } }
        $c | Add-Member ScriptMethod Refresh { }
        $c | Add-Member ScriptMethod Dispose { }
        $c
    }
    function Invoke-Action([string]$Id, [string]$Action) {
        Invoke-SaServiceAction -ArgsJson (@{ id = $Id; action = $Action } | ConvertTo-Json -Compress)
    }
}

Describe 'The service list' {
    It 'has every Windows service, by name' {
        $body = Get-SaServices
        $body.supported | Should -BeTrue
        $body.manager | Should -BeExactly 'windows'
        $names = @($body.services | ForEach-Object { $_.id })
        $names | Should -Contain 'Spooler'
        Add-Type -AssemblyName System.ServiceProcess
        @([ServiceProcess.ServiceController]::GetServices() | Where-Object { $names -notcontains $_.ServiceName }).Count | Should -BeLessThan 3
    }
    It 'says <state> for <what>' -ForEach @(
        @{ what = 'a running one'; with = @{}; state = 'running'; detail = ''; id = 42; boot = 'enabled' }
        @{ what = 'one that never started'; with = @{ State = 'Stopped'; ProcessId = 0; ExitCode = 1077; StartMode = 'Manual' }; state = 'stopped'; detail = ''; id = $null; boot = 'manual' }
        @{ what = 'one that ended badly'; with = @{ State = 'Stopped'; ProcessId = 0; ExitCode = 1067 }; state = 'failed'; detail = 'exit code 1067'; id = $null; boot = 'enabled' }
        @{ what = 'one with a code of its own'; with = @{ State = 'Stopped'; ProcessId = 0; ExitCode = 1066; ServiceSpecificExitCode = 7 }; state = 'failed'; detail = 'exit code 7'; id = $null; boot = 'enabled' }
        @{ what = 'a disabled one'; with = @{ State = 'Stopped'; ProcessId = 0; StartMode = 'Disabled' }; state = 'stopped'; detail = ''; id = $null; boot = 'disabled' }
        @{ what = 'a starting one'; with = @{ State = 'Start Pending' }; state = 'starting'; detail = ''; id = 42; boot = 'enabled' }
        @{ what = 'a stopping one'; with = @{ State = 'Stop Pending' }; state = 'stopping'; detail = ''; id = 42; boot = 'enabled' }
        @{ what = 'a paused one'; with = @{ State = 'Paused' }; state = 'running'; detail = 'paused'; id = 42; boot = 'enabled' }
    ) {
        $row = ConvertTo-SaService (New-Service $with)
        "$($row.state)|$($row.detail)|$($row.pid)|$($row.boot)" | Should -BeExactly "$state|$detail|$id|$boot"
        "$($row.id)|$($row.name)|$($row.description)|$($row.scope)|$($row.needs_admin)" | Should -BeExactly 'Demo|Demo|Demo Service|system|True'
    }
    It 'gives the details of one, and refuses an unknown name' {
        $info = Get-SaServiceInfo -ArgsJson '{"id":"Spooler"}'
        $info.program | Should -BeLike '*spoolsv.exe*'
        $info.path | Should -BeExactly 'HKLM\SYSTEM\CurrentControlSet\Services\Spooler'
        foreach ($id in 'no-such-thing', 'Spool*', "x' OR Name='Spooler", '') {
            (Get-SaServiceInfo -ArgsJson (@{ id = $id } | ConvertTo-Json)).refusal.code | Should -BeExactly 'not_found' -Because $id
        }
    }
}

Describe 'Starting and stopping a service' {
    BeforeEach {
        Mock Test-SaElevated { $true }
        Mock Get-SaServiceRows { New-Service @{ Name = $Name; StartMode = $mode } }
        $script:mode = 'Auto'
    }
    It 'does what was asked and gives the service back' {
        foreach ($case in @(@('stop', 'Running', 'stop'), @('start', 'Stopped', 'start'), @('restart', 'Running', 'stop,start'), @('restart', 'Stopped', 'start'))) {
            $script:c = New-Controller $case[1]
            Mock Get-SaServiceController { $c }
            (Invoke-Action 'Demo' $case[0]).service.id | Should -BeExactly 'Demo'
            $c.Asked -join ',' | Should -BeExactly $case[2]
        }
    }
    It 'gives Windows'' own reason when it fails' {
        $script:c = New-Controller 'Running' 'Access is denied'
        Mock Get-SaServiceController { $c }
        $r = (Invoke-Action 'Demo' 'stop').refusal
        "$($r.status) $($r.code) $($r.message)" | Should -BeExactly '502 failed Access is denied'
    }
    It 'stops nothing that running services depend on, and names them' {
        $script:c = New-Controller 'Running' '' @('Fax', 'Print')
        Mock Get-SaServiceController { $c }
        foreach ($action in 'stop', 'restart') {
            $r = (Invoke-Action 'Demo' $action).refusal
            "$($r.status) $($r.code)" | Should -BeExactly '502 failed'
            $r.message | Should -BeLike '*Fax, Print*'
        }
        $c.Asked.Count | Should -Be 0
    }
    It 'never touches one without administrator rights, an unknown one or with another action' {
        Mock Get-SaServiceController { throw 'touched' }
        (Invoke-Action 'Demo' 'delete').refusal.code | Should -BeExactly 'bad_request'
        $script:mode = 'Disabled'
        (Invoke-Action 'Demo' 'start').refusal.code | Should -BeExactly 'masked'
        Mock Test-SaElevated { $false }
        (Invoke-Action 'Demo' 'stop').refusal.code | Should -BeExactly 'not_elevated'
        Mock Get-SaServiceRows { }
        (Invoke-Action 'Demo' 'stop').refusal.code | Should -BeExactly 'not_found'
    }
}

Describe 'Scheduled tasks' {
    It 'puts <text> in words' -ForEach @(
        @{ text = 'every day at 03:15'; xml = '<CalendarTrigger><StartBoundary>2024-01-01T03:15:00</StartBoundary><ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay></CalendarTrigger>' }
        @{ text = 'every 3 days at 03:15'; xml = '<CalendarTrigger><StartBoundary>2024-01-01T03:15:00</StartBoundary><ScheduleByDay><DaysInterval>3</DaysInterval></ScheduleByDay></CalendarTrigger>' }
        @{ text = 'every Monday to Friday at 08:00'; xml = '<CalendarTrigger><StartBoundary>2024-01-01T08:00:00</StartBoundary><ScheduleByWeek><WeeksInterval>1</WeeksInterval><DaysOfWeek><Friday /><Monday /><Tuesday /><Wednesday /><Thursday /></DaysOfWeek></ScheduleByWeek></CalendarTrigger>' }
        @{ text = 'every Monday and Sunday at 08:00, every 2 weeks'; xml = '<CalendarTrigger><StartBoundary>2024-01-01T08:00:00</StartBoundary><ScheduleByWeek><WeeksInterval>2</WeeksInterval><DaysOfWeek><Sunday /><Monday /></DaysOfWeek></ScheduleByWeek></CalendarTrigger>' }
        @{ text = 'every month on day 5 at 08:00'; xml = '<CalendarTrigger><StartBoundary>2024-01-01T08:00:00</StartBoundary><ScheduleByMonth><DaysOfMonth><Day>5</Day></DaysOfMonth><Months><January /><February /><March /><April /><May /><June /><July /><August /><September /><October /><November /><December /></Months></ScheduleByMonth></CalendarTrigger>' }
        @{ text = 'once, on 2026-12-24 at 10:00'; xml = '<TimeTrigger><StartBoundary>2026-12-24T10:00:00</StartBoundary></TimeTrigger>' }
        @{ text = 'every hour'; xml = '<TimeTrigger><StartBoundary>2024-01-01T08:00:00</StartBoundary><Repetition><Interval>PT1H</Interval></Repetition></TimeTrigger>' }
        @{ text = 'every day at 08:00, then every 15 minutes for 2 hours'; xml = '<CalendarTrigger><StartBoundary>2024-01-01T08:00:00</StartBoundary><Repetition><Interval>PT15M</Interval><Duration>PT2H</Duration></Repetition><ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay></CalendarTrigger>' }
        @{ text = 'when the computer starts'; xml = '<BootTrigger />' }
        @{ text = 'when someone signs in'; xml = '<LogonTrigger />' }
        @{ text = ''; xml = '<CalendarTrigger><StartBoundary>2024-01-01T08:00:00</StartBoundary><ScheduleByMonth><DaysOfMonth><Day>5</Day></DaysOfMonth><Months><January /></Months></ScheduleByMonth></CalendarTrigger>' }
    ) {
        $t = Get-Trigger $xml
        [string]$t.text | Should -BeExactly $text
        $t.raw | Should -Not -BeNullOrEmpty
    }
    It 'writes any other schedule as it is defined' {
        (Get-Trigger '<CalendarTrigger><StartBoundary>2024-01-01T08:00:00</StartBoundary><ScheduleByMonth><DaysOfMonth><Day>5</Day></DaysOfMonth><Months><January /></Months></ScheduleByMonth></CalendarTrigger>').raw |
            Should -BeExactly 'CalendarTrigger: StartBoundary 2024-01-01T08:00:00, Day 5, January'
    }
    It 'leaves a switched-off trigger out of the words' {
        $xml = '<Task><Triggers><LogonTrigger /><TimeTrigger><StartBoundary>2025-01-01T00:00:00</StartBoundary><Enabled>false</Enabled></TimeTrigger></Triggers><Actions><Exec><Command>a.exe</Command><Arguments>-b</Arguments></Exec></Actions></Task>'
        $t = ConvertTo-SaTask ([pscustomobject]@{ Xml = $xml; Path = '\X\Y'; Enabled = $true; NextRunTime = [datetime]'1899-12-30'; LastRunTime = [datetime]'1999-11-30'; LastTaskResult = 267011 })
        $t.schedule_text | Should -BeExactly 'when someone signs in'
        $t.schedule | Should -BeLike 'LogonTrigger; TimeTrigger: *Enabled false'
        "$($t.name)|$($t.command)|$($t.next)|$($t.last)|$($t.last_result)" | Should -BeExactly 'X\Y|a.exe -b|||'
    }
    It 'reads the last result <code>' -ForEach @(
        @{ code = 0; ok = $true; text = 'Succeeded' }
        @{ code = 267009; ok = $true; text = 'Running now' }
        @{ code = 267014; ok = $false; text = 'Stopped before it finished' }
        @{ code = 1; ok = $false; text = 'Exit code 1' }
        @{ code = -2147024894; ok = $false; text = 'Exit code 0x80070002' }
    ) {
        $r = ConvertTo-SaTaskResult $code
        "$($r.ok) $($r.text)" | Should -BeExactly "$ok $text"
    }
    It 'has no result for one that has never run' { ConvertTo-SaTaskResult 267011 | Should -BeNullOrEmpty }
    It 'lists this computer''s tasks, soonest first' {
        $body = Get-SaScheduledTasks
        $body.tasks.Count | Should -BeGreaterThan 20
        @($body.tasks | ForEach-Object { $_.id } | Sort-Object -Unique).Count | Should -Be $body.tasks.Count
        $next = @($body.tasks | ForEach-Object { $_.next } | Where-Object { $_ })
        ($next -join ',') | Should -BeExactly (($next | Sort-Object) -join ',')
        $one = @($body.tasks | Where-Object { $_.next })[0]
        $folder = '\' + $one.name.Substring(0, $one.name.LastIndexOf('\') + 1)
        $real = (Get-ScheduledTask -TaskPath $folder -TaskName $one.name.Split('\')[-1] | Get-ScheduledTaskInfo).NextRunTime
        [math]::Abs($one.next - [DateTimeOffset]::new($real).ToUnixTimeSeconds()) | Should -BeLessOrEqual 1
        foreach ($t in $body.tasks) { $t.schedule | Should -Not -BeNullOrEmpty; ($null -ne $t.off_reason) | Should -Be (-not $t.enabled) }
    }
}
