# Updates: what the hidden Windows PowerShell that a check or an install runs in does
# (src/cs/39-updates.cs starts it with the functions it needs). -Session, -NewList and -Winget are
# replaced in tests. Write-SaJobLine is there in an install: one line of what the page shows.

# The updates Windows Update has waiting, as JSON. The optional ones (drivers, previews), which
# Windows doesn't install by itself either, are only counted.
function Get-SaWindowsUpdates {
    param($Session = (New-Object -ComObject Microsoft.Update.Session))
    $Session.ClientApplicationID = 'SimpleAdmin'
    # Security updates, and Defender's definitions: by number, as the names are in Windows' language
    $security = '0fa1201d-4330-4fa8-8ae9-b877473b6441', 'e0789628-ce08-4437-be74-2495b842f43b'
    $optional = 0
    $list = @(foreach ($u in $Session.CreateUpdateSearcher().Search('IsInstalled=0 and IsHidden=0').Updates) {
        if ($u.BrowseOnly) { $optional++; continue }
        $kinds = @(foreach ($c in $u.Categories) { "$($c.CategoryID)" })
        [pscustomobject]@{
            id = "$($u.Identity.UpdateID)"; name = "$($u.Title)"
            restart = $u.InstallationBehavior.RebootBehavior -gt 0
            security = [bool]$u.MsrcSeverity -or @($kinds | Where-Object { $security -contains $_ }).Count -gt 0
        }
    })
    $note = $null
    if ($optional -eq 1) { $note = '1 optional update (a driver or a preview, say) is left out: see it in Windows Settings.' }
    if ($optional -gt 1) { $note = "$optional optional updates (drivers and previews, say) are left out: see them in Windows Settings." }
    [pscustomobject]@{ updates = $list; note = $note } | ConvertTo-Json -Depth 4 -Compress
}

# What Windows Update has done, newest first, as JSON.
function Get-SaUpdateHistory {
    param($Session = (New-Object -ComObject Microsoft.Update.Session))
    $results = @{ 1 = 'installing'; 2 = 'installed'; 3 = 'installed_with_errors'; 4 = 'failed'; 5 = 'stopped' }
    $searcher = $Session.CreateUpdateSearcher()
    $count = $searcher.GetTotalHistoryCount()
    $epoch = New-Object DateTime(1970, 1, 1, 0, 0, 0, ([DateTimeKind]::Utc))
    $list = @(if ($count -gt 0) {
        foreach ($e in $searcher.QueryHistory(0, [Math]::Min($count, 100))) {
            if (-not $e.Title -or -not $results.ContainsKey([int]$e.ResultCode)) { continue }
            [pscustomobject]@{
                time = [Math]::Floor(($e.Date - $epoch).TotalSeconds); name = "$($e.Title)"
                action = $(if ($e.Operation -eq 2) { 'uninstall' } else { 'install' })
                result = $results[[int]$e.ResultCode]; code = $(if ($e.HResult) { '0x{0:X8}' -f [int]$e.HResult } else { $null })
            }
        }
    })
    [pscustomobject]@{ entries = $list } | ConvertTo-Json -Depth 4 -Compress
}

# Downloads and installs the updates with these ids, or every one that isn't optional. The exit
# code: 0 when all went well. Licences are never accepted for anyone.
function Install-SaWindowsUpdates {
    param([string[]]$Ids, $Session = (New-Object -ComObject Microsoft.Update.Session),
        [scriptblock]$NewList = { , (New-Object -ComObject Microsoft.Update.UpdateColl) })
    $Session.ClientApplicationID = 'SimpleAdmin'
    Write-SaJobLine 'Asking Windows Update what is waiting...'
    $chosen = @(foreach ($u in $Session.CreateUpdateSearcher().Search('IsInstalled=0 and IsHidden=0').Updates) {
        if ($Ids) { if ($Ids -contains "$($u.Identity.UpdateID)") { $u } } elseif (-not $u.BrowseOnly) { $u }
    })
    if ($chosen.Count -eq 0) {
        Write-SaJobLine 'Nothing to install: it is installed already, or no longer offered.'
        return $(if ($Ids) { 1 } else { 0 })
    }
    $failed = 0
    $restart = $false
    $n = 0
    foreach ($u in $chosen) {
        $n++
        $which = "($n of $($chosen.Count)) $($u.Title)"
        if (-not $u.EulaAccepted -or $u.InstallationBehavior.CanRequestUserInput) {
            Write-SaJobLine "Left out, it has licence terms to accept or a question to answer: $which. Install it in Windows Settings."
            $failed++
            continue
        }
        $list = & $NewList
        [void]$list.Add($u)
        $installer = $Session.CreateUpdateInstaller()
        if ($installer.RebootRequiredBeforeInstallation) {
            Write-SaJobLine 'Windows wants a restart before anything more is installed.'
            return 1
        }
        try {
            if (-not $u.IsDownloaded) {
                Write-SaJobLine "Downloading $which"
                $downloader = $Session.CreateUpdateDownloader()
                $downloader.Updates = $list
                $result = $downloader.Download()
                if ($result.ResultCode -ne 2) {
                    Write-SaJobLine ('  The download failed (0x{0:X8}).' -f [int]$result.HResult)
                    $failed++
                    continue
                }
            }
            Write-SaJobLine "Installing $which"
            $installer.Updates = $list
            $result = $installer.Install()
            if ($result.RebootRequired) { $restart = $true }
            if ($result.ResultCode -eq 2) { Write-SaJobLine '  Installed.' } else {
                Write-SaJobLine ('  It failed (0x{0:X8}).' -f [int]$result.HResult)
                $failed++
            }
        } catch {
            Write-SaJobLine "  It failed: $($_.Exception.GetBaseException().Message.Trim())"
            $failed++
        }
    }
    if ($restart) { Write-SaJobLine 'Restart the computer to finish installing.' }
    if ($failed) { return 1 }
    return 0
}

# Updates these apps with winget, one after another, or all of them. No agreement is accepted.
function Install-SaWingetApps {
    param([string]$Winget, [string[]]$Ids)
    $ErrorActionPreference = 'Continue'  # what winget writes as an error is a line, not a stop
    $rest = '--source', 'winget', '--silent', '--disable-interactivity'
    if (-not $Ids) {
        & $Winget upgrade --all @rest 2>&1 | ForEach-Object { Write-SaJobLine "$_" }
        return $LASTEXITCODE
    }
    $failed = 0
    foreach ($id in $Ids) {
        Write-SaJobLine "Updating $id"
        & $Winget upgrade --id $id --exact @rest 2>&1 | ForEach-Object { Write-SaJobLine "$_" }
        if ($LASTEXITCODE -ne 0) {
            Write-SaJobLine "  $id wasn't updated (code $LASTEXITCODE)."
            $failed++
        }
    }
    if ($failed) { return 1 }
    return 0
}

# The text of these functions, for the PowerShell they run in.
function Get-SaUpdateScript {
    $text = @{}
    foreach ($name in 'Get-SaWindowsUpdates', 'Get-SaUpdateHistory', 'Install-SaWindowsUpdates', 'Install-SaWingetApps') {
        $body = (Get-Item -LiteralPath "function:$name").ScriptBlock.ToString()
        $text[$name] = "function $name {`n" + (($body -split '\r?\n' | ForEach-Object { $_.Trim() }) -join "`n") + "`n}`n"
    }
    $text
}
