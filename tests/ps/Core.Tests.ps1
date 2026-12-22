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

Describe 'ConnectionSlots' {
    It 'takes 24 connections from one address, an IPv6 /64 counting as one' {
        $slots = [SimpleAdmin.ConnectionSlots]::new()
        foreach ($i in 1..24) { $slots.Take("2001:db8:1:2::$i") | Should -BeTrue }
        $slots.Take('2001:db8:1:2:ffff::1') | Should -BeFalse
        $slots.Take('2001:db8:1:3::1') | Should -BeTrue
        $slots.Release('2001:db8:1:2::7')
        $slots.Take('2001:db8:1:2:ffff::1') | Should -BeTrue
        $slots.Take('2001:db8:1:2::1') | Should -BeFalse
    }
    It 'takes 64 connections in all, and a refused one uses no place' {
        $slots = [SimpleAdmin.ConnectionSlots]::new()
        foreach ($n in 1..4) { foreach ($i in 1..16) { $slots.Take("10.0.0.$n") | Should -BeTrue } }
        foreach ($i in 1..30) { $slots.Take('10.0.0.9') | Should -BeFalse }
        $slots.Release('10.0.0.1')
        $slots.Take('10.0.0.9') | Should -BeTrue
        $slots.Take('10.0.0.9') | Should -BeFalse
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
    It 'appends to an existing file and makes it private' {
        $path = Join-Path $script:dir 'old.log'
        [IO.File]::WriteAllText($path, "keep`r`n")
        Get-Said $path @('more') | Out-Null
        $lines = [IO.File]::ReadAllLines($path)
        $lines[0] | Should -BeExactly 'keep'
        $lines[1] | Should -Match ' more$'
        Assert-OnlyMine $path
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
