# Dot-sourcing (for tests) loads everything above and starts nothing.
if ($MyInvocation.InvocationName -eq '.') { return }
if ($Version) { Write-Output $SaVersion; exit 0 }
$SaConfig = @{}
foreach ($SaName in $SaSettingNames) { $SaConfig[$SaName] = Get-Variable -Name $SaName -ValueOnly -ErrorAction SilentlyContinue }
$SaExitCode = @(Invoke-SaMain -ScriptPath $PSCommandPath -Config $SaConfig)[-1]
if ('SimpleAdmin.ProcessExit' -as [type]) { [SimpleAdmin.ProcessExit]::ExitNow([int]$SaExitCode) }
exit ([int]$SaExitCode)
