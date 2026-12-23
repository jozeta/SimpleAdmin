# Unit tests for the terminal (src/cs/31-terminal.cs): the pseudo-console, control messages and the
# saved commands.
BeforeAll {
    . (Join-Path $PSScriptRoot 'Common.ps1')
    $cmd = "$env:SystemRoot\System32\cmd.exe"
    function Read-Until($Session, [string]$Marker, [int]$Seconds = 15) {
        $text = ''; $until = [DateTime]::UtcNow.AddSeconds($Seconds)
        while ($text -notlike "*$Marker*" -and [DateTime]::UtcNow -lt $until) {
            [void]$Session.OutputReady.WaitOne(200)
            $data = $Session.Read()
            if ($null -eq $data) { break }
            $text += [Text.Encoding]::UTF8.GetString($data)
        }
        $text
    }
    function Send($Session, [string]$Text) { [void]$Session.Write([Text.Encoding]::UTF8.GetBytes($Text)) }
    function Get-Code([scriptblock]$Do) {
        try { & $Do | Out-Null; 'nothing' } catch { $e = $_.Exception; while ($e.InnerException) { $e = $e.InnerException }; "$($e.Status) $($e.Code)" }
    }
}

Describe 'A shell in a pseudo-console' {
    It 'takes input, gives output with every letter, and its exit code' {
        $s = [SimpleAdmin.PtySession]::new($cmd, 80, 24, $env:USERPROFILE)
        try {
            Send $s "echo A%NUMBER_OF_PROCESSORS%B $([char]0xE5)`r"
            Read-Until $s "A$env:NUMBER_OF_PROCESSORS`B $([char]0xE5)" | Should -BeLike "*A$env:NUMBER_OF_PROCESSORS`B $([char]0xE5)*"
            $s.ExitCode | Should -BeNullOrEmpty
            Send $s "exit 7`r"
            while ($null -ne $s.Read()) { [void]$s.OutputReady.WaitOne(200) }
            $s.ExitCode | Should -Be 7
        } finally { $s.Close(2000) }
    }
    It 'has a fresh environment, not SimpleAdmin''s own' {
        $env:SA_SECRET_TEST = 'x'
        $s = [SimpleAdmin.PtySession]::new($cmd, 80, 24, $env:USERPROFILE)
        try {
            Send $s "echo [%SA_SECRET_TEST%] %USERNAME%.`r"
            Read-Until $s "$env:USERNAME." | Should -BeLike "*[[]%SA_SECRET_TEST%] $env:USERNAME.*"
        } finally { $s.Close(2000); $env:SA_SECRET_TEST = $null }
    }
    It 'ends the shell and what runs in it when closed, also while output is waiting' {
        $s = [SimpleAdmin.PtySession]::new($cmd, 80, 24, $env:USERPROFILE)
        Send $s "ping -t -w 7412365 127.0.0.1`r"
        [void](Read-Until $s 'TTL')
        $shell = Get-Process -Id $s.Id
        $watch = [Diagnostics.Stopwatch]::StartNew()
        $s.Close(2000)
        $watch.Elapsed.TotalSeconds | Should -BeLessThan 5
        $shell.WaitForExit(1000) | Should -BeTrue
        Start-Sleep -Milliseconds 300
        Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%7412365%' AND Name='PING.EXE'" | Should -BeNullOrEmpty
    }
    It 'refuses more input than it can hold' {
        $s = [SimpleAdmin.PtySession]::new($cmd, 80, 24, $env:USERPROFILE)
        try { $s.Write((New-Object byte[] (2MB))) | Should -BeFalse } finally { $s.Close(2000) }
    }
}

