#requires -Version 5.1
[CmdletBinding(PositionalBinding=$false)]
param(
    [ValidateSet('diagnose','check','submit')][string]$Mode = 'check',
    [int]$StudioProcessId,
    [string]$DialogId,
    [string]$Message
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0
if ($Mode -eq 'submit' -and ($StudioProcessId -lt 1 -or [string]::IsNullOrWhiteSpace($DialogId) -or
    [string]::IsNullOrWhiteSpace($Message) -or $Message.Length -gt 200 -or $Message -match '[\p{Cc}\u2028\u2029]')) {
    throw 'Submit requires the verified Studio PID, READY DialogId and one approved line of 1-200 characters.'
}

function Select-Studio($Processes, $Session, $Target) {
    $localStudios = @($Processes | Where-Object { $_.SessionId -eq $Session })
    if ($Target -lt 0) { throw 'Invalid Studio PID.' }
    if ($Target -gt 0) {
        $selected = @($localStudios | Where-Object { $_.Id -eq $Target })
        if ($selected.Count -eq 1) { return $selected[0] }
        if (@($Processes | Where-Object { $_.Id -eq $Target }).Count) {
            throw 'Studio belongs to another Windows session. Use the same interactive desktop.'
        }
        throw 'Verified Studio PID is no longer running.'
    }
    if (!$localStudios.Count) {
        if ($Processes.Count) { throw 'Studio belongs to another Windows session.' }
        throw 'No Roblox Studio process found.'
    }
    if ($localStudios.Count -ne 1) {
        throw "Multiple Studio processes. Supply the verified -StudioProcessId. Candidates: $($localStudios.Id -join ', ')"
    }
    return $localStudios[0]
}

function Test-DesktopAccess($Interactive, $HostElevated, $StudioElevated) {
    if (!$Interactive) { throw 'Use an interactive Windows desktop.' }
    if ($HostElevated -ne $StudioElevated) {
        throw 'Elevation mismatch. Run Studio and the agent as the same standard user without Run as administrator.'
    }
}

function Get-Pattern($Element, $Pattern, $Label) {
    $result = $null
    if (!$Element.TryGetCurrentPattern($Pattern, [ref]$result) -or $null -eq $result) {
        throw "Studio does not expose $Label. Complete the dialog manually."
    }
    return $result
}

function Get-CommitDialog {
    $node = [System.Windows.Automation.AutomationElement]::FocusedElement
    $walker = [System.Windows.Automation.TreeWalker]::RawViewWalker
    for ($depth = 0; $depth -lt 64 -and $null -ne $node; $depth++) {
        if ($node.Current.ProcessId -ne $studio.Id) { break }
        if ($node.Current.ControlType -eq [System.Windows.Automation.ControlType]::Window) {
            $titles = 'Commit Draft','Commit Drafts','Commit Scripts','Commit Script Changes'
            if ($node.Current.Name -notin $titles) { break }
            $window = Get-Pattern $node ([System.Windows.Automation.WindowPattern]::Pattern) 'WindowPattern'
            if ($window.Current.IsModal -and $node.Current.IsEnabled -and !$node.Current.IsOffscreen) {
                return $node
            }
            break
        }
        $node = $walker.GetParent($node)
    }
    throw 'Focus a supported Roblox Studio commit dialog.'
}

function Get-Controls($dialog, $type) {
    $filter = [System.Windows.Automation.PropertyCondition]::new(
        [System.Windows.Automation.AutomationElement]::ControlTypeProperty, $type)
    $dialog.FindAll([System.Windows.Automation.TreeScope]::Descendants, $filter) |
        Where-Object { $_.Current.ProcessId -eq $studio.Id -and !$_.Current.IsOffscreen }
}

function Get-ElementKey($Element) {
    $ids = $Element.GetRuntimeId()
    if (!$ids -or $ids.Length -eq 0) { throw 'Missing UI Automation runtime ID.' }
    return ($ids -join '.')
}

function Get-CommitState {
    if ($studio.HasExited) { throw 'Studio exited.' }
    $dialog = Get-CommitDialog
    $fields = @(foreach ($kind in @([System.Windows.Automation.ControlType]::Edit,
                                    [System.Windows.Automation.ControlType]::Document)) {
        Get-Controls $dialog $kind
    })
    $buttons = @(Get-Controls $dialog ([System.Windows.Automation.ControlType]::Button) |
        Where-Object { $_.Current.Name -in 'Commit','Submit' })
    if ($fields.Count -ne 1 -or $buttons.Count -ne 1) {
        throw "Expected one editor and one commit button; found $($fields.Count) editor(s), $($buttons.Count) button(s)."
    }
    if (!$fields[0].Current.IsEnabled -or $fields[0].Current.IsPassword) { throw 'Unsafe message field.' }
    $field = Get-Pattern $fields[0] ([System.Windows.Automation.ValuePattern]::Pattern) 'editable ValuePattern'
    if ($field.Current.IsReadOnly) { throw 'Read-only message field.' }
    $button = Get-Pattern $buttons[0] ([System.Windows.Automation.InvokePattern]::Pattern) 'InvokePattern'
    # Bind both calls to the same process lifetime, modal window and controls.
    $key = @($studio.StartTime.Ticks, $dialog.Current.NativeWindowHandle,
        ($dialog.Current.Name -replace ' ',''), (Get-ElementKey $dialog),
        (Get-ElementKey $fields[0]), (Get-ElementKey $buttons[0]), $buttons[0].Current.Name) -join ':'
    if (![System.Windows.Automation.Automation]::Compare($dialog, (Get-CommitDialog))) {
        throw 'Dialog focus changed.'
    }
    return [pscustomobject]@{ Key=$key; Field=$field; Button=$button; Enabled=$buttons[0].Current.IsEnabled }
}

function Invoke-ApprovedCommit($ExpectedKey, $Text) {
    $state = Get-CommitState
    if (![string]::Equals($ExpectedKey, $state.Key, [StringComparison]::Ordinal)) { throw 'Dialog or controls changed.' }
    if ($state.Field.Current.Value -cne '') { throw 'Message already populated. Review manually.' }
    $state.Field.SetValue($Text)
    # Some providers enable Commit asynchronously. Only read while waiting.
    for ($i = 0; $i -lt 10; $i++) {
        Start-Sleep -Milliseconds 100
        $current = Get-CommitState
        if (![string]::Equals($ExpectedKey, $current.Key, [StringComparison]::Ordinal)) { throw 'Dialog or controls changed.' }
        $value = $current.Field.Current.Value
        if (![string]::Equals($value, $Text, [StringComparison]::Ordinal)) {
            if ($value -ceq '') { continue }
            throw 'Message readback mismatch. Review manually.'
        }
        if ($current.Enabled) {
            $current.Button.Invoke()
            return 'SUBMIT REQUESTED: verify draft removal and shared source in Studio.'
        }
    }
    throw 'Message or button not ready. Complete manually.'
}

if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT -or $PSVersionTable.PSEdition -ne 'Desktop') {
    throw 'Use Windows PowerShell 5.1 (powershell.exe) on the interactive Studio desktop.'
}
$caller = [Diagnostics.Process]::GetCurrentProcess()
$studios = @(Get-Process -Name RobloxStudioBeta,RobloxStudio -ErrorAction SilentlyContinue)
$studio = Select-Studio $studios $caller.SessionId $StudioProcessId
try {
    Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
    # Query only the elevation bit. Never request write access or elevate the helper.
    Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
public static class DevFlowAccess {
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern IntPtr OpenProcess(uint access, bool inherit, int pid);
    [DllImport("advapi32.dll", SetLastError=true)]
    static extern bool OpenProcessToken(IntPtr process, uint access, out IntPtr token);
    [DllImport("advapi32.dll", SetLastError=true)]
    static extern bool GetTokenInformation(IntPtr token, int kind, out int value, int length, out int used);
    [DllImport("kernel32.dll")]
    static extern bool CloseHandle(IntPtr handle);
    public static bool Elevated(int pid) {
        IntPtr process = OpenProcess(0x1000, false, pid); // PROCESS_QUERY_LIMITED_INFORMATION
        if (process == IntPtr.Zero) throw new Win32Exception(Marshal.GetLastWin32Error());
        try {
            IntPtr token;
            if (!OpenProcessToken(process, 8, out token)) throw new Win32Exception(Marshal.GetLastWin32Error());
            try {
                int value, used;
                if (!GetTokenInformation(token, 20, out value, 4, out used))
                    throw new Win32Exception(Marshal.GetLastWin32Error());
                return value != 0;
            } finally { CloseHandle(token); }
        } finally { CloseHandle(process); }
    }
}
'@
    $hostElevated = [DevFlowAccess]::Elevated($caller.Id)
    $studioElevated = [DevFlowAccess]::Elevated($studio.Id)
    Test-DesktopAccess ([Environment]::UserInteractive) $hostElevated $studioElevated
    if ($studio.MainWindowHandle -eq [IntPtr]::Zero) { throw 'No visible Studio window. Check the interactive desktop.' }
    $window = [System.Windows.Automation.AutomationElement]::FromHandle($studio.MainWindowHandle)
    if ($null -eq $window -or $window.Current.ProcessId -ne $studio.Id -or $studio.HasExited) {
        throw 'Cannot verify the Studio window owner. Check the desktop and target PID.'
    }
    if ($Mode -eq 'diagnose') {
        "READ ONLY: PID $($studio.Id) Session $($caller.SessionId) Elevated=$studioElevated UI Automation window readable. Commit controls untested."
        return
    }
} catch {
    $cause = $_.Exception.GetBaseException()
    if ($cause -is [UnauthorizedAccessException] -or $cause.HResult -eq -2147024891 -or
        ($cause -is [ComponentModel.Win32Exception] -and $cause.NativeErrorCode -eq 5)) {
        throw 'Windows denied access. Check desktop session, elevation and organization policy. Do not bypass policy.'
    }
    throw
}
if ($Mode -eq 'check') {
    $state = Get-CommitState
    if ($state.Field.Current.Value -cne '') { throw 'Message already populated. Review manually.' }
    "READY: PID $($studio.Id) DialogId $($state.Key)"
    return
}
if ($studio.Id -ne $StudioProcessId) { throw 'Studio PID changed.' }
$gate = [Threading.Mutex]::new($false, "Local\SkillRobloxDevFlowCommit-$StudioProcessId")
try {
    if (!$gate.WaitOne(0)) { throw 'A submission is already in progress.' }
    try { Invoke-ApprovedCommit $DialogId $Message }
    finally { $gate.ReleaseMutex() }
} finally {
    $gate.Dispose()
}
