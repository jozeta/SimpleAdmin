# Unit tests for the C# network core (src/cs). Run in a new process each time:
#   powershell -NoProfile -Command "Invoke-Pester tests/ps -Output Detailed"
#   pwsh -NoProfile -Command "Invoke-Pester tests/ps -Output Detailed"
BeforeAll {
    . (Join-Path $PSScriptRoot 'Common.ps1')
}

Describe 'Net' {
    It 'Normalize unwraps ::ffff:192.168.1.5' {
        [SimpleAdmin.Net]::Normalize('::ffff:192.168.1.5').ToString() | Should -Be '192.168.1.5'
    }
    It 'Normalize drops a zone' {
        [SimpleAdmin.Net]::Normalize('fe80::1%12').ToString() | Should -Be 'fe80::1'
    }
    It 'IsAllowed accepts fe80::1%12' {
        $nets = [SimpleAdmin.Net]::ParseNetworks([string[]]@('private'))
        [SimpleAdmin.Net]::IsAllowed('fe80::1%12', $nets) | Should -BeTrue
    }
    It 'IsAllowed accepts private and loopback addresses' {
        $nets = [SimpleAdmin.Net]::ParseNetworks([string[]]@('private'))
        foreach ($ip in '127.0.0.1', '::1', '10.1.2.3', '172.31.255.255', '192.168.0.195', '169.254.1.1', 'fd00::5', '::ffff:10.0.0.1') {
            [SimpleAdmin.Net]::IsAllowed($ip, $nets) | Should -BeTrue -Because $ip
        }
    }
    It 'public address refused' {
        $nets = [SimpleAdmin.Net]::ParseNetworks([string[]]@('private'))
        foreach ($ip in '8.8.8.8', '172.32.0.1', '100.64.0.1', '2001:db8::1', 'not an ip') {
            [SimpleAdmin.Net]::IsAllowed($ip, $nets) | Should -BeFalse -Because $ip
        }
    }
    It 'a listed CIDR admits only its range' {
        $nets = [SimpleAdmin.Net]::ParseNetworks([string[]]@('10.0.0.0/8', '2001:db8::/32'))
        [SimpleAdmin.Net]::IsAllowed('10.200.0.1', $nets) | Should -BeTrue
        [SimpleAdmin.Net]::IsAllowed('2001:db8:1::1', $nets) | Should -BeTrue
        [SimpleAdmin.Net]::IsAllowed('127.0.0.1', $nets) | Should -BeFalse
    }
    It 'a CIDR with host bits set is refused with a suggestion' {
        { [SimpleAdmin.Net]::ParseNetworks([string[]]@('10.0.0.1/8')) } |
            Should -Throw -ExpectedMessage "*ALLOWED_NETWORKS has an invalid network '10.0.0.1/8'*use the network address, e.g. 10.0.0.0/8*"
    }
    It 'nonsense networks are refused' {
        foreach ($bad in 'abc', '10.0.0.0/33', '300.1.1.1', '1', '10.0.0.0/', '::/129') {
            { [SimpleAdmin.Net]::ParseNetworks([string[]]@($bad)) } | Should -Throw -Because $bad
        }
    }
    It 'IsLoopback' {
        [SimpleAdmin.Net]::IsLoopback('127.0.0.5') | Should -BeTrue
        [SimpleAdmin.Net]::IsLoopback('::ffff:127.0.0.1') | Should -BeTrue
        [SimpleAdmin.Net]::IsLoopback('192.168.1.2') | Should -BeFalse
    }
}

Describe 'Host and Origin rules' {
    BeforeAll {
        $allowed = [SimpleAdmin.HostRules]::AllowedHosts([string[]]@('localhost', 'MyPC', 'MyPC.local'), [string[]]@('127.0.0.1', '::1', 'fe80::1%7'))
    }
    It 'SplitHost normalises names, ports and IPv6' {
        [SimpleAdmin.HostRules]::SplitHost('MyPC.:8443').Host | Should -Be 'mypc'
        [SimpleAdmin.HostRules]::SplitHost('MyPC.:8443').Port | Should -Be 8443
        [SimpleAdmin.HostRules]::SplitHost('[fe80::1%25en0]:1').Host | Should -Be '[fe80::1]'
        [SimpleAdmin.HostRules]::SplitHost('localhost').Port | Should -Be -1
        foreach ($bad in '', ' localhost', 'a:b:c', '[1.2.3.4]', 'evil host', 'x:99999', 'x:', '[::1') {
            [SimpleAdmin.HostRules]::SplitHost($bad) | Should -BeNullOrEmpty -Because $bad
        }
    }
    It 'HostOk accepts our names and any IP literal on our port' {
        foreach ($h in 'localhost:8443', 'mypc:8443', 'MYPC.local.:8443', '10.255.255.1:8443', '[2001:db8::9]:8443') {
            [SimpleAdmin.HostRules]::HostOk($h, $allowed, 8443, 'https') | Should -BeTrue -Because $h
        }
    }
    It 'HostOk refuses other names and ports' {
        foreach ($h in 'evil.example:8443', 'localhost:8444', 'localhost', $null) {
            [SimpleAdmin.HostRules]::HostOk($h, $allowed, 8443, 'https') | Should -BeFalse -Because "$h"
        }
        [SimpleAdmin.HostRules]::HostOk('localhost', $allowed, 443, 'https') | Should -BeTrue
    }
    It 'OriginOk needs the scheme plus this request''s own Host' {
        [SimpleAdmin.HostRules]::OriginOk('https://localhost:8443', 'localhost:8443', $allowed, 8443, 'https') | Should -BeTrue
        [SimpleAdmin.HostRules]::OriginOk('https://localhost:8443', '127.0.0.1:8443', $allowed, 8443, 'https') | Should -BeFalse
        [SimpleAdmin.HostRules]::OriginOk('http://localhost:8443', 'localhost:8443', $allowed, 8443, 'https') | Should -BeFalse
        [SimpleAdmin.HostRules]::OriginOk('https://evil.example:8443', 'evil.example:8443', $allowed, 8443, 'https') | Should -BeFalse
        [SimpleAdmin.HostRules]::OriginOk($null, 'localhost:8443', $allowed, 8443, 'https') | Should -BeFalse
    }
}