Describe 'The terminal''s messages' {
    It 'reads the size <q>' -ForEach @(
        @{ q = $null; out = 80 }, @{ q = '1000'; out = 1000 }, @{ q = '0'; out = '400 bad_request' }, @{ q = '1001'; out = '400 bad_request' }
        @{ q = 'x'; out = '400 bad_request' }, @{ q = ''; out = '400 bad_request' }, @{ q = '-5'; out = '400 bad_request' }
    ) {
        $got = Get-Code { $script:size = [SimpleAdmin.TerminalRules]::Size([NullString]::Value, 80); if ($null -ne $q) { $script:size = [SimpleAdmin.TerminalRules]::Size($q, 80) } }
        if ($got -eq 'nothing') { $size | Should -Be $out } else { $got | Should -BeExactly $out }
    }
    It 'knows the terminal''s own answers from typing' {
        $e = [string][char]27
        foreach ($t in "$e[12;40R", "$e[?1;2c", "$e[I$e[O", "$e]11;rgb:0d0d/1111/1717$e\", "$e[?2004;1`$y") { [SimpleAdmin.TerminalRules]::IsReport([Text.Encoding]::ASCII.GetBytes($t)) | Should -BeTrue -Because $t }
        foreach ($t in 'x', "$e[A", "$e[12;40Rx", '', "$e]11;a`rb$e\") { [SimpleAdmin.TerminalRules]::IsReport([Text.Encoding]::ASCII.GetBytes($t)) | Should -BeFalse -Because $t }
    }
    It 'finds the shell to run' {
        [SimpleAdmin.TerminalRules]::Shell('') | Should -Be "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
        [SimpleAdmin.TerminalRules]::Shell('cmd.exe') | Should -Be $cmd
        [SimpleAdmin.TerminalRules]::Shell('%SystemRoot%\System32\cmd.exe') | Should -Be $cmd
        Get-Code { [SimpleAdmin.TerminalRules]::Shell('C:\nope\sh.exe') } | Should -BeExactly '500 no_shell'
    }
}

Describe 'Saved commands' {
    BeforeEach { $dir = Join-Path $TestDrive ([Guid]::NewGuid().ToString('N')); $store = [SimpleAdmin.CommandStore]::new($dir); $file = Join-Path $dir 'terminal-commands.json' }
    BeforeAll { function ConvertTo-List([string]$Json) { , [SimpleAdmin.Json]::Parse($Json) } }
    It 'reads as empty until the first save, and when the file is damaged' {
        $store.Read()['version'] | Should -Be 0
        [void](New-Item -ItemType Directory $dir)
        foreach ($text in '{', '[]', '{"version":-1,"commands":[]}', '{"version":1.5,"commands":[]}', '{"version":3,"commands":[{"name":"x"}]}') {
            [IO.File]::WriteAllText($file, $text)
            $store.Read()['version'] | Should -Be 0 -Because $text
        }
        [void]$store.Replace(0, (ConvertTo-List '[{"name":"a","command":"dir"}]'))
        $store.Read()['version'] | Should -Be 1
        @(Get-ChildItem $dir).Count | Should -Be 1
    }
    It 'never reads through a link' {
        $other = Join-Path $TestDrive 'other'; [void](New-Item -ItemType Directory $other)
        [void](New-Item -ItemType Directory $dir)
        [void](New-Item -ItemType Junction -Path $file -Target $other)
        $store.Read()['version'] | Should -Be 0
        [IO.Directory]::Delete($file)
    }
    It 'ignores a file with a second name, and replaces only its own name' {
        [void]$store.Replace(0, (ConvertTo-List '[{"name":"a","command":"dir"}]'))
        $store.Read()['version'] | Should -Be 1
        $other = Join-Path $TestDrive ([Guid]::NewGuid().ToString('N'))
        [void](New-Item -ItemType HardLink -Path $other -Value $file)
        $store.Read()['version'] | Should -Be 0
        [void]$store.Replace(0, (ConvertTo-List '[{"name":"b","command":"dir"}]'))
        $store.Read()['commands'][0]['name'] | Should -Be 'b'
        [IO.File]::ReadAllText($other) | Should -Match '"name": *"a"'
    }
    It 'ignores a file another account owns' {
        [void](New-Item -ItemType Directory $dir)
        [IO.File]::WriteAllText($file, '{"version":4,"commands":[{"name":"a","command":"dir"}]}')
        $store.Read()['version'] | Should -Be 4
        icacls $file /setowner '*S-1-5-32-545' 2>&1 | Out-Null  # the Users group
        if ($LASTEXITCODE -ne 0) { Set-ItResult -Skipped -Because 'giving a file to another account needs administrator rights'; return }
        $store.Read()['version'] | Should -Be 0
    }
    It 'reads a file a run as administrator left, owned by <who>, in a folder only this account and administrators can change' -ForEach @(
        @{ who = 'Administrators'; sid = '*S-1-5-32-544' }, @{ who = 'SYSTEM'; sid = '*S-1-5-18' }
    ) {
        [SimpleAdmin.StateFolder]::Prepare($dir)
        [IO.File]::WriteAllText($file, '{"version":4,"commands":[{"name":"a","command":"dir"}]}')
        icacls $file /setowner $sid 2>&1 | Out-Null
        if ($LASTEXITCODE -ne 0) { Set-ItResult -Skipped -Because 'giving a file to another account needs administrator rights'; return }
        (Get-Acl -LiteralPath $file).GetOwner([Security.Principal.SecurityIdentifier]).Value | Should -Be $sid.TrimStart('*')
        $store.Read()['version'] | Should -Be 4
        [void]$store.Replace(4, (ConvertTo-List '[{"name":"b","command":"dir"}]'))
        (Get-Acl -LiteralPath $file).GetOwner([Security.Principal.SecurityIdentifier]).Value | Should -Be ([Security.Principal.WindowsIdentity]::GetCurrent().User.Value)
        $store.Read()['version'] | Should -Be 5
    }
    It 'ignores a file owned by SYSTEM in a folder other accounts can change' {
        [void](New-Item -ItemType Directory $dir)
        icacls $dir /grant '*S-1-5-32-545:(OI)(CI)M' 2>&1 | Out-Null
        [IO.File]::WriteAllText($file, '{"version":4,"commands":[{"name":"a","command":"dir"}]}')
        $store.Read()['version'] | Should -Be 4
        icacls $file /setowner '*S-1-5-18' 2>&1 | Out-Null
        if ($LASTEXITCODE -ne 0) { Set-ItResult -Skipped -Because 'giving a file to another account needs administrator rights'; return }
        $store.Read()['version'] | Should -Be 0
    }
    It 'takes names and commands up to their limits, counted in characters' {
        $smile = [char]::ConvertFromUtf32(0x1F600)
        [void]$store.Replace(0, (ConvertTo-List ('[{"name":"' + $smile * 60 + '","command":"' + 'a' * 2000 + '"}]')))
        foreach ($bad in ('[{"name":"' + $smile * 61 + '","command":"a"}]'), ('[{"name":"a","command":"' + 'a' * 2001 + '"}]'), '[{"name":" ","command":"a"}]',
            '[{"name":"a","command":"a\u0085"}]', '[{"name":"a","command":"a","x":1}]', '{}') {
            Get-Code { $store.Replace(1, (ConvertTo-List $bad)) } | Should -BeExactly '400 bad_request' -Because $bad
        }
        $store.Read()['version'] | Should -Be 1
    }
}
