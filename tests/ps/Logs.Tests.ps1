# Unit tests for Logs on Windows (src/cs/36-logs.cs and 37-eventlog.cs). They only read the Event
# Log; the one new event they wait for is the one Windows PowerShell writes itself when it starts.
BeforeAll {
    . (Join-Path $PSScriptRoot 'Common.ps1')
    function New-Query([hashtable]$Set = @{}, [double]$Now = 1000000) {
        $raw = [Collections.Generic.Dictionary[string, string]]::new()
        foreach ($key in $Set.Keys) { $raw[$key] = [string]$Set[$key] }
        [SimpleAdmin.LogQuery]::Parse($raw, $Now)
    }
    function Get-Refusal([scriptblock]$Call) {
        try { & $Call | Out-Null; 'none' } catch {
            $e = $_.Exception
            while ($e.InnerException) { $e = $e.InnerException }
            if ($e.Code -is [string]) { "$($e.Status) $($e.Code)" } else { "$($e.GetType().Name): $($e.Message)" }
        }
    }
    function New-Entry([double]$Time, [string]$Message, [string]$Level = 'error', [string]$Source = 'app', $ProcessId = 7) {
        [SimpleAdmin.LogEntry]::new("t:$Time", $Time, $Level, $Source, 'System', $ProcessId, 'NT AUTHORITY\SYSTEM', 'S-1-5-18', $Message)
    }
    function Get-Page($Entries, [hashtable]$Set = @{}, [double]$Now = 1000000) { [SimpleAdmin.LogPages]::Page([SimpleAdmin.LogEntry[]]@($Entries), (New-Query $Set $Now), $null) }
    $all = 'critical,error,warning,info,debug'
}

Describe 'A search''s query' {
    It 'has the defaults: the last 15 minutes, critical to warning, 500 entries' {
        $q = New-Query
        "$($q.Source) $($q.Since) $($q.Until) $($q.Limit) $(($q.Levels | Sort-Object) -join ',')" | Should -Be 'system 999100 1000000 500 critical,error,warning'
        (New-Query @{ last = 60 }).Since | Should -Be 999940
    }
    It 'refuses a malformed value' {
        $bad = @{ source = 'x' }, @{ levels = 'loud' }, @{ levels = '' }, @{ mode = 'x' }, @{ case = '2' }, @{ since = 10; until = 5 }, @{ last = 0 },
            @{ last = 5; since = 1 }, @{ limit = 0 }, @{ limit = 2001 }, @{ pid = 'x' }, @{ pid = 0 }, @{ skip = -1 }, @{ since = 'NaN' }, @{ q = "a`nb" },
            @{ q = 'x' * 301 }, @{ exclude = (1..11 -join "`n") }, @{ source = 'file' }, @{ source = 'file'; file = '../x' }, @{ source = 'file'; file = '/x' },
            @{ mode = 'regex'; q = '(' }
        foreach ($set in $bad) { Get-Refusal { New-Query $set } | Should -Be '400 bad_request' -Because ($set.Keys + $set.Values -join ' ') }
    }
    It 'refuses a repeat inside a repeat, and only that' {
        foreach ($text in '(a+)+', '(\w+\s?)+', '((a*)b)*', '(?:x{2,})+', '(a|b+){3,}', '([+]a+)*') { Get-Refusal { New-Query @{ mode = 'regex'; q = $text } } | Should -Be '400 bad_request' -Because $text }
        foreach ($text in '(ab)+', 'a+b+', '(a?b)+', '\(a+\)+', '([a+]b)+', '(a+)?', '(a+){2}', '^(4624|4625):') { Get-Refusal { New-Query @{ mode = 'regex'; q = $text } } | Should -Be 'none' -Because $text }
    }
}

