# Dot-sourcing (for tests) loads everything above and starts nothing.
if ($MyInvocation.InvocationName -eq '.') { return }
if ($Version) { Write-Output $SaVersion; exit 0 }
Write-Output 'Server not implemented yet'
exit 1
