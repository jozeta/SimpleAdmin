# Unit tests for Files on Windows (src/cs/33-files.cs and 34-files-search.cs): everything happens in
# a temporary folder, beside one it must never reach.
BeforeAll {
    . (Join-Path $PSScriptRoot 'Common.ps1')
    $none = [Threading.CancellationToken]::None
    function Get-Refusal([scriptblock]$Call) {
        try { & $Call | Out-Null; 'none' } catch {
            $e = $_.Exception
            while ($e.InnerException) { $e = $e.InnerException }
            if ($e.Code -is [string]) { "$($e.Status) $($e.Code)" } else { "$($e.GetType().Name): $($e.Message)" }
        }
    }
    function New-Link([string]$Path, [string]$Target) { [void](New-Item -ItemType Junction -Path $Path -Target $Target) }
    function Get-Bytes([string]$Text) { , [Text.Encoding]::UTF8.GetBytes($Text) }
    function Send-File($Area, [string]$Folder, [string]$Name, [string]$Text, [bool]$Overwrite, [int]$Length = -1) {
        $stream = [IO.MemoryStream]::new([Text.Encoding]::UTF8.GetBytes($Text))
        if ($Length -lt 0) { $Length = $stream.Length }
        $Area.Upload($Folder, $Name, $Length, [SimpleAdmin.ReadBytes] { param($n) $b = New-Object byte[] $n; $got = $stream.Read($b, 0, $n); [Array]::Resize([ref]$b, $got); , $b }.GetNewClosure(), $Overwrite)
    }
    function Get-Names([string]$Path) { @([IO.Directory]::GetFileSystemEntries($Path) | ForEach-Object { [IO.Path]::GetFileName($_) } | Sort-Object) -join ',' }
}

