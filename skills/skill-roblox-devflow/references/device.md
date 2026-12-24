# First installation and handover

Use the reviewed release package or source checkout. Never synthesize personal paths or install permissions. Run from the tool root with Python 3.9+ (`python3` on macOS, `py -3` on Windows). Replace U and P with verified positive IDs. The wizard cannot silently install desktop software.

1. `python3 installer/setup.py doctor` reports the OS, commands on PATH and manual checks. Verify MCP and agent permissions separately. Explain missing prerequisites in the user's language.
2. With device setup authorized: `python3 installer/setup.py install --universe U --place P`. Open the printed project folder in the agent. It contains the skill, instructions for compatible agents and per-device diagnostics. Preserve customized files. If blocked by OneDrive/iCloud redirects or junctions, choose an explicit local `--home PATH` and use it consistently. Keep this directory private.
3. `python3 installer/setup.py check --universe U --place P` verifies managed files and reports the local base hash or `empty`. Refresh with the workflow's snapshot procedure. Verify the final check before marking device setup complete in the plugin. Acknowledgment is local to this Studio account and place, not proof of permissions.
4. For macOS, permit the actual agent host under Accessibility and Automation → System Events. Windows requires Windows PowerShell 5.1 at Studio's privilege level, an unlocked desktop and team-approved execution policy. Test with `powershell.exe -NoProfile -NonInteractive -Mta -File automation/windows/Test-Commit.ps1`. It uses simulated controls. If either integration is unavailable use manual commit. Never bypass OS controls.
5. Ask a fresh session in the workspace for environment, version, unresolved risks and handover. Check against Studio. Do not claim support for clients you haven't tested.

