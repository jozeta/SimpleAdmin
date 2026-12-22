# Unit tests for the hardware on the dashboard: src/ps/65-hardware.ps1 (processor, memory, machine,
# disks) and src/cs/42-hardware.cs (temperatures, fans, a disk's health, the caches). Only reads.
BeforeAll { . (Join-Path $PSScriptRoot 'Common.ps1') }

Describe 'Hardware from Windows' {
    BeforeEach {
        $script:board = [pscustomobject]@{ Manufacturer = 'ASUSTeK COMPUTER INC.'; Product = 'TUF GAMING B850' }
        $script:system = [pscustomobject]@{ Manufacturer = 'LENOVO'; Model = '21CB'; TotalPhysicalMemory = 34359738368 }
        $script:product = [pscustomobject]@{ Version = 'ThinkPad X1' }
        $script:cpus = @([pscustomobject]@{ Name = 'Some  CPU @ 3 GHz   '; NumberOfCores = 8; NumberOfLogicalProcessors = 16 })
        $script:disks = @(
            [pscustomobject]@{ DeviceId = '1'; FriendlyName = 'NVMe one'; MediaType = 4; BusType = 17; Size = 1000; HealthStatus = 0 }
            [pscustomobject]@{ DeviceId = '0'; FriendlyName = 'Old disk '; MediaType = 3; BusType = 11; Size = 2000; HealthStatus = 1 }
            [pscustomobject]@{ DeviceId = '2'; FriendlyName = 'Stick'; MediaType = 0; BusType = 7; Size = 3000; HealthStatus = 5 }
            [pscustomobject]@{ DeviceId = '3'; FriendlyName = 'Disk image'; MediaType = 0; BusType = 15; Size = 3000; HealthStatus = 0 }
            [pscustomobject]@{ DeviceId = '4'; FriendlyName = 'Empty reader'; MediaType = 0; BusType = 7; Size = 0; HealthStatus = 0 })
        Mock Get-CimInstance {
            switch ($ClassName) {
                'Win32_BaseBoard' { $script:board } 'Win32_ComputerSystem' { $script:system } 'Win32_ComputerSystemProduct' { $script:product }
                'Win32_Processor' { $script:cpus } 'MSFT_PhysicalDisk' { $script:disks }
            }
        }
    }
    It 'gives the processor, memory and machine' {
        $script:cpus += $script:cpus[0]
        $hw = Get-SaHardware
        $hw.cpu.model | Should -BeExactly 'Some CPU @ 3 GHz'
        "$($hw.cpu.cores) $($hw.cpu.threads) $($hw.memory_total)" | Should -Be '16 32 34359738368'
        "$($hw.machine.vendor)|$($hw.machine.model)" | Should -BeExactly 'LENOVO|ThinkPad X1 (21CB)'
    }
    It 'names a home-built computer by its board' {
        $script:system = [pscustomobject]@{ Manufacturer = 'ASUS'; Model = 'System Product Name'; TotalPhysicalMemory = 1 }
        $m = (Get-SaHardware).machine
        "$($m.vendor)|$($m.model)" | Should -BeExactly 'ASUSTeK COMPUTER INC.|TUF GAMING B850'
        $script:board = $null
        $script:system = [pscustomobject]@{ Manufacturer = 'To Be Filled By O.E.M.'; Model = 'Default string'; TotalPhysicalMemory = 1 }
        (Get-SaHardware).machine | Should -BeNullOrEmpty
    }
    It 'lists the physical disks by number, without disk images and empty readers' {
        $d = (Get-SaHardware).disks
        ($d | ForEach-Object { "$($_.number) $($_.name) $($_.model) $($_.type) $($_.removable) $($_.health)" }) -join '|' |
            Should -BeExactly '0 Disk 0 Old disk hdd False failed|1 Disk 1 NVMe one nvme False passed|2 Disk 2 Stick unknown True '
    }
    It 'gives what it can when a source fails' {
        Mock Get-CimInstance { throw 'no' } -ParameterFilter { $ClassName -in 'Win32_Processor', 'Win32_BaseBoard', 'Win32_ComputerSystemProduct' }
        $hw = Get-SaHardware
        $hw.cpu.model | Should -Not -BeNullOrEmpty
        $hw.cpu.threads | Should -BeGreaterThan 0
        $hw.disks.Count | Should -Be 3
    }
    It 'reads thermal zones, without impossible readings' {
        Mock Get-CimInstance {
            [pscustomobject]@{ Name = '\_TZ.THM0'; HighPrecisionTemperature = 3182; Temperature = 318 }
            [pscustomobject]@{ Name = '\_TZ.BAD'; HighPrecisionTemperature = 0; Temperature = 0 }
        }
        $z = @(Get-SaThermalZones)
        $z.Count | Should -Be 1
        "$($z[0].label) $(([double]$z[0].c).ToString([Globalization.CultureInfo]::InvariantCulture))" | Should -BeExactly 'Thermal zone THM0 45.1'
    }
}

