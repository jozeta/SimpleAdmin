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
        @($names | Where-Object { $SaSettingNames -notcontains $_ }) -join ', ' | Should -BeExactly 'SESSION_TIMEOUT_MINUTES, DASHBOARD_REFRESH_SECONDS, PROCESSES_REFRESH_SECONDS, MAX_TERMINALS, LOG_FILE'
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
    }
    AfterAll {
        $meta = Join-Path $script:stateDir 'cert.json'
        if (Test-Path -LiteralPath $meta) {
            $thumb = [SimpleAdmin.Json]::Parse([IO.File]::ReadAllText($meta))['thumbprint']
            [void][SimpleAdmin.CertStore]::Delete($thumb)
        }
        foreach ($t in $script:made) { [void][SimpleAdmin.CertStore]::Delete($t) }
        Remove-Item -LiteralPath $script:stateDir -Recurse -Force -ErrorAction SilentlyContinue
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

Describe 'Firewall' {
    BeforeDiscovery {
        $principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
        $elevated = $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    }

    It 'firewall rule add/remove when elevated' -Skip:(-not $elevated) {
        Add-SaFirewallRule -Port 48443 | Should -BeTrue
        $rule = Get-NetFirewallRule -DisplayName 'SimpleAdmin (temporary)'
        @($rule).Count | Should -Be 1
        ($rule | Get-NetFirewallPortFilter).LocalPort | Should -Be '48443'
        $rule.Profile.ToString() | Should -Be 'Private'
        Remove-SaFirewallRule
        Get-NetFirewallRule -DisplayName 'SimpleAdmin (temporary)' -ErrorAction SilentlyContinue | Should -BeNullOrEmpty
    }
    It 'does nothing without admin rights' -Skip:$elevated {
        Add-SaFirewallRule -Port 48443 | Should -BeFalse
    }
}
