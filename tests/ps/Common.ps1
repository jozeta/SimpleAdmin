# Shared by the Pester tests; dot-source it in BeforeAll. It loads the PowerShell parts from src/ps
# and compiles the C# core with Import-SaCore, the same way the built script does. Run each Pester
# session in a new process: a compiled type stays loaded for the life of the process.
$RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)

$partFiles = Get-ChildItem -Path (Join-Path $RepoRoot 'src/ps') -Filter '*.ps1' |
    Where-Object { $_.Name -notlike '00-*' -and $_.Name -notlike '90-*' } | Sort-Object Name
foreach ($partFile in $partFiles) { . $partFile.FullName }
# Windows PowerShell started from PowerShell 7 inherits its module path (no Cert: drive then).
Repair-SaModulePath

if (-not ('SimpleAdmin.Net' -as [type])) {
    $csFiles = Get-ChildItem -Path (Join-Path $RepoRoot 'src/cs') -Filter '*.cs' | Sort-Object Name
    Import-SaCore -Source (($csFiles | ForEach-Object { [IO.File]::ReadAllText($_.FullName) }) -join "`n`n")
}
