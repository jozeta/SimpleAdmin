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

Describe 'LoginLimiter' {
    BeforeAll {
        $script:now = 1000.0
        $clock = [Func[double]] { $script:now }
    }
    It 'backoff schedule 30/60/.../900' {
        $limiter = [SimpleAdmin.LoginLimiter]::new($clock)
        foreach ($i in 1..5) { $limiter.Attempt('192.168.1.5') | Should -Be 0 }
        $waits = foreach ($i in 1..7) {
            $wait = $limiter.Attempt('192.168.1.5')
            $script:now += $wait
            $limiter.Attempt('192.168.1.5') | Out-Null
            $limiter.Check('192.168.1.5')
        }
        $first = [SimpleAdmin.LoginLimiter]::new($clock)
        foreach ($i in 1..5) { $first.Attempt('10.0.0.1') | Out-Null }
        $first.Attempt('10.0.0.1') | Should -Be 30
        $waits | Should -Be @(60, 120, 240, 480, 900, 900, 900)
    }
    It 'a wait leaves the count alone and success resets it' {
        $limiter = [SimpleAdmin.LoginLimiter]::new($clock)
        foreach ($i in 1..5) { $limiter.Attempt('10.0.0.2') | Out-Null }
        $limiter.Attempt('10.0.0.2') | Should -BeGreaterThan 0
        $limiter.Count('10.0.0.2') | Should -Be 5
        $limiter.Succeeded('10.0.0.2')
        $limiter.Count('10.0.0.2') | Should -Be 0
        $limiter.Check('10.0.0.2') | Should -Be 0
    }
    It 'IPv6 addresses in one /64 share a bucket' {
        $limiter = [SimpleAdmin.LoginLimiter]::new($clock)
        foreach ($i in 1..5) { $limiter.Attempt("2001:db8:1:2::$i") | Out-Null }
        $limiter.Attempt('2001:db8:1:2::99') | Should -Be 30
        $limiter.Check('2001:db8:1:3::1') | Should -Be 0
    }
    It 'more than 30 failures in 15 minutes make everyone wait 60 s' {
        $limiter = [SimpleAdmin.LoginLimiter]::new($clock)
        foreach ($i in 1..31) { $limiter.Attempt("10.9.0.$i") | Out-Null }
        $limiter.Attempt('10.9.1.1') | Should -Be 60
        $script:now += 901
        $limiter.Attempt('10.9.1.1') | Should -Be 0
    }
}

Describe 'Sessions' {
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
