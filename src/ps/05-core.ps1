# Compiles the C# network core (src/cs, embedded by build.py as $SaCoreSource) with Add-Type.
function Import-SaCore {
    param([Parameter(Mandatory = $true)][string]$Source)
    if ($PSVersionTable.PSEdition -eq 'Core') {
        # PowerShell 7 references the whole runtime (its ref folder) and this engine by default.
        # The Event Log is an extra beside them, and naming one assembly replaces the defaults,
        # so they are all named.
        $named = @(Get-ChildItem -LiteralPath (Join-Path $PSHOME 'ref') -Filter '*.dll' | ForEach-Object { $_.FullName })
        $named += [psobject].Assembly.Location, (Join-Path $PSHOME 'System.Diagnostics.EventLog.dll')
        Add-Type -TypeDefinition $Source -Language CSharp -ReferencedAssemblies $named -ErrorAction Stop
    } else {
        # Windows PowerShell 5.1: the core hosts runspaces for the system actions, so it needs
        # this engine's assembly on top of the defaults, and System.Core for the CNG key types.
        Add-Type -TypeDefinition $Source -Language CSharp -ReferencedAssemblies @([psobject].Assembly.Location, 'System.Core', 'System.Xml') -ErrorAction Stop
    }
}
