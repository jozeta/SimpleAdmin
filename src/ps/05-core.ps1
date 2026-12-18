# Compiles the C# network core (src/cs, embedded by build.py as $SaCoreSource) with Add-Type.
function Import-SaCore {
    param([Parameter(Mandatory = $true)][string]$Source)
    if ($PSVersionTable.PSEdition -eq 'Core') {
        # PowerShell 7 references the whole runtime and this engine by default; naming any
        # assembly here would replace those defaults.
        Add-Type -TypeDefinition $Source -Language CSharp -ErrorAction Stop
    } else {
        # Windows PowerShell 5.1: the core hosts runspaces for the system actions, so it needs
        # this engine's assembly on top of the defaults, and System.Core for the CNG key types.
        Add-Type -TypeDefinition $Source -Language CSharp -ReferencedAssemblies @([psobject].Assembly.Location, 'System.Core') -ErrorAction Stop
    }
}
