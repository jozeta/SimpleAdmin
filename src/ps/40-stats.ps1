# Stats and system info for /api/stats and /api/system, and the runspace pool the core calls them
# through. The functions run in that pool, so they may only use each other and $SaShared.
$SaShared = [hashtable]::Synchronized(@{})

function Get-SaCpuSample {
    $p = Get-CimInstance -ClassName Win32_PerfRawData_PerfOS_Processor -Filter "Name='_Total'" `
        -Property PercentProcessorTime, Timestamp_Sys100NS -ErrorAction Stop
    @{ Idle = [double]$p.PercentProcessorTime; Ts = [double]$p.Timestamp_Sys100NS }
}

# Busy % of all processors since the previous sample (the raw counter is idle time in 100 ns
# units). The first call takes a 0.2 s baseline; calls closer than 0.5 s reuse the last value.
function Get-SaCpuPercent {
    [Threading.Monitor]::Enter($SaShared.SyncRoot)
    try {
        $cur = Get-SaCpuSample
        $prev = $SaShared['CpuPrev']
        if ($null -eq $prev) {
            Start-Sleep -Milliseconds 200
            $prev = $cur
            $cur = Get-SaCpuSample
        } elseif ($cur.Ts - $prev.Ts -lt 5000000 -and $null -ne $SaShared['CpuPct']) {
            return $SaShared['CpuPct']
        }
        $span = $cur.Ts - $prev.Ts
        $pct = 0.0
        if ($span -gt 0) { $pct = 100 * (1 - ($cur.Idle - $prev.Idle) / $span) }
        $pct = [math]::Round([math]::Max(0, [math]::Min(100, $pct)), 1)
        $SaShared['CpuPrev'] = $cur
        $SaShared['CpuPct'] = $pct
        $pct
    } catch {
        0.0
    } finally {
        [Threading.Monitor]::Exit($SaShared.SyncRoot)
    }
}

function Get-SaStats {
    $cpu = Get-SaCpuPercent
    try {
        $os = Get-CimInstance -ClassName Win32_OperatingSystem -Property TotalVisibleMemorySize, FreePhysicalMemory -ErrorAction Stop
        $total = [long]$os.TotalVisibleMemorySize * 1024
        $mem = [ordered]@{ total = $total; used = [math]::Max([long]0, $total - [long]$os.FreePhysicalMemory * 1024) }
        $SaShared['Mem'] = $mem
    } catch {
        $mem = $SaShared['Mem']  # the last good value (zeros until there is one)
        if ($null -eq $mem) { $mem = [ordered]@{ total = 0; used = 0 } }
    }
    $disks = New-Object Collections.ArrayList
    try {
        foreach ($d in Get-CimInstance -ClassName Win32_LogicalDisk -Filter 'DriveType=3' -Property DeviceID, Size, FreeSpace -ErrorAction Stop) {
            if ($d.Size -gt 0) {
                [void]$disks.Add([ordered]@{ mount = $d.DeviceID + '\'; total = [long]$d.Size; used = [long]$d.Size - [long]$d.FreeSpace })
            }
        }
    } catch {
        foreach ($d in [IO.DriveInfo]::GetDrives()) {
            if ($d.DriveType -eq 'Fixed' -and $d.IsReady -and $d.TotalSize -gt 0) {
                [void]$disks.Add([ordered]@{ mount = $d.Name; total = $d.TotalSize; used = $d.TotalSize - $d.TotalFreeSpace })
            }
        }
    }
    [ordered]@{
        ts      = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() / 1000.0
        cpu_pct = $cpu
        mem     = $mem
        disks   = $disks
    }
}

function Test-SaElevated {
    $principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Get-SaSystemInfo {
    $os = Get-CimInstance -ClassName Win32_OperatingSystem -Property Caption, BuildNumber, LastBootUpTime -ErrorAction Stop
    $edition = ($os.Caption -replace '^\s*Microsoft\s+', '' -replace '^Windows\s+', '').Trim()
    [ordered]@{
        os         = 'Windows'
        os_version = "$edition (build $($os.BuildNumber))"
        uptime_s   = [long]((Get-Date) - $os.LastBootUpTime).TotalSeconds
        elevated   = [bool](Test-SaElevated)
    }
}

# The busiest GPU's busy %: per engine, the utilisation summed over processes; the busiest engine
# of any adapter wins (as Task Manager shows it). $null when there are no GPU counters.
function Get-SaGpu {
    $engines = Get-CimInstance -ClassName Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine `
        -Property Name, UtilizationPercentage -ErrorAction Stop
    $sums = @{}
    foreach ($e in $engines) {
        if ($e.Name -match 'luid_(0x[0-9A-Fa-f]+_0x[0-9A-Fa-f]+)_phys_([0-9]+)_eng_([0-9]+)') {
            $key = $Matches[1] + '/' + $Matches[2] + '/' + $Matches[3]
            $sums[$key] = [double]$sums[$key] + [double]$e.UtilizationPercentage
        }
    }
    if ($sums.Count -eq 0) { return $null }
    $busiest = ($sums.Values | Measure-Object -Maximum).Maximum
    [double][math]::Min(100, [math]::Max(0, $busiest))
}

# The action host the core calls, each action in a pooled runspace.
function New-SaActions {
    param([int]$MaxRunspaces = 4)
    $state = [Management.Automation.Runspaces.InitialSessionState]::CreateDefault2()
    $state.ExecutionPolicy = [Microsoft.PowerShell.ExecutionPolicy]::Bypass
    $state.ImportPSModule(@('CimCmdlets'))
    foreach ($name in 'Get-SaCpuSample', 'Get-SaCpuPercent', 'Get-SaStats', 'Test-SaElevated', 'Get-SaSystemInfo', 'Get-SaGpu', 'Get-SaInnermostMessage' + $SaServiceFunctions + $SaSecurityFunctions +
        $SaHardwareFunctions + $SaAppFunctions) {
        $definition = (Get-Item -LiteralPath "function:$name").ScriptBlock.ToString()
        $state.Commands.Add((New-Object Management.Automation.Runspaces.SessionStateFunctionEntry($name, $definition)))
    }
    $state.Variables.Add((New-Object Management.Automation.Runspaces.SessionStateVariableEntry('SaShared', $SaShared, 'Samples shared by the runspaces')))
    $commands = @{
        stats = 'Get-SaStats'; system = 'Get-SaSystemInfo'; gpu = 'Get-SaGpu'
        services = 'Get-SaServices'; 'service-info' = 'Get-SaServiceInfo'; 'service-action' = 'Invoke-SaServiceAction'
        scheduled = 'Get-SaScheduledTasks'; security = 'Get-SaSecurityChecks'
        hardware = 'Get-SaHardware'; thermal = 'Get-SaThermal'; apps = 'Get-SaInstalledApps'
    }
    New-Object SimpleAdmin.RunspaceActions($state, $commands, $MaxRunspaces)
}
