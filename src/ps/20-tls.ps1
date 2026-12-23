# TLS: a self-signed certificate in the current user's store (no admin rights, no netsh binding),
# reused while it is valid and covers every name. StateDir\cert.json records which one it is.
$SaCertDays = 825
$SaCertFriendlyName = 'SimpleAdmin'

function Get-SaCertificateNames {
    param([string[]]$Hostnames, [string[]]$IPs)
    $names = New-Object Collections.Generic.List[string]
    foreach ($h in $Hostnames) {
        if ($h -match '^[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?$' -and -not $names.Contains("DNS=$h")) { $names.Add("DNS=$h") }
    }
    foreach ($ip in $IPs) {
        $address = $null
        if ([SimpleAdmin.Net]::TryNormalize($ip, [ref]$address)) {
            $entry = "IPAddress=$address"
            if (-not $names.Contains($entry)) { $names.Add($entry) }
        }
    }
    if ($names.Count -eq 0) { $names.Add('DNS=localhost') }
    , $names.ToArray()
}

# StateDir\cert.json, only if it is a file of this account reached without a link (anything else
# counts as none and is replaced); $null when there is none.
function Read-SaCertificateRecord {
    param([string]$StateDir)
    try {
        $bytes = [SimpleAdmin.StateFolder]::ReadFile($StateDir, 'cert.json', 65536)
        if ($null -eq $bytes) { return $null }
        $meta = [SimpleAdmin.Json]::Parse([Text.Encoding]::UTF8.GetString($bytes))
        if ($meta -isnot [Collections.IDictionary]) { return $null }
        return $meta
    } catch {
        return $null
    }
}

# A certificate this program made, in this account's store, or $null: whatever cert.json says,
# no other certificate is served or removed.
function Get-SaOwnCertificate {
    param([string]$Thumbprint)
    if ($Thumbprint -notmatch '^[0-9A-F]{40}$') { return $null }
    $cert = Get-Item -LiteralPath "Cert:\CurrentUser\My\$Thumbprint" -ErrorAction SilentlyContinue
    if ($null -eq $cert -or $cert.FriendlyName -ne $SaCertFriendlyName -or $cert.Subject -ne 'CN=SimpleAdmin') { return $null }
    $cert
}

function Get-SaStoredCertificate {
    param([string]$StateDir, [string[]]$Names)
    try {
        $meta = Read-SaCertificateRecord -StateDir $StateDir
        if ($null -eq $meta) { return $null }
        foreach ($name in $Names) { if (@($meta['names']) -notcontains $name) { return $null } }
        $cert = Get-SaOwnCertificate -Thumbprint ([string]$meta['thumbprint'])
        if ($null -eq $cert -or -not $cert.HasPrivateKey -or $cert.NotAfter -lt (Get-Date).AddDays(1)) { return $null }
        return $cert
    } catch {
        return $null
    }
}

# Returns the X509Certificate2 to serve; throws with a message on how to turn HTTPS off.
function Get-SaCertificate {
    param(
        [Parameter(Mandatory = $true)][string]$StateDir,
        [string[]]$Hostnames = @(),
        [string[]]$IPs = @()
    )
    $names = Get-SaCertificateNames -Hostnames $Hostnames -IPs $IPs
    $existing = Get-SaStoredCertificate -StateDir $StateDir -Names $names
    if ($null -ne $existing) { return $existing }
    try {
        # Made private if missing, and refused when another account could change it.
        [SimpleAdmin.StateFolder]::Prepare($StateDir)
        $old = $null
        $record = Read-SaCertificateRecord -StateDir $StateDir
        if ($null -ne $record) { try { $old = [string]$record['thumbprint'] } catch { $old = $null } }
        $san = '2.5.29.17={text}' + ($names -join '&')
        $cert = New-SelfSignedCertificate -CertStoreLocation 'Cert:\CurrentUser\My' -Subject 'CN=SimpleAdmin' `
            -FriendlyName $SaCertFriendlyName -KeyAlgorithm 'ECDSA_nistP256' -KeyExportPolicy NonExportable `
            -NotAfter (Get-Date).AddDays($SaCertDays) -TextExtension @($san) -ErrorAction Stop
        $meta = [ordered]@{ thumbprint = $cert.Thumbprint; names = $names }
        # Written beside it and renamed over it: never through a link at the name.
        [SimpleAdmin.StateFolder]::WriteFile($StateDir, 'cert.json', [Text.Encoding]::UTF8.GetBytes([SimpleAdmin.Json]::Write($meta)))
        if ($old -and $old -ne $cert.Thumbprint -and $null -ne (Get-SaOwnCertificate -Thumbprint $old)) {
            [void][SimpleAdmin.CertStore]::Delete($old)
        }
        # Expired ones this program made earlier (for example with another STATE_DIR) go too.
        Get-ChildItem -Path 'Cert:\CurrentUser\My' -ErrorAction SilentlyContinue |
            Where-Object { $_.FriendlyName -eq $SaCertFriendlyName -and $_.Subject -eq 'CN=SimpleAdmin' -and $_.NotAfter -lt (Get-Date) } |
            ForEach-Object { [void][SimpleAdmin.CertStore]::Delete($_.Thumbprint) }
        return $cert
    } catch {
        throw ("HTTPS is on, but no certificate could be made (" + $_.Exception.Message + "). " +
            'To run without HTTPS on a network you fully trust, set $HTTPS = $false in the settings at the top of this file.')
    }
}