Describe 'Matching' {
    It 'finds text in the message or the source, in any case unless asked' {
        $e = (New-Entry 999999 'The disk is FULL' 'error' 'Ntfs')
        @((Get-Page $e @{ q = 'full' })['entries']).Count | Should -Be 1
        @((Get-Page $e @{ q = 'full'; case = 1 })['entries']).Count | Should -Be 0
        @((Get-Page $e @{ q = 'NTFS' })['entries']).Count | Should -Be 1
        @((Get-Page $e @{ q = 'dis'; mode = 'word' })['entries']).Count | Should -Be 0
        @((Get-Page $e @{ q = 'disk'; mode = 'word' })['entries']).Count | Should -Be 1
        @((Get-Page $e @{ q = '^the .* full$'; mode = 'regex' })['entries']).Count | Should -Be 1
        @((Get-Page $e @{ exclude = "x`nDISK" })['entries']).Count | Should -Be 0
    }
    It 'narrows by level, source or log, process and account' {
        $e = (New-Entry 999999 'x')
        foreach ($pair in @(@{ levels = 'info' }, 0), @(@{ unit = 'APP' }, 1), @(@{ unit = 'system' }, 1), @(@{ unit = 'ap' }, 0), @(@{ pid = 7 }, 1), @(@{ pid = 8 }, 0),
            @(@{ user = 'system' }, 1), @(@{ user = 'NT AUTHORITY\SYSTEM' }, 1), @(@{ user = 'S-1-5-18' }, 1), @(@{ user = 'sys' }, 0)) {
            @((Get-Page $e $pair[0])['entries']).Count | Should -Be $pair[1] -Because (@($pair[0].Keys) + @($pair[0].Values) -join ' ')
        }
    }
    It 'stops a regular expression that takes too long' {
        $e = (New-Entry 999999 ('a' * 4000 + '!'))
        $watch = [Diagnostics.Stopwatch]::StartNew()
        Get-Refusal { Get-Page $e @{ mode = 'regex'; q = '(a|a)*a*a*a*[^a-z!]' } } | Should -Be '400 bad_request'
        $watch.Elapsed.TotalSeconds | Should -BeLessThan 5
    }
}

Describe 'Pages and counts' {
    It 'goes on where the last page ended, also within one moment' {
        $entries = foreach ($t in 999990, 999980, 999980, 999980, 999970) { New-Entry $t "at $t" }
        $first = Get-Page $entries @{ limit = 2 }
        "$($first['more']) $($first['next']['until']) $($first['next']['skip'])" | Should -Be 'True 999980 1'
        $second = Get-Page ($entries | Select-Object -Skip 1) @{ limit = 2; until = 999980; skip = 1 }
        "$(@($second['entries']).Count) $($second['next']['until']) $($second['next']['skip'])" | Should -Be '2 999980 3'
        $third = Get-Page ($entries | Select-Object -Skip 1) @{ limit = 2; until = 999980; skip = 3 }
        "$(@($third['entries']).Count) $($third['more']) $($third['next'])" | Should -Be '1 False '
    }
    It 'says how far it got when the time is up' {
        $script:left = 2
        $page = [SimpleAdmin.LogPages]::Page([SimpleAdmin.LogEntry[]]@((New-Entry 999990 'a'), (New-Entry 999980 'b'), (New-Entry 999970 'c')), (New-Query), [Func[bool]] { $script:left-- -le 0 })
        "$(@($page['entries']).Count) $($page['partial']) $($page['partial_reason']) $($page['reached']) $($page['next']['until']) $($page['next']['skip'])" | Should -Be '2 True time 999970 999970 0'
    }
    It 'counts by time, level and source' {
        $entries = @((New-Entry 999999 'a'), (New-Entry 999960 'b' 'warning' 'x'), (New-Entry 999000 'c' 'error' 'x'))
        $sum = [SimpleAdmin.LogPages]::Summary([SimpleAdmin.LogEntry[]]$entries, (New-Query @{ last = 1200 }), $null, $null)
        "$($sum['bucket_s']) $($sum['total']) $($sum['levels']['error']) $($sum['sources'][0]['name']) $($sum['sources'][0]['n'])" | Should -Be '60 3 2 x 2'
        ($sum['buckets'] | ForEach-Object { $_['counts'].Values } | Measure-Object -Sum).Sum | Should -Be 3
        $sum['buckets'].Count | Should -BeLessOrEqual 61
        [SimpleAdmin.LogPages]::Bucket(400 * 86400) | Should -Be (7 * 86400)
        [SimpleAdmin.LogPages]::Bucket(4000 * 86400) | Should -Be (67 * 86400)
    }
    It 'holds far-off times to 1970 and a day from now, so any range gives at most 61 buckets' {
        $q = New-Query @{ since = 0; until = '1.1068e21' }
        "$($q.Since) $($q.Until)" | Should -Be '0 1086400'
        $q = New-Query @{ since = '-1e300'; until = '1e300' }
        "$($q.Since) $($q.Until)" | Should -Be '0 1086400'
        $sum = [SimpleAdmin.LogPages]::Summary([SimpleAdmin.LogEntry[]]@((New-Entry 999999 'a')), (New-Query @{ since = 0; until = '1.1068e21' }), $null, $null)
        $sum['buckets'].Count | Should -BeLessOrEqual 61
        $sum['total'] | Should -Be 1
        # a size never wraps round, however long the span
        foreach ($span in 1.1068e21, 1e300) { [SimpleAdmin.LogPages]::Bucket($span) | Should -BeGreaterOrEqual (7 * 86400) -Because $span }
    }
    It 'stops a count when a newer one asks' {
        $stop = [Threading.ManualResetEvent]::new($true)
        $sum = [SimpleAdmin.LogPages]::Summary([SimpleAdmin.LogEntry[]]@((New-Entry 999999 'a')), (New-Query), $null, $stop)
        "$($sum['partial']) $($sum['partial_reason'])" | Should -Be 'True stopped'
    }
}

