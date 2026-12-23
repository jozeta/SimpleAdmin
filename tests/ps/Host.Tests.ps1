# Unit tests for the PowerShell host (src/ps): settings, certificate, firewall and stats.
BeforeAll {
    . (Join-Path $PSScriptRoot 'Common.ps1')

    function New-TestConfig {
        @{
            PASSWORD = 'pw'; PORT = 8443; BIND = '0.0.0.0'; HTTPS = $true; FILE_ROOT = ''
            IDLE_TIMEOUT_MINUTES = 30; ALLOWED_NETWORKS = @('private'); SHELL = ''
            FEATURES = @{ dashboard = $true }; STATE_DIR = ''
        }
    }
}

Describe 'Get-SaSettings' {
    It 'accepts the defaults' {
        $s = Get-SaSettings -Config (New-TestConfig)
        $s.Port | Should -Be 8443
        $s.IdleTimeoutSeconds | Should -Be 1800
        $s.Features['users'] | Should -BeTrue
        $s.StateDir | Should -Be (Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'SimpleAdmin')
        $s.Networks.Count | Should -Be 8
    }
    It 'takes ~ as the home folder in FILE_ROOT' {
        $config = New-TestConfig
        foreach ($pair in @(@('', $HOME), @('~', $HOME), @('~\x', "$HOME\x"), @('%SystemDrive%\', "$env:SystemDrive\"), @('C:\~a', 'C:\~a'))) {
            $config.FILE_ROOT = $pair[0]
            (Get-SaSettings -Config $config).FileRoot.TrimEnd('\') | Should -Be $pair[1].TrimEnd('\')
        }
    }
    It 'settings reject bad CIDR' {
        $c = New-TestConfig
        $c.ALLOWED_NETWORKS = @('192.168.1.5/24')
        { Get-SaSettings -Config $c } | Should -Throw -ExpectedMessage "ALLOWED_NETWORKS has an invalid network '192.168.1.5/24'*use the network address, e.g. 192.168.1.0/24"
    }
    It 'rejects wrong types with the Python wording' {
        $cases = @(
            @{ Key = 'PORT'; Value = '8443'; Message = 'PORT must be a whole number' },
            @{ Key = 'PORT'; Value = 70000; Message = 'PORT must be between 1 and 65535' },
            @{ Key = 'HTTPS'; Value = 'yes'; Message = 'HTTPS must be true or false*' },
            @{ Key = 'IDLE_TIMEOUT_MINUTES'; Value = -1; Message = 'IDLE_TIMEOUT_MINUTES must not be negative' },
            @{ Key = 'ALLOWED_NETWORKS'; Value = 'private'; Message = 'ALLOWED_NETWORKS must be a list*' },
            @{ Key = 'FEATURES'; Value = @{ nope = $true }; Message = 'FEATURES has unknown keys: nope' },
            @{ Key = 'FEATURES'; Value = @{ users = 'no' }; Message = "FEATURES?'users'? must be true or false*" },
            @{ Key = 'PASSWORD'; Value = $null; Message = 'PASSWORD must be text' }
        )
        foreach ($case in $cases) {
            $c = New-TestConfig
            $c[$case.Key] = $case.Value
            { Get-SaSettings -Config $c } | Should -Throw -ExpectedMessage $case.Message -Because $case.Message
        }
    }
    It 'takes fractional idle minutes' {
        $c = New-TestConfig
        $c.IDLE_TIMEOUT_MINUTES = 0.1
        (Get-SaSettings -Config $c).IdleTimeoutSeconds | Should -Be 6
    }
    It 'refuses an empty password, and names the setting that allows it' {
        $c = New-TestConfig
        $c.PASSWORD = ''
        { Get-SaSettings -Config $c } | Should -Throw -ExpectedMessage 'PASSWORD is empty, so anyone on the allowed networks could log in. *set ALLOW_EMPTY_PASSWORD = True to start without one.'
        $c.ALLOW_EMPTY_PASSWORD = $false
        { Get-SaSettings -Config $c } | Should -Throw -ExpectedMessage 'PASSWORD is empty*'
    }
    It 'ALLOW_EMPTY_PASSWORD lets an empty password through, and must be true or false' {
        $c = New-TestConfig
        $c.PASSWORD = ''
        $c.ALLOW_EMPTY_PASSWORD = $true
        (Get-SaSettings -Config $c).Password | Should -BeExactly ''
        foreach ($bad in 'yes', 1) {
            $c.ALLOW_EMPTY_PASSWORD = $bad
            { Get-SaSettings -Config $c } | Should -Throw -ExpectedMessage 'ALLOW_EMPTY_PASSWORD must be True or False*' -Because "$bad"
        }
    }
    It 'reads every setting of the shipped settings block' {
        $head = [IO.File]::ReadAllText((Join-Path $RepoRoot 'src/templates/head.ps1'))
        $names = [regex]::Matches($head, '(?m)^\$([A-Z_]+) = ') | ForEach-Object { $_.Groups[1].Value }
        $names.Count | Should -BeGreaterThan 10
        @($names | Where-Object { $SaSettingNames -notcontains $_ }) -join ', ' | Should -BeExactly ''
    }
    It 'the optional settings have the Python defaults' {
        $s = Get-SaSettings -Config (New-TestConfig)
        $s.SessionTimeoutSeconds | Should -Be 1800
        $s.DashboardRefreshSeconds | Should -Be 2
        $s.ProcessesRefreshSeconds | Should -Be 3
        $s.MaxTerminals | Should -Be 8
        $s.LogFile | Should -BeNullOrEmpty
    }
    It 'reads the optional settings' {
        $c = New-TestConfig
        $c.SESSION_TIMEOUT_MINUTES = 0.5; $c.DASHBOARD_REFRESH_SECONDS = 1
        $c.PROCESSES_REFRESH_SECONDS = 10.5; $c.MAX_TERMINALS = 2; $c.LOG_FILE = '%TEMP%\sa.log'
        $s = Get-SaSettings -Config $c
        $s.SessionTimeoutSeconds | Should -Be 30
        $s.DashboardRefreshSeconds | Should -Be 1
        $s.ProcessesRefreshSeconds | Should -Be 10.5
        $s.MaxTerminals | Should -Be 2
        $s.LogFile | Should -Be (Join-Path $env:TEMP 'sa.log')
        $c.SESSION_TIMEOUT_MINUTES = 0
        (Get-SaSettings -Config $c).SessionTimeoutSeconds | Should -Be 0
        $c.LOG_FILE = 'sa.log'
        (Get-SaSettings -Config $c).LogFile | Should -Be (Join-Path (Get-Location -PSProvider FileSystem).ProviderPath 'sa.log')
    }
    It 'refuses wrong optional settings, not-a-number too' {
        $minutes = 'SESSION_TIMEOUT_MINUTES must be a number of minutes from 0 to 10080 (a week)'
        $dash = 'DASHBOARD_REFRESH_SECONDS must be a number of seconds from 1 to 60'
        $procs = 'PROCESSES_REFRESH_SECONDS must be a number of seconds from 1 to 60'
        $terms = 'MAX_TERMINALS must be a whole number from 1 to 64'
        $cases = @(
            @('SESSION_TIMEOUT_MINUTES', -1, $minutes), @('SESSION_TIMEOUT_MINUTES', '5', $minutes),
            @('SESSION_TIMEOUT_MINUTES', 10081, $minutes), @('SESSION_TIMEOUT_MINUTES', [double]::NaN, $minutes),
            @('DASHBOARD_REFRESH_SECONDS', 0.5, $dash), @('DASHBOARD_REFRESH_SECONDS', 61, $dash),
            @('DASHBOARD_REFRESH_SECONDS', [double]::PositiveInfinity, $dash),
            @('PROCESSES_REFRESH_SECONDS', 0, $procs), @('PROCESSES_REFRESH_SECONDS', $true, $procs),
            @('MAX_TERMINALS', 0, $terms), @('MAX_TERMINALS', 65, $terms), @('MAX_TERMINALS', 2.5, $terms),
            @('LOG_FILE', 5, 'LOG_FILE must be text (a file path, or empty)')
        )
        foreach ($case in $cases) {
            $c = New-TestConfig
            $c[$case[0]] = $case[1]
            { Get-SaSettings -Config $c } | Should -Throw -ExpectedMessage $case[2] -Because "$($case[0]) = $($case[1])"
        }
    }
}

Describe 'Passwords in the settings block' {
    BeforeAll {
        # p, a-umlaut, $$, space, 'w"d  -- written as PowerShell source in single quotes
        $script:want = 'p' + [char]0xE4 + '$$ ''w"d'
        $script:source = "# ---- SimpleAdmin settings ----`n`$PASSWORD = 'p" + [char]0xE4 + "`$`$ ''w`"d'`n# ---- end of settings ----`n"
        $script:dir = Join-Path ([IO.Path]::GetTempPath()) ('sa-host-' + [guid]::NewGuid())
        New-Item -ItemType Directory -Path $script:dir | Out-Null
    }
    AfterAll { Remove-Item -LiteralPath $script:dir -Recurse -Force }

    It 'single-quoted password with $ and a-umlaut survives (UTF-8 with BOM)' {
        $path = Join-Path $script:dir 'bom.ps1'
        [IO.File]::WriteAllText($path, $script:source + "`$PASSWORD", (New-Object Text.UTF8Encoding($true)))
        & $path | Should -BeExactly $script:want
    }
    It 'single-quoted password with $ and a-umlaut survives (UTF-8 without BOM, as Notepad saves)' {
        $path = Join-Path $script:dir 'nobom.ps1'
        [IO.File]::WriteAllText($path, $script:source, (New-Object Text.UTF8Encoding($false)))
        (Read-SaUtf8TextSettings -Path $path)['PASSWORD'] | Should -BeExactly $script:want
    }
    It 'leaves ASCII and BOM files alone' {
        $path = Join-Path $script:dir 'ascii.ps1'
        [IO.File]::WriteAllText($path, "# ---- SimpleAdmin settings ----`n`$PASSWORD = 'x'`n# ---- end of settings ----`n")
        (Read-SaUtf8TextSettings -Path $path).Count | Should -Be 0
        (Read-SaUtf8TextSettings -Path (Join-Path $script:dir 'bom.ps1')).Count | Should -Be 0
    }
}

Describe 'Get-SaCertificate' {
    BeforeAll {
        $script:stateDir = Join-Path ([IO.Path]::GetTempPath()) ('sa-cert-' + [guid]::NewGuid())
        $script:made = @(); $script:others = @(); $script:dirs = @()
        function New-StateDir {
            $dir = Join-Path ([IO.Path]::GetTempPath()) ('sa-cert-' + [guid]::NewGuid())
            New-Item -ItemType Directory -Path $dir | Out-Null
            $script:dirs += $dir
            $dir
        }
    }
    AfterAll {
        $meta = Join-Path $script:stateDir 'cert.json'
        if (Test-Path -LiteralPath $meta) {
            $thumb = [SimpleAdmin.Json]::Parse([IO.File]::ReadAllText($meta))['thumbprint']
            [void][SimpleAdmin.CertStore]::Delete($thumb)
        }
        foreach ($t in $script:made + $script:others) { [void][SimpleAdmin.CertStore]::Delete($t) }
        foreach ($d in @($script:stateDir) + $script:dirs) { Remove-Item -LiteralPath $d -Recurse -Force -ErrorAction SilentlyContinue }
    }
    It 'certificate created then reused' {
        $script:made = @()
        $first = Get-SaCertificate -StateDir $script:stateDir -Hostnames @('localhost', 'testbox') -IPs @('127.0.0.1', '::1')
        $script:made += $first.Thumbprint
        $first.HasPrivateKey | Should -BeTrue
        $first.NotAfter | Should -BeGreaterThan (Get-Date).AddDays(800)
        $again = Get-SaCertificate -StateDir $script:stateDir -Hostnames @('localhost', 'testbox') -IPs @('127.0.0.1', '::1')
        $again.Thumbprint | Should -Be $first.Thumbprint
    }
    It 'makes a new one when a name is missing, and removes the old one' {
        $old = Get-SaCertificate -StateDir $script:stateDir -Hostnames @('localhost', 'testbox') -IPs @('127.0.0.1')
        $new = Get-SaCertificate -StateDir $script:stateDir -Hostnames @('localhost', 'otherbox') -IPs @('127.0.0.1')
        $script:made += $new.Thumbprint
        $new.Thumbprint | Should -Not -Be $old.Thumbprint
        Test-Path -LiteralPath "Cert:\CurrentUser\My\$($old.Thumbprint)" | Should -BeFalse
    }
    It 'serves over TLS with the names in the certificate' {
        $cert = Get-SaCertificate -StateDir $script:stateDir -Hostnames @('localhost', 'otherbox') -IPs @('127.0.0.1')
        $san = ($cert.Extensions | Where-Object { $_.Oid.Value -eq '2.5.29.17' }).Format($false)
        $san | Should -Match 'otherbox'
        $san | Should -Match '127\.0\.0\.1'
    }
    It 'replaces a cert.json that is a hard link or a symbolic link, never the file it leads to' {
        $dir = New-StateDir
        $victim = Join-Path $dir 'victim.txt'
        [IO.File]::WriteAllText($victim, 'keep')
        $meta = Join-Path $dir 'cert.json'
        New-Item -ItemType HardLink -Path $meta -Value $victim | Out-Null
        $cert = Get-SaCertificate -StateDir $dir -Hostnames @('localhost') -IPs @('127.0.0.1')
        $script:made += $cert.Thumbprint
        [IO.File]::ReadAllText($victim) | Should -BeExactly 'keep'
        [SimpleAdmin.Json]::Parse([IO.File]::ReadAllText($meta))['thumbprint'] | Should -Be $cert.Thumbprint

        $dir = New-StateDir
        $meta = Join-Path $dir 'cert.json'
        try { New-Item -ItemType SymbolicLink -Path $meta -Value $victim -ErrorAction Stop | Out-Null }
        catch { Set-ItResult -Skipped -Because 'making a symbolic link needs administrator rights or developer mode'; return }
        $cert = Get-SaCertificate -StateDir $dir -Hostnames @('localhost') -IPs @('127.0.0.1')
        $script:made += $cert.Thumbprint
        [IO.File]::ReadAllText($victim) | Should -BeExactly 'keep'
        (Get-Item -LiteralPath $meta).LinkType | Should -BeNullOrEmpty
    }
    It 'removes no certificate it did not make, whatever cert.json names' {
        $other = New-SelfSignedCertificate -CertStoreLocation 'Cert:\CurrentUser\My' -Subject 'CN=sa-test-other' -FriendlyName 'sa-test-other' `
            -KeyAlgorithm 'ECDSA_nistP256' -NotAfter (Get-Date).AddDays(2) -ErrorAction Stop
        $script:others += $other.Thumbprint
        $dir = New-StateDir
        [IO.File]::WriteAllText((Join-Path $dir 'cert.json'), '{"thumbprint":"' + $other.Thumbprint + '","names":[]}')
        $cert = Get-SaCertificate -StateDir $dir -Hostnames @('localhost') -IPs @('127.0.0.1')
        $script:made += $cert.Thumbprint
        $cert.Thumbprint | Should -Not -Be $other.Thumbprint
        Test-Path -LiteralPath "Cert:\CurrentUser\My\$($other.Thumbprint)" | Should -BeTrue
    }
    It 'serves no certificate it did not make, whatever cert.json names' {
        $other = New-SelfSignedCertificate -CertStoreLocation 'Cert:\CurrentUser\My' -Subject 'CN=sa-test-other' -FriendlyName 'sa-test-other' `
            -KeyAlgorithm 'ECDSA_nistP256' -NotAfter (Get-Date).AddDays(30) -TextExtension @('2.5.29.17={text}DNS=localhost&IPAddress=127.0.0.1') -ErrorAction Stop
        $script:others += $other.Thumbprint
        $dir = New-StateDir
        [IO.File]::WriteAllText((Join-Path $dir 'cert.json'), '{"thumbprint":"' + $other.Thumbprint + '","names":["DNS=localhost","IPAddress=127.0.0.1"]}')
        $cert = Get-SaCertificate -StateDir $dir -Hostnames @('localhost') -IPs @('127.0.0.1')
        $script:made += $cert.Thumbprint
        $cert.Thumbprint | Should -Not -Be $other.Thumbprint
        $cert.FriendlyName | Should -Be 'SimpleAdmin'
    }
}

Describe 'Stats' {
    BeforeAll { $script:actions = New-SaActions -MaxRunspaces 2 }
    AfterAll { $script:actions.Dispose() }

    It 'stats schema' {
        $s = [SimpleAdmin.Json]::Parse($script:actions.Invoke('stats', '{}'))
        $s['ts'] | Should -BeGreaterThan 1.7e9
        $s['cpu_pct'] | Should -BeGreaterOrEqual 0
        $s['cpu_pct'] | Should -BeLessOrEqual 100
        $s['mem']['total'] | Should -BeGreaterThan 0
        $s['mem']['used'] | Should -BeLessOrEqual $s['mem']['total']
        $s['disks'].Count | Should -BeGreaterThan 0
        foreach ($d in $s['disks']) {
            $d['mount'] | Should -Match '^[A-Z]:\\$'
            $d['total'] | Should -BeGreaterThan 0
            $d['used'] | Should -BeLessOrEqual $d['total']
        }
    }
    It 'system info' {
        $i = [SimpleAdmin.Json]::Parse($script:actions.Invoke('system', '{}'))
        $i['os'] | Should -Be 'Windows'
        $i['os_version'] | Should -Match '\(build [0-9]+\)$'
        $i['uptime_s'] | Should -BeGreaterThan 0
        $i['elevated'] | Should -BeOfType [bool]
    }
    It 'gpu is a percentage or null' {
        $g = [SimpleAdmin.Json]::Parse($script:actions.Invoke('gpu', '{}'))
        if ($null -ne $g) {
            $g | Should -BeGreaterOrEqual 0
            $g | Should -BeLessOrEqual 100
        }
    }
}

Describe 'Public networks' {
    It 'names every active network that is Public, in one line' {
        Mock Get-NetConnectionProfile {
            [pscustomobject]@{ Name = 'Home 3'; NetworkCategory = 'Public' }
            [pscustomobject]@{ Name = 'Tailscale'; NetworkCategory = 'Private' }
            [pscustomobject]@{ Name = "Caf$([char]0xE9)`r`n$([char]27)[2J"; NetworkCategory = 'Public' }
            [pscustomobject]@{ Name = 'Work'; NetworkCategory = 'DomainAuthenticated' }
        }
        $line = @(Get-SaPublicNetworkWarning)
        $line | Should -HaveCount 2
        $line[0] | Should -BeExactly ("Warning: Windows has these networks set to Public: Home 3, Caf$([char]0xE9)???[2J. " +
            'Other devices on them can''t reach SimpleAdmin until they are set to Private in Windows Settings (Network & internet).')
        $line[1] | Should -BeExactly ('Warning: Work is a domain network. SimpleAdmin''s temporary firewall rule is for networks set to Private only, ' +
            'so other devices on it reach SimpleAdmin only if the domain''s firewall rules allow it.')
    }
    It 'names domain networks, where the domain''s rules decide' {
        Mock Get-NetConnectionProfile {
            [pscustomobject]@{ Name = 'corp.example'; NetworkCategory = 'DomainAuthenticated' }
            [pscustomobject]@{ Name = 'lab.example'; NetworkCategory = 'DomainAuthenticated' }
        }
        Get-SaPublicNetworkWarning | Should -BeExactly ('Warning: these are domain networks: corp.example, lab.example. ' +
            'SimpleAdmin''s temporary firewall rule is for networks set to Private only, so other devices on them reach SimpleAdmin only if the domain''s firewall rules allow it.')
    }
    It 'says it for one network' {
        Mock Get-NetConnectionProfile { [pscustomobject]@{ Name = 'Home 3'; NetworkCategory = 'Public' } }
        Get-SaPublicNetworkWarning | Should -BeExactly ('Warning: Windows has the network Home 3 set to Public. ' +
            'Other devices on it can''t reach SimpleAdmin until it is set to Private in Windows Settings (Network & internet).')
    }
    It 'says nothing without a Public network, or when Windows can''t tell' {
        Mock Get-NetConnectionProfile { [pscustomobject]@{ Name = 'Home'; NetworkCategory = 'Private' } }
        Get-SaPublicNetworkWarning | Should -BeNullOrEmpty
        Mock Get-NetConnectionProfile { throw 'no such class' }
        Get-SaPublicNetworkWarning | Should -BeNullOrEmpty
    }
    It 'the warning without administrator rights promises only networks set to Private' {
        $line = Get-SaNotElevatedWarning -Port 8443
        $line | Should -BeLike 'Warning: SimpleAdmin is not running as administrator*'
        $line | Should -BeLike '*temporary firewall rule for port 8443*networks set to Private only*'
        $line | Should -Not -BeLike '*let them in*'
    }
}

Describe 'Firewall' {
    BeforeDiscovery {
        $principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
        $elevated = $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    }

    It 'firewall rule add/remove when elevated' -Skip:(-not $elevated) {
        $private = [SimpleAdmin.Net]::ParseNetworks([string[]]@('private'))
        try {
            Add-SaFirewallRule -Port 48443 -Networks $private | Should -BeTrue
            $rule = Get-NetFirewallRule -DisplayName 'SimpleAdmin (temporary)'
            @($rule).Count | Should -Be 1
            ($rule | Get-NetFirewallPortFilter).LocalPort | Should -Be '48443'
            $rule.Profile.ToString() | Should -Be 'Private'
            [Environment]::ExpandEnvironmentVariables(($rule | Get-NetFirewallApplicationFilter).Program) | Should -Be ([Diagnostics.Process]::GetCurrentProcess().MainModule.FileName)
            @(($rule | Get-NetFirewallAddressFilter).RemoteAddress) | Should -Not -Contain 'Any'
            Remove-SaFirewallRule
            Get-NetFirewallRule -DisplayName 'SimpleAdmin (temporary)' -ErrorAction SilentlyContinue | Should -BeNullOrEmpty
        } finally { [SimpleAdmin.ConsoleClose]::Forget() }
    }
    It 'does nothing without admin rights' -Skip:$elevated {
        Add-SaFirewallRule -Port 48443 -Networks ([SimpleAdmin.Net]::ParseNetworks([string[]]@('private'))) | Should -BeFalse
    }
    It 'is only for this PowerShell and the allowed networks' {
        Mock Test-SaElevated { $true }
        Mock Remove-SaFirewallRule { }
        Mock New-NetFirewallRule { }
        try {
            Add-SaFirewallRule -Port 8443 -Networks ([SimpleAdmin.Net]::ParseNetworks([string[]]@('private'))) | Should -BeTrue
        } finally { [SimpleAdmin.ConsoleClose]::Forget() }
        Should -Invoke New-NetFirewallRule -Times 1 -Exactly -ParameterFilter {
            $p = $PesterBoundParameters  # not $Profile: that name is PowerShell's own
            $p.Program -eq [Diagnostics.Process]::GetCurrentProcess().MainModule.FileName -and (@($p.LocalPort) -join ' ') -eq '8443' -and [string]$p.Profile -eq 'Private' -and [string]$p.Direction -eq 'Inbound' -and
            (@($p.RemoteAddress) -join ' ') -eq '10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 169.254.0.0/16 fe80::/10 fc00::/7'
        }
    }
    It 'lets in no more than ALLOWED_NETWORKS, and adds no rule for loopback only' {
        Mock Test-SaElevated { $true }
        Mock Remove-SaFirewallRule { }
        Mock New-NetFirewallRule { }
        try {
            Add-SaFirewallRule -Port 8443 -Networks ([SimpleAdmin.Net]::ParseNetworks([string[]]@('10.1.0.0/16', '0.0.0.0/0', '127.0.0.1'))) | Should -BeTrue
            Should -Invoke New-NetFirewallRule -Times 1 -Exactly -ParameterFilter { (@($PesterBoundParameters.RemoteAddress) -join ' ') -eq '10.1.0.0/16 0.0.0.0-255.255.255.255' }
            Add-SaFirewallRule -Port 8443 -Networks ([SimpleAdmin.Net]::ParseNetworks([string[]]@('127.0.0.0/8', '::1'))) | Should -BeFalse
            Should -Invoke New-NetFirewallRule -Times 1 -Exactly
        } finally { [SimpleAdmin.ConsoleClose]::Forget() }
    }
    It 'removes the rule with netsh when the console closes' {
        [SimpleAdmin.ConsoleClose]::NetshArguments('SimpleAdmin (temporary)') | Should -BeExactly 'advfirewall firewall delete rule name="SimpleAdmin (temporary)"'
        { [SimpleAdmin.ConsoleClose]::RemoveFirewallRuleOnClose('a"b') } | Should -Throw
    }
}

Describe 'EXTRA_HOSTS' {
    BeforeAll {
        function Get-Hosts($Value) {
            $config = @{ PASSWORD = 'x'; PORT = 8443; BIND = '0.0.0.0'; HTTPS = $true; FILE_ROOT = '~'; IDLE_TIMEOUT_MINUTES = 1; ALLOWED_NETWORKS = @('private'); SHELL = ''; FEATURES = @{}; STATE_DIR = '' }
            if ($PSBoundParameters.ContainsKey('Value')) { $config['EXTRA_HOSTS'] = $Value }
            , (Get-SaSettings -Config $config).ExtraHosts
        }
    }
    It 'is none when the line is missing' { (Get-Hosts).Count | Should -Be 0; (Get-Hosts @()).Count | Should -Be 0 }
    It 'takes names and addresses, each once' {
        (Get-Hosts @('Server.Home.ARPA.', 'studio.tail1234.ts.net', 'nas', 'NAS', 'nas.', '10.8.0.1', 'FD00::0:5')) -join ' ' | Should -BeExactly 'server.home.arpa studio.tail1234.ts.net nas 10.8.0.1 fd00::5'
    }
    It 'refuses anything else' {
        foreach ($bad in "nas`n", "10.0.0.1`n", ' nas', '*.example.com', 'host:8443', 'https://host', 'a,b', 'bad name', '-x.com', 'x-.com', '', 'a..b', 'fe80::1%en0', '[fd00::5]', (('a' * 64) + '.com'),
            (('a.' * 127) + 'com'), 'host/path', "$([char]0xE9).com", 5, $null) {
            { Get-Hosts @(, $bad) } | Should -Throw '*EXTRA_HOSTS*' -Because "'$bad'"
        }
        { Get-Hosts 'nas' } | Should -Throw '*EXTRA_HOSTS*'
    }
    It 'reaches the certificate''s names and the names it answers to' {
        $names = [SimpleAdmin.Addresses]::ServerNames('host', [string[]]@('server.home.arpa', '10.8.0.1', 'fd00::5'))
        $addresses = [SimpleAdmin.Addresses]::ServerAddresses('0.0.0.0', [string[]]@(), [string[]]@('server.home.arpa', '10.8.0.1', 'fd00::5'))
        $names[-1] | Should -Be 'server.home.arpa'
        $names | Should -Not -Contain '10.8.0.1'
        ($addresses | Select-Object -Last 2) -join ' ' | Should -Be '10.8.0.1 fd00::5'
        $allowed = [SimpleAdmin.HostRules]::AllowedHosts($names, $addresses)
        foreach ($h in 'server.home.arpa', '[fd00::5]') { $allowed.Contains($h) | Should -BeTrue -Because $h }
    }
}

Describe 'While the server stops' {
    It 'answers an API request with 503 stopping, not 401' {
        $options = [SimpleAdmin.ServerOptions]::new()
        $options.Password = 'x'; $options.Bind = '127.0.0.1'; $options.Version = '0'; $options.StateDir = [string]$TestDrive; $options.FileRoot = [string]$TestDrive
        $options.Networks = [SimpleAdmin.Net]::ParseNetworks([string[]]@('127.0.0.0/8')); $options.HostNames = [string[]]@('localhost'); $options.HostAddresses = [string[]]@('127.0.0.1'); $options.Ips = [string[]]@()
        $probe = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0); $probe.Start(); $options.Port = $probe.LocalEndpoint.Port; $probe.Stop()
        $actions = New-SaActions -MaxRunspaces 1
        $server = [SimpleAdmin.Server]::new($options, $actions)
        $server.Start()
        try {
            # one connection each: without a session the server closes it after one answer
            $ask = {
                $client = [Net.Sockets.TcpClient]::new('127.0.0.1', $options.Port)
                try {
                    $client.ReceiveTimeout = 5000
                    $stream = $client.GetStream()
                    $bytes = [Text.Encoding]::ASCII.GetBytes("GET /api/system HTTP/1.1`r`nHost: 127.0.0.1:$($options.Port)`r`n`r`n")
                    $stream.Write($bytes, 0, $bytes.Length)
                    $got = ''; $buffer = [byte[]]::new(4096)
                    while ($got -notmatch '\}$') { $n = $stream.Read($buffer, 0, 4096); if ($n -eq 0) { break }; $got += [Text.Encoding]::UTF8.GetString($buffer, 0, $n) }
                    $got
                } finally { $client.Close() }
            }
            & $ask | Should -Match '^HTTP/1\.1 401 '
            $server.RequestStop()
            $answer = & $ask
            $answer | Should -Match '^HTTP/1\.1 503 '
            $answer | Should -Match '"error": ?"stopping"'
            $answer | Should -Match '(?i)connection: close'
        } finally { $server.Stop(); $actions.Dispose() }
    }
}

Describe 'The IPv6 side of the port' {
    BeforeAll {
        function New-TestServer([string]$Bind, [int]$Port) {
            $options = [SimpleAdmin.ServerOptions]::new()
            $options.Password = 'x'; $options.Bind = $Bind; $options.Port = $Port; $options.Version = '0'; $options.StateDir = [string]$TestDrive; $options.FileRoot = [string]$TestDrive
            $options.Networks = [SimpleAdmin.Net]::ParseNetworks([string[]]@('127.0.0.0/8')); $options.HostNames = [string[]]@('localhost'); $options.HostAddresses = [string[]]@('127.0.0.1'); $options.Ips = [string[]]@()
            $script:actions = New-SaActions -MaxRunspaces 1
            [SimpleAdmin.Server]::new($options, $script:actions)
        }
        # A port free in both families.
        function Get-FreePort {
            $probe = [Net.Sockets.Socket]::new([Net.Sockets.AddressFamily]::InterNetworkV6, [Net.Sockets.SocketType]::Stream, [Net.Sockets.ProtocolType]::Tcp)
            $probe.DualMode = $true
            $probe.Bind([Net.IPEndPoint]::new([Net.IPAddress]::IPv6Any, 0)); $port = $probe.LocalEndPoint.Port; $probe.Close()
            $port
        }
        function Test-Ipv6Bind([Net.IPAddress]$Address, [int]$Port) {
            $other = [Net.Sockets.Socket]::new([Net.Sockets.AddressFamily]::InterNetworkV6, [Net.Sockets.SocketType]::Stream, [Net.Sockets.ProtocolType]::Tcp)
            try { $other.DualMode = $false; $other.Bind([Net.IPEndPoint]::new($Address, $Port)); $true } catch { $false } finally { $other.Close() }
        }
    }
    BeforeDiscovery { $noIpv6 = -not [Net.Sockets.Socket]::OSSupportsIPv6 }

    It 'an IPv4 loopback BIND holds [::1] on the same port' -Skip:$noIpv6 {
        $port = Get-FreePort
        $server = New-TestServer '127.0.0.1' $port
        $server.Start()
        try { Test-Ipv6Bind ([Net.IPAddress]::IPv6Loopback) $port | Should -BeFalse }
        finally { $server.Stop(); $script:actions.Dispose() }
        Test-Ipv6Bind ([Net.IPAddress]::IPv6Loopback) $port | Should -BeTrue -Because 'the stop gives the port back'
    }
    It 'BIND 0.0.0.0 holds [::] on the same port' -Skip:$noIpv6 {
        $port = Get-FreePort
        $server = New-TestServer '0.0.0.0' $port
        $server.Start()
        try {
            Test-Ipv6Bind ([Net.IPAddress]::IPv6Any) $port | Should -BeFalse
            Test-Ipv6Bind ([Net.IPAddress]::IPv6Loopback) $port | Should -BeFalse
        } finally { $server.Stop(); $script:actions.Dispose() }
    }
    It 'refuses to start when another program has the IPv6 side' -Skip:$noIpv6 {
        $port = Get-FreePort
        $other = [Net.Sockets.Socket]::new([Net.Sockets.AddressFamily]::InterNetworkV6, [Net.Sockets.SocketType]::Stream, [Net.Sockets.ProtocolType]::Tcp)
        try {
            $other.DualMode = $false
            $other.Bind([Net.IPEndPoint]::new([Net.IPAddress]::IPv6Loopback, $port)); $other.Listen(1)
            $server = New-TestServer '127.0.0.1' $port
            { $server.Start() } | Should -Throw "*Port $port is already in use for IPv6*"
            $script:actions.Dispose()
            # the IPv4 side was given back
            $v4 = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, $port); $v4.Start(); $v4.Stop()
        } finally { $other.Close() }
    }
}

Describe 'Connections without a session' {
    It 'get one answer and Connection: close; with a session they stay open' {
        $options = [SimpleAdmin.ServerOptions]::new()
        $options.Password = 'x'; $options.Bind = '127.0.0.1'; $options.Version = '0'; $options.StateDir = [string]$TestDrive; $options.FileRoot = [string]$TestDrive
        $options.Networks = [SimpleAdmin.Net]::ParseNetworks([string[]]@('127.0.0.0/8')); $options.HostNames = [string[]]@('localhost'); $options.HostAddresses = [string[]]@('127.0.0.1'); $options.Ips = [string[]]@()
        $probe = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0); $probe.Start(); $options.Port = $probe.LocalEndpoint.Port; $probe.Stop()
        $actions = New-SaActions -MaxRunspaces 1
        $server = [SimpleAdmin.Server]::new($options, $actions)
        $server.Start()
        $ask = {
            param($Stream, [string]$Extra)
            $bytes = [Text.Encoding]::ASCII.GetBytes("GET /api/session HTTP/1.1`r`nHost: 127.0.0.1:$($options.Port)`r`n$Extra`r`n")
            $Stream.Write($bytes, 0, $bytes.Length)
            $got = ''; $buffer = [byte[]]::new(4096)
            while ($got -notmatch '\}$') { $n = $Stream.Read($buffer, 0, 4096); if ($n -eq 0) { break }; $got += [Text.Encoding]::UTF8.GetString($buffer, 0, $n) }
            $got
        }
        try {
            $client = [Net.Sockets.TcpClient]::new('127.0.0.1', $options.Port)
            try {
                $client.ReceiveTimeout = 5000
                $stream = $client.GetStream()
                $answer = & $ask $stream ''
                $answer | Should -Match '^HTTP/1\.1 200 '
                $answer | Should -Match '(?i)connection: close'
                $stream.Read([byte[]]::new(1), 0, 1) | Should -Be 0 -Because 'the server closed the connection'
            } finally { $client.Close() }
            $token = $server.Sessions.Create('127.0.0.1', 'test')
            $client = [Net.Sockets.TcpClient]::new('127.0.0.1', $options.Port)
            try {
                $client.ReceiveTimeout = 5000
                $stream = $client.GetStream()
                foreach ($i in 1..2) {
                    $answer = & $ask $stream "Cookie: sa_session=$token`r`n"
                    $answer | Should -Match '^HTTP/1\.1 200 '
                    $answer | Should -Not -Match '(?i)connection: close'
                }
            } finally { $client.Close() }
        } finally { $server.Stop(); $actions.Dispose() }
    }
}