Describe 'Reachability' {
    BeforeAll {
        # "reachable url internet" for a listener on $On ('dual ::' for an IPv6 socket that also takes IPv4).
        function Get-Reach([string[]]$Nets, $Addresses, [string]$On, [string[]]$Shown = @(), [string]$Scheme = 'https') {
            $dual = $On.StartsWith('dual ')
            $address = [Net.IPAddress]::Parse($On.Replace('dual ', ''))
            $listener = [SimpleAdmin.Listener]::new($address, $dual)
            $known = $null
            if ($null -ne $Addresses) { $known = [string[]]@($Addresses) }
            $r = [SimpleAdmin.Reachability]::Of([SimpleAdmin.Net]::ParseNetworks($Nets), $known, $listener, $Shown, $Scheme, 8443)
            "$($r['lan']['reachable']) $($r['lan']['url']) $($r['internet'])"
        }
        $script:unread = $null
    }
    It '<name>' -ForEach @(
        @{ name = 'the default allow-list blocks the internet'; nets = 'private'; on = '0.0.0.0'; ips = '192.168.0.195'; want = 'True https://192.168.0.195:8443 blocked' }
        @{ name = 'a public IPv6 address with a private allow-list is blocked'; nets = 'private'; on = 'dual ::'; ips = '192.168.0.195', '2a01:4f8::1'; want = 'True https://192.168.0.195:8443 blocked' }
        @{ name = 'an open allow-list with a public IPv4 address is exposed'; nets = '0.0.0.0/0'; on = '0.0.0.0'; ips = '203.0.113.7'; want = 'True https://203.0.113.7:8443 exposed' }
        @{ name = 'an open allow-list with a public IPv6 address is exposed'; nets = '::/0'; on = '::'; ips = '2a01:4f8::1'; want = 'True https://[2a01:4f8::1]:8443 exposed' }
        @{ name = 'an open allow-list without a public address needs a port forward'; nets = '0.0.0.0/0'; on = '0.0.0.0'; ips = '192.168.0.195'; want = 'True https://192.168.0.195:8443 port_forward_only' }
        @{ name = 'a carrier NAT address is reachable by other customers'; nets = '0.0.0.0/0'; on = '0.0.0.0'; ips = '100.64.3.4'; want = 'True https://100.64.3.4:8443 exposed' }
        @{ name = 'a carrier NAT address outside the allow-list is not exposed'; nets = '8.0.0.0/8'; on = '0.0.0.0'; ips = '100.64.3.4'; want = 'False  port_forward_only' }
        @{ name = 'admitting carrier NAT is not private only'; nets = '100.64.0.0/10'; on = '0.0.0.0'; ips = '192.168.0.5'; want = 'False  port_forward_only' }
        @{ name = 'a listener on 127.0.0.2 is only this computer'; nets = '0.0.0.0/0', '::/0'; on = '127.0.0.2'; ips = '192.168.0.195'; want = 'False  blocked' }
        @{ name = 'a listener on ::1 is only this computer'; nets = '0.0.0.0/0', '::/0'; on = '::1'; ips = '192.168.0.195'; want = 'False  blocked' }
        @{ name = 'a loopback-only allow-list is only this computer'; nets = '127.0.0.1/32'; on = '0.0.0.0'; ips = '192.168.0.195'; want = 'False  blocked' }
        @{ name = 'a specific address is the URL'; nets = 'private'; on = '10.0.0.5'; ips = '192.168.0.195', '10.0.0.5'; want = 'True https://10.0.0.5:8443 blocked' }
        @{ name = 'a specific address outside the allow-list is not reachable'; nets = '192.168.0.0/16'; on = '10.0.0.5'; ips = '192.168.0.5', '10.0.0.5'; want = 'False  blocked' }
        @{ name = 'a specific public address is exposed'; nets = '0.0.0.0/0'; on = '203.0.113.7'; ips = '192.168.0.5'; want = 'True https://203.0.113.7:8443 exposed' }
        @{ name = 'a specific private address hides the public one'; nets = '0.0.0.0/0'; on = '192.168.0.5'; ips = '192.168.0.5', '203.0.113.9'; want = 'True https://192.168.0.5:8443 port_forward_only' }
        @{ name = 'a mapped listener address is IPv4'; nets = '0.0.0.0/0'; on = '::ffff:203.0.113.7'; ips = '192.168.0.5'; want = 'True https://203.0.113.7:8443 exposed' }
        @{ name = 'no usable address: reachable, without a URL'; nets = 'private'; on = 'dual ::'; ips = 'fe80::1'; want = 'True  blocked' }
        @{ name = 'IPv4 comes before IPv6 in the URL'; nets = 'private'; on = 'dual ::'; ips = 'fd00::5', '192.168.0.9', 'fe80::1'; want = 'True https://192.168.0.9:8443 blocked' }
        @{ name = 'an IPv6-only listener serves only IPv6'; nets = '0.0.0.0/0'; on = '::'; ips = '203.0.113.7', 'fd00::5'; want = 'False  port_forward_only' }
        @{ name = 'an IPv4 listener ignores IPv6 addresses'; nets = '0.0.0.0/0', '::/0'; on = '0.0.0.0'; ips = '192.168.0.5', '2a01:4f8::1'; want = 'True https://192.168.0.5:8443 port_forward_only' }
        @{ name = 'an unseen IPv6 address is not assumed'; nets = '::/0'; on = 'dual ::'; ips = '192.168.0.5'; want = 'False  port_forward_only' }
        @{ name = 'mapped allow-list networks never admit anyone'; nets = 'private', '::ffff:0:0/96'; on = 'dual ::'; ips = '203.0.113.7'; want = 'False  blocked' }
        @{ name = 'mapped interface addresses are unwrapped'; nets = '0.0.0.0/0'; on = 'dual ::'; ips = '::ffff:203.0.113.7'; want = 'True https://203.0.113.7:8443 exposed' }
        @{ name = 'the URL is an address inside the allow-list'; nets = '10.0.0.0/8'; on = '0.0.0.0'; ips = '192.168.0.5', '10.0.0.5'; want = 'True https://10.0.0.5:8443 blocked' }
        @{ name = 'multicast and reserved addresses are not public'; nets = '0.0.0.0/0'; on = '0.0.0.0'; ips = '224.0.0.5', '240.0.0.1'; want = 'True https://224.0.0.5:8443 port_forward_only' }
    ) {
        Get-Reach $nets $ips $on | Should -BeExactly $want
    }
    It 'prefers an address the page shows, and says http without HTTPS' {
        Get-Reach 'private' @('192.168.0.5', '192.168.0.9') '0.0.0.0' @('192.168.0.9') 'http' | Should -BeExactly 'True http://192.168.0.9:8443 blocked'
    }
    It 'assumes the worst when the addresses can''t be read' {
        Get-Reach '0.0.0.0/0' $unread '0.0.0.0' @('192.168.0.9') | Should -BeExactly 'True https://192.168.0.9:8443 exposed'
        Get-Reach '10.0.0.0/8' $unread '0.0.0.0' @('192.168.0.9') | Should -BeExactly 'True  blocked'
        Get-Reach '0.0.0.0/0' $unread '127.0.0.1' | Should -BeExactly 'False  blocked'
    }
    It 'reads every address of this computer but loopback' {
        $found = [SimpleAdmin.Addresses]::OfInterfaces()
        $want = @(Get-NetIPAddress | ForEach-Object { ($_.IPAddress -split '%')[0] } | Where-Object { $_ -notmatch '^127\.' -and $_ -ne '::1' } | Sort-Object -Unique)
        @($found | Sort-Object -Unique) -join ' ' | Should -BeExactly ($want -join ' ')
    }
}

