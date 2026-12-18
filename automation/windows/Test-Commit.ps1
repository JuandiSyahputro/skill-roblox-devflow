# Offline regression tests. No Studio process, window, or real button is used.
#requires -Version 5.1
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0
$path = Join-Path $PSScriptRoot 'Commit.ps1'
$errorsFound = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$null, [ref]$errorsFound)
if ($errorsFound.Count) { throw ($errorsFound -join "`n") }
$native = $ast.Find({ param($node)
    $node -is [System.Management.Automation.Language.StringConstantExpressionAst] -and
        $node.Value -like '*public static class DevFlowAccess*'
}, $true)
Add-Type -TypeDefinition $native.Value
if ($PSVersionTable.PSEdition -eq 'Desktop') {
    if ([DevFlowAccess]::Elevated($PID) -isnot [bool]) { throw 'Cannot query own elevation.' }
    Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
    foreach ($pattern in @([System.Windows.Automation.WindowPattern]::Pattern,
        [System.Windows.Automation.InvokePattern]::Pattern, [System.Windows.Automation.ValuePattern]::Pattern,
        [System.Windows.Automation.ExpandCollapsePattern]::Pattern)) {
        if ($null -eq $pattern) { throw 'Missing UI Automation pattern.' }
    }
    'PASS Windows UI Automation assemblies'
}
# Load decision functions only. Do not run the helper entry point.
$functions = $ast.EndBlock.Statements | Where-Object {
    $_ -is [System.Management.Automation.Language.FunctionDefinitionAst] -and
        $_.Name -in 'Invoke-ApprovedCommit','Select-Studio','Test-DesktopAccess','Complete-Copy','Select-LocalStudio','Get-ExperienceAction'
}
foreach ($fn in $functions) { . ([scriptblock]::Create($fn.Extent.Text)) }

function Expect-Block($Action, $Reason) {
    try { & $Action }
    catch {
        if ($_.Exception.Message -notlike "$Reason*") { throw }
        "PASS $Reason"
        return
    }
    throw "Expected refusal: $Reason"
}
$processes = @([pscustomobject]@{Id=11;SessionId=1}, [pscustomobject]@{Id=12;SessionId=1},
               [pscustomobject]@{Id=13;SessionId=2})
if ((Select-Studio $processes 1 12).Id -ne 12) { throw 'Selected wrong process.' }
if ((Select-Studio $processes 2 0).Id -ne 13) { throw 'Wrong session.' }
Test-DesktopAccess $true $false $false
'PASS selected PID and equivalent elevation'
Expect-Block { Select-Studio $processes 1 0 } 'Multiple Studio'
Expect-Block { Select-Studio $processes 1 13 } 'Studio belongs to another'
Expect-Block { Select-Studio $processes 1 14 } 'Verified Studio PID'
Expect-Block { Select-Studio @() 1 0 } 'No Roblox Studio'
Expect-Block { Test-DesktopAccess $false $false $false } 'Use an interactive'
Expect-Block { Test-DesktopAccess $true $false $true } 'Elevation mismatch'
Expect-Block { Test-DesktopAccess $true $true $false } 'Elevation mismatch'

$title = 'Harbor & Hill.rbxl'
$caption = "$title - Roblox Studio"
$localWindow = [pscustomobject]@{Id=21; SessionId=1; MainWindowTitle=$caption}
$remoteWindow = [pscustomobject]@{Id=22; SessionId=2; MainWindowTitle=$caption}
if ((Select-LocalStudio @($localWindow,$remoteWindow) 1 $title) -ne 21) { throw 'Wrong local window.' }
Expect-Block { Select-LocalStudio @($localWindow,$localWindow) 1 $title } 'Cannot identify'
Expect-Block { Select-LocalStudio @($remoteWindow) 1 $title } 'Cannot identify'
Expect-Block { Select-LocalStudio @($localWindow) 1 '../Harbor.rbxl' } 'Invalid local'
$cloud = [pscustomobject]@{Current=@{Name='Save to Roblox';IsEnabled=$true}}
$disk = [pscustomobject]@{Current=@{Name='Save to File'}}
$publish = [pscustomobject]@{Current=@{Name='Publish to Roblox';IsEnabled=$true}}
if ((Get-ExperienceAction @($disk,$publish,$cloud) $caption $title) -ne $cloud) { throw 'Wrong save action.' }
'PASS Save Experience window and menu selection'
Expect-Block { Get-ExperienceAction @($cloud,$disk) 'Other - Roblox Studio' $title } 'Check the local'
Expect-Block { Get-ExperienceAction @($cloud,$cloud,$disk) $caption $title } 'Check the local'
Expect-Block { Get-ExperienceAction @($publish,$disk) $caption $title } 'Check the local'
Expect-Block { Get-ExperienceAction @($cloud) $caption $title } 'Check the local'
$cloud.Current.IsEnabled=$false
Expect-Block { Get-ExperienceAction @($cloud,$disk) $caption $title } 'Check the local'

