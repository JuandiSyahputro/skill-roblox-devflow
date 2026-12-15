# Offline regression tests. No Studio process, window, or real button is used.
#requires -Version 5.1
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0
$path = Join-Path $PSScriptRoot 'Commit.ps1'
$errorsFound = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$null, [ref]$errorsFound)
if ($errorsFound.Count) { throw ($errorsFound -join "`n") }
if ($PSVersionTable.PSEdition -eq 'Desktop') {
    Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
    foreach ($pattern in @([System.Windows.Automation.WindowPattern]::Pattern,
        [System.Windows.Automation.InvokePattern]::Pattern, [System.Windows.Automation.ValuePattern]::Pattern)) {
        if ($null -eq $pattern) { throw 'Missing UI Automation pattern.' }
    }
    'PASS Windows UI Automation assemblies'
}
# Load just the decision function. Do not run the helper entry point.
$fn = $ast.EndBlock.Statements | Where-Object {
    $_ -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $_.Name -eq 'Invoke-ApprovedCommit'
}
. ([scriptblock]::Create($fn.Extent.Text))

function Get-CommitState {
    $script:reads++
    if ($script:reads -gt 1) {
        switch ($scenario) {
            'replaced' { $state.Key = 'different' }
            'focus' { throw 'Dialog focus changed.' }
            'delayed' { $state.Enabled = $script:reads -ge 4 }
        }
    }
    return $state
}
function Test-Scenario($scenario, $expectedError, $writes, $calls) {
    $script:reads = 0
    $field = [pscustomobject]@{ Current = @{Value=''}; Writes=0 }
    $field | Add-Member ScriptMethod SetValue {
        param($value)
        $this.Writes++
        if ($scenario -eq 'mismatch') { $value = $value.ToLowerInvariant() }
        $this.Current.Value = $value
    }
    $button = [pscustomobject]@{ Calls=0 }
    $button | Add-Member ScriptMethod Invoke {
        $this.Calls++
        if ($scenario -eq 'uncertain') { throw 'Provider disconnected.' }
    }
    $state = [pscustomobject]@{ Field=$field; Button=$button; Key='same'; Enabled=$scenario -notin 'disabled','delayed' }
    if ($scenario -eq 'existing') { $field.Current.Value = 'Manual message' }
    if ($scenario -eq 'stale') { $state.Key = 'other' }
    $failure = ''
    try { $result = Invoke-ApprovedCommit 'same' 'MatchUI: Add spacing & preserve $text' }
    catch { $failure = $_.Exception.Message }
    if ($failure -notlike "$expectedError*" -or (!$expectedError -and ($failure -or $result -notlike 'SUBMIT REQUESTED*')) -or
        $field.Writes -ne $writes -or $button.Calls -ne $calls) {
        throw "$scenario failed: $failure; writes=$($field.Writes) calls=$($button.Calls)"
    }
    "PASS $scenario"
}
Test-Scenario normal '' 1 1
Test-Scenario delayed '' 1 1
Test-Scenario stale 'Dialog or controls changed' 0 0
Test-Scenario existing 'Message already populated' 0 0
Test-Scenario replaced 'Dialog or controls changed' 1 0
Test-Scenario focus 'Dialog focus changed' 1 0
Test-Scenario mismatch 'Message readback mismatch' 1 0
Test-Scenario disabled 'Message or button not ready' 1 0
Test-Scenario uncertain '*Provider disconnected*' 1 1