Describe 'ConnectionSlots' {
    It 'takes 12 connections from one address before sign-in, an IPv6 /64 counting as one' {
        $slots = [SimpleAdmin.ConnectionSlots]::new()
        foreach ($i in 1..12) { $slots.Take("2001:db8:1:2::$i") | Should -BeTrue }
        $slots.Take('2001:db8:1:2:ffff::1') | Should -BeFalse
        $slots.Take('2001:db8:1:3::1') | Should -BeTrue
        $slots.Release('2001:db8:1:2::7')
        $slots.Take('2001:db8:1:2:ffff::1') | Should -BeTrue
        $slots.Take('2001:db8:1:2::1') | Should -BeFalse
    }
    It 'counts all of fe80::/10 as one address, and an IPv4-mapped address as IPv4' {
        $slots = [SimpleAdmin.ConnectionSlots]::new()
        foreach ($i in 1..12) { $slots.Take(('fe80:0:0:{0:x}::1' -f $i)) | Should -BeTrue }
        $slots.Take('febf::9') | Should -BeFalse
        [SimpleAdmin.Net]::LimiterKey('fe80::1') | Should -BeExactly ([SimpleAdmin.Net]::LimiterKey('fe80:0:0:1::2'))
        [SimpleAdmin.Net]::LimiterKey('fd00::1') | Should -Not -BeExactly ([SimpleAdmin.Net]::LimiterKey('fe80::1'))
        $slots.Take('::ffff:192.168.1.10') | Should -BeTrue
        foreach ($i in 1..11) { $slots.Take('192.168.1.10') | Should -BeTrue }
        $slots.Take('192.168.1.10') | Should -BeFalse
    }
    It 'takes 24 from one address once the connections are signed in' {
        $slots = [SimpleAdmin.ConnectionSlots]::new()
        foreach ($i in 1..24) { $slots.Take('10.0.0.1') | Should -BeTrue; $slots.SignedIn('10.0.0.1') }
        $slots.Take('10.0.0.1') | Should -BeFalse
        $slots.Release('10.0.0.1', $true)
        $slots.Take('10.0.0.1') | Should -BeTrue
    }
    It 'lets an address with a live session past a full pre-login pool, within its own caps' {
        $slots = [SimpleAdmin.ConnectionSlots]::new()
        foreach ($i in 0..39) { $slots.Take("10.0.$([math]::Floor($i / 12)).$($i % 12 + 1)") | Should -BeTrue }
        $slots.Take('192.168.1.50') | Should -BeFalse
        foreach ($i in 1..24) { $slots.Take('192.168.1.50', $true) | Should -BeTrue }
        $slots.Take('192.168.1.50', $true) | Should -BeFalse
        $slots.Take('192.168.1.51') | Should -BeFalse
    }
    It 'does not hold an address with a live session to the pre-login share, only to its total' {
        # a signed-in browser reloading eight terminals, the stats and its files opens more than
        # 12 new connections at once, before any of them proves a session
        $slots = [SimpleAdmin.ConnectionSlots]::new()
        foreach ($i in 1..20) { $slots.Take('192.168.1.50', $true) | Should -BeTrue }
        foreach ($i in 21..24) { $slots.Take('192.168.1.50', $true) | Should -BeTrue }
        $slots.Take('192.168.1.50', $true) | Should -BeFalse
        foreach ($i in 1..12) { $slots.Take('192.168.1.9') | Should -BeTrue }
        $slots.Take('192.168.1.9') | Should -BeFalse
    }
    It 'knows which addresses have a live session' {
        $script:t = 1000.0
        $sessions = [SimpleAdmin.Sessions]::new(60, [Func[double]] { $script:t })
        [void]$sessions.Create('::ffff:10.0.0.1', 'x')
        $sessions.HasLive('10.0.0.1') | Should -BeTrue
        $sessions.HasLive('10.0.0.2') | Should -BeFalse
        $sessions.HasLive('not an address') | Should -BeFalse
        $script:t = 1061
        $sessions.HasLive('10.0.0.1') | Should -BeFalse
    }
    It 'keeps places for signed-in connections, and a refused one uses no place' {
        $slots = [SimpleAdmin.ConnectionSlots]::new()
        $taken = 0
        foreach ($n in 1..64) { if ($slots.Take("10.0.0.$n")) { $taken++ } }
        $taken | Should -Be 40
        foreach ($n in 1..40) { $slots.SignedIn("10.0.0.$n") }
        foreach ($n in 1..24) { $slots.Take("10.0.1.$n") | Should -BeTrue }
        foreach ($i in 1..30) { $slots.Take('10.0.2.1') | Should -BeFalse }
        $slots.Release('10.0.0.1', $true)
        $slots.Take('10.0.2.1') | Should -BeTrue
        $slots.Take('10.0.2.2') | Should -BeFalse
    }
}

