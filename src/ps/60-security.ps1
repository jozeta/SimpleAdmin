# The Security section's checks of Windows itself, read-only and without administrator rights
# (only the disk's encryption can need them)
# (docs/api.md, "Security checks"). They run in the pooled runspaces: name every function in
# $SaSecurityFunctions. The first ones read one source each; tests replace them.
$SaSecurityFunctions = 'Get-SaRegistryValue', 'Get-SaDefenderStatus', 'Get-SaAntivirusProducts', 'Get-SaFirewallProfile', 'Get-SaDriveProtection',
'Get-SaEncryptableVolume', 'Get-SaDriveState', 'Get-SaGuestAccount', 'Test-SaServiceRunning', 'New-SaCheck', 'Get-SaFirewallCheck', 'Get-SaAntivirusCheck', 'Get-SaDiskCheck', 'Get-SaAutoUpdatesCheck',
'Get-SaUacCheck', 'Get-SaSmb1Check', 'Get-SaSecureBootCheck', 'Get-SaAutoLoginCheck', 'Get-SaGuestCheck', 'Get-SaSharingCheck', 'Get-SaSecurityChecks'

# A value under HKEY_LOCAL_MACHINE; $null when it isn't there, an error when it can't be read.
function Get-SaRegistryValue {
    param([string]$Path, [string]$Name)
    $view = if ([Environment]::Is64BitOperatingSystem) { [Microsoft.Win32.RegistryView]::Registry64 } else { [Microsoft.Win32.RegistryView]::Default }
    $machine = [Microsoft.Win32.RegistryKey]::OpenBaseKey([Microsoft.Win32.RegistryHive]::LocalMachine, $view)
    try {
        $key = $machine.OpenSubKey($Path)
        if ($null -eq $key) { return $null }
        try { return $key.GetValue($Name) } finally { $key.Close() }
    } finally { $machine.Close() }
}

function Get-SaDefenderStatus {
    # not there on a computer without Defender
    Get-CimInstance -Namespace root/Microsoft/Windows/Defender -ClassName MSFT_MpComputerStatus -OperationTimeoutSec 5 -ErrorAction SilentlyContinue
}

function Get-SaAntivirusProducts {
    # Windows' own list; Windows Server has none
    @(Get-CimInstance -Namespace root/SecurityCenter2 -ClassName AntiVirusProduct -OperationTimeoutSec 5 -ErrorAction SilentlyContinue)
}

# Whether the firewall is on for a kind of network: 1 domain, 2 private, 4 public.
function Get-SaFirewallProfile {
    param([int]$Number)
    [bool](New-Object -ComObject HNetCfg.FwPolicy2).FirewallEnabled($Number)
}