function Request-DialogFocus($Dialog) {
    $script:activations++
    if ($Dialog -ne 'approved') { throw 'Unexpected target.' }
    if ($scenario -eq 'denied') { throw 'Windows denied foreground activation.' }
    $state.Foreground = $true
}
function Test-DialogFocus($Dialog) {
    return ($Dialog -eq 'approved' -and $state.Foreground -and
        !($scenario -eq 'lateLoss' -and $field.Writes))
}
function Get-CommitState([switch]$AllowBackground) {
    $script:reads++
    if (!$AllowBackground -and !$state.Foreground) { throw 'Dialog focus changed.' }
    if ($script:reads -gt 1) {
        switch ($scenario) {
            'replaced' { $state.Key = 'different' }
            'swapOnFocus' { $state.Key = 'different' }
            'typedOnFocus' { $state.Field.Current.Value = 'Manual message' }
            'focus' { throw 'Dialog focus changed.' }
            'delayed' { $state.Enabled = $script:reads -ge 4 }
        }
    }
    return $state
}
function Test-Scenario($scenario, $expectedError, $writes, $calls, $activationsExpected=0) {
    $script:reads = 0
    $script:activations = 0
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
    $state = [pscustomobject]@{ Field=$field; Button=$button; Key='same'; Enabled=$scenario -notin 'disabled','delayed'
        Dialog='approved'; Foreground=$scenario -notin 'background','denied','swapOnFocus','typedOnFocus','stale','existing' }
    if ($scenario -eq 'existing') { $field.Current.Value = 'Manual message' }
    if ($scenario -eq 'stale') { $state.Key = 'other' }
    $failure = ''
    try { $result = Invoke-ApprovedCommit 'same' 'MatchUI: Add spacing & preserve $text' }
    catch { $failure = $_.Exception.Message }
    if ($failure -notlike "$expectedError*" -or (!$expectedError -and ($failure -or $result -notlike 'SUBMIT REQUESTED*')) -or
        $field.Writes -ne $writes -or $button.Calls -ne $calls -or $script:activations -ne $activationsExpected) {
        throw "$scenario failed: $failure; writes=$($field.Writes) calls=$($button.Calls) focus=$script:activations"
    }
    "PASS $scenario"
}
Test-Scenario normal '' 1 1
Test-Scenario background '' 1 1 1
Test-Scenario denied 'Windows denied foreground' 0 0 1
Test-Scenario swapOnFocus 'Dialog or controls changed' 0 0 1
Test-Scenario typedOnFocus 'Message already populated' 0 0 1
Test-Scenario lateLoss 'Dialog focus changed' 1 0
Test-Scenario delayed '' 1 1
Test-Scenario stale 'Dialog or controls changed' 0 0
Test-Scenario existing 'Message already populated' 0 0
Test-Scenario replaced 'Dialog or controls changed' 1 0
Test-Scenario focus 'Dialog focus changed' 1 0
Test-Scenario mismatch 'Message readback mismatch' 1 0
Test-Scenario disabled 'Message or button not ready' 1 0
Test-Scenario uncertain '*Provider disconnected*' 1 1

function Get-CopyState {
    if ($field.Writes -and $scenario -eq 'swap') { $state.Key = 'other' }
    return $state
}
$target = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString() + '.rbxl')
foreach ($scenario in 'ok','swap','lateLoss','existing','mismatch','disabled') {
    $field = [pscustomobject]@{ Current=@{Value=''}; Writes=0 }
    $field | Add-Member ScriptMethod SetValue {
        param($value)
        $this.Writes++
        if ($scenario -ne 'mismatch') { $this.Current.Value = $value }
    }
    $button = [pscustomobject]@{ Calls=0 }
    $button | Add-Member ScriptMethod Invoke { $this.Calls++ }
    $state = [pscustomobject]@{ Field=$field; Button=$button; Key='first'; Enabled=$scenario -ne 'disabled'
        Dialog='approved'; Foreground=$true }
    if ($scenario -eq 'existing') { $field.Current.Value='user.rbxl' }
    if ($scenario -eq 'ok') { Complete-Copy $target }
    elseif ($scenario -eq 'existing') { Expect-Block { Complete-Copy $target } 'Existing filename' }
    else { Expect-Block { Complete-Copy $target } 'Copy controls' }
    if ($button.Calls -ne [int]($scenario -eq 'ok') -or $field.Writes -ne [int]($scenario -ne 'existing')) {
        throw "Unexpected copy action: $scenario"
    }
}