Describe 'LoginLimiter' {
    BeforeAll {
        # A clock without a script block: the long floods below ask it hundreds of thousands of times.
        if (-not ('SaTestClock' -as [type])) {
            Add-Type -TypeDefinition 'public class SaTestClock { public double T = 1000; public double Read() { return T; } public System.Func<double> Now { get { return Read; } } }'
        }
        # The limiter's constants and what it remembers (private: the server never needs them).
        function Get-Private($Object, [string]$Name) {
            $flags = [Reflection.BindingFlags]'NonPublic, Public, Instance, Static'
            $Object.GetType().GetField($Name, $flags).GetValue($Object)
        }
        function New-Limiter { $script:clock = [SaTestClock]::new(); [SimpleAdmin.LoginLimiter]::new($script:clock.Now) }
        function Get-Recent($Limiter) { (Get-Private $Limiter 'recent').Count }
        function Get-Tokens($Limiter) { foreach ($b in 'fresh', 'failed') { (Get-Private $Limiter $b).Tokens } }
        function Set-Tokens($Limiter, [string]$Bucket, [double]$Tokens) {
            $b = Get-Private $Limiter $Bucket
            $b.Tokens = $Tokens
            $b.Counted = $script:clock.T
        }
        # Use up the shared tries, as an attacker would have.
        function Clear-Bucket($Limiter) { foreach ($b in 'fresh', 'failed') { Set-Tokens $Limiter $b 0 } }
        # More than 60 failures from addresses of their own (4 each, no waits yet).
        function Invoke-Flood($Limiter) {
            foreach ($i in 1..16) { foreach ($n in 1..4) { [void]$Limiter.Attempt("10.2.0.$i") } }
            Get-Recent $Limiter | Should -BeGreaterThan 60
        }
        # More than 120 failures: 30 addresses, five each (past the allowance after two).
        function Invoke-HardFlood($Limiter) {
            foreach ($n in 1..5) { foreach ($i in 1..30) { [void]$Limiter.Attempt("10.2.1.$i") } }
            Get-Recent $Limiter | Should -BeGreaterThan 120
        }
        # The most of these (sorted) times that fall inside any one 15 minutes.
        function Get-MostInAWindow([double[]]$Times) {
            $most = 0; $from = 0
            for ($i = 0; $i -lt $Times.Count; $i++) {
                while ($Times[$i] - $Times[$from] -ge 900) { $from++ }
                $most = [math]::Max($most, $i - $from + 1)
            }
            $most
        }
    }

    It 'has the constants of the macOS/Linux server' {
        $limiter = New-Limiter
        $want = [ordered]@{
            Free = 4; Base = 30; Cap = 900; GlobalWindow = 900; GlobalCeiling = 60; GlobalHard = 120; GlobalAllowance = 2
            BucketSize = 3; BucketEvery = 20; GoodMisses = 2; Decay = 900; GoodTtl = 3600
        }
        foreach ($name in $want.Keys) { Get-Private $limiter $name | Should -Be $want[$name] -Because $name }
        [SimpleAdmin.LoginLimiter]::HardBound | Should -Be 217
    }
    It 'backoff schedule 30/60/.../900' {
        $limiter = New-Limiter
        foreach ($i in 1..5) { $limiter.Attempt('1.2.3.4') | Should -Be 0 }
        $limiter.Attempt('1.2.3.4') | Should -Be 30
        $limiter.Check('1.2.3.4') | Should -Be 30
        $clock.T += 30
        foreach ($want in 60, 120, 240, 480, 900) {
            $limiter.Attempt('1.2.3.4') | Should -Be 0
            $limiter.Attempt('1.2.3.4') | Should -Be $want
            $clock.T += $want
        }
        [void]$limiter.Attempt('1.2.3.4')
        $limiter.Succeeded('1.2.3.4')
        $limiter.Check('1.2.3.4') | Should -Be 0
        $limiter.Attempt('1.2.3.4') | Should -Be 0
    }
    It 'a wait leaves the count alone and success resets it' {
        $limiter = New-Limiter
        foreach ($i in 1..5) { [void]$limiter.Attempt('10.0.0.2') }
        $limiter.Attempt('10.0.0.2') | Should -BeGreaterThan 0
        $limiter.Count('10.0.0.2') | Should -Be 5
        $limiter.Succeeded('10.0.0.2')
        $limiter.Count('10.0.0.2') | Should -Be 0
        $limiter.Check('10.0.0.2') | Should -Be 0
    }
    It 'IPv6 addresses in one /64 share a count' {
        $limiter = New-Limiter
        foreach ($i in 1..5) { [void]$limiter.Attempt("2001:db8:1:2::$i") }
        $limiter.Attempt('2001:db8:1:2:aaaa::9') | Should -Be 30
        $limiter.Attempt('2001:db8:1:3::1') | Should -Be 0
    }

    # ---- the bounds
    It 'addresses that failed and keep retrying are held to 217 in any 15 minutes' {
        $limiter = New-Limiter
        $ips = 1..100 | ForEach-Object { "10.8.0.$_" }
        $times = New-Object Collections.Generic.List[double]
        foreach ($second in 1..2400) {
            foreach ($ip in $ips) { if ($limiter.Attempt($ip) -eq 0) { $times.Add($clock.T) } }
            $clock.T += 1
        }
        Get-MostInAWindow $times.ToArray() | Should -BeLessOrEqual 217
    }
    It 'ever new addresses are held to 217 in any 15 minutes' {
        $limiter = New-Limiter
        $times = New-Object Collections.Generic.List[double]
        $n = 0
        foreach ($second in 1..3600) {
            foreach ($i in 1..5) {
                $n++
                $ip = "10.$([math]::Floor($n / 60000)).$([math]::Floor($n / 250) % 240).$($n % 250 + 1)"
                foreach ($try in 1..4) { if ($limiter.Attempt($ip) -eq 0) { $times.Add($clock.T) } }
            }
            $clock.T += 1
        }
        Get-MostInAWindow $times.ToArray() | Should -BeLessOrEqual 217
    }
    It 'the bound holds across sign-ins on an address shared with an attacker' {
        $limiter = New-Limiter
        $ips = @(1..100 | ForEach-Object { "10.8.0.$_" }) + '192.168.1.20'
        $times = New-Object Collections.Generic.List[double]
        $signins = New-Object Collections.Generic.List[double]
        $due = $clock.T
        foreach ($second in 1..2400) {
            if ($clock.T -ge $due) {
                $ticket = $null
                if ($limiter.Attempt('192.168.1.20', [ref]$ticket) -eq 0) {
                    $limiter.Succeeded('192.168.1.20', $ticket)
                    $signins.Add($clock.T)
                    $due = $clock.T + 60
                }
            }
            foreach ($ip in $ips) { if ($limiter.Attempt($ip) -eq 0) { $times.Add($clock.T) } }
            $clock.T += 1
        }
        $signins.Count | Should -BeGreaterThan 10
        $extra = 2 * (Get-MostInAWindow $signins.ToArray())
        Get-MostInAWindow $times.ToArray() | Should -BeLessOrEqual (217 + $extra)
    }
    It 'a burst of new addresses gets the 61 and then only the shared tries' {
        $limiter = New-Limiter
        $allowed = 0
        foreach ($i in 0..1999) {
            foreach ($try in 1..4) { if ($limiter.Attempt("10.4.$([math]::Floor($i / 200)).$($i % 200 + 1)") -eq 0) { $allowed++ } }
        }
        $allowed | Should -BeLessOrEqual (60 + 1 + 3 * 4)
        $limiter.Attempt('10.9.9.9') | Should -BeGreaterThan 0
    }
    It 'forgetting the oldest addresses gives no new allowance over the ceiling' {
        $limiter = New-Limiter
        $limiter.GetType().GetField('maxKeys', [Reflection.BindingFlags]'NonPublic, Instance').SetValue($limiter, 3)
        $allowed = 0
        foreach ($i in 0..499) { if ($limiter.Attempt("10.5.0.$($i % 250 + 1)") -eq 0) { $allowed++ } }
        $allowed | Should -BeLessOrEqual (60 + 1 + 3 * 4)
        (Get-Private $limiter 'state').Count | Should -Be 3
    }
    It 'addresses that failed get only their own back-off between the limits' {
        $limiter = New-Limiter
        foreach ($i in 1..15) { foreach ($n in 1..4) { [void]$limiter.Attempt("10.8.0.$i") } }
        [void]$limiter.Attempt('10.9.0.1')
        $allowed = 0
        foreach ($second in 1..900) {
            foreach ($i in 1..10) { if ($limiter.Attempt("10.8.0.$i") -eq 0) { $allowed++ } }
            $clock.T += 1
        }
        Get-Recent $limiter | Should -BeLessOrEqual 120
        $allowed | Should -Be 50  # 30, 60, 120, 240, 480 s: five more each, never a shared try
        $limiter.Attempt('10.9.9.9') | Should -Be 0
    }

    # ---- the global rules
    It 'past 60 failures an address with fewer than two of its own needs a shared try' {
        $limiter = New-Limiter
        Invoke-Flood $limiter
        Clear-Bucket $limiter
        $limiter.Attempt('10.9.9.9') | Should -Be 20
        $clock.T += 20
        $limiter.Attempt('10.9.9.9') | Should -Be 0
        $limiter.Attempt('10.9.9.9') | Should -Be 20
        $clock.T += 20
        $limiter.Attempt('10.9.9.9') | Should -Be 0
        $before = Get-Tokens $limiter
        foreach ($i in 1..3) { $limiter.Attempt('10.9.9.9') | Should -Be 0 }  # past the allowance: its own back-off
        $limiter.Attempt('10.9.9.9') | Should -Be 30
        Get-Tokens $limiter | Should -Be $before
        $clock.T += 901
        $limiter.Attempt('10.9.9.9') | Should -Be 0
    }
    It 'nothing is shared below the ceiling' {
        $limiter = New-Limiter
        foreach ($i in 1..56) { [void]$limiter.Attempt("10.0.0.$i") }
        Clear-Bucket $limiter
        foreach ($i in 1..4) { $limiter.Attempt('10.9.9.9') | Should -Be 0 }
    }
    It 'past 120 failures everyone draws a shared try, but a recent sign-in survives one typo' {
        $limiter = New-Limiter
        [void]$limiter.Attempt('10.1.1.1')
        $limiter.Succeeded('10.1.1.1')
        Invoke-HardFlood $limiter
        $clock.T += 30
        Clear-Bucket $limiter
        $limiter.Attempt('10.2.1.1') | Should -Be 20
        $limiter.Attempt('10.9.9.9') | Should -Be 20
        $limiter.Attempt('10.1.1.1') | Should -Be 0
        $limiter.Attempt('10.1.1.1') | Should -Be 0
        $limiter.Attempt('10.1.1.1') | Should -Be 20
    }
    It 'inside its own back-off an address waits its own time and takes no shared try' {
        $limiter = New-Limiter
        foreach ($i in 1..5) { [void]$limiter.Attempt('10.3.3.3') }
        Invoke-HardFlood $limiter
        $before = Get-Tokens $limiter
        $limiter.Attempt('10.3.3.3') | Should -Be $limiter.Check('10.3.3.3')
        Get-Tokens $limiter | Should -Be $before
    }

    # ---- the owner
    It 'a sign-in within the hour skips the global rules, and after it no longer does' {
        $limiter = New-Limiter
        [void]$limiter.Attempt('10.1.1.1')
        $limiter.Succeeded('10.1.1.1')
        Invoke-Flood $limiter
        Clear-Bucket $limiter
        $limiter.Attempt('10.3.3.3') | Should -BeGreaterThan 0
        $limiter.Attempt('10.1.1.1') | Should -Be 0
        $limiter = New-Limiter
        [void]$limiter.Attempt('10.1.1.1')
        $limiter.Succeeded('10.1.1.1')
        $clock.T += 3601
        Invoke-Flood $limiter
        Clear-Bucket $limiter
        $limiter.Attempt('10.1.1.1') | Should -BeGreaterThan 0
    }
    It 'an owner with a typo gets in between the limits' {
        $limiter = New-Limiter
        Invoke-Flood $limiter
        foreach ($second in 0..599) {
            foreach ($i in 1..10) { [void]$limiter.Attempt("10.2.0.$i") }
            if ($second -eq 300) {
                $limiter.Attempt('192.168.1.20') | Should -Be 0
                $limiter.Attempt('192.168.1.20') | Should -Be 0
                $limiter.Succeeded('192.168.1.20')
            }
            $clock.T += 1
        }
        Get-Recent $limiter | Should -BeLessOrEqual 120
        $limiter.Attempt('192.168.1.20') | Should -Be 0
    }
    It 'past the hard limit an owner competes only with new addresses' {
        $limiter = New-Limiter
        foreach ($i in 1..30) { foreach ($n in 1..2) { [void]$limiter.Attempt("10.8.0.$i") } }
        $typoAt = $null; $inAt = $null
        foreach ($second in 0..1199) {
            foreach ($i in 1..30) { [void]$limiter.Attempt("10.8.0.$i") }
            if ($second -eq 600) {
                Get-Recent $limiter | Should -BeGreaterThan 120
                $typoAt = $clock.T
            }
            if ($null -ne $typoAt) {
                $wait = $limiter.Attempt('192.168.1.20')
                $wait | Should -BeLessOrEqual 20
                if ($wait -eq 0 -and $limiter.Count('192.168.1.20') -eq 2) { $inAt = $clock.T; break }
            }
            $clock.T += 1
        }
        $inAt | Should -Not -BeNullOrEmpty
        $inAt - $typoAt | Should -BeLessOrEqual 40
    }
    It 'an owner waits at most 20 s for new addresses, and past the allowance only their own back-off' {
        $limiter = New-Limiter
        foreach ($i in 0..1999) { [void]$limiter.Attempt("10.4.$([math]::Floor($i / 200)).$($i % 200 + 1)") }
        $wait = $limiter.Attempt('192.168.1.20')
        $wait | Should -BeGreaterThan 0
        $wait | Should -BeLessOrEqual 20
        $clock.T += $wait
        $limiter.Attempt('192.168.1.20') | Should -Be 0
        $clock.T += 20
        foreach ($i in 1..4) { $limiter.Attempt('192.168.1.20') | Should -Be 0 }
        $limiter.Attempt('192.168.1.20') | Should -Be 30
        $clock.T += 30
        $limiter.Attempt('192.168.1.20') | Should -Be 0
    }

    # ---- the ticket: a sign-in takes back only its own try
    It 'a sign-in leaves earlier failures in the window' {
        $limiter = New-Limiter
        foreach ($i in 1..3) { [void]$limiter.Attempt('10.1.1.1') }
        [void]$limiter.Attempt('10.1.1.1')
        $limiter.Succeeded('10.1.1.1')
        Get-Recent $limiter | Should -Be 3
        $limiter.Count('10.1.1.1') | Should -Be 0
    }
    It 'a neighbour''s failure between the attempt and the sign-in stays counted' {
        $limiter = New-Limiter
        $ticket = $null
        $limiter.Attempt('192.168.1.20', [ref]$ticket) | Should -Be 0
        $clock.T += 5
        [void]$limiter.Attempt('192.168.1.20')
        $limiter.Succeeded('192.168.1.20', $ticket)
        $left = Get-Private $limiter 'recent'
        $left.Count | Should -Be 1
        $left[0].Time | Should -Be 1005
    }
    It 'a sign-in during a flood gives its shared try back, never above the cap' {
        $limiter = New-Limiter
        Invoke-HardFlood $limiter
        $before = Get-Tokens $limiter
        $ticket = $null
        $limiter.Attempt('192.168.1.20', [ref]$ticket) | Should -Be 0
        (Get-Tokens $limiter)[0] | Should -Be ($before[0] - 1)
        $limiter.Succeeded('192.168.1.20', $ticket)
        Get-Tokens $limiter | Should -Be $before
        Set-Tokens $limiter 'fresh' 3
        $limiter.Attempt('192.168.1.22', [ref]$ticket) | Should -Be 0
        Set-Tokens $limiter 'fresh' 3
        $limiter.Succeeded('192.168.1.22', $ticket)
        (Get-Tokens $limiter)[0] | Should -Be 3
    }
    It 'a refused attempt has no ticket' {
        $limiter = New-Limiter
        $ticket = $null
        foreach ($i in 1..5) { [void]$limiter.Attempt('1.2.3.4', [ref]$ticket) }
        $ticket | Should -Not -BeNullOrEmpty
        $limiter.Attempt('1.2.3.4', [ref]$ticket) | Should -BeGreaterThan 0
        $ticket | Should -BeNullOrEmpty
    }
    It '200 sign-ins leave the limits untouched' {
        $limiter = New-Limiter
        foreach ($i in 0..199) {
            $ticket = $null
            $limiter.Attempt("192.168.1.$($i % 5 + 1)", [ref]$ticket) | Should -Be 0
            $limiter.Succeeded("192.168.1.$($i % 5 + 1)", $ticket)
            $clock.T += 4
        }
        Get-Recent $limiter | Should -Be 0
        foreach ($i in 1..4) { $limiter.Attempt('10.9.9.9') | Should -Be 0 }
        Get-Tokens $limiter | Should -Be @(3, 3)
    }
    It 'failures are forgotten 15 minutes after the last wait' {
        $limiter = New-Limiter
        foreach ($i in 1..5) { [void]$limiter.Attempt('1.2.3.4') }
        $clock.T += 30 + 899
        $limiter.Attempt('1.2.3.4') | Should -Be 0
        $limiter.Count('1.2.3.4') | Should -Be 6
        $clock.T += 60 + 901
        $limiter.Attempt('1.2.3.4') | Should -Be 0
        $limiter.Count('1.2.3.4') | Should -Be 1
    }
}