# How Windows' own disk is protected, as Explorer knows it: 1 on, 2 off, 3 being encrypted,
# 4 being decrypted, 5 suspended, 6 locked; 0 or nothing when Windows doesn't say.
function Get-SaDriveProtection {
    (New-Object -ComObject Shell.Application).NameSpace("$env:SystemDrive\").Self.ExtendedProperty('System.Volume.BitLockerProtection')
}

# What BitLocker itself says of Windows' disk; administrators only.
function Get-SaEncryptableVolume {
    $ask = @{ Namespace = 'root/cimv2/Security/MicrosoftVolumeEncryption'; ClassName = 'Win32_EncryptableVolume' }
    Get-CimInstance @ask -Filter "DriveLetter='$env:SystemDrive'" -OperationTimeoutSec 5 -ErrorAction SilentlyContinue
}

# The disk's state in Explorer's numbers. Where Explorer doesn't say, BitLocker is asked.
function Get-SaDriveState {
    $known = Get-SaDriveProtection
    if ($known -in 1..6 -or -not (Test-SaElevated)) { return $known }
    $volume = Get-SaEncryptableVolume
    if ($null -eq $volume) { return 0 }
    $on = $volume.ProtectionStatus -eq 1
    if ($null -eq $volume.ConversionStatus) { if ($on) { return 1 } else { return 0 } }
    switch ([int]$volume.ConversionStatus) {
        0 { return 2 }
        1 { if ($on) { return 1 } else { return 5 } }
        { $_ -in 2, 4 } { return 3 }
        { $_ -in 3, 5 } { return 4 }
    }
    0
}

function Get-SaGuestAccount {
    # by its number: its name is in Windows' language
    Get-CimInstance -ClassName Win32_UserAccount -Filter "LocalAccount=TRUE AND SID LIKE 'S-1-5-21-%-501'" -OperationTimeoutSec 5 -ErrorAction Stop
}

function Test-SaServiceRunning {
    param([string]$Name)
    $service = Get-CimInstance -ClassName Win32_Service -Filter "Name='$Name'" -OperationTimeoutSec 5 -ErrorAction Stop
    [bool]($service -and $service.State -eq 'Running')
}

function New-SaCheck {
    param([string]$State, [string]$Detail, [string]$How = '')
    @{ state = $State; detail = $Detail; how = $How }
}

function Get-SaFirewallCheck {
    $names = [ordered]@{ 1 = 'domain'; 2 = 'private'; 4 = 'public' }
    $off = @(foreach ($n in 1, 2, 4) { if (-not (Get-SaFirewallProfile -Number $n)) { $names[[object]$n] } })
    if ($off.Count -eq 0) { return New-SaCheck 'ok' 'Windows Firewall is on for every kind of network.' }
    $detail = 'Windows Firewall is off for ' + ($off -join ' and ') + ' networks. (Another firewall program may do its work.)'
    New-SaCheck 'attention' $detail 'Windows Security > Firewall & network protection: turn it on for each network.'
}

function Get-SaAntivirusCheck {
    $how = 'Windows Security > Virus & threat protection.'
    $other = @(Get-SaAntivirusProducts | Where-Object { $_.displayName -ne 'Windows Defender' -and $_.displayName -ne 'Microsoft Defender Antivirus' })
    $on = @($other | Where-Object { ([long]$_.productState -band 0xF000) -eq 0x1000 })
    if ($on.Count) { return New-SaCheck 'ok' "$($on[0].displayName) is on and protects this computer." }
    $defender = Get-SaDefenderStatus
    if ($null -eq $defender) { return New-SaCheck 'unknown' 'Whether a virus protection is on couldn''t be read.' $how }
    if (-not $defender.AntivirusEnabled -or -not $defender.RealTimeProtectionEnabled) {
        return New-SaCheck 'attention' 'Microsoft Defender''s real-time protection is off, and no other virus protection is on.' "$how Turn on Real-time protection."
    }
    $age = [long]$defender.AntivirusSignatureAge
    if ($age -gt 7) { return New-SaCheck 'attention' "Microsoft Defender is on, but what it knows about viruses is $age days old." "$how Check for updates of the protection." }
    New-SaCheck 'ok' 'Microsoft Defender is on, with real-time protection and fresh definitions.'
}

function Get-SaDiskCheck {
    $drive = $env:SystemDrive
    $how = 'Settings > Privacy & security > Device encryption, or BitLocker on Windows Pro.'
    switch (Get-SaDriveState) {
        1 { return New-SaCheck 'ok' "$drive is encrypted (BitLocker)." }
        2 { return New-SaCheck 'attention' "$drive isn't encrypted: anyone who takes the disk can read it." $how }
        3 { return New-SaCheck 'attention' "$drive is being encrypted now; it isn't fully protected until that is done." }
        4 { return New-SaCheck 'attention' "$drive is being decrypted." $how }
        5 { return New-SaCheck 'attention' "$drive is encrypted, but the protection is suspended: the key lies open on the disk." 'Resume the protection in BitLocker''s settings.' }
    }
    if (Test-SaElevated) { return New-SaCheck 'unknown' "Windows doesn't say whether $drive is encrypted." $how }
    New-SaCheck 'unknown' "Windows only tells administrators whether $drive is encrypted." "Run SimpleAdmin as administrator to see it here, or look in $how"
}

function Get-SaAutoUpdatesCheck {
    $windows = 'SOFTWARE\Microsoft\Windows'
    if ((Get-SaRegistryValue -Path 'SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU' -Name 'NoAutoUpdate') -eq 1) {
        return New-SaCheck 'attention' 'Automatic updates are turned off by a policy.' 'Group Policy > Windows Update > Configure Automatic Updates, or ask who manages this computer.'
    }
    if ((Get-SaRegistryValue -Path 'SYSTEM\CurrentControlSet\Services\wuauserv' -Name 'Start') -eq 4) {
        return New-SaCheck 'attention' 'The Windows Update service is disabled, so no updates are installed.' 'Services: set Windows Update to Manual.'
    }
    $until = [DateTime]::MinValue
    $text = [string](Get-SaRegistryValue -Path "${windows}Update\UX\Settings" -Name 'PauseUpdatesExpiryTime')
    $style = [Globalization.DateTimeStyles]'AdjustToUniversal, AssumeUniversal'
    if ([DateTime]::TryParse($text, [Globalization.CultureInfo]::InvariantCulture, $style, [ref]$until) -and $until -gt [DateTime]::UtcNow) {
        return New-SaCheck 'attention' "Windows updates are paused until $($until.ToLocalTime().ToString('yyyy-MM-dd'))." 'Settings > Windows Update > Resume updates.'
    }
    New-SaCheck 'ok' 'Windows installs its updates by itself.'
}

function Get-SaUacCheck {
    $path = 'SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System'
    $how = 'Control Panel > User Accounts > Change User Account Control settings.'
    if ((Get-SaRegistryValue -Path $path -Name 'EnableLUA') -eq 0) {
        return New-SaCheck 'attention' 'User Account Control is off: every program an administrator starts has full rights.' $how
    }
    if ((Get-SaRegistryValue -Path $path -Name 'ConsentPromptBehaviorAdmin') -eq 0) {
        return New-SaCheck 'attention' 'Windows never asks before a program gets administrator rights.' $how
    }
    New-SaCheck 'ok' 'Windows asks before a program gets administrator rights.'
}

function Get-SaSmb1Check {
    $services = 'SYSTEM\CurrentControlSet\Services'
    $client = Get-SaRegistryValue -Path "$services\mrxsmb10" -Name 'Start'
    $server = Get-SaRegistryValue -Path "$services\srv" -Name 'Start'
    $allowed = Get-SaRegistryValue -Path "$services\LanmanServer\Parameters" -Name 'SMB1'
    if (($null -ne $client -and $client -ne 4) -or ($null -ne $server -and $server -ne 4 -and $allowed -ne 0)) {
        return New-SaCheck 'attention' 'The old file sharing protocol SMB 1 is on. It has known holes that worms have used.' 'Turn Windows features on or off: clear SMB 1.0/CIFS File Sharing Support.'
    }
    New-SaCheck 'ok' 'The old file sharing protocol SMB 1 is off.'
}

function Get-SaSecureBootCheck {
    $on = Get-SaRegistryValue -Path 'SYSTEM\CurrentControlSet\Control\SecureBoot\State' -Name 'UEFISecureBootEnabled'
    if ($null -eq $on) { return $null }  # an older or virtual computer that has no Secure Boot
    if ($on -eq 1) { return New-SaCheck 'ok' 'Secure Boot is on: only a trusted system can start.' }
    New-SaCheck 'attention' 'Secure Boot is off: a changed system could start before Windows.' 'Turn it on in the computer''s own settings (UEFI), reached while it starts.'
}

function Get-SaAutoLoginCheck {
    $path = 'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon'
    if ([string](Get-SaRegistryValue -Path $path -Name 'AutoAdminLogon') -ne '1') { return New-SaCheck 'ok' 'Starting this computer asks who signs in.' }
    $who = [string](Get-SaRegistryValue -Path $path -Name 'DefaultUserName')
    if (-not $who) { $who = 'an account' }
    New-SaCheck 'attention' "This computer signs in as $who by itself when it starts: anyone who turns it on gets that account." 'Run netplwiz and tick "Users must enter a user name and password".'
}

function Get-SaGuestCheck {
    $guest = Get-SaGuestAccount
    if ($guest -and -not $guest.Disabled) { return New-SaCheck 'attention' 'The guest account is on: anyone can sign in without a password.' 'As administrator: net user guest /active:no' }
    New-SaCheck 'ok' 'The guest account is off.'
}

function Get-SaSharingCheck {
    $on = @()
    if ((Get-SaRegistryValue -Path 'SYSTEM\CurrentControlSet\Control\Terminal Server' -Name 'fDenyTSConnections') -eq 0) { $on += 'Remote Desktop' }
    if (Test-SaServiceRunning -Name 'sshd') { $on += 'OpenSSH Server' }
    if (Test-SaServiceRunning -Name 'WinRM') { $on += 'Windows Remote Management' }
    if ($on.Count -eq 0) { return New-SaCheck 'ok' 'Remote Desktop, OpenSSH Server and Windows Remote Management are off.' }
    New-SaCheck 'attention' ('On: ' + ($on -join ', ') + '. Each lets others on the network sign in to this computer.') 'Turn off what you don''t use: Settings > System > Remote Desktop, or Services.'
}

# One that fails says it can't tell; the rest go on.
function Get-SaSecurityChecks {
    $list = New-Object Collections.ArrayList
    $all = [ordered]@{
        firewall = 'Firewall', 'Get-SaFirewallCheck'; antivirus = 'Virus protection', 'Get-SaAntivirusCheck'; disk_encryption = 'Disk encryption', 'Get-SaDiskCheck'
        auto_updates = 'Automatic updates', 'Get-SaAutoUpdatesCheck'; uac = 'User Account Control', 'Get-SaUacCheck'; smb1 = 'SMB 1', 'Get-SaSmb1Check'
        secure_boot = 'Secure Boot', 'Get-SaSecureBootCheck'; auto_login = 'Automatic sign-in', 'Get-SaAutoLoginCheck'; guest = 'Guest account', 'Get-SaGuestCheck'
        sharing = 'Remote access', 'Get-SaSharingCheck'
    }
    foreach ($id in $all.Keys) {
        $title, $function = $all[$id]
        try { $check = & $function } catch { $check = New-SaCheck 'unknown' 'This couldn''t be read.' }
        if ($null -eq $check) { continue }
        $detail = ($check.detail -replace '[\p{C}\s]+', ' ').Trim()
        if ($detail.Length -gt 300) { $detail = $detail.Substring(0, 297) + '...' }
        [void]$list.Add([ordered]@{ id = $id; title = $title; state = $check.state; detail = $detail; how = $check.how })
    }
    @{ checks = $list }
}
