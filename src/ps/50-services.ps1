# The Services section: Windows services (list, details, start, stop, restart) and the scheduled
# tasks (read-only). These run in the pooled runspaces: name every function in $SaServiceFunctions.
# A refusal is @{ refusal = @{ status; code; message } }; the core answers with it as an error.
$SaServiceFunctions = 'New-SaRefusal', 'Get-SaServiceRows', 'Get-SaServiceController', 'ConvertTo-SaService', 'Get-SaServices',
'Get-SaServiceInfo', 'Wait-SaService', 'Invoke-SaServiceAction', 'Get-SaXmlText', 'ConvertTo-SaDuration', 'Get-SaWeekdayText',
'Get-SaCalendarText', 'ConvertTo-SaTaskTrigger', 'ConvertTo-SaTaskResult', 'Get-SaTaskUser', 'ConvertTo-SaTask', 'Get-SaScheduledTasks'

function New-SaRefusal {
    param([int]$Status, [string]$Code, [string]$Message)
    @{ refusal = [ordered]@{ status = $Status; code = $Code; message = $Message } }
}

# ---- services

# Every service, or the one with exactly this name.
function Get-SaServiceRows {
    param([string]$Name)
    $query = @{ ClassName = 'Win32_Service'; OperationTimeoutSec = 30; ErrorAction = 'Stop' }
    if (-not $PSBoundParameters.ContainsKey('Name')) { return Get-CimInstance @query }
    $query.Filter = "Name='" + $Name.Replace('\', '\\').Replace("'", "\'") + "'"
    Get-CimInstance @query | Where-Object { $_.Name -ceq $Name }
}

function Get-SaServiceController {
    param([string]$Name)
    Add-Type -AssemblyName System.ServiceProcess
    New-Object ServiceProcess.ServiceController($Name)
}

function ConvertTo-SaService {
    param($Row)
    $code = [long]$Row.ExitCode
    if ($code -eq 1066) { $code = [long]$Row.ServiceSpecificExitCode }  # the service has a code of its own
    $detail = ''
    switch ($Row.State) {
        'Running' { $state = 'running' }
        'Paused' { $state = 'running'; $detail = 'paused' }
        { $_ -in 'Start Pending', 'Continue Pending' } { $state = 'starting' }
        { $_ -in 'Stop Pending', 'Pause Pending' } { $state = 'stopping' }
        default {
            $state = 'stopped'
            # 1077: not started since the computer started
            if ($code -ne 0 -and $code -ne 1077) { $state = 'failed'; $detail = "exit code $code" }
        }
    }
    $boot = switch ($Row.StartMode) { 'Auto' { 'enabled' } 'Manual' { 'manual' } 'Disabled' { 'disabled' } default { $null } }
    [ordered]@{
        id = $Row.Name; name = $Row.Name; description = [string]$Row.DisplayName; state = $state; detail = $detail
        pid = $(if ($Row.ProcessId) { [long]$Row.ProcessId } else { $null })
        boot = $boot; scope = 'system'; needs_admin = $true
    }
}

function Get-SaServices {
    $list = New-Object Collections.ArrayList
    foreach ($row in (Get-SaServiceRows | Sort-Object Name)) { [void]$list.Add((ConvertTo-SaService $row)) }
    [ordered]@{ supported = $true; manager = 'windows'; elevated = [bool](Test-SaElevated); services = $list }
}

function Get-SaServiceInfo {
    param([string]$ArgsJson)
    $id = [string]([SimpleAdmin.Json]::Parse($ArgsJson)['id'])
    $row = Get-SaServiceRows -Name $id
    if (-not $row) { return New-SaRefusal 404 'not_found' 'There is no such service.' }
    $service = ConvertTo-SaService $row
    $code = [long]$row.ExitCode
    if ($code -eq 1066) { $code = [long]$row.ServiceSpecificExitCode }
    [ordered]@{
        id = $row.Name; name = $row.Name; path = 'HKLM\SYSTEM\CurrentControlSet\Services\' + $row.Name
        program = $row.PathName; pid = $service.pid
        last_exit = $(if ($service.pid -or $code -eq 1077) { $null } else { $code })
        boot = $service.boot; keepalive = $null
    }
}

# Waits until the service is as wanted; past the time it says so instead of a bare time-out.
function Wait-SaService {
    param($Controller, [string]$Status, [string]$Name)
    try { $Controller.WaitForStatus($Status, [TimeSpan]::FromSeconds(50)) }
    catch {
        $Controller.Refresh()
        if ("$($Controller.Status)" -ne $Status) { throw "$Name didn't get there within 50 seconds; Windows may still be working on it." }
    }
}

function Invoke-SaServiceAction {
    param([string]$ArgsJson)
    $asked = [SimpleAdmin.Json]::Parse($ArgsJson)
    $id = [string]$asked['id']
    $action = [string]$asked['action']
    if ($action -cnotin 'start', 'stop', 'restart') { return New-SaRefusal 400 'bad_request' 'The action is start, stop or restart.' }
    $row = Get-SaServiceRows -Name $id
    if (-not $row) { return New-SaRefusal 404 'not_found' 'There is no such service.' }
    if (-not (Test-SaElevated)) { return New-SaRefusal 403 'not_elevated' 'Run SimpleAdmin as administrator to manage this service.' }
    if ($row.StartMode -eq 'Disabled' -and $action -ne 'stop') {
        return New-SaRefusal 409 'masked' "$id is disabled, so it can't be started: change its startup type first (in the Services app)."
    }
    $controller = $null
    try {
        $controller = Get-SaServiceController -Name $id
        if ($action -ne 'start' -and "$($controller.Status)" -ne 'Stopped') {
            # Stop would take these down too, without a word
            $users = @($controller.DependentServices | Where-Object { "$($_.Status)" -ne 'Stopped' } | ForEach-Object { $_.ServiceName })
            if ($users.Count) { return New-SaRefusal 502 'failed' ("Other running services need ${id}: " + ($users -join ', ') + '. Stop them first.') }
            $controller.Stop()
            Wait-SaService $controller 'Stopped' $id
        }
        $controller.Refresh()
        if ($action -ne 'stop' -and "$($controller.Status)" -ne 'Running') {
            $controller.Start()
            Wait-SaService $controller 'Running' $id
        }
    } catch {
        return New-SaRefusal 502 'failed' (Get-SaInnermostMessage $_)
    } finally {
        if ($controller) { $controller.Dispose() }
    }
    # The action worked: a listing that fails now mustn't turn that into an error.
    try { $fresh = Get-SaServiceRows -Name $id } catch { $fresh = $null }
    if (-not $fresh) { $fresh = $row }
    @{ service = (ConvertTo-SaService $fresh) }
}

# ---- scheduled tasks

# The text of a child element, by its local name; $null without one.
function Get-SaXmlText {
    param($Element, [string]$Path)
    $steps = ($Path -split '/' | ForEach-Object { "*[local-name()='$_']" }) -join '/'
    $node = $Element.SelectSingleNode($steps)
    if ($node) { $node.InnerText.Trim() } else { $null }
}

# "PT15M" -> "15 minutes"; with -Every "hour" rather than "1 hour".
function ConvertTo-SaDuration {
    param([string]$Text, [switch]$Every)
    try { $seconds = [long][Xml.XmlConvert]::ToTimeSpan($Text).TotalSeconds } catch { return $null }
    if ($seconds -le 0) { return $null }
    foreach ($unit in @(86400, 'day'), @(3600, 'hour'), @(60, 'minute'), @(1, 'second')) {
        if ($seconds % $unit[0]) { continue }
        $n = $seconds / $unit[0]
        if ($n -eq 1) { if ($Every) { return $unit[1] } else { return "1 $($unit[1])" } }
        return "$n $($unit[1])s"
    }
}

# "Monday to Friday" or "Monday, Wednesday and Friday"; "day" for all seven.
function Get-SaWeekdayText {
    param([string[]]$Days)
    $order = 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'
    $at = @(0..6 | Where-Object { $Days -contains $order[$_] })
    if ($at.Count -eq 0) { return $null }
    if ($at.Count -eq 7) { return 'day' }
    if ($at.Count -gt 2 -and $at[-1] - $at[0] -eq $at.Count - 1) { return "$($order[$at[0]]) to $($order[$at[-1]])" }
    $names = @($at | ForEach-Object { $order[$_] })
    if ($names.Count -eq 1) { return $names[0] }
    ($names[0..($names.Count - 2)] -join ', ') + ' and ' + $names[-1]
}

# A CalendarTrigger in plain words, for the simple shapes only.
function Get-SaCalendarText {
    param($Trigger, [string]$At)
    $days = Get-SaXmlText $Trigger 'ScheduleByDay/DaysInterval'
    if ($days) { if ($days -eq '1') { return "every day at $At" } else { return "every $days days at $At" } }
    $week = $Trigger.SelectSingleNode("*[local-name()='ScheduleByWeek']")
    if ($week) {
        $names = @($week.SelectNodes("*[local-name()='DaysOfWeek']/*") | ForEach-Object { $_.LocalName })
        $text = Get-SaWeekdayText $names
        if (-not $text) { return $null }
        $weeks = Get-SaXmlText $week 'WeeksInterval'
        return "every $text at $At" + $(if ($weeks -and $weeks -ne '1') { ", every $weeks weeks" })
    }
    $month = $Trigger.SelectSingleNode("*[local-name()='ScheduleByMonth']")
    if ($month) {
        $dates = @($month.SelectNodes("*[local-name()='DaysOfMonth']/*") | ForEach-Object { $_.InnerText })
        if ($dates.Count -eq 1 -and $dates[0] -match '^\d+$' -and $month.SelectNodes("*[local-name()='Months']/*").Count -eq 12) {
            return "every month on day $($dates[0]) at $At"
        }
    }
    $null
}

# {raw, text}: the trigger as it is defined, and in plain words where that is simple ($null else).
function ConvertTo-SaTaskTrigger {
    param($Trigger)
    $parts = @($Trigger.SelectNodes('.//*[not(*)]') | ForEach-Object { ($_.LocalName + ' ' + ($_.InnerText -replace '\s+', ' ')).Trim() })
    $raw = $Trigger.LocalName
    if ($parts.Count) { $raw += ': ' + ($parts -join ', ') }
    if ($raw.Length -gt 500) { $raw = $raw.Substring(0, 500) + '...' }
    $result = @{ raw = $raw; text = $null; off = (Get-SaXmlText $Trigger 'Enabled') -eq 'false' }
    # Off, or with an end: the words would promise too much
    if ($result.off -or (Get-SaXmlText $Trigger 'EndBoundary')) { return $result }

    $start = Get-SaXmlText $Trigger 'StartBoundary'
    $local = $null
    if ($start) {
        try { $local = [DateTimeOffset]::Parse($start, [Globalization.CultureInfo]::InvariantCulture, 'AssumeLocal').LocalDateTime } catch { return $result }
    }
    $clock = if ($local) { $local.ToString('HH:mm', [Globalization.CultureInfo]::InvariantCulture) }
    $repeat = ConvertTo-SaDuration (Get-SaXmlText $Trigger 'Repetition/Interval') -Every
    $for = ConvertTo-SaDuration (Get-SaXmlText $Trigger 'Repetition/Duration')
    $text = $null
    switch ($Trigger.LocalName) {
        # In another time zone the hour here moves with summer time: shown as written
        'CalendarTrigger' { if ($local -and $start -notmatch '(Z|[+-]\d\d:\d\d)$') { $text = Get-SaCalendarText $Trigger $clock } }
        'TimeTrigger' {
            if ($repeat -and -not $for) { $result.text = "every $repeat"; return $result }
            if ($local) { $text = 'once, on ' + $local.ToString('yyyy-MM-dd', [Globalization.CultureInfo]::InvariantCulture) + " at $clock" }
        }
        'BootTrigger' { $text = 'when the computer starts' }
        'LogonTrigger' {
            $user = Get-SaTaskUser (Get-SaXmlText $Trigger 'UserId')
            $text = if ($user) { "when $user signs in" } else { 'when someone signs in' }
        }
        'IdleTrigger' { $text = 'when the computer is idle' }
        'EventTrigger' { $text = 'when a certain event is logged' }
        'RegistrationTrigger' { $text = 'when the task is created or changed' }
        'SessionStateChangeTrigger' {
            switch (Get-SaXmlText $Trigger 'StateChange') {
                'SessionLock' { $text = 'when the computer is locked' }
                'SessionUnlock' { $text = 'when the computer is unlocked' }
            }
        }
    }
    if ($text -and $repeat) { $text += ", then every $repeat" + $(if ($for) { " for $for" }) }
    $result.text = $text
    $result
}

function ConvertTo-SaTaskResult {
    param([long]$Code)
    switch ($Code) {
        0 { return [ordered]@{ ok = $true; text = 'Succeeded' } }
        267009 { return [ordered]@{ ok = $true; text = 'Running now' } }
        267045 { return [ordered]@{ ok = $true; text = 'Waiting to run' } }
        267014 { return [ordered]@{ ok = $false; text = 'Stopped before it finished' } }
        267011 { return $null }  # has never run
    }
    $text = if ($Code -gt 0 -and $Code -lt 65536) { "$Code" } else { '0x{0:X8}' -f ($Code -band 4294967295L) }
    [ordered]@{ ok = $false; text = "Exit code $text" }
}

# An account's plain name from a SID or DOMAIN\name; the SID itself when Windows knows no name.
function Get-SaTaskUser {
    param([string]$Id)
    if (-not $Id) { return $null }
    if ($Id -match '^S-1-') {
        try { $Id = (New-Object Security.Principal.SecurityIdentifier($Id)).Translate([Security.Principal.NTAccount]).Value } catch { return $Id }
    }
    $Id.Split('\')[-1]
}

function ConvertTo-SaTask {
    param($Task)
    $doc = New-Object Xml.XmlDocument
    $doc.XmlResolver = $null  # nothing outside the text is read
    $doc.LoadXml($Task.Xml)
    $root = $doc.DocumentElement
    $triggers = @($root.SelectNodes("*[local-name()='Triggers']/*") | ForEach-Object { ConvertTo-SaTaskTrigger $_ })
    $schedule = 'No trigger'
    $text = 'only when something starts it'
    if ($triggers.Count) {
        $schedule = ($triggers | ForEach-Object { $_.raw }) -join '; '
        $on = @($triggers | Where-Object { -not $_.off })
        $words = @($on | ForEach-Object { $_.text } | Where-Object { $_ } | Select-Object -Unique)
        $text = if (-not $on.Count -or @($on | Where-Object { -not $_.text }).Count) { $null } else { $words -join '; ' }
    }
    $commands = @(foreach ($action in $root.SelectNodes("*[local-name()='Actions']/*")) {
            if ($action.LocalName -eq 'Exec') { ((Get-SaXmlText $action 'Command') + ' ' + (Get-SaXmlText $action 'Arguments')).Trim() }
            elseif ($action.LocalName -eq 'ComHandler') { 'COM handler ' + (Get-SaXmlText $action 'ClassId') }
            else { $action.LocalName }
        })
    $account = Get-SaXmlText $root 'Principals/Principal/UserId'
    if (-not $account) { $account = Get-SaXmlText $root 'Principals/Principal/GroupId' }
    # Task Scheduler gives a date in 1899 or 1999 for "never"
    $next = [datetime]$Task.NextRunTime
    $last = [datetime]$Task.LastRunTime
    $enabled = [bool]$Task.Enabled
    $ran = $last.Year -gt 2000
    [ordered]@{
        id = 'task-scheduler:' + $Task.Path; source = 'task-scheduler'; name = $Task.Path.TrimStart('\')
        schedule = $schedule; schedule_text = $text
        next = $(if ($enabled -and $next.Year -gt 2000) { [DateTimeOffset]::new($next).ToUnixTimeSeconds() } else { $null })
        last = $(if ($ran) { [DateTimeOffset]::new($last).ToUnixTimeSeconds() } else { $null })
        last_result = $(if ($ran) { ConvertTo-SaTaskResult $Task.LastTaskResult } else { $null })
        command = $(if ($commands.Count) { $commands -join '; ' } else { $null })
        user = (Get-SaTaskUser $account); file = $null; files_path = $null
        enabled = $enabled; off_reason = $(if ($enabled) { $null } else { "It is disabled in Task Scheduler." })
    }
}

# The COM interface: ten times faster than Get-ScheduledTask with Get-ScheduledTaskInfo.
function Get-SaScheduledTasks {
    $notes = New-Object Collections.ArrayList
    $tasks = New-Object Collections.ArrayList
    if (-not (Test-SaElevated)) { [void]$notes.Add('Windows shows some tasks to administrators only: start SimpleAdmin as administrator to see them all.') }
    $folders = New-Object Collections.Queue
    try {
        $scheduler = New-Object -ComObject Schedule.Service
        $scheduler.Connect()
        $folders.Enqueue($scheduler.GetFolder('\'))
    } catch {
        [void]$notes.Add("The scheduled tasks couldn't be read: " + (Get-SaInnermostMessage $_))
    }
    while ($folders.Count) {
        $folder = $folders.Dequeue()
        try {
            foreach ($child in $folder.GetFolders(0)) { $folders.Enqueue($child) }
            $found = @($folder.GetTasks(1))  # 1: hidden ones too
        } catch {
            [void]$notes.Add("The tasks in $($folder.Path) couldn't be read: " + (Get-SaInnermostMessage $_))
            continue
        }
        foreach ($task in $found) {
            try { [void]$tasks.Add((ConvertTo-SaTask $task)) }
            catch { [void]$notes.Add("$($task.Path) couldn't be read: " + (Get-SaInnermostMessage $_)) }
        }
    }
    $sorted = New-Object Collections.ArrayList
    foreach ($task in ($tasks | Sort-Object { $null -eq $_.next }, { $_.next }, { $_.name })) { [void]$sorted.Add($task) }
    [ordered]@{ tasks = $sorted; notes = $notes }
}