For **Check this device**, verify the target, account, workspace version and affected files. If the workspace needs setup or repair, ask before writing. Keep the [Drafts Mode check](workflow.md#verify-drafts-mode) separate and perform it before editing and submitting drafts.

After workspace verification, **Done on this device** or **Already checked — dismiss reminder** hides the local reminder for that account and place. Neither verifies the session. If draft readiness is uncertain, report the blocker. The wizard resets manual answers on reopen.

## Smart Updater

From the installed user-level skill or a reviewed v2.5.0+ package, run `python3 bootstrap/update.py --check` to compare the installation with the official stable release. On Windows use `py -3`. For an approved upgrade, run without `--check` and confirm the version and scope. Use `--global-only` unless the developer wants all default managed workspaces refreshed too. Custom locations require separate workspace preflight. Only direct installation from Studio needs the companion. Restart Studio and the agent after verification, plus the companion if in use.

## Local companion setup

File verification does not start the helper. Start a manual session or use the optional launcher, then choose **Enable companion** in each place. **Close for now** hides setup without bypassing the paired place and clipboard checks. Reopen from Plugins to connect. The standalone plugin supports manual mode only.

If `py -3 --version` fails on Windows, check `python --version`. With Python 3.9+, substitute `python` for `py -3` throughout this guide, including `python automation\clipboard.py --places-session`.

With explicit developer consent, run `python3 automation/clipboard.py --enable-on-demand` on macOS or `py -3 automation\clipboard.py --enable-on-demand` on Windows from the verified installed skill folder. This registers a per-user LaunchAgent on macOS or a Windows Startup app named **Skill Roblox DevFlow**. The Windows launcher starts immediately and at sign-in, keeping localhost:48764 available between worker sessions. Remove either registration with `--disable-on-demand` from the same installation before uninstalling. For manual startup use `python3 automation/clipboard.py --places-session` (`py -3 automation\clipboard.py --places-session` on Windows) and retry within three minutes on localhost:48763. Never expose the pairing key. The session expires about one minute after the last connected place stops renewing. Manual `--places` needs Ctrl+C.

## Workspace preflight

From the reviewed **user-level installation** or current release checkout, use `python3 installer/setup.py context --universe U --place P --developer D --input SNAPSHOT` when a fresh snapshot and verified account are available. This includes managed-file verification and scoped receipt status. Otherwise use `python3 installer/setup.py check --universe U --place P`. Use `--home` for custom roots. If only a workspace copy is available, report its version and that freshness is unknown. Do not use the game's `CurrentVersion` as the tool version.

Report missing, outdated, newer or conflicting files. For a check only, stop at reporting. For authorized device setup or upgrade, use `install` from the same reviewed root with identical IDs and storage options, then repeat `check`. Never downgrade or overwrite local edits. Continue read-only Studio checks independently; don't run stale workspace automation. A tool upgrade does not change the game's version or require a save.

## Local onboarding

For verified `0/0` places explain that no cloud registration is needed for local development. Ask only for choices not already made. Indonesian: **Buat experience di Roblox / Lanjut secara lokal / Buka experience yang sudah ada / Batal**.

- **Create:** Enter the experience name, choose a personal or group owner and select the intended environment. **Create** shows the details for Studio File → Publish. Only the developer publishes. Confirm the owner and private access in Studio; group membership alone does not establish publishing rights. After creation recheck both IDs directly and show the pair before cloud setup. Review the environment before confirming setup.
- **Local → Start a new workspace:** The managed `--places` companion requests **File → Save to Roblox** in the foreground unpublished place. No catalog window is needed. If unavailable, guide the developer to the same menu manually. Leave Name, Creator, Team Create, Data Sharing and Save to the developer. After cancellation choose Back. Once both IDs are positive, hide the start button. On a clean cloud place, open the environment choices and **Help** after companion setup. **Back** shows the current place details. Verify both IDs, review the environment and wait for **Confirm setup** before creating rules. Reuse matching configurations and preserve legacy review, existing memory and separate workspace migration.
- **Offline notes or Resume a workspace:** Have the developer save a local place file. For a new offline workspace requested in chat run `python3 installer/setup.py local` once. Report the printed folder and its 32-character ID. Open that workspace; keep notes in `HANDOVER.md`. The workspace does not save the Studio file. To resume, confirm the exact folder with the developer and run `python3 installer/setup.py local --local-id ID`. Never infer identity from `Place1` or `0/0`. No Team Create commits, versioning or cloud saves in local mode.
- **Existing:** Save local work first. For the paired plugin, keep one separate Studio Start Page open with the same account. Verify the helper checksum and, with consent, run `python3 automation/clipboard.py --places` (`py -3 automation\clipboard.py --places` on Windows) instead of update mode. Select owner, experience and place. Only **Open** requests the window switch. Leave Studio save prompts to the developer. Check the terminal and refresh Studio sessions to verify both destination IDs. Never repeat an uncertain request. For standalone or unavailable automation, open manually from Studio Home.
- **Cancel:** Stop immediately without changes.

### After cloud registration

When the agent next sees a selected cloud place, check whether the current workspace is under `local/` or the developer identifies an earlier local workspace. Do not scan or automatically select unrelated folders. Confirm the original local ID and the intended experience, place and environment. Review the live configuration and any existing history. Close apps holding the source folder; run from the global skill or reviewed package outside the moving workspace.

Run `python3 installer/setup.py migrate --local-id ID --universe U --place P` with the original `--home` if applicable. Show the preview and ask explicit permission to move this folder to this exact destination. Recheck Studio IDs, then repeat with `--confirm TOKEN` from the preview. Stop on any conflict; never merge or overwrite. Open the new folder and run `check` before normal cloud onboarding and sync. The retained `local.json` records provenance only. Do not upload private notes or assume the place itself was transferred.

## Prompt selection and optional update companion

Use **Copy** below the desired prompt. Wait for **Copied!** or click the prompt and press ⌘C or Ctrl+C for manual copy. **Download Now → Install Now** uses the paired helper in update mode. Verify `automation/clipboard.py` against the local manifest. With developer consent run `python3 automation/clipboard.py` (Windows: `py -3 automation\clipboard.py`) from the skill root for the update. Ctrl+C stops it. Never print or share the pairing key.

## Read-only permission diagnostics

During cloud device setup, on permission questions and before initiating AutoCommit, check the local helper SHA-256 against the reviewed manifest. Run the appropriate `diagnose` from the tool root with a 15-second timeout. This does not require an open commit dialog and must not click, type or submit. Use the actual agent host and desktop. Never infer a permission denial from the number of Studio processes.

- Windows: `powershell.exe -NoProfile -NonInteractive -Mta -File automation/windows/Commit.ps1 -Mode diagnose -StudioProcessId PID`. Check Windows PowerShell 5.1, interactive session, elevation parity and UI Automation access to the matching window. If a policy prevents scripts, Add-Type or UI Automation, report the actual failure and use manual completion. For an elevation mismatch use both applications as the same standard user. Never bypass execution policy or request administrator access as a workaround.
- macOS: use `osascript -l JavaScript automation/macos/Commit.js diagnose PID` for the independently verified target. This reads Accessibility directly; System Events may list no windows even when the modal is accessible. Use the legacy `osascript automation/macos/Commit.applescript diagnose` only for PID discovery. Before opening Commit require a readable window and `modal=false`. Resolve an existing modal first. Report the actual error; an empty window list is not evidence of a permission denial.

Omit the PID argument or `-StudioProcessId PID` for discovery. Multiple candidates require an independently verified OS PID. Match the selected MCP Edit session, IDs and account to its window (for example, have the developer focus the verified place and confirm the foreground process). Never infer the mapping from a process name, window title, list order or MCP UUID alone. If ambiguous, stop native automation. Do not ask the user to close unrelated sessions by default. A readable window does not prove writable controls. Report diagnostics separately from READY.

## Local copy permissions

For [AutoBackup](workflow.md#autobackup-and-dependency-review), verify the platform helper checksum and use the same PID and read-only permission checks above. Capture the exact current window title, including the active script tab if present. Only the requested export may activate Studio and use **Download a Copy**. Experimental Windows support requires an English File menu, a focused **Download a Copy** modal, an empty **File name** field and a standard **Save** button. The helper supplies a unique absolute path under Documents. If controls, language or permissions differ, inspect the existing dialog and complete manually.

## Native dialog fallback

Only for a newly initiated explicitly approved commit with verified scope that MCP cannot submit. Match SHA-256 of the local helper with the reviewed manifest beside SKILL.md. Independently confirm the same verified Studio PID, correct place and English modal. Follow any stricter project rules, including single-instance requirements. Never automate a previous or ambiguous operation. Run in the background with a 15-second process timeout. Pass arguments literally, never interpolate generated text into shell code.

On both platforms, READY may refer to a background dialog. `check` never changes focus. Only `submit` may request focus once for the verified Studio target. Windows binds the request to the exact DialogId and owning PID. Both helpers recheck the modal, controls and foreground before writing and pressing. If Windows denies activation, report that denial and request manual completion of the existing dialog. Never force focus or retry.

| OS | Read-only check | Submit once, immediately after READY |
|---|---|---|
| macOS | `osascript -l JavaScript automation/macos/Commit.js check PID` | `osascript -l JavaScript automation/macos/Commit.js submit PID MESSAGE` |
| Windows | `powershell.exe -NoProfile -NonInteractive -Mta -File automation/windows/Commit.ps1 -Mode check -StudioProcessId PID` | `powershell.exe -NoProfile -NonInteractive -Mta -File automation/windows/Commit.ps1 -Mode submit -StudioProcessId PID -DialogId TOKEN -Message MESSAGE` |

Require exit code 0, READY and a matching PID. TOKEN is the exact DialogId returned on Windows. On macOS `active` is AppKit and `frontmost` is Accessibility. If they disagree at check time, stop. After requesting activation once, the helper allows up to one second for both to agree before editing. Refuse unsupported controls, focus changes or existing text. On failure or timeout provide the message for manual completion. Do not retry. SUBMIT REQUESTED is not confirmation: verify through Studio.
