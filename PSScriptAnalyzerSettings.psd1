# PSScriptAnalyzer settings for src/ps and tests/ps:
#   Invoke-ScriptAnalyzer -Recurse -Path src/ps -Settings PSScriptAnalyzerSettings.psd1
@{
    Severity     = @('Error', 'Warning')
    ExcludeRules = @(
        # The parts are dot-sourced into one script whose settings block sets globals such as
        # $PASSWORD that the functions read; they are not module members.
        'PSAvoidGlobalVars',
        # Variables are shared across parts and across Pester's BeforeAll / It blocks, which this
        # rule can't follow (every finding was one of these).
        'PSUseDeclaredVarsMoreThanAssignments'
    )
    Rules        = @{
        # Must run unchanged on Windows PowerShell 5.1 and PowerShell 7.
        PSUseCompatibleSyntax = @{
            Enable         = $true
            TargetVersions = @('5.1', '7.0')
        }
    }
}