Describe 'SimpleAdmin''s own record' {
    It 'keeps what strangers cause apart, so it never pushes the rest out' {
        $record = [SimpleAdmin.ActivityRecord]::new(3, 2)
        $record.Add('Logged in (from 1.2.3.4)')
        foreach ($i in 1..9) { $record.Add("Login failed: wrong password (from 1.2.3.$i)") }
        $page = $record.Search((New-Query @{ source = 'simpleadmin'; levels = $all; last = 60 } ([SimpleAdmin.LogPages]::Now())))
        (@($page['entries']) | ForEach-Object { $_['message'] }) -join '|' | Should -Be 'Login failed: wrong password (from 1.2.3.9)|Login failed: wrong password (from 1.2.3.8)|Logged in (from 1.2.3.4)'
        $page['kind'] | Should -Be 'simpleadmin'
    }
    It 'gives each line a level' {
        $lines = [ordered]@{ 'Error: x' = 'error'; 'Warning: x' = 'warning'; 'Refused connection from 1' = 'warning'; 'Login failed: wrong password (from 1)' = 'warning'
            'Service X couldn''t be started: y (from 1)' = 'error'; 'Saved a failed.txt' = 'error'; 'Logged in (from 1)' = 'info' }
        foreach ($line in $lines.Keys) { [SimpleAdmin.ActivityRecord]::LevelOf($line) | Should -Be $lines[$line] -Because $line }
    }
}

