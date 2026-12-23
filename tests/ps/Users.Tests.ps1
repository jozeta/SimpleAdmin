# Unit tests for the Users section (src/cs/43-accounts.cs, 44-accounts-windows.cs). The rules run
# against a made-up account list; of this computer's real accounts nothing but the list is read.
BeforeAll {
    . (Join-Path $PSScriptRoot 'Common.ps1')
    # Built from text: the C# types it needs aren't there yet when this file is read.
    . ([scriptblock]::Create(@'
class FakeStore : SimpleAdmin.IAccountStore {
    [Collections.Generic.List[SimpleAdmin.LocalUser]] $People = [Collections.Generic.List[SimpleAdmin.LocalUser]]::new()
    [Collections.Generic.List[SimpleAdmin.LocalGroup]] $Teams = [Collections.Generic.List[SimpleAdmin.LocalGroup]]::new()
    [Collections.ArrayList] $Calls = [Collections.ArrayList]::new()
    [string] $Fail = ''
    [bool] $SignedIn = $false
    [bool] $Unlisted = $false  # the list can't be read once a user was made
    [void] Note([string] $what) {
        [void]$this.Calls.Add($what)
        if ($this.Fail -and $what.StartsWith($this.Fail)) { throw [SimpleAdmin.ApiException]::new(502, 'system_refused', 'Windows said no.') }
    }
    [void] AddUser([string] $name, [int] $rid) {
        $u = [SimpleAdmin.LocalUser]::new(); $u.Name = $name; $u.FullName = ''; $u.Rid = $rid; $u.Sid = "S-1-5-21-1-2-3-$rid"
        $this.People.Add($u)
    }
    [void] AddGroup([string] $name, [string] $sid) { $g = [SimpleAdmin.LocalGroup]::new(); $g.Name = $name; $g.Sid = $sid; $this.Teams.Add($g) }
    [Collections.Generic.List[SimpleAdmin.LocalUser]] Users() {
        if ($this.Unlisted -and $this.Calls.Count) { throw [SimpleAdmin.ApiException]::new(502, 'system_refused', 'Windows said no.') }
        return $this.People
    }
    [Collections.Generic.List[SimpleAdmin.LocalGroup]] Groups() { return $this.Teams }
    [void] Create([string] $name, [string] $fullName, [string] $password) { $this.Note("create $name|$fullName|$password"); $this.AddUser($name, 2000) }
    [void] SetPassword([SimpleAdmin.LocalUser] $u, [string] $password) { $this.Note("password $($u.Name) $password") }
    [void] SetDisabled([SimpleAdmin.LocalUser] $u, [bool] $off) { $this.Note("disabled $($u.Name) $off"); $u.Disabled = $off }
    [void] Join([SimpleAdmin.LocalUser] $u, [SimpleAdmin.LocalGroup] $g) { $this.Note("join $($u.Name) $($g.Name)"); $g.MemberSids.Add($u.Sid) }
    [void] Leave([SimpleAdmin.LocalUser] $u, [SimpleAdmin.LocalGroup] $g) { $this.Note("leave $($u.Name) $($g.Name)"); [void]$g.MemberSids.Remove($u.Sid) }
    [void] EndSessions([SimpleAdmin.LocalUser] $u) { $this.Note("end $($u.Name)") }
    [bool] ProfileInUse([SimpleAdmin.LocalUser] $u) { return $this.SignedIn }
    [void] Delete([SimpleAdmin.LocalUser] $u) { $this.Note("delete $($u.Name)"); [void]$this.People.Remove($u) }
    [void] DeleteProfile([SimpleAdmin.LocalUser] $u) { $this.Note("profile $($u.Name)") }
}
function New-Fake { [FakeStore]::new() }
'@))
    function Get-Code([scriptblock]$Do) {
        try { $null = & $Do; 'fine' } catch {
            $e = $_.Exception; while ($e.InnerException) { $e = $e.InnerException }
            if ($e -is [SimpleAdmin.ApiException]) { "$($e.Status) $($e.Code)" } else { "$($e.GetType().Name): $($e.Message)" }
        }
    }
    function ConvertTo-Fields([hashtable]$Table) { , ([SimpleAdmin.Json]::Parse(($Table | ConvertTo-Json -Compress))) }
}

Describe 'The rules for changing accounts' {
    BeforeEach {
        $script:store = New-Fake
        $store.AddUser('Administrator', 500); $store.People[0].Disabled = $true  # as on most computers
        $store.AddUser('Guest', 501); $store.AddUser('me', 1001); $store.AddUser('alice', 1002); $store.AddUser('With Space', 1003)
        $store.AddGroup('Administratoren', 'S-1-5-32-544'); $store.AddGroup('Benutzer', 'S-1-5-32-545'); $store.AddGroup('Remote', 'S-1-5-32-555'); $store.AddGroup('team', 'S-1-5-21-1-2-3-1010')
        foreach ($rid in 500, 1001) { $store.Teams[0].MemberSids.Add("S-1-5-21-1-2-3-$rid") }
        $store.Teams[0].Others.Add('CORP\Domain Admins')
        $script:accounts = [SimpleAdmin.Accounts]::new($store, [string[]]@('S-1-5-21-1-2-3-1001'))
    }
    It 'lists users and groups as docs/api.md says' {
        $store.Users()[3].Disabled = $true
        $b = [SimpleAdmin.Json]::Write($accounts.Snapshot()) | ConvertFrom-Json
        ($b.users | ForEach-Object { "$($_.name) $($_.id) $($_.groups -join ',') locked=$($_.locked) admin=$($_.admin) system=$($_.system) current=$($_.current)" }) -join '|' | Should -BeExactly (
            'Administrator 500 Administratoren locked=True admin=True system=False current=False|Guest 501  locked=False admin=False system=True current=False|' +
            'me 1001 Administratoren locked=False admin=True system=False current=True|alice 1002  locked=True admin=False system=False current=False|' +
            'With Space 1003  locked=False admin=False system=False current=False')
        ($b.groups | ForEach-Object { "$($_.name) $($_.id) $($_.members -join ',') $($_.admin) $($_.system) $(@($_.primary).Count)" }) -join '|' | Should -BeExactly (
            'Administratoren 544 Administrator,me,CORP\Domain Admins True True 0|Benutzer 545  False True 0|Remote 555  False False 0|team 1010  False False 0')
    }
    It 'creates a user in Users and the chosen groups' {
        $accounts.Create('dave', 'Dave D', 'pw', [string[]]@('team', 'Benutzer'))
        $store.Calls -join '; ' | Should -BeExactly 'create dave|Dave D|pw; join dave Benutzer; join dave team'
    }
    It 'takes a half-made user back' {
        $store.Fail = 'join dave team'
        Get-Code { $accounts.Create('dave', '', 'pw', [string[]]@('team')) } | Should -Be '502 system_refused'
        $store.Calls[-1] | Should -Be 'delete dave'
        $store.Calls.Clear(); $store.Fail = ''; $store.Unlisted = $true
        Get-Code { $accounts.Create('fred', '', 'pw', [string[]]@()) } | Should -Be '502 system_refused'
        $store.Calls -join '; ' | Should -Be 'create fred||pw; delete fred' -Because 'an account nobody can find again must not stay'
        $store.Unlisted = $false
        $store.Fail = 'create'; $store.Calls.Clear()
        Get-Code { $accounts.Create('erin', '', 'pw', [string[]]@()) } | Should -Be '502 system_refused'
        $store.Calls.Count | Should -Be 1 -Because 'nothing was made, so nothing is deleted'
    }
    It 'refuses bad names, passwords and groups before anything runs' {
        foreach ($n in '', '-x', '.x', 'a b', 'x.', ('a' * 21), 'nul', 'com1.x', "a`n", $null) { Get-Code { $accounts.Create($n, '', 'pw', [string[]]@()) } | Should -Be '400 bad_request' -Because "'$n'" }
        foreach ($f in ('x' * 65), 'a:b', 'a,b', "a`tb", '-x', [string][char]0x2028) { Get-Code { $accounts.Create('dave', $f, 'pw', [string[]]@()) } | Should -Be '400 bad_request' -Because "'$f'" }
        foreach ($p in '', ('x' * 257), "a`nb", ([string][char]0xE5 * 257), ([string][char]0x20AC * 200), [string][char]0xD800) {
            Get-Code { $accounts.Create('dave', '', $p, [string[]]@()) } | Should -Be '400 bad_request'
            Get-Code { $accounts.ResetPassword('alice', $p) } | Should -Be '400 bad_request'
        }
        Get-Code { $accounts.Create('dave', '', 'pw', [string[]]@('nope')) } | Should -Be '400 bad_request'
        Get-Code { $accounts.Create('ALICE', '', 'pw', [string[]]@()) } | Should -Be '409 exists'
        Get-Code { $accounts.Create('Team', '', 'pw', [string[]]@()) } | Should -Be '409 exists'
        $store.Calls.Count | Should -Be 0
    }
    It 'protects the account in use and the last administrator' {
        Get-Code { $accounts.SetLocked('me', $true, $false) } | Should -Be '409 is_current_user'
        Get-Code { $accounts.Delete('me', $true) } | Should -Be '409 is_current_user'
        Get-Code { $accounts.ChangeGroups('me', [string[]]@(), [string[]]@('Administratoren')) } | Should -Be '409 last_admin' -Because 'the built-in Administrator is off'
        $store.Calls.Count | Should -Be 0
        $accounts.ChangeGroups('alice', [string[]]@('Administratoren'), [string[]]@())
        $accounts.ChangeGroups('me', [string[]]@(), [string[]]@('Administratoren'))
        Get-Code { $accounts.SetLocked('alice', $true, $false) } | Should -Be '409 last_admin'
        Get-Code { $accounts.Delete('alice', $true) } | Should -Be '409 last_admin'
    }
    It 'counts the built-in Administrator when it is on' {
        $store.People[0].Disabled = $false
        $accounts.ChangeGroups('me', [string[]]@(), [string[]]@('Administratoren'))
        Get-Code { $accounts.SetLocked('Administrator', $true, $false) } | Should -Be '409 last_admin' -Because 'it is the only one left'
        Get-Code { $accounts.ChangeGroups('Administrator', [string[]]@(), [string[]]@('Administratoren')) } | Should -Be '409 last_admin'
    }
    It 'checks every group before the first change' {
        Get-Code { $accounts.ChangeGroups('alice', [string[]]@('team'), [string[]]@('nope')) } | Should -Be '400 bad_request'
        Get-Code { $accounts.ChangeGroups('me', [string[]]@('team'), [string[]]@('Administratoren')) } | Should -Be '409 last_admin'
        $store.Calls.Count | Should -Be 0
    }
    It 'locks, ends sessions and unlocks' {
        $accounts.SetLocked('alice', $true, $true) | Should -BeNullOrEmpty
        $store.Calls -join '; ' | Should -BeExactly 'disabled alice True; end alice'
        $store.Fail = 'end'
        $accounts.SetLocked('alice', $true, $true) | Should -BeExactly "alice is locked, but their open sessions couldn't be ended."
        $accounts.SetLocked('alice', $false, $true) | Should -BeNullOrEmpty
        $store.Calls[-1] | Should -Be 'disabled alice False'
    }
    It 'deletes, with or without the home folder' {
        $store.SignedIn = $true
        Get-Code { $accounts.Delete('alice', $false) } | Should -Be '409 signed_in'
        $store.Calls.Count | Should -Be 0
        $store.SignedIn = $false
        $accounts.Delete('alice', $true) | Should -BeNullOrEmpty
        $store.Calls -join '; ' | Should -BeExactly 'delete alice'
        $store.AddUser('bob', 1004)
        $store.Fail = 'profile'
        $accounts.Delete('bob', $false) | Should -BeExactly "bob is deleted, but their home folder couldn't be deleted."
    }
    It 'sends a Microsoft account''s owner to Microsoft for the password' {
        $store.Users()[3].Microsoft = $true
        Get-Code { $accounts.ResetPassword('alice', 'pw') } | Should -Be '409 microsoft_account'
        Get-Code { $accounts.ResetPassword('nobody', 'pw') } | Should -Be '404 no_such_user'
        Get-Code { $accounts.ResetPassword('With Space', 'pw') } | Should -Be '400 bad_request'
        $store.Calls.Count | Should -Be 0
    }
    It 'knows what each address changes' {
        $route = { param($path) $r = [SimpleAdmin.AccountChange]::Route($path); if ($r) { "$($r[0]) $($r[1])" } else { 'none' } }
        & $route '/api/users' | Should -BeExactly ' create'
        foreach ($a in 'groups', 'password', 'lock', 'delete') { & $route "/api/users/Al.ice_1-x/$a" | Should -BeExactly "Al.ice_1-x $a" }
        foreach ($p in '/api/users/', '/api/users/alice', '/api/users/.a/lock', '/api/users/a b/lock', '/api/users/alice/other', "/api/users/alice/lock`n", ('/api/users/' + 'a' * 21 + '/lock')) {
            & $route $p | Should -Be 'none' -Because $p
        }
    }
    It 'reads a change from the request strictly, and never says the password' {
        $said = { param($action, $name, $body) [SimpleAdmin.AccountChange]::Apply($accounts, $name, $action, (ConvertTo-Fields $body)) }
        (& $said 'create' $null @{ name = 'dave'; password = 'hemligt' }).Said | Should -BeExactly 'User dave created'
        (& $said 'password' 'alice' @{ password = 'hemligt' }).Said | Should -BeExactly 'User alice password reset'
        (& $said 'groups' 'alice' @{ add = @('team', 'Remote') }).Said | Should -BeExactly 'User alice groups changed'
        (& $said 'lock' 'alice' @{ locked = $true }).Said | Should -BeExactly 'User alice locked'
        $store.Calls -join ' ' | Should -Not -Match '\bend\b' -Because 'end_sessions is off unless asked for'
        (& $said 'lock' 'alice' @{ locked = $false }).Said | Should -BeExactly 'User alice unlocked'
        (& $said 'delete' 'alice' @{}).Said | Should -BeExactly 'User alice deleted'
        $store.Calls -join ' ' | Should -Not -Match 'profile' -Because 'the home folder stays unless asked for'
        foreach ($bad in @('lock', @{}), @('lock', @{ locked = 'true' }), @('lock', @{ locked = $true; end_sessions = 1 }), @('delete', @{ keep_home = 'no' }), @('groups', @{ add = 'team' }),
            @('groups', @{ add = @(1, 2) }), @('password', @{ password = 5 }), @('password', @{})) {
            Get-Code { & $said $bad[0] 'me' $bad[1] } | Should -Be '400 bad_request' -Because "$($bad[0]) $($bad[1] | ConvertTo-Json -Compress)"
        }
        foreach ($bad in @{}, @{ name = 1; password = 'x' }, @{ name = 'erin' }, @{ name = 'erin'; password = 'x'; full_name = 1 }) { Get-Code { & $said 'create' $null $bad } | Should -Be '400 bad_request' }
    }
}

Describe 'Whose session, and what is left to end' {
    BeforeAll {
        $script:running = [Collections.Generic.List[SimpleAdmin.RunningProgram]]::new()
        foreach ($p in @(1, 10, 'winlogon.exe', 'S-SYS'), @(1, 11, 'Explorer.EXE', 'S-BOB'), @(1, 12, 'tool.exe', 'S-ALICE'), @(0, 13, 'ssh.exe', 'S-ALICE'), @(2, 14, 'app.exe', 'S-ALICE'), @(2, 15, 'hidden.exe', $null)) {
            $r = [SimpleAdmin.RunningProgram]::new(); $r.Session = $p[0]; $r.Pid = $p[1]; $r.Name = $p[2]; $r.Sid = $p[3]; $running.Add($r)
        }
    }
    It 'ends their programs everywhere but in the sessions being signed out' {
        $left = { param([int[]]$out) ([SimpleAdmin.WindowsAccounts]::Left($running, 'S-ALICE', [Collections.Generic.List[int]]$out) | ForEach-Object { $_.Pid }) -join ' ' }
        & $left @(2) | Should -Be '12 13' -Because 'one runs in someone else''s session'
        & $left @() | Should -Be '12 13 14'
    }
    It 'ends programs started while the last ones were ended, round after round, and says when some are left' {
        # A made-up computer: ending one of alice's programs may start another, as a program that
        # keeps starting a copy of itself would.
        $script:world = [Collections.Generic.List[SimpleAdmin.RunningProgram]]::new()
        $script:spawns = 0; $script:ended = [Collections.ArrayList]::new(); $script:answer = 0
        function Add-Program([int]$Id, [int]$Session) {
            $r = [SimpleAdmin.RunningProgram]::new(); $r.Session = $Session; $r.Pid = $Id; $r.Name = 'x.exe'; $r.Sid = 'S-ALICE'; $script:world.Add($r)
        }
        $theirs = [Func[Collections.Generic.List[SimpleAdmin.RunningProgram]]] { , [Collections.Generic.List[SimpleAdmin.RunningProgram]]::new($script:world) }
        $end = [Func[SimpleAdmin.RunningProgram, int]] {
            param($p)
            [void]$script:ended.Add($p.Pid)
            if ($script:answer -ne 0) { return $script:answer }
            [void]$script:world.Remove($p)
            if ($script:spawns -gt 0) { $script:spawns--; Add-Program ($p.Pid + 100) $p.Session }
            return 0
        }
        $none = [Collections.Generic.List[int]]::new()
        $failed = 0

        Add-Program 1 0; $script:spawns = 3
        [SimpleAdmin.WindowsAccounts]::EndAll($theirs, $none, $end, 20, 0, 0, [ref]$failed) | Should -Be 0
        $script:ended -join ' ' | Should -Be '1 101 201 301' -Because 'each child started after the last look is ended too'
        "$($script:world.Count) $failed" | Should -Be '0 0'

        $script:world.Clear(); $script:ended.Clear(); Add-Program 1 0; $script:spawns = 1000
        [SimpleAdmin.WindowsAccounts]::EndAll($theirs, $none, $end, 5, 0, 0, [ref]$failed) | Should -Be 1 -Because 'it stops after the rounds and says one is left'
        $script:ended.Count | Should -Be 5

        $script:world.Clear(); $script:ended.Clear(); $script:spawns = 0; Add-Program 7 2
        $out = [Collections.Generic.List[int]]::new(); $out.Add(2)
        [SimpleAdmin.WindowsAccounts]::EndAll($theirs, $out, $end, 3, 3, 0, [ref]$failed) | Should -Be 1 -Because 'a session being signed out is left to the sign-out at first'
        $script:ended.Count | Should -Be 0
        [SimpleAdmin.WindowsAccounts]::EndAll($theirs, $out, $end, 3, 1, 0, [ref]$failed) | Should -Be 0 -Because 'after that it is ended too'
        $script:ended -join ' ' | Should -Be '7'

        $script:ended.Clear(); Add-Program 9 0; $script:answer = 5
        [SimpleAdmin.WindowsAccounts]::EndAll($theirs, $none, $end, 2, 0, 0, [ref]$failed) | Should -Be 1
        $failed | Should -Be 5 -Because 'Windows'' reason is kept for the warning'
    }
    It 'knows whose desktop it is after the account got another name' {
        [SimpleAdmin.WindowsAccounts]::DesktopOwner($running, 1) | Should -Be 'S-BOB'
        [SimpleAdmin.WindowsAccounts]::DesktopOwner($running, 2) | Should -BeNullOrEmpty
    }
    It 'finds its own desktop on this computer' {
        $me = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
        $mine = [SimpleAdmin.WindowsAccounts]::Running() | Where-Object { $_.Pid -eq $PID }
        "$($mine.Sid) $($mine.Name -replace '\.exe$', '')" | Should -Be "$me $((Get-Process -Id $PID).ProcessName)"
    }
}

Describe 'This computer''s accounts, read only' {
    It 'finds the accounts and groups Windows has' {
        $store = [SimpleAdmin.WindowsAccounts]::new()
        $users = $store.Users(); $groups = $store.Groups()
        $want = Get-CimInstance Win32_UserAccount -Filter 'LocalAccount=TRUE' | Sort-Object Name
        ($users | Sort-Object Name | ForEach-Object { "$($_.Name)|$($_.Sid)|$($_.Disabled)" }) -join "`n" | Should -BeExactly (($want | ForEach-Object { "$($_.Name)|$($_.SID)|$($_.Disabled)" }) -join "`n")
        @($groups | Where-Object { $_.Sid -eq 'S-1-5-32-544' }).Count | Should -Be 1
        ($groups | Sort-Object Name | ForEach-Object { "$($_.Name)|$($_.Sid)" }) -join "`n" | Should -BeExactly (
            (Get-CimInstance Win32_Group -Filter 'LocalAccount=TRUE' | Sort-Object Name | ForEach-Object { "$($_.Name)|$($_.SID)" }) -join "`n")
        $me = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
        [SimpleAdmin.WindowsAccounts]::InUse() | Should -Contain $me
    }
}
