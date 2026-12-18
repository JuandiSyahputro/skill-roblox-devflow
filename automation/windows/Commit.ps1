#requires -Version 5.1
[CmdletBinding(PositionalBinding=$false)]
param(
    [ValidateSet('diagnose','check','submit','backup','experience')][string]$Mode = 'check',
    [int]$StudioProcessId,
    [string]$DialogId,
    [string]$Message,
    [string]$WindowTitle,
    [string]$CopyName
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

function Select-LocalStudio($Processes, $Session, $Title) {
    if ([string]::IsNullOrWhiteSpace($Title) -or $Title -match '[/\\\p{Cc}]') { throw 'Invalid local place name.' }
    $candidates = @($Processes | Where-Object {
        $_.SessionId -eq $Session -and [IO.Path]::GetFileName($_.MainWindowTitle) -ceq "$Title - Roblox Studio"
    })
    if ($candidates.Count -ne 1) { throw 'Cannot identify the local place.' }
    return $candidates[0].Id
}

function Get-ExperienceAction($Items, $CurrentTitle, $Title) {
    $save = @($Items | Where-Object { $_.Current.Name -ceq 'Save to Roblox' })
    if ($save.Count -ne 1 -or !$save[0].Current.IsEnabled -or
        @($Items | Where-Object { $_.Current.Name -ceq 'Save to File' }).Count -ne 1 -or
        [IO.Path]::GetFileName($CurrentTitle) -cne "$Title - Roblox Studio") { throw 'Check the local place.' }
    return $save[0]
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

function Get-FocusedDialog {
    $node = [System.Windows.Automation.AutomationElement]::FocusedElement
    $walker = [System.Windows.Automation.TreeWalker]::RawViewWalker
    for ($depth = 0; $depth -lt 64 -and $null -ne $node; $depth++) {
        if ($node.Current.ProcessId -ne $studio.Id) { break }
        if ($node.Current.ControlType -eq [System.Windows.Automation.ControlType]::Window) {
            return $node
        }
        $node = $walker.GetParent($node)
    }
    return $null
}

function Get-CommitDialog([switch]$Copy) {
    $titles = @('Commit Draft','Commit Drafts','Commit Scripts','Commit Script Changes')
    if ($Copy) { $titles = @('Download a Copy') }
    # Owned dialogs can appear under the Studio window or as desktop children.
    $filter = [System.Windows.Automation.PropertyCondition]::new(
        [System.Windows.Automation.AutomationElement]::ProcessIdProperty, [int]$studio.Id)
    $found = @{}
    foreach ($parent in @([System.Windows.Automation.AutomationElement]::RootElement, $window)) {
        foreach ($node in $parent.FindAll([System.Windows.Automation.TreeScope]::Children, $filter)) {
            if ($node.Current.ControlType -ne [System.Windows.Automation.ControlType]::Window -or
                $node.Current.ProcessId -ne $studio.Id -or
                $node.Current.Name -cnotin $titles) { continue }
            $pattern = Get-Pattern $node ([System.Windows.Automation.WindowPattern]::Pattern) 'WindowPattern'
            if ($pattern.Current.IsModal -and $node.Current.IsEnabled -and !$node.Current.IsOffscreen) {
                $found[(Get-ElementKey $node)] = $node
            }
        }
    }
    if ($found.Count -ne 1) { throw "Expected one matching Studio modal; found $($found.Count)." }
    return @($found.Values)[0]
}

function Test-DialogFocus($Dialog) {
    $focused = Get-FocusedDialog
    return ($null -ne $focused -and [System.Windows.Automation.Automation]::Compare($Dialog, $focused) -and
        [DevFlowAccess]::Foreground($Dialog.Current.NativeWindowHandle, $studio.Id))
}

function Request-DialogFocus($Dialog) {
    if ($studio.HasExited -or ![DevFlowAccess]::Activate($Dialog.Current.NativeWindowHandle, $studio.Id)) {
        throw 'Windows denied foreground activation. Complete the existing dialog manually.'
    }
    for ($i = 0; $i -lt 10; $i++) {
        if (Test-DialogFocus $Dialog) { return }
        Start-Sleep -Milliseconds 75
    }
    throw 'Dialog focus could not be verified.'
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

function Get-CommitState([switch]$AllowBackground) {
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
    if (![DevFlowAccess]::Owned($dialog.Current.NativeWindowHandle, $studio.Id)) { throw 'Invalid dialog owner.' }
    $foreground = Test-DialogFocus $dialog
    if (!$AllowBackground -and !$foreground) { throw 'Dialog focus changed.' }
    return [pscustomobject]@{ Key=$key; Field=$field; Button=$button; Enabled=$buttons[0].Current.IsEnabled
        Dialog=$dialog; Foreground=$foreground }
}

function Get-CopyState {
    if ($studio.HasExited -or $window.Current.Name -cne $WindowTitle) { throw 'Studio window changed.' }
    $dialog = Get-CommitDialog -Copy
    if (!(Test-DialogFocus $dialog)) { throw 'Copy dialog focus changed.' }
    $fields = @(Get-Controls $dialog ([System.Windows.Automation.ControlType]::Edit) |
        Where-Object { $_.Current.Name -cin 'File name:', 'File name' })
    $buttons = @(Get-Controls $dialog ([System.Windows.Automation.ControlType]::Button) |
        Where-Object { $_.Current.Name -ceq 'Save' -and $_.Current.AutomationId -eq '1' })
    if ($fields.Count -ne 1 -or $buttons.Count -ne 1 -or !$fields[0].Current.IsEnabled -or
        $fields[0].Current.IsPassword) { throw 'Ambiguous copy controls.' }
    $field = Get-Pattern $fields[0] ([System.Windows.Automation.ValuePattern]::Pattern) 'ValuePattern'
    if ($field.Current.IsReadOnly) { throw 'Read-only filename.' }
    $button = Get-Pattern $buttons[0] ([System.Windows.Automation.InvokePattern]::Pattern) 'InvokePattern'
    $key = @((Get-ElementKey $dialog), (Get-ElementKey $fields[0]), (Get-ElementKey $buttons[0])) -join ':'
    return [pscustomobject]@{ Key=$key; Field=$field; Button=$button; Dialog=$dialog; Enabled=$buttons[0].Current.IsEnabled }
}

function Complete-Copy($Target) {
    $first = Get-CopyState
    $expectedKey = $first.Key
    if ($first.Field.Current.Value -cne '' -or (Test-Path -LiteralPath $Target)) { throw 'Existing filename or target.' }
    $first.Field.SetValue($Target)
    $last = Get-CopyState
    if ($last.Key -cne $expectedKey -or !$last.Enabled -or $last.Field.Current.Value -cne $Target -or
        (Test-Path -LiteralPath $Target) -or !(Test-DialogFocus $last.Dialog)) { throw 'Copy controls or destination changed.' }
    $last.Button.Invoke()
}

function Invoke-LocalCopy {
    if ($CopyName -cnotmatch '\ADevFlow-[a-f0-9]{32}\.rbxl\z' -or [string]::IsNullOrWhiteSpace($WindowTitle) -or
        $window.Current.Name -cne $WindowTitle -or !$window.Current.IsEnabled -or $studio.HasExited) {
        throw 'Invalid export or Studio window.'
    }
    $docs = [Environment]::GetFolderPath('MyDocuments')
    if (!$docs -or !(Test-Path -LiteralPath $docs -PathType Container)) { throw 'Documents unavailable.' }
    $target = Join-Path $docs $CopyName
    Request-DialogFocus $window
    $kind = [System.Windows.Automation.ControlType]::MenuItem
    $menus = @(Get-Controls $window $kind | Where-Object { $_.Current.Name -ceq 'File' })
    if ($menus.Count -ne 1 -or !(Test-DialogFocus $window)) { throw 'Cannot identify File menu.' }
    $menu = Get-Pattern $menus[0] ([System.Windows.Automation.ExpandCollapsePattern]::Pattern) 'File menu'
    $menu.Expand()
    Start-Sleep -Milliseconds 200
    $items = @(Get-Controls $menus[0] $kind | Where-Object { $_.Current.Name -ceq 'Download a Copy' })
    if ($items.Count -ne 1 -or !$items[0].Current.IsEnabled -or $window.Current.Name -cne $WindowTitle -or
        ![DevFlowAccess]::Foreground($window.Current.NativeWindowHandle, $studio.Id)) { throw 'Cannot identify Download a Copy.' }
    $item = Get-Pattern $items[0] ([System.Windows.Automation.InvokePattern]::Pattern) 'Download a Copy'
    $item.Invoke()
    for ($i=0; $i -lt 40; $i++) {
        Start-Sleep -Milliseconds 100
        $focused = Get-FocusedDialog
        if ($null -ne $focused -and $focused.Current.Name -ceq 'Download a Copy') {
            Complete-Copy $target
            return "COPY REQUESTED: $CopyName"
        }
    }
    throw 'Inspect the existing export dialog manually.'
}

function Invoke-ApprovedCommit($ExpectedKey, $Text) {
    $state = Get-CommitState -AllowBackground
    if (![string]::Equals($ExpectedKey, $state.Key, [StringComparison]::Ordinal)) { throw 'Dialog or controls changed.' }
    if ($state.Field.Current.Value -cne '') { throw 'Message already populated. Review manually.' }
    if (!$state.Foreground) {
        Request-DialogFocus $state.Dialog
        $state = Get-CommitState
        if ($state.Key -cne $ExpectedKey) { throw 'Dialog or controls changed.' }
        if ($state.Field.Current.Value -cne '') { throw 'Message already populated. Review manually.' }
    }
    if (!(Test-DialogFocus $state.Dialog)) { throw 'Dialog focus changed.' }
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
            if (!(Test-DialogFocus $current.Dialog)) { throw 'Dialog focus changed.' }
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
if ($Mode -eq 'experience') {
    $StudioProcessId = Select-LocalStudio $studios $caller.SessionId $WindowTitle
}
$studio = Select-Studio $studios $caller.SessionId $StudioProcessId
try {
    Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
    # Query only the elevation bit. Never request write access or elevate the helper.
    Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
public static class DevFlowAccess {
    [DllImport("user32.dll")]
    static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint owner);
    [DllImport("user32.dll")]
    static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")]
    static extern bool SetForegroundWindow(IntPtr hwnd);
    public static bool Owned(int handle, int pid) {
        uint owner;
        return handle != 0 && GetWindowThreadProcessId(new IntPtr(handle), out owner) != 0 && owner == pid;
    }
    public static bool Foreground(int handle, int pid) {
        return Owned(handle, pid) && GetForegroundWindow() == new IntPtr(handle);
    }
    public static bool Activate(int handle, int pid) {
        return Owned(handle, pid) && SetForegroundWindow(new IntPtr(handle));
    }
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
if ($Mode -eq 'experience') {
    $kind = [System.Windows.Automation.ControlType]::MenuItem
    $file = @(Get-Controls $window $kind | Where-Object { $_.Current.Name -ceq 'File' })
    if ($file.Count -ne 1 -or !(Test-DialogFocus $window)) { throw 'Focus the local Studio place.' }
    $menu = Get-Pattern $file[0] ([System.Windows.Automation.ExpandCollapsePattern]::Pattern) 'File menu'
    $menu.Expand()
    Start-Sleep -Milliseconds 200
    $items = @(Get-Controls $file[0] $kind)
    $save = Get-ExperienceAction $items $window.Current.Name $WindowTitle
    $action = Get-Pattern $save ([System.Windows.Automation.InvokePattern]::Pattern) 'Save to Roblox'
    if ($studio.HasExited -or $save.Current.ProcessId -ne $studio.Id -or
        !$save.Current.IsEnabled -or $save.Current.IsOffscreen -or
        [IO.Path]::GetFileName($window.Current.Name) -cne "$WindowTitle - Roblox Studio" -or
        ![DevFlowAccess]::Foreground($window.Current.NativeWindowHandle, $studio.Id)) { throw 'Check the local place.' }
    $action.Invoke()
    'DIALOG REQUESTED'
    return
}
if ($Mode -eq 'check') {
    $state = Get-CommitState -AllowBackground
    if ($state.Field.Current.Value -cne '') { throw 'Message already populated. Review manually.' }
    "READY: PID $($studio.Id) DialogId $($state.Key)"
    return
}
if ($studio.Id -ne $StudioProcessId) { throw 'Studio PID changed.' }
$gate = [Threading.Mutex]::new($false, "Local\SkillRobloxDevFlowCommit-$StudioProcessId")
try {
    if (!$gate.WaitOne(0)) { throw 'A submission is already in progress.' }
    try {
        if ($Mode -eq 'backup') { Invoke-LocalCopy }
        else { Invoke-ApprovedCommit $DialogId $Message }
    }
    finally { $gate.ReleaseMutex() }
} finally {
    $gate.Dispose()
}