Describe 'Disk health and temperatures' {
    It 'reads an NVMe health log and its limits' {
        $log = [byte[]]::new(512); $id = [byte[]]::new(4096)
        [BitConverter]::GetBytes([uint16]306).CopyTo($log, 1)
        [BitConverter]::GetBytes([uint64]1955).CopyTo($log, 128)
        [BitConverter]::GetBytes([uint16]357).CopyTo($id, 266)
        [BitConverter]::GetBytes([uint16]363).CopyTo($id, 268)
        $h = [SimpleAdmin.NvmeHealth]::Parse($log, $id)
        "$($h.Failing) $([int]$h.Celsius) $([int]$h.High) $([int]$h.Critical) $($h.Hours)" | Should -Be 'False 33 84 90 1955'
        $log[0] = 4
        [SimpleAdmin.NvmeHealth]::Parse($log, $null).Failing | Should -BeTrue
        [SimpleAdmin.NvmeHealth]::Parse($log, $null).High | Should -BeNullOrEmpty
        [SimpleAdmin.NvmeHealth]::Parse([byte[]]::new(512), $id).Celsius | Should -BeNullOrEmpty -Because '0 K is no reading'
    }
    It 'reads a graphics card''s temperature, limits and fan' {
        $perf = [byte[]]::new(64); $caps = [byte[]]::new(40)
        [BitConverter]::GetBytes([uint32]1200).CopyTo($perf, 48); [BitConverter]::GetBytes([uint32]396).CopyTo($perf, 56)
        [BitConverter]::GetBytes([uint32]2500).CopyTo($caps, 24); [BitConverter]::GetBytes([uint32]880).CopyTo($caps, 28)
        $s = [SimpleAdmin.Sensors]::new()
        $s.AddGpu('A card', $perf, $caps)
        $s.AddGpu('A card', $perf, $caps)
        $s.AddGpu('Nothing', [byte[]]::new(64), [byte[]]::new(40))
        $j = [SimpleAdmin.Json]::Write($s.Body()) | ConvertFrom-Json
        ($j.temps | ForEach-Object { "$($_.label) $([int]($_.c * 10)) $($_.high) $($_.crit)" }) -join '|' | Should -BeExactly 'A card 396  88|A card (2) 396  88'
        ($j.fans | ForEach-Object { "$($_.label) $($_.rpm)" }) -join '|' | Should -BeExactly 'A card 1200|A card (2) 1200'
    }
    It 'is null with nothing to read' { [SimpleAdmin.Sensors]::new().Body() | Should -BeNullOrEmpty }
    It 'finds the disk Windows is on' {
        @([SimpleAdmin.DiskMap]::DisksOf($env:SystemDrive)).Count | Should -BeGreaterThan 0
        @([SimpleAdmin.DiskMap]::DisksOf('?:')).Count | Should -Be 0
    }
}

Describe 'The caches' {
    It 'collects at most once a minute, and again on request after 10 seconds' {
        $script:now = 100.0; $script:runs = 0; $script:fail = $false
        $c = [SimpleAdmin.HardwareCache]::new([Func[Collections.Specialized.OrderedDictionary]] {
                $script:runs++; if ($script:fail) { throw 'broken' }; $d = [Collections.Specialized.OrderedDictionary]::new(); $d['n'] = $script:runs; $d }, [Func[double]] { $script:now })
        $c.Get($false)['n'] | Should -Be 1
        $script:now = 105; $c.Get($true)['n'] | Should -Be 1
        $script:now = 111; $c.Get($false)['n'] | Should -Be 1
        $c.Get($true)['n'] | Should -Be 2
        $script:now = 172; $script:fail = $true
        { $c.Get($false) } | Should -Throw '*broken*'
        $script:fail = $false
        $c.Get($false)['n'] | Should -Be 4 -Because 'a failure is not kept'
    }
    It 'keeps the last reading through three failures' {
        $script:n = 0
        $r = [SimpleAdmin.SensorsReader]::new([Func[Collections.Specialized.OrderedDictionary]] {
                $script:n++; if ($script:n -gt 1) { throw 'x' }; $d = [Collections.Specialized.OrderedDictionary]::new(); $d['temps'] = 1; $d })
        $r.ReadOnce()['temps'] | Should -Be 1
        foreach ($i in 1..3) { $r.ReadOnce()['temps'] | Should -Be 1 }
        $r.ReadOnce() | Should -BeNullOrEmpty
    }
}
