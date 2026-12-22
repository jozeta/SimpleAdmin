# The dashboard's Hardware card: processor, memory, machine and the physical disks, and the
# thermal zones, read without administrator rights (docs/api.md, "Hardware"). They run in the pooled
# runspaces: name every function in $SaHardwareFunctions. The core adds where a disk is mounted and
# an NVMe disk's own health log (src/cs/42-hardware.cs).
$SaHardwareFunctions = 'Get-SaHardwareRow', 'ConvertTo-SaHardwareName', 'Get-SaMachine', 'Get-SaPhysicalDisks', 'Get-SaDiskCounters', 'Get-SaHardware', 'Get-SaThermalZones',
'Get-SaThermal'

# The rows of a class, or nothing when it can't be read.
function Get-SaHardwareRow {
    param([string]$ClassName, [string]$Namespace = 'root/cimv2')
    try { Get-CimInstance -Namespace $Namespace -ClassName $ClassName -OperationTimeoutSec 15 -ErrorAction Stop } catch { $null = $_ }
}

# A name as one line; $null for nothing, and for what makers leave when they fill in nothing.
function ConvertTo-SaHardwareName {
    param($Value)
    $text = ([string]$Value -replace '[\p{C}\s]+', ' ').Trim()
    if ($text.Length -gt 128) { $text = $text.Substring(0, 128) }
    $empty = '', 'to be filled by o.e.m.', 'system product name', 'system manufacturer', 'default string', 'not specified', 'not applicable', 'none', 'o.e.m.', 'oem', 'unknown',
    'type1productconfigid'
    if ($empty -contains $text) { return $null }
    $text
}

function Get-SaMachine {
    param($System)
    $vendor = ConvertTo-SaHardwareName $System.Manufacturer
    $model = ConvertTo-SaHardwareName $System.Model
    if ($vendor -eq 'LENOVO' -and $model) {
        # Lenovo keeps the readable name in the version
        $version = ConvertTo-SaHardwareName (Get-SaHardwareRow 'Win32_ComputerSystemProduct' | Select-Object -First 1).Version
        if ($version -and $version -ne $model) { $model = "$version ($model)" }
    }
    if (-not $model) {
        # a home-built computer: its board says what it is
        $board = Get-SaHardwareRow 'Win32_BaseBoard' | Select-Object -First 1
        $model = ConvertTo-SaHardwareName $board.Product
        if ($model) { $made = ConvertTo-SaHardwareName $board.Manufacturer; if ($made) { $vendor = $made } }
    }
    if ($vendor -or $model) { [ordered]@{ vendor = $vendor; model = $model } }
}

# Temperature and hours of a solid-state disk that isn't NVMe, which Windows gives only an
# administrator. Not asked of a hard disk: that would wake a sleeping one.
function Get-SaDiskCounters {
    param($Disk)
    try { $Disk | Get-StorageReliabilityCounter -ErrorAction Stop } catch { $null = $_ }
}

function Get-SaPhysicalDisks {
    $list = New-Object Collections.ArrayList
    $elevated = Test-SaElevated
    $rows = Get-SaHardwareRow 'MSFT_PhysicalDisk' 'root/Microsoft/Windows/Storage'
    foreach ($d in ($rows | Where-Object { $_.Size -gt 0 -and $_.BusType -ne 15 -and $_.DeviceId -match '^\d+$' } | Sort-Object { [int]$_.DeviceId })) {
        $type = if ($d.BusType -eq 17) { 'nvme' } else { switch ($d.MediaType) { 3 { 'hdd' } 4 { 'ssd' } default { 'unknown' } } }
        $counters = if ($elevated -and $type -eq 'ssd') { Get-SaDiskCounters $d }
        [void]$list.Add([ordered]@{
                number = [int]$d.DeviceId; name = "Disk $($d.DeviceId)"; model = ConvertTo-SaHardwareName $d.FriendlyName; size = [long]$d.Size; type = $type
                removable = $d.BusType -eq 7 -or $d.BusType -eq 12  # USB, SD
                health = $(switch ($d.HealthStatus) { 0 { 'passed' } 1 { 'failed' } 2 { 'failed' } default { $null } })  # 1: Windows expects it to fail
                temperature_c = $(if ($counters.Temperature -gt 0) { [int]$counters.Temperature } else { $null })
                power_on_hours = $(if ($counters.PowerOnHours -gt 0) { [long]$counters.PowerOnHours } else { $null })
            })
    }
    , $list
}

function Get-SaHardware {
    $cpus = @(Get-SaHardwareRow 'Win32_Processor' | Where-Object { $_ })
    $cpu = [ordered]@{ model = $null; cores = $null; threads = [Environment]::ProcessorCount }
    if ($cpus.Count) {
        $cpu.model = ConvertTo-SaHardwareName $cpus[0].Name
        $cpu.cores = [int]($cpus | Measure-Object NumberOfCores -Sum).Sum
        $cpu.threads = [int]($cpus | Measure-Object NumberOfLogicalProcessors -Sum).Sum
    } else {
        $cpu.model = ConvertTo-SaHardwareName ([Microsoft.Win32.Registry]::GetValue('HKEY_LOCAL_MACHINE\HARDWARE\DESCRIPTION\System\CentralProcessor\0', 'ProcessorNameString', $null))
    }
    $system = Get-SaHardwareRow 'Win32_ComputerSystem' | Select-Object -First 1
    $disks = Get-SaPhysicalDisks
    [ordered]@{
        cpu = $cpu; memory_total = $(if ($system.TotalPhysicalMemory) { [long]$system.TotalPhysicalMemory } else { $null })
        machine = Get-SaMachine $system; disks = $disks
    }
}

function Get-SaThermalZones {
    foreach ($z in Get-SaHardwareRow 'Win32_PerfFormattedData_Counters_ThermalZoneInformation') {
        $kelvin = if ($z.HighPrecisionTemperature) { $z.HighPrecisionTemperature / 10.0 } else { [double]$z.Temperature }
        $c = [Math]::Round($kelvin - 273.15, 1, [MidpointRounding]::AwayFromZero)
        if ($c -lt -40 -or $c -gt 150) { continue }
        [ordered]@{ label = 'Thermal zone ' + ([string]$z.Name -replace '^.*[\\.]', ''); c = $c }
    }
}

function Get-SaThermal { @{ zones = @(Get-SaThermalZones) } }