Describe 'Sessions' {
    It 'lists who is signed in and ends one, the others or all' {
        $s = [SimpleAdmin.Sessions]::new()
        $a = $s.Create('10.0.0.1', 'Edge on Windows'); $b = $s.Create('10.0.0.2', 'Safari on iPhone'); $c = $s.Create('10.0.0.3', 'X')
        $s.Touch($a)
        $rows = $s.Listing($b)
        ($rows | ForEach-Object { $_['ip'] })[0] | Should -BeExactly '10.0.0.1'
        @($rows | Where-Object { $_['current'] }).ForEach({ $_['browser'] }) | Should -BeExactly 'Safari on iPhone'
        $rows[0]['since'] | Should -Match '^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$'
        $rows[0]['id'].Length | Should -Be 12
        $s.End($rows[0]['id']) | Should -BeExactly $a
        $s.End('nope') | Should -BeNullOrEmpty
        $s.EndOthers($b) | Should -BeExactly $c
        $s.EndAll() | Should -BeExactly $b
        $s.Valid($b) | Should -BeFalse
    }
    It 'names the browser <label>' -ForEach @(
        @{ label = 'Edge on Windows'; ua = 'Mozilla/5.0 (Windows NT 10.0) AppleWebKit Chrome/120 Safari/537 Edg/120' }
        @{ label = 'Safari on iPhone'; ua = 'Mozilla/5.0 (iPhone; CPU) Version/17 Safari/604' }
        @{ label = 'Unknown browser'; ua = 'curl/8 <b>' }
        @{ label = 'Unknown browser'; ua = $null }
    ) { [SimpleAdmin.Sessions]::BrowserLabel($ua) | Should -BeExactly $label }
    It 'session roundtrip' {
        $sessions = [SimpleAdmin.Sessions]::new()
        $token = $sessions.Create()
        $token.Length | Should -BeGreaterOrEqual 43
        $token | Should -Match '^[A-Za-z0-9_-]+$'
        $sessions.Valid($token) | Should -BeTrue
        $sessions.Valid('nope') | Should -BeFalse
        $sessions.Valid($null) | Should -BeFalse
        $sessions.Drop($token)
        $sessions.Valid($token) | Should -BeFalse
    }
    It 'a session ends after the timeout without activity, and never comes back' {
        $script:now = 100.0
        $sessions = [SimpleAdmin.Sessions]::new(60, [Func[double]] { $script:now })
        $token = $sessions.Create()
        $script:now += 50
        $sessions.Remaining($token) | Should -Be 10
        $sessions.Valid($token) | Should -BeTrue
        $sessions.Remaining($token) | Should -Be 10  # looking is not activity
        $sessions.Touch($token)
        $script:now += 50
        $sessions.Valid($token) | Should -BeTrue
        $script:now += 61
        $sessions.Remaining($token) | Should -Be 0
        $sessions.Touch($token)
        $sessions.Valid($token) | Should -BeFalse
        $sessions.Remaining($token) | Should -Be 0
    }
    It 'a timeout of 0 never ends a session' {
        $script:now = 0.0
        $sessions = [SimpleAdmin.Sessions]::new(0, [Func[double]] { $script:now })
        $token = $sessions.Create()
        $script:now += 1e9
        $sessions.Valid($token) | Should -BeTrue
        $sessions.Remaining($token) | Should -BeNullOrEmpty
    }
    It 'passwords compare exactly' {
        [SimpleAdmin.Security]::PasswordsMatch("p$([char]0xe4)`$`$ 'w`"d", "p$([char]0xe4)`$`$ 'w`"d") | Should -BeTrue
        [SimpleAdmin.Security]::PasswordsMatch('abc', 'abd') | Should -BeFalse
        [SimpleAdmin.Security]::PasswordsMatch('', '') | Should -BeTrue
    }
}

Describe 'RefusalLog and IdleTracker' {
    BeforeAll {
        $script:now = 0.0
        $clock = [Func[double]] { $script:now }
    }
    It 'prints once per address per minute, then the count' {
        $log = [SimpleAdmin.RefusalLog]::new($clock)
        $log.Note('8.8.8.8') | Should -Be 'Refused connection from 8.8.8.8 (not in ALLOWED_NETWORKS)'
        $log.Note('8.8.8.8') | Should -BeNullOrEmpty
        $log.Note('8.8.8.8') | Should -BeNullOrEmpty
        $script:now = 61
        $log.Note('8.8.8.8') | Should -Be 'Refused connection from 8.8.8.8 (not in ALLOWED_NETWORKS) (2 more)'
    }
    It 'counts each wording on its own' {
        $script:now = 0
        $log = [SimpleAdmin.RefusalLog]::new($clock)
        $failed = 'Login failed: wrong password (from {0})'
        $log.Note('10.1.1.1', $failed) | Should -Be 'Login failed: wrong password (from 10.1.1.1)'
        $log.Note('10.1.1.1', $failed) | Should -BeNullOrEmpty
        $log.Note('10.1.1.1') | Should -Not -BeNullOrEmpty
        $script:now = 61
        $log.Note('10.1.1.1', $failed) | Should -Be 'Login failed: wrong password (from 10.1.1.1) (1 more)'
    }
    It 'names four IPv6 devices of a network, then the network' {
        $log = [SimpleAdmin.RefusalLog]::new($clock)
        foreach ($i in 1..4) { $log.Note("fd00:1:2:3::$i") | Should -BeLike "*from fd00:1:2:3::$i (*" }
        $log.Note('fd00:1:2:3::99') | Should -BeLike '*from fd00:1:2:3::/64 (*'
        $log.Note('fd00:1:2:3::100') | Should -BeNullOrEmpty
        $log.Note('fd00:1:2:3::1') | Should -BeNullOrEmpty
        $log.Note('fd00:1:2:4::1') | Should -Not -BeNullOrEmpty
    }
    It 'counts every link-local address as one network: more than four fe80:: addresses are one key' {
        $script:now = 0
        $log = [SimpleAdmin.RefusalLog]::new($clock)
        foreach ($i in 1..4) { $log.Note(('fe80:0:0:{0:x}::1%3' -f $i)) | Should -BeLike ('*from fe80:0:0:{0:x}::1 (*' -f $i) }
        $log.Note('fe80:0:0:99::1') | Should -BeLike '*from fe80::/10 (*'
        foreach ($i in 100..140) { $log.Note(('fe80:0:0:{0:x}::1' -f $i)) | Should -BeNullOrEmpty }
        $log.Note('fe80::1') | Should -BeNullOrEmpty
    }
    It 'a full table holds new addresses back to one line a minute and says so' {
        $script:now = 0
        $log = [SimpleAdmin.RefusalLog]::new($clock)
        foreach ($i in 0..1023) { [void]$log.Note("10.0.$([math]::Floor($i / 256)).$($i % 256)") }
        $log.Note('10.9.9.9') | Should -BeLike '*from 10.9.9.9 *too many addresses at once: lines from new ones are held back to one a minute)'
        $log.Note('10.9.9.10') | Should -BeNullOrEmpty
        $log.Note('10.0.0.0') | Should -BeNullOrEmpty
        $log.Note('10.9.9.9', 'Login failed (from {0})') | Should -Be 'Login failed (from 10.9.9.9)'
        $script:now = 61
        $log.Note('10.9.9.11') | Should -Be 'Refused connection from 10.9.9.11 (not in ALLOWED_NETWORKS)'
        $log.Note('10.9.9.11') | Should -BeNullOrEmpty
    }
    It 'idle time runs out, and 0 never does' {
        $script:now = 0
        $idle = [SimpleAdmin.IdleTracker]::new(60, $clock)
        $script:now = 59
        $idle.Expired() | Should -BeFalse
        $idle.Remaining() | Should -Be 1
        $idle.Touch()
        $script:now = 100
        $idle.Remaining() | Should -Be 19
        $script:now = 200
        $idle.Expired() | Should -BeTrue
        $never = [SimpleAdmin.IdleTracker]::new(0, $clock)
        $never.Remaining() | Should -BeNullOrEmpty
        $never.Expired() | Should -BeFalse
    }
}

Describe 'Json' {
    It 'writes ASCII JSON in insertion order' {
        $d = [Collections.Specialized.OrderedDictionary]::new()
        $d['a'] = 1; $d['b'] = 'x"y\z'; $d['c'] = $null; $d['d'] = $true; $d['e'] = [object[]]@(1.5, ('h' + [char]0xe5))
        [SimpleAdmin.Json]::Write($d) | Should -BeExactly '{"a": 1, "b": "x\"y\\z", "c": null, "d": true, "e": [1.5, "h\u00e5"]}'
    }
    It 'reads objects, arrays, numbers, escapes' {
        $v = [SimpleAdmin.Json]::Parse('{"password": "p\u00e4$ \"q\"", "n": [1, -2.5e1, true, null]}')
        $v['password'] | Should -BeExactly "p$([char]0xe4)`$ `"q`""
        $v['n'][1] | Should -Be -25
        $v['n'][2] | Should -BeTrue
    }
    It 'refuses malformed JSON' {
        foreach ($bad in '', '{', '{"a" 1}', '[1,]', '{"a": 1} x', "'a'", 'NaN', '01') {
            { [SimpleAdmin.Json]::Parse($bad) } | Should -Throw -Because $bad
        }
    }
}

Describe 'WebSocket' {
    It 'WebSocket accept key RFC example' {
        [SimpleAdmin.WebSocket]::AcceptKey('dGhlIHNhbXBsZSBub25jZQ==') | Should -Be 's3pPLMBiTxaQ9kYGzzhZRbK+xOo='
    }
    It 'encodes short, medium and long frames' {
        [SimpleAdmin.WebSocket]::EncodeFrame([byte[]]@(1, 2), 1)[0..1] | Should -Be @(0x81, 2)
        $mid = [SimpleAdmin.WebSocket]::EncodeFrame([byte[]]::new(300), 2)
        $mid[0..3] | Should -Be @(0x82, 126, 1, 44)
        $big = [SimpleAdmin.WebSocket]::EncodeFrame([byte[]]::new(70000), 1)
        $big[1] | Should -Be 127
        $big.Length | Should -Be (70000 + 10)
    }
    It 'reads a masked client frame and waits for a whole one' {
        # "Hello" masked with 37 fa 21 3d (RFC 6455 section 5.7)
        $frame = [byte[]]@(0x81, 0x85, 0x37, 0xfa, 0x21, 0x3d, 0x7f, 0x9f, 0x4d, 0x51, 0x58)
        $parsed = [SimpleAdmin.WebSocket]::TryReadFrame($frame, 0, 10)
        $parsed | Should -BeNullOrEmpty
        $parsed = [SimpleAdmin.WebSocket]::TryReadFrame($frame, 0, 11)
        $parsed.Opcode | Should -Be 1
        $parsed.Length | Should -Be 11
        [Text.Encoding]::ASCII.GetString($parsed.Payload) | Should -Be 'Hello'
    }
    It 'refuses unmasked frames, reserved bits and oversized control frames' {
        $cases = @(
            @{ Bytes = [byte[]]@(0x81, 0x00); Code = 1002 },
            @{ Bytes = [byte[]]@(0xC1, 0x80, 0, 0, 0, 0); Code = 1002 },
            @{ Bytes = [byte[]]@(0x89, 0xFE, 0, 200, 0, 0, 0, 0); Code = 1002 },
            @{ Bytes = [byte[]]@(0x82, 0xFF, 0, 0, 0, 0, 0, 0x20, 0, 0, 0, 0, 0, 0); Code = 1009 }
        )
        foreach ($case in $cases) {
            $code = 0
            try { [SimpleAdmin.WebSocket]::TryReadFrame($case.Bytes, 0, $case.Bytes.Length) | Out-Null }
            catch { $code = $_.Exception.InnerException.Code }
            $code | Should -Be $case.Code
        }
    }
}

Describe 'LOG_FILE' {
    BeforeAll {
        $script:dir = Join-Path ([IO.Path]::GetTempPath()) ('sa-log-' + [guid]::NewGuid())
        New-Item -ItemType Directory -Path $script:dir | Out-Null
        # What Log.Say prints on the console, with the lines also going to $Path.
        function Get-Said([string]$Path, [string[]]$Lines) {
            $out = [Console]::Out
            $text = New-Object IO.StringWriter
            [Console]::SetOut($text)
            try {
                [SimpleAdmin.Log]::SetFile($Path)
                foreach ($line in $Lines) { [SimpleAdmin.Log]::Say($line) }
            } finally {
                [SimpleAdmin.Log]::SetFile($null)
                [Console]::SetOut($out)
            }
            $text.ToString()
        }
        $script:me = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
        function Assert-OnlyMine([string]$Path) {
            $acl = Get-Acl -LiteralPath $Path
            $acl.AreAccessRulesProtected | Should -BeTrue
            # also when run as administrator, whose new files would belong to the Administrators group
            $acl.GetOwner([Security.Principal.SecurityIdentifier]).Value | Should -Be $script:me
            $rules = @($acl.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier]))
            $rules.Count | Should -Be 1
            $rules[0].IdentityReference.Value | Should -Be $script:me
            $rules[0].FileSystemRights | Should -Be 'FullControl'
        }
    }
    AfterAll { Remove-Item -LiteralPath $script:dir -Recurse -Force }

    It 'writes every line with the date and 24-hour time, to a file only this account can read' {
        $path = Join-Path $script:dir 'new.log'
        Get-Said $path @('one', "tv$([char]0xe5)") | Should -Be "one`r`ntv$([char]0xe5)`r`n"
        $lines = [IO.File]::ReadAllLines($path)
        $lines.Count | Should -Be 2
        $lines[0] | Should -Match '^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d one$'
        $lines[1] | Should -Match " tv$([char]0xe5)$"
        [Math]::Abs(((Get-Date) - [datetime]::ParseExact($lines[0].Substring(0, 19), 'yyyy-MM-dd HH:mm:ss', [cultureinfo]::InvariantCulture)).TotalSeconds) | Should -BeLessThan 60
        Assert-OnlyMine $path
    }
    It 'appends to the file of an earlier run' {
        $path = Join-Path $script:dir 'again.log'
        Get-Said $path @('one') | Out-Null
        Get-Said $path @('two') | Should -Be "two`r`n"
        $lines = [IO.File]::ReadAllLines($path)
        $lines.Count | Should -Be 2
        $lines[1] | Should -Match ' two$'
        Assert-OnlyMine $path
    }
    It 'appends to an existing file of this account and leaves its permissions alone' {
        # run as administrator, a file made here belongs to the Administrators group, as 0.9.0's log did
        $path = Join-Path $script:dir 'old.log'
        [IO.File]::WriteAllText($path, "keep`r`n")
        $before = (Get-Acl -LiteralPath $path).Sddl
        Get-Said $path @('more') | Should -Be "more`r`n"
        $lines = [IO.File]::ReadAllLines($path)
        $lines[0] | Should -BeExactly 'keep'
        $lines[1] | Should -Match ' more$'
        (Get-Acl -LiteralPath $path).Sddl | Should -BeExactly $before
    }
    It 'refuses a path through a folder junction, and makes no file where it leads' {
        $target = Join-Path $script:dir 'elsewhere'
        New-Item -ItemType Directory -Path $target | Out-Null
        $junction = Join-Path $script:dir 'swapped'
        New-Item -ItemType Junction -Path $junction -Value $target | Out-Null
        Get-Said (Join-Path $junction 'sa.log') @('x') |
            Should -BeLike "*LOG_FILE * can't be written (its folder is reached through a link or junction, as *elsewhere): writing to it stopped.*"
        Test-Path -LiteralPath (Join-Path $target 'sa.log') | Should -BeFalse
    }
    It 'says at start, before any line, that the file can''t be used' {
        Get-Said (Join-Path $script:dir 'nope\sa.log') @() | Should -BeLike "LOG_FILE * can't be written (*): writing to it stopped.*"
    }
    It 'refuses a hard link to another file, says so once and leaves it alone' {
        $precious = Join-Path $script:dir 'precious.txt'
        [IO.File]::WriteAllText($precious, 'keep')
        $before = (Get-Acl -LiteralPath $precious).Sddl
        $path = Join-Path $script:dir 'planted.log'
        New-Item -ItemType HardLink -Path $path -Value $precious | Out-Null
        $said = Get-Said $path @('one', 'two')
        [regex]::Matches($said, "LOG_FILE .* can't be written \(.*\): writing to it stopped\.").Count | Should -Be 1
        $said | Should -Match 'two'
        [IO.File]::ReadAllText($precious) | Should -BeExactly 'keep'
        (Get-Acl -LiteralPath $precious).Sddl | Should -BeExactly $before
    }
    It 'refuses a folder link, a folder, a missing folder and a device' {
        $target = Join-Path $script:dir 'target'
        New-Item -ItemType Directory -Path $target | Out-Null
        $junction = Join-Path $script:dir 'junction.log'
        New-Item -ItemType Junction -Path $junction -Value $target | Out-Null
        foreach ($path in $junction, $target, (Join-Path $script:dir 'nope\sa.log'), '\\.\NUL') {
            Get-Said $path @('x') | Should -BeLike "*LOG_FILE * can't be written (*): writing to it stopped.*" -Because $path
        }
    }
    It 'refuses a symbolic link' {
        $target = Join-Path $script:dir 'aim.txt'
        [IO.File]::WriteAllText($target, 'keep')
        $path = Join-Path $script:dir 'link.log'
        try { New-Item -ItemType SymbolicLink -Path $path -Value $target -ErrorAction Stop | Out-Null }
        catch { Set-ItResult -Skipped -Because 'making a symbolic link needs administrator rights or developer mode'; return }
        Get-Said $path @('x') | Should -BeLike "*can't be written*"
        [IO.File]::ReadAllText($target) | Should -BeExactly 'keep'
    }
}

Describe 'Log.Printable' {
    It 'replaces control characters, line and paragraph separators, and direction marks' {
        foreach ($code in 0x0A, 0x0D, 0x1B, 0x85, 0x2028, 0x2029, 0x200E, 0x200F, 0x202A, 0x202B, 0x202C, 0x202D, 0x202E, 0x2066, 0x2067, 0x2068, 0x2069, 0xFEFF) {
            [SimpleAdmin.Log]::Printable("a$([char]$code)b", 100) | Should -BeExactly 'a?b' -Because ('U+{0:X4}' -f $code)
        }
        $text = "r$([char]0xE4)ksm$([char]0xF6)rg$([char]0xE5)s 1"
        [SimpleAdmin.Log]::Printable($text, 100) | Should -BeExactly $text
        [SimpleAdmin.Log]::Printable('abcdef', 3) | Should -BeExactly 'abc'
    }
}

Describe 'STATE_DIR' {
    BeforeAll {
        $script:base = Join-Path ([IO.Path]::GetTempPath()) ('sa-state-' + [guid]::NewGuid())
        New-Item -ItemType Directory -Path $script:base | Out-Null
        $script:me = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
        function Grant-Users([string]$Path, [string]$Rights) {
            icacls $Path /grant "*S-1-5-32-545:$Rights" | Out-Null
            $LASTEXITCODE | Should -Be 0
        }
    }
    AfterAll { Remove-Item -LiteralPath $script:base -Recurse -Force -ErrorAction SilentlyContinue }

    It 'makes a missing folder for this account, SYSTEM and administrators only, and uses it again' {
        $dir = Join-Path $script:base 'new\state'
        [SimpleAdmin.StateFolder]::Prepare($dir)
        $acl = Get-Acl -LiteralPath $dir
        $acl.AreAccessRulesProtected | Should -BeTrue
        $acl.GetOwner([Security.Principal.SecurityIdentifier]).Value | Should -Be $script:me
        $who = @($acl.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier]) | ForEach-Object { $_.IdentityReference.Value } | Sort-Object -Unique)
        ($who -join ',') | Should -Be ((@($script:me, 'S-1-5-18', 'S-1-5-32-544') | Sort-Object -Unique) -join ',')
        { [SimpleAdmin.StateFolder]::Prepare($dir) } | Should -Not -Throw
    }
    It 'uses an existing folder that only this account and administrators can change, as 1.0.0 made it' {
        $dir = Join-Path $script:base 'existing'
        New-Item -ItemType Directory -Path $dir | Out-Null
        { [SimpleAdmin.StateFolder]::Prepare($dir) } | Should -Not -Throw
        (Get-Acl -LiteralPath $dir).AreAccessRulesProtected | Should -BeFalse  # left as it was
    }
    It 'refuses a folder reached through a junction' {
        $real = Join-Path $script:base 'real'
        New-Item -ItemType Directory -Path $real | Out-Null
        $junction = Join-Path $script:base 'junction'
        New-Item -ItemType Junction -Path $junction -Value $real | Out-Null
        { [SimpleAdmin.StateFolder]::Prepare($junction) } | Should -Throw '*STATE_DIR * can''t be used (it is reached through a link or junction, as *real)*'
        { [SimpleAdmin.StateFolder]::Prepare((Join-Path $junction 'state')) } | Should -Throw '*link or junction*'
    }
    It 'refuses a folder another group can change, and one in a folder another group can change' {
        $shared = Join-Path $script:base 'shared'
        New-Item -ItemType Directory -Path $shared | Out-Null
        Grant-Users $shared '(OI)(CI)M'
        { [SimpleAdmin.StateFolder]::Prepare($shared) } | Should -Throw '*STATE_DIR * can''t be used (other accounts can change it: *). Choose a folder*'
        { [SimpleAdmin.StateFolder]::Prepare((Join-Path $shared 'state')) } | Should -Throw "*other accounts can change *shared: *"
        $parent = Join-Path $script:base 'parent'
        New-Item -ItemType Directory -Path $parent | Out-Null
        Grant-Users $parent '(DC)'  # may remove or rename what is in it
        { [SimpleAdmin.StateFolder]::Prepare((Join-Path $parent 'state')) } | Should -Throw "*other accounts can change *parent: *"
    }
    It 'refuses a folder whose new files another group could change' {
        $dir = Join-Path $script:base 'inherits'
        New-Item -ItemType Directory -Path $dir | Out-Null
        Grant-Users $dir '(OI)(IO)M'
        { [SimpleAdmin.StateFolder]::Prepare($dir) } | Should -Throw '*other accounts can change it*'
    }
}
