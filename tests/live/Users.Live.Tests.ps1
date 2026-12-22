# Live test of the Windows users backend on this computer. Never runs by itself, and isn't in
# tests/ps: it creates and deletes a real account, so it needs an administrator's PowerShell and an
# explicit opt-in:
#
#     $env:SA_USERS_LIVE = '1'; Invoke-Pester tests/live/Users.Live.Tests.ps1 -Output Detailed
#
# The account is called sa-test-<6 letters>, a name nothing has yet; only that one is deleted.
BeforeDiscovery {
    $principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    $off = $env:SA_USERS_LIVE -ne '1' -or -not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

Describe 'A real account' -Skip:$off {
    BeforeAll {
        . (Join-Path (Split-Path $PSScriptRoot) 'ps\Common.ps1')
        function Get-Random6 { -join (1..6 | ForEach-Object { [char](Get-Random -Minimum 97 -Maximum 123) }) }
        function Get-Password { 'Aa1!' + [Guid]::NewGuid().ToString('N') }
        function Get-Test { (Get-CimInstance Win32_UserAccount -Filter "LocalAccount=TRUE AND Name='$script:name'") }
        # Signs in with the password as a network client would, without a session.
        Add-Type -AssemblyName System.DirectoryServices.AccountManagement
        function Test-Password([string]$Text) {
            $context = New-Object DirectoryServices.AccountManagement.PrincipalContext('Machine')
            try { $context.ValidateCredentials($script:name, $Text) } finally { $context.Dispose() }
        }
        do { $script:name = 'sa-test-' + (Get-Random6) } while (Get-Test)
        $script:accounts = [SimpleAdmin.Accounts]::new([SimpleAdmin.WindowsAccounts]::new(), [SimpleAdmin.WindowsAccounts]::InUse())
        function Get-Row { ([SimpleAdmin.Json]::Write($accounts.Snapshot()) | ConvertFrom-Json).users | Where-Object { $_.name -eq $script:name } }
        $script:admins = (New-Object Security.Principal.SecurityIdentifier('S-1-5-32-544')).Translate([Security.Principal.NTAccount]).Value.Split('\')[-1]
    }
    AfterAll { if ($script:name -and (Get-Test)) { [void]$accounts.Delete($script:name, $true) } }

    It 'is made, changed, locked and deleted' {
        $first = Get-Password; $second = Get-Password
        $accounts.Create($name, 'Test Person', $first, [string[]]@())
        $row = Get-Row
        $row.full_name | Should -Be 'Test Person'
        @($row.groups).Count | Should -Be 1
        Test-Password $first | Should -BeTrue
        $accounts.ResetPassword($name, $second)
        Test-Password $first | Should -BeFalse
        Test-Password $second | Should -BeTrue
        $accounts.ChangeGroups($name, [string[]]@($admins), [string[]]@())
        (Get-Row).admin | Should -BeTrue
        $accounts.ChangeGroups($name, [string[]]@(), [string[]]@($admins))
        (Get-Row).admin | Should -BeFalse
        $accounts.SetLocked($name, $true, $true) | Should -BeNullOrEmpty
        (Get-Row).locked | Should -BeTrue
        (Get-Test).Disabled | Should -BeTrue
        $accounts.SetLocked($name, $false, $false) | Should -BeNullOrEmpty
        (Get-Test).Disabled | Should -BeFalse
        $accounts.Delete($name, $false) | Should -BeNullOrEmpty -Because 'someone who never signed in has no home folder'
        Get-Test | Should -BeNullOrEmpty
    }
}