Describe 'Files' {
    BeforeEach {
        $script:base = Join-Path ([IO.Path]::GetTempPath()) ('sa-files-' + [Guid]::NewGuid().ToString('N'))
        $script:root = Join-Path $base 'root'
        $script:outside = Join-Path $base 'outside'
        [void](New-Item -ItemType Directory -Path "$root\docs", $outside)
        [IO.File]::WriteAllText("$root\docs\a.txt", "hello`n")
        [IO.File]::WriteAllText("$outside\secret.txt", 'secret')
        $script:files = [SimpleAdmin.FileArea]::new($root)
    }
    AfterEach {
        # cmd's rd removes a junction itself, never what it points to
        cmd /c "attrib -r `"$base\*`" /s & rd /s /q `"$base`"" | Out-Null
    }

    Context 'Links' {
        It 'opens a folder link inside the root and gives its real path' {
            New-Link "$root\in" "$root\docs"
            $body = $files.Listing('in')
            $body['path'] | Should -Be 'docs'
            $body['entries'][0]['name'] | Should -Be 'a.txt'
            $entry = $files.Listing('')['entries'] | Where-Object { $_['name'] -eq 'in' }
            "$($entry['type']) $($entry['link']) $($entry['link_to'])" | Should -Be 'dir True docs'
        }
        It 'lists a link that points outside as a link, and opens nothing through it' {
            New-Link "$root\out" $outside
            $entry = $files.Listing('')['entries'] | Where-Object { $_['name'] -eq 'out' }
            "$($entry['type']) $($entry['link']) [$($entry['link_to'])]" | Should -Be 'link True []'
            Get-Refusal { $files.Listing('out') } | Should -Be '403 outside_root'
            Get-Refusal { $files.OpenDownload('out/secret.txt') } | Should -Be '403 outside_root'
            Get-Refusal { $files.MakeFolder('out', 'x') } | Should -Be '403 outside_root'
            Get-Refusal { $files.WriteText('out/secret.txt', 'x', $null) } | Should -Be '403 outside_root'
            Get-Refusal { $files.Delete('out/secret.txt') } | Should -Be '403 outside_root'
            Get-Names $outside | Should -Be 'secret.txt'
        }
        It 'refuses a change through a link inside the root' {
            New-Link "$root\in" "$root\docs"
            Get-Refusal { $files.Delete('in/a.txt') } | Should -Be '409 through_link'
            Get-Refusal { Send-File $files 'in' 'x.txt' 'x' $false } | Should -Be '409 through_link'
            Get-Names "$root\docs" | Should -Be 'a.txt'
        }
        It 'deletes and renames a link as itself, also inside a deleted folder' {
            New-Link "$root\out" $outside
            $files.Rename('out', 'out2')
            $files.Delete('out2')
            New-Link "$root\docs\out" $outside
            $files.Delete('docs')
            Get-Names $root | Should -Be ''
            Get-Names $outside | Should -Be 'secret.txt'
        }
        It 'gives up on links that go round in a circle' {
            New-Link "$root\a" "$root\docs"
            New-Link "$root\b" "$root\a"
            [IO.Directory]::Delete("$root\a")
            New-Link "$root\a" "$root\b"
            Get-Refusal { $files.Listing('a') } | Should -Match '^40[04] '
            ($files.Listing('')['entries'] | Where-Object { $_['name'] -eq 'a' })['type'] | Should -Be 'link'
        }
        It 'never contacts a server a link names' {
            [SimpleAdmin.FileArea]::LinkParts('\??\UNC\server\share\x', $false, 'C:\data', @('a')) | Should -BeNullOrEmpty
            [SimpleAdmin.FileArea]::LinkParts('\??\Volume{0}\x', $false, 'C:\data', @('a')) | Should -BeNullOrEmpty
            [SimpleAdmin.FileArea]::LinkParts('\??\D:\x', $false, 'C:\', @('a')) | Should -BeNullOrEmpty
            [SimpleAdmin.FileArea]::LinkParts('\??\C:\database', $false, 'C:\data', @('a')) | Should -BeNullOrEmpty
            [SimpleAdmin.FileArea]::LinkParts('\??\c:\DATA\x\y', $false, 'C:\data', @('a')) -join '/' | Should -Be 'x/y'
            [SimpleAdmin.FileArea]::LinkParts('..\b', $true, 'C:\data', @('a', 'c')) -join '/' | Should -Be 'a/b'
            [SimpleAdmin.FileArea]::LinkParts('..\..\..\b', $true, 'C:\data', @('a', 'c')) | Should -BeNullOrEmpty
            [SimpleAdmin.FileArea]::LinkParts('\data\x', $true, 'C:\data', @('a', 'c')) -join '/' | Should -Be 'x'
            # deeper than any real folder: never walked
            [SimpleAdmin.FileArea]::LinkParts(('a\' * 300), $true, 'C:\data', @()) | Should -BeNullOrEmpty
            @([SimpleAdmin.FileArea]::LinkParts(('a\' * 200), $true, 'C:\data', @())).Count | Should -Be 200
        }
        It 'does nothing once the root itself was swapped for a link' {
            [IO.Directory]::Move($root, "$base\moved")
            New-Link $root $outside
            $calls = @(
                { $files.Listing('') }, { $files.Info('secret.txt') }, { $files.ReadText('secret.txt') }, { $files.OpenDownload('secret.txt') },
                { $files.MakeFolder('', 'x') }, { $files.NewFile('', 'x.txt') }, { $files.WriteText('x.txt', 'x', $null) },
                { Send-File $files '' 'x.txt' 'x' $false }, { $files.Delete('secret.txt') }, { $files.Rename('secret.txt', 'y.txt') },
                { $files.Copy('secret.txt', '', 'z.txt', $null) }, { $files.Search('', 'secret', $true, $null) }
            )
            foreach ($call in $calls) { Get-Refusal $call | Should -Be '403 outside_root' -Because "$call" }
            Get-Names $outside | Should -Be 'secret.txt'
            # a link back to the very same folder is refused too: the root itself must not be a link
            [IO.Directory]::Delete($root)
            New-Link $root "$base\moved"
            Get-Refusal { $files.Listing('') } | Should -Be '403 outside_root'
            Get-Refusal { $files.NewFile('', 'x.txt') } | Should -Be '403 outside_root'
            # another folder by the same name is refused as well
            [IO.Directory]::Delete($root)
            [void](New-Item -ItemType Directory -Path $root)
            Get-Refusal { $files.NewFile('', 'x.txt') } | Should -Be '403 outside_root'
            Get-Names $root | Should -Be ''
            # put back as it was, it works again
            [IO.Directory]::Delete($root)
            [IO.Directory]::Move("$base\moved", $root)
            $files.Listing('')['entries'][0]['name'] | Should -Be 'docs'
        }
        It 'never takes a root that is a link, or goes through one' {
            New-Link "$base\rootlink" $root
            Get-Refusal { [SimpleAdmin.FileArea]::new("$base\rootlink").Listing('') } | Should -Be '403 outside_root'
            New-Link "$base\up" $base
            Get-Refusal { [SimpleAdmin.FileArea]::new("$base\up\root").NewFile('', 'x.txt') } | Should -Be '403 outside_root'
            Get-Names $root | Should -Be 'docs'
        }
        It 'never takes a junction to a folder inside a disk for a mounted disk' {
            $volume = (Get-CimInstance Win32_Volume -Filter "DriveLetter='$env:SystemDrive'").DeviceID
            $volume | Should -Match '^\\\\\?\\Volume\{'
            cmd /c mklink /J "$base\volfolder" "$($volume)Windows" | Out-Null
            Get-Refusal { [SimpleAdmin.FileArea]::new("$base\volfolder").Listing('') } | Should -Be '403 outside_root'
        }
        It 'takes a root with a reparse tag that does not lead elsewhere for a folder' {
            # tags as hex text: PowerShell 5.1 reads 0x80000000 and up as negative numbers
            function Get-Kind([uint32]$Attributes, [string]$Tag) { [SimpleAdmin.FileArea]::RootLinkKind($Attributes, [Convert]::ToUInt32($Tag, 16)) }
            # 0x400 is the reparse-point attribute: without it a tag means nothing
            Get-Kind 0x10 '0' | Should -Be 'folder'
            Get-Kind 0x10 'A000000C' | Should -Be 'folder'
            # OneDrive's cloud files, deduplication and other tags that don't lead to another place
            foreach ($tag in '9000001A', '9000101A', '9000F01A', '80000013', '8000001E', '80000017') {
                Get-Kind 0x410 $tag | Should -Be 'folder' -Because $tag
            }
            Get-Kind 0x410 'A0000003' | Should -Be 'mount'
            foreach ($tag in 'A000000C', 'A000001D', 'A0000027', '20000000') {
                Get-Kind 0x410 $tag | Should -Be 'link' -Because $tag
            }
        }
        It 'learns a root made after start, never through a link' {
            $later = [SimpleAdmin.FileArea]::new("$base\later")
            Get-Refusal { $later.Listing('') } | Should -Be '404 not_found'
            New-Link "$base\later" $outside
            Get-Refusal { $later.Listing('') } | Should -Be '403 outside_root'
            Get-Refusal { $later.NewFile('', 'x.txt') } | Should -Be '403 outside_root'
            Get-Names $outside | Should -Be 'secret.txt'
            [IO.Directory]::Delete("$base\later")
            [void](New-Item -ItemType Directory -Path "$base\later")
            $later.NewFile('', 'x.txt')
            Get-Names "$base\later" | Should -Be 'x.txt'
        }
        It 'works in a root that is a whole disk' {
            $disk = [SimpleAdmin.FileArea]::new("$env:SystemDrive\")
            @($disk.Listing('')['entries']).Count | Should -BeGreaterThan 0
            $disk.Info('Windows')['type'] | Should -Be 'dir'
        }
        It 'lists at most its limit, and says so' {
            foreach ($i in 1..5) { [IO.File]::WriteAllText("$root\docs\f$i.txt", 'x') }
            $files.Listing('docs')['truncated'] | Should -BeFalse
            $files.ListingLimit = 3
            $body = $files.Listing('docs')
            $body['truncated'] | Should -BeTrue
            @($body['entries']).Count | Should -Be 3
        }
        It 'shows links as links once the time for following them is spent' {
            New-Link "$root\in" "$root\docs"
            $files.ListingLinkBudget = 0
            $entry = $files.Listing('')['entries'] | Where-Object { $_['name'] -eq 'in' }
            "$($entry['type']) $($entry['link']) [$($entry['link_to'])]" | Should -Be 'link True []'
            $files.Listing('in')['path'] | Should -Be 'docs'  # opening it still follows it
        }
        It 'lists a folder full of long link chains in good time' {
            New-Link "$root\c0" "$root\docs"
            foreach ($i in 1..39) { New-Link "$root\c$i" "$root\c$($i - 1)" }
            [void](New-Item -ItemType Directory -Path "$root\many")
            foreach ($i in 1..200) { New-Link "$root\many\l$i" "$root\c39" }
            $watch = [Diagnostics.Stopwatch]::StartNew()
            $body = $files.Listing('many')
            $watch.Stop()
            @($body['entries']).Count | Should -Be 200
            $watch.Elapsed.TotalSeconds | Should -BeLessThan 30
        }
        It 'makes nothing in a folder swapped for a link after it was opened' {
            [void](New-Item -ItemType Directory -Path "$root\swap")
            $folder = $files.OpenFolder('swap')
            try {
                [IO.Directory]::Delete("$root\swap")
                New-Link "$root\swap" $outside
                Get-Refusal { [SimpleAdmin.NtFile]::MakeFolder($folder, 'x') } | Should -Not -Be 'none'
            } finally { $folder.Dispose() }
            Get-Names $outside | Should -Be 'secret.txt'
        }
        It 'makes nothing in an open folder turned into a link itself' {
            # the folder stays the same one (its handle stays open): only its reparse point is new
            [void](New-Item -ItemType Directory -Path "$root\turn")
            New-Link "$base\pattern" $outside
            $folder = $files.OpenFolder('turn')
            $pattern = [SimpleAdmin.FileArea]::new($base).OpenFolder('')
            try {
                $link = [SimpleAdmin.NtFile]::Open($pattern, 'pattern', 0x80, 0)
                $turned = [SimpleAdmin.NtFile]::Open($folder, '', 0x100, 0)
                [SimpleAdmin.NtFile]::SetLinkData($turned, [SimpleAdmin.NtFile]::LinkData($link))
                [IO.File]::GetAttributes("$root\turn") -band 'ReparsePoint' | Should -Be 'ReparsePoint'
                Get-Refusal { [SimpleAdmin.NtFile]::MakeFolder($folder, 'x') } | Should -Match 'C000050B|C0000280'
            } finally { foreach ($h in $link, $turned, $folder, $pattern) { if ($h) { $h.Dispose() } } }
            Get-Names $outside | Should -Be 'secret.txt'
        }
    }

    Context 'Names and paths' {
        It 'refuses a path that could mean something else' {
            foreach ($path in '/etc', '../outside', 'docs/../x', 'docs//a.txt', 'docs\a.txt', 'docs/a.txt:s', 'C:', "a`0") {
                Get-Refusal { $files.Info($path) } | Should -Be '400 bad_path' -Because $path
            }
        }
        It 'refuses a new name Windows can''t use' {
            foreach ($name in '', '.', '..', 'a/b', 'a\b', 'a:b', 'a*', 'a?', 'a"', 'a<', 'a>', 'a|', 'a.', 'a ', "a`tb", 'con', 'NUL.txt', 'LPT1', ('x' * 256)) {
                Get-Refusal { $files.NewFile('', $name) } | Should -Be '400 bad_name' -Because $name
            }
            foreach ($name in 'console', '.hidden', 'a b.txt', ('x' * 255)) { Get-Refusal { $files.NewFile('', $name) } | Should -Be 'none' -Because $name }
        }
        It 'opens a path longer than 260 characters' {
            $deep = ''
            foreach ($i in 1..4) { $files.MakeFolder($deep, 'd' * 100); $deep = ($deep + '/' + 'd' * 100).TrimStart('/') }
            $files.NewFile($deep, 'end.txt')
            $files.Listing($deep)['entries'][0]['name'] | Should -Be 'end.txt'
            $files.Delete('d' * 100)
        }
        It 'changes only the case of a name' {
            $files.Rename('docs/a.txt', 'A.txt')
            Get-Names "$root\docs" | Should -BeExactly 'A.txt'
        }
        It 'gives the root''s name, never its path' {
            $files.Listing('')['root_name'] | Should -Be 'root'
            [SimpleAdmin.FileArea]::new("$env:SystemDrive\").Listing('')['root_name'] | Should -Be $env:SystemDrive
            [SimpleAdmin.FileArea]::new($env:SystemDrive).Listing('')['root_name'] | Should -Be $env:SystemDrive
        }
        It 'says where a full path is below the root' {
            $files.PathOf("$root\docs\a.txt") | Should -Be 'docs/a.txt'
            $files.PathOf(("$root\docs\a.txt").ToUpper()) | Should -Be 'DOCS/A.TXT'
            $files.PathOf($root) | Should -BeNullOrEmpty
            $files.PathOf($root + 'er\x') | Should -BeNullOrEmpty
            [SimpleAdmin.FileArea]::new('C:\').PathOf('C:\Windows\explorer.exe') | Should -Be 'Windows/explorer.exe'
        }
    }

    Context 'Changes' {
        It 'keeps who may use a file, its attributes and when it was made, when replacing it' {
            $path = "$root\docs\a.txt"
            icacls $path /inheritance:r /grant "$env:USERNAME`:F" | Out-Null
            [IO.File]::SetCreationTimeUtc($path, [DateTime]'2020-01-02')
            [IO.File]::SetAttributes($path, 'Hidden')
            $rights = (Get-Acl -LiteralPath $path).Sddl
            $expect = $files.ReadText('docs/a.txt')
            $saved = $files.WriteText('docs/a.txt', 'new', @{ mtime_ns = $expect['mtime_ns']; size = [double]$expect['size'] })
            [IO.File]::ReadAllText($path) | Should -Be 'new'
            (Get-Acl -LiteralPath $path).Sddl | Should -Be $rights
            [IO.File]::GetAttributes($path) -band 'Hidden' | Should -Be 'Hidden'
            [IO.File]::GetCreationTimeUtc($path) | Should -Be ([DateTime]'2020-01-02')
            $saved['mtime_ns'] | Should -Be $files.ReadText('docs/a.txt')['mtime_ns']
            Send-File $files 'docs' 'a.txt' 'again' $true
            (Get-Acl -LiteralPath $path).Sddl | Should -Be $rights
            Get-Names "$root\docs" | Should -Be 'a.txt'  # nothing left behind
        }
        It 'refuses to save over another file put at the name with the same size and time' {
            $path = "$root\docs\a.txt"
            $read = $files.ReadText('docs/a.txt')
            $read['file_id'] | Should -Not -BeNullOrEmpty
            $expect = @{ mtime_ns = $read['mtime_ns']; size = [double]$read['size']; file_id = $read['file_id'] }
            $time = [IO.File]::GetLastWriteTimeUtc($path)
            [IO.File]::Move($path, "$root\docs\old.txt")
            [IO.File]::WriteAllText($path, "HELLO`n")
            [IO.File]::SetLastWriteTimeUtc($path, $time)
            $files.ReadText('docs/a.txt')['mtime_ns'] | Should -Be $read['mtime_ns']  # all but the file itself is the same
            Get-Refusal { $files.WriteText('docs/a.txt', 'mine', $expect) } | Should -Be '409 changed'
            [IO.File]::ReadAllText($path) | Should -Be "HELLO`n"
            $read = $files.ReadText('docs/a.txt')
            $saved = $files.WriteText('docs/a.txt', 'mine', @{ mtime_ns = $read['mtime_ns']; size = [double]$read['size']; file_id = $read['file_id'] })
            [IO.File]::ReadAllText($path) | Should -Be 'mine'
            $saved['file_id'] | Should -Be $files.ReadText('docs/a.txt')['file_id']
        }
        It 'keeps the mark that a file was downloaded when it is edited' {
            Set-Content -LiteralPath "$root\docs\a.txt" -Stream 'Zone.Identifier' -Value '[ZoneTransfer]'
            [void]$files.WriteText('docs/a.txt', 'new', $null)
            [IO.File]::ReadAllText("$root\docs\a.txt") | Should -Be 'new'
            Get-Content -LiteralPath "$root\docs\a.txt" -Stream 'Zone.Identifier' | Should -Be '[ZoneTransfer]'
        }
        It 'keeps an encrypted file encrypted, saved or copied' {
            try { [IO.File]::Encrypt("$root\docs\a.txt") } catch { Set-ItResult -Skipped -Because 'this Windows can''t encrypt files'; return }
            [void]$files.WriteText('docs/a.txt', 'new', $null)
            [void]$files.Copy('docs/a.txt', '', 'b.txt', $null)
            foreach ($path in "$root\docs\a.txt", "$root\b.txt") {
                [IO.File]::GetAttributes($path) -band 'Encrypted' | Should -Be 'Encrypted'
                [IO.File]::ReadAllText($path) | Should -Be 'new'
            }
        }
        It 'refuses to write what should be encrypted where it can''t be' {
            # this disk or Windows can't encrypt: the file must not be made in the clear
            $folder = $files.OpenFolder('')
            try {
                try { [SimpleAdmin.NtFile]::MakeFile($folder, 'e.txt', 3, $null, $true).Dispose(); $made = [IO.File]::GetAttributes("$root\e.txt") } catch { $made = 'refused' }
                if ($made -ne 'refused') { $made -band 'Encrypted' | Should -Be 'Encrypted' }
                else { Get-Names $root | Should -Be 'docs' }
            } finally { $folder.Dispose() }
        }
        It 'leaves nothing behind when the copy is stopped at the end' {
            Get-Refusal { $files.Copy('docs', '', 'copy', [Action] { throw [IO.IOException]::new('signed out') }) } | Should -Match 'signed out'
            Get-Names $root | Should -Be 'docs'
        }
        It 'refuses to replace a read-only file, and one that another program holds' {
            [IO.File]::SetAttributes("$root\docs\a.txt", 'ReadOnly')
            Get-Refusal { $files.WriteText('docs/a.txt', 'x', $null) } | Should -Be '403 permission_denied'
            Get-Refusal { Send-File $files 'docs' 'a.txt' 'x' $true } | Should -Be '403 permission_denied'
            [IO.File]::SetAttributes("$root\docs\a.txt", 'Normal')
            $held = [IO.File]::Open("$root\docs\a.txt", 'Open', 'Read', 'None')
            try {
                Get-Refusal { $files.WriteText('docs/a.txt', 'x', $null) } | Should -Be '409 in_use'
                Get-Refusal { $files.Delete('docs/a.txt') } | Should -Be '409 in_use'
                Get-Refusal { $files.ReadText('docs/a.txt') } | Should -Be '409 in_use'
            } finally { $held.Dispose() }
            [IO.File]::ReadAllText("$root\docs\a.txt") | Should -Be "hello`n"
            Get-Names "$root\docs" | Should -Be 'a.txt'
        }
        It 'deletes a read-only file and a folder with everything in it' {
            [void](New-Item -ItemType Directory -Path "$root\docs\x\y")
            [IO.File]::WriteAllText("$root\docs\x\y\r.txt", '1')
            [IO.File]::SetAttributes("$root\docs\x\y\r.txt", 'ReadOnly')
            $files.Delete('docs')
            Get-Names $root | Should -Be ''
        }
        It 'leaves nothing behind when an upload is cut short' {
            Get-Refusal { Send-File $files 'docs' 'x.bin' 'abc' $false 10 } | Should -Be '400 cut_short'
            Get-Names "$root\docs" | Should -Be 'a.txt'
            Get-Refusal { Send-File $files 'docs' 'a.txt' 'abc' $false } | Should -Be '409 exists'
            Get-Refusal { Send-File $files '' 'docs' 'abc' $true } | Should -Be '409 is_folder'
            Get-Refusal { Send-File $files '' 'big' 'abc' $false ([int]::MaxValue) } | Should -Match '^(507 no_space|400 cut_short)$'
        }
        It 'copies a file with its time, attributes and extra streams (where it was downloaded from)' {
            Set-Content -LiteralPath "$root\docs\a.txt" -Stream 'Zone.Identifier' -Value '[ZoneTransfer]'
            [IO.File]::SetLastWriteTimeUtc("$root\docs\a.txt", [DateTime]'2021-03-04')
            $files.Copy('docs/a.txt', '', 'b.txt', $null) | Should -Be 0
            [IO.File]::ReadAllText("$root\b.txt") | Should -Be "hello`n"
            [IO.File]::GetLastWriteTimeUtc("$root\b.txt") | Should -Be ([DateTime]'2021-03-04')
            Get-Content -LiteralPath "$root\b.txt" -Stream 'Zone.Identifier' | Should -Be '[ZoneTransfer]'
            Get-Refusal { $files.Copy('docs/a.txt', '', 'B.TXT', $null) } | Should -Be '409 exists'
        }
        It 'copies a folder, its links as links' {
            New-Link "$root\docs\out" $outside
            [void](New-Item -ItemType Directory -Path "$root\docs\sub")
            [IO.File]::WriteAllText("$root\docs\sub\c.txt", 'c')
            $files.Copy('docs', '', 'copy', $null) | Should -Be 0
            [IO.File]::ReadAllText("$root\copy\sub\c.txt") | Should -Be 'c'
            [IO.File]::GetAttributes("$root\copy\out") -band 'ReparsePoint' | Should -Be 'ReparsePoint'
            Get-Names $root | Should -Be 'copy,docs'
        }
        It 'leaves nothing behind when a file in a copied folder can''t be read' {
            [IO.File]::WriteAllText("$root\docs\z.txt", 'z')
            $held = [IO.File]::Open("$root\docs\z.txt", 'Open', 'Read', 'None')
            try { Get-Refusal { $files.Copy('docs', '', 'copy', $null) } | Should -Be '409 in_use' } finally { $held.Dispose() }
            Get-Names $root | Should -Be 'docs'
        }
        It 'never puts a folder into itself, however it is spelled' {
            [void](New-Item -ItemType Directory -Path "$root\docs\sub")
            Get-Refusal { $files.Move('docs', 'DOCS/sub', $null) } | Should -Be '400 into_itself'
            Get-Refusal { $files.Copy('docs', 'Docs', 'x', $null) } | Should -Be '400 into_itself'
            Get-Refusal { $files.Move('docs', '', $null) } | Should -Be 'none'
            Get-Refusal { $files.Move('docs/a.txt', 'docs/sub', $null) } | Should -Be 'none'
            Get-Names "$root\docs\sub" | Should -Be 'a.txt'
        }
        It 'says when a file isn''t text' {
            [IO.File]::WriteAllBytes("$root\n.bin", [byte[]](65, 0, 66))
            [IO.File]::WriteAllBytes("$root\l.txt", [byte[]](0xE5, 0xE4))
            [IO.File]::WriteAllBytes("$root\big.txt", (New-Object byte[] (1MB + 1)))
            Get-Refusal { $files.ReadText('n.bin') } | Should -Be '415 not_text'
            Get-Refusal { $files.ReadText('l.txt') } | Should -Be '415 not_text'
            Get-Refusal { $files.ReadText('big.txt') } | Should -Be '413 too_large'
            Get-Refusal { $files.ReadText('docs') } | Should -Be '400 not_a_file'
            Get-Refusal { $files.ReadText('docs/a.txt/x') } | Should -Be '400 not_a_folder'
            Get-Refusal { $files.ReadText('nope') } | Should -Be '404 not_found'
        }
    }

    Context 'Properties' {
        It 'counts what a folder holds and names the owner and attributes' {
            [IO.File]::SetAttributes("$root\docs\a.txt", 'ReadOnly, Hidden')
            $info = $files.Info('docs')
            "$($info['items']) $($info['size']) $($info['partial'])" | Should -Be '1 6 False'
            $info = $files.Info('docs/a.txt')
            $info['attributes'] -join ',' | Should -Be 'read_only,hidden'
            # the owner Windows reports: an administrator's new files belong to the Administrators group
            $info['owner'] | Should -Be (Get-Acl -LiteralPath "$root\docs\a.txt").Owner
            $info['system'] | Should -BeFalse
            [SimpleAdmin.FileArea]::new("$env:SystemDrive\").Info('Windows/explorer.exe')['system'] | Should -BeTrue
        }
        It 'describes a file Windows keeps to itself, from its folder' {
            $disk = [SimpleAdmin.FileArea]::new("$env:SystemDrive\")
            $own = $disk.Listing('')['entries'] | Where-Object { $_['name'] -in 'pagefile.sys', 'swapfile.sys', 'hiberfil.sys' } | Select-Object -First 1
            if (-not $own) { Set-ItResult -Skipped -Because 'this computer has no such file'; return }
            $info = $disk.Info($own['name'])
            "$($info['type']) $($info['size'])" | Should -Be "file $($own['size'])"
        }
        It 'says a link points outside, not where' {
            New-Link "$root\out" $outside
            $info = $files.Info('out')
            "$($info['type']) [$($info['link_inside'])] $($info['size'])" | Should -Be 'link [] 0'
        }
    }

    Context 'Search' {
        It 'finds names and contents, whatever the case' {
            [IO.File]::WriteAllText("$root\docs\B.log", "one`r`n  Sm$([char]0xD6)rg$([char]0xE5)s two`r`n")
            $body = $files.Search('', '*.LOG', $false, $null)
            $body['results'][0]['path'] | Should -Be 'docs/B.log'
            $hit = $files.Search('', "SM$([char]0xF6)RG", $true, $null)['results'][0]
            "$($hit['line']) $($hit['snippet'])" | Should -Be "2 Sm$([char]0xD6)rg$([char]0xE5)s two"
            $files.Search('', 'hel*', $true, $null)['results'].Count | Should -Be 0
        }
        It 'never goes through a link' {
            New-Link "$root\out" $outside
            New-Link "$root\in" "$root\docs"
            $files.Search('', 'secret', $true, $null)['results'].Count | Should -Be 0
            @($files.Search('', 'a.txt', $false, $null)['results']).Count | Should -Be 1
        }
        It 'stops when told to, and refuses an empty search' {
            $stop = [Threading.ManualResetEvent]::new($true)
            $files.Search('', 'a', $false, $stop)['reason'] | Should -Be 'cancelled'
            Get-Refusal { $files.Search('', ' ', $false, $null) } | Should -Be '400 bad_request'
            Get-Refusal { $files.Search('', ('x' * 201), $false, $null) } | Should -Be '400 bad_request'
        }
        It 'frees the place of a search stuck long past its time' {
            $slots = [SimpleAdmin.SearchSlots]::new(1, 0.2)
            $stuck = $slots.Start('one', '')
            $slots.Start('two', '') | Should -BeNullOrEmpty
            Start-Sleep -Milliseconds 500
            $slots.Start('two', '') | Should -Not -BeNullOrEmpty
            $stuck.WaitOne(0) | Should -BeTrue
        }
        It 'lets one session search once, and only a few at a time' {
            $slots = [SimpleAdmin.SearchSlots]::new(2)
            $a = $slots.Start('one', 'x')
            $b = $slots.Start('one', 'y')
            $a.WaitOne(0) | Should -BeTrue
            $slots.Cancel('one', 'x')
            $b.WaitOne(0) | Should -BeFalse
            $slots.Cancel('one', 'y')
            $b.WaitOne(0) | Should -BeTrue
            [void]$slots.Start('two', '')
            $slots.Start('three', '') | Should -BeNullOrEmpty
            $slots.Done('two', $null)
            $slots.Done('one', $b)
            $slots.Start('three', '') | Should -Not -BeNullOrEmpty
        }
    }
}
