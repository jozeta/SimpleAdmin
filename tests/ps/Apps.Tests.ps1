# Unit tests for the list of installed apps (src/ps/57-apps.ps1). Reads a registry key of its own
# under HKCU:\Software\SimpleAdminTests and the computer's real list; changes nothing else.
BeforeAll { . (Join-Path $PSScriptRoot 'Common.ps1') }

Describe 'Installed apps' {
    BeforeAll {
        $script:root = "Software\SimpleAdminTests\$([Guid]::NewGuid())"
        function Add-App([string]$Key, [hashtable]$Values) {
            $k = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey("$script:root\$Key")
            foreach ($n in $Values.Keys) { $k.SetValue($n, $Values[$n]) }
            $k.Close()
        }
        Add-App 'a' @{ DisplayName = " Editor`n"; DisplayVersion = '1.2'; Publisher = 'Someone'; InstallDate = '20261221'; EstimatedSize = 2048 }
        Add-App 'b' @{ DisplayName = 'Bare' }
        Add-App 'same' @{ DisplayName = 'Bare' }
        Add-App 'date' @{ DisplayName = 'Odd date'; InstallDate = '12/21/2026' }
        Add-App 'part' @{ DisplayName = 'A part'; SystemComponent = 1 }
        Add-App 'patch' @{ DisplayName = 'A patch'; ParentKeyName = 'a' }
        Add-App 'fix' @{ DisplayName = 'KB1'; ReleaseType = 'Security Update' }
        Add-App 'noname' @{ DisplayVersion = '1' }
        $script:open = { [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey($script:root) }
    }
    AfterAll {
        [Microsoft.Win32.Registry]::CurrentUser.DeleteSubKeyTree($script:root, $false)
        $all = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Software\SimpleAdminTests')
        if ($all) { $empty = $all.SubKeyCount -eq 0; $all.Close(); if ($empty) { [Microsoft.Win32.Registry]::CurrentUser.DeleteSubKey('Software\SimpleAdminTests', $false) } }
    }
    It 'gives what Windows itself would list' {
        $apps = @(ConvertTo-SaApps -Key (& $open) -Scope 'user')
        ($apps | ForEach-Object { "$($_.name)|$($_.version)|$($_.publisher)|$($_.installed)|$($_.size)|$($_.scope)" } | Sort-Object) -join "`n" | Should -BeExactly (
            "Bare|||||user`nBare|||||user`nEditor|1.2|Someone|2026-12-21|2097152|user`nOdd date|||||user")
    }
    It 'names each app once, in order, for this computer' {
        $actions = New-SaActions -MaxRunspaces 1
        try { $body = $actions.Invoke('apps', '{}') | ConvertFrom-Json } finally { $actions.Dispose() }
        $apps = @($body.apps)
        $apps.Count | Should -BeGreaterThan 0
        foreach ($a in $apps) { $a.name | Should -Not -BeNullOrEmpty; $a.scope | Should -BeIn 'computer', 'user' }
        @($apps | Group-Object { "$($_.name)|$($_.version)|$($_.scope)" } | Where-Object { $_.Count -gt 1 }).Count | Should -Be 0
    }
}
