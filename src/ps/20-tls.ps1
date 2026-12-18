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

function Get-SaStoredCertificate {
    param([string]$MetaPath, [string[]]$Names)
    if (-not (Test-Path -LiteralPath $MetaPath)) { return $null }
    try {
        $meta = [SimpleAdmin.Json]::Parse([IO.File]::ReadAllText($MetaPath))
        $thumbprint = [string]$meta['thumbprint']
        if ($thumbprint -notmatch '^[0-9A-F]{40}$') { return $null }
        foreach ($name in $Names) { if (@($meta['names']) -notcontains $name) { return $null } }
        $cert = Get-Item -LiteralPath "Cert:\CurrentUser\My\$thumbprint" -ErrorAction Stop
        if (-not $cert.HasPrivateKey -or $cert.NotAfter -lt (Get-Date).AddDays(1)) { return $null }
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
    $metaPath = Join-Path $StateDir 'cert.json'
    $existing = Get-SaStoredCertificate -MetaPath $metaPath -Names $names
    if ($null -ne $existing) { return $existing }
    try {
        if (-not (Test-Path -LiteralPath $StateDir)) { New-Item -ItemType Directory -Path $StateDir -Force | Out-Null }
        $old = $null
        if (Test-Path -LiteralPath $metaPath) {
            try { $old = [string]([SimpleAdmin.Json]::Parse([IO.File]::ReadAllText($metaPath))['thumbprint']) } catch { $old = $null }
        }
        $san = '2.5.29.17={text}' + ($names -join '&')
        $cert = New-SelfSignedCertificate -CertStoreLocation 'Cert:\CurrentUser\My' -Subject 'CN=SimpleAdmin' `
            -FriendlyName $SaCertFriendlyName -KeyAlgorithm 'ECDSA_nistP256' -KeyExportPolicy NonExportable `
            -NotAfter (Get-Date).AddDays($SaCertDays) -TextExtension @($san) -ErrorAction Stop
        $meta = [ordered]@{ thumbprint = $cert.Thumbprint; names = $names }
        [IO.File]::WriteAllText($metaPath, [SimpleAdmin.Json]::Write($meta))
        if ($old -match '^[0-9A-F]{40}$' -and $old -ne $cert.Thumbprint) {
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