Describe 'The Event Log' {
    BeforeAll {
        $logs = [SimpleAdmin.EventLogs]::new()
        function Search([hashtable]$Set) { $logs.Search((New-Query $Set ([SimpleAdmin.LogPages]::Now()))) }
    }
    It 'reads the system logs together, newest first, with the event''s number first' {
        $page = Search @{ last = 30 * 86400; levels = $all; limit = 300 }
        $page['kind'] | Should -Be 'eventlog'
        $entries = @($page['entries'])
        $entries.Count | Should -Be 300
        $times = @($entries | ForEach-Object { $_['time'] })
        ($times -join ' ') | Should -Be (($times | Sort-Object -Descending) -join ' ')
        foreach ($e in $entries) { $e['message'] | Should -Match "^$($e['fields']['EventID']): " }
        @($entries | ForEach-Object { $_['unit'] } | Select-Object -Unique) | Should -Not -BeNullOrEmpty
        # the same as Windows says
        $own = Get-WinEvent -LogName $entries[0]['unit'] -FilterXPath "*[System[EventRecordID=$($entries[0]['fields']['Record'])]]"
        $own.ProviderName | Should -Be $entries[0]['source']
        [Math]::Abs(([DateTimeOffset]$own.TimeCreated).ToUnixTimeMilliseconds() / 1000 - $entries[0]['time']) | Should -BeLessThan 0.01
    }
    It 'gives every page once' {
        # A range that ended a while ago: an event written between the searches can't change them.
        $inv = [Globalization.CultureInfo]::InvariantCulture
        $until = [Math]::Floor([SimpleAdmin.LogPages]::Now()) - 60
        $since = ($until - 30 * 86400).ToString('R', $inv)
        $until = $until.ToString('R', $inv)
        $first = Search @{ since = $since; until = $until; levels = $all; limit = 50 }
        $both = Search @{ since = $since; until = $until; levels = $all; limit = 100 }
        $second = Search @{ since = $since; until = $first['next']['until'].ToString('R', $inv); skip = $first['next']['skip']; levels = $all; limit = 50 }
        (@($first['entries']) + @($second['entries']) | ForEach-Object { $_['id'] }) -join ' ' | Should -Be ((@($both['entries']) | ForEach-Object { $_['id'] }) -join ' ')
    }
    It 'asks for only the levels wanted' {
        foreach ($level in 'error', 'info') {
            foreach ($e in (Search @{ last = 30 * 86400; levels = $level; limit = 50 })['entries']) { $e['level'] | Should -Be $level }
        }
    }
    It 'says when the Security log needs an administrator' {
        $page = Search @{ last = 60 }
        if ([SimpleAdmin.Rights]::Elevated()) { $page['notes'].Count | Should -Be 0 } else { $page['notes'][0] | Should -Match 'administrator' }
    }
    It 'lists the other logs, and searches one' {
        $list = $logs.Files()
        $names = @($list['files'] | ForEach-Object { $_['path'] })
        $names | Should -Contain 'Windows PowerShell'
        $page = Search @{ source = 'file'; file = 'Windows PowerShell'; last = 300 * 86400; levels = $all; limit = 3 }
        "$($page['source']) $($page['kind']) $($page['file'])" | Should -Be 'file eventlog Windows PowerShell'
        Get-Refusal { Search @{ source = 'file'; file = 'no-such-log' } } | Should -Be '404 not_found'
        if (-not [SimpleAdmin.Rights]::Elevated()) { Get-Refusal { Search @{ source = 'file'; file = 'Security' } } | Should -Be '403 forbidden' }
    }
    It 'follows a log: new events come by themselves' {
        $follow = $logs.Follow((New-Query @{ source = 'file'; file = 'Windows PowerShell'; levels = $all }))
        try {
            @($follow.Take()['entries']).Count | Should -Be 0
            & "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -Command '1' | Out-Null
            $got = @(); $until = [DateTime]::UtcNow.AddSeconds(15)
            while (-not $got -and [DateTime]::UtcNow -lt $until) { Start-Sleep -Milliseconds 200; $got = @($follow.Take()['entries']) }
            $got[0]['source'] | Should -Be 'PowerShell'
            $follow.Failed | Should -BeNullOrEmpty
        } finally { $follow.Dispose() }
    }
    It 'follows only a few at once, and frees the place' {
        $query = New-Query @{ source = 'simpleadmin'; levels = $all }
        $open = @(1..4 | ForEach-Object { $logs.Follow($query) })
        try { Get-Refusal { $logs.Follow($query) } | Should -Be '503 busy' } finally { foreach ($f in $open) { $f.Dispose(); $f.Dispose() } }
        $again = $logs.Follow($query)
        $again.Dispose()
    }
    It 'counts what it left out when entries come faster than they are taken' {
        $query = New-Query @{ source = 'simpleadmin'; levels = $all }
        $follow = $logs.Follow($query)
        try {
            foreach ($i in 1..2300) { [SimpleAdmin.Log]::Record.Add("line $i") }
            $first = $follow.Take()
            "$(@($first['entries']).Count) $($first['dropped']) $($first['entries'][0]['message'])" | Should -Be '200 300 line 301'
            "$($follow.Take()['dropped'])" | Should -Be '0'
        } finally { $follow.Dispose() }
    }
}
