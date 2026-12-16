# First installation and handover

Use the reviewed release package or source checkout. Never synthesize personal paths or install permissions. Run from the tool root with Python 3.9+ (`python3` on macOS, `py -3` on Windows). Replace U and P with verified positive IDs. The wizard cannot silently install desktop software.

1. `python3 installer/setup.py doctor` reports the OS, commands on PATH and manual checks. Verify MCP and agent permissions separately. Explain missing prerequisites in the user's language.
2. With device setup authorized: `python3 installer/setup.py install --universe U --place P`. Open the printed project folder in the agent. It contains the skill, instructions for compatible agents and per-device diagnostics. Preserve customized files. If blocked by OneDrive/iCloud redirects or junctions, choose an explicit local `--home PATH` and use it consistently. Keep this directory private.
3. `python3 installer/setup.py check --universe U --place P` verifies managed files and reports the local base hash or `empty`. Refresh with the workflow's snapshot procedure. Verify the final check before marking device setup complete in the plugin. Acknowledgment is local to this Studio account and place, not proof of permissions.
4. For macOS, permit the actual agent host under Accessibility and Automation → System Events. Windows requires Windows PowerShell 5.1 at Studio's privilege level, an unlocked desktop and team-approved execution policy. Test with `powershell.exe -NoProfile -NonInteractive -Mta -File automation/windows/Test-Commit.ps1`. It uses simulated controls. If either integration is unavailable use manual commit. Never bypass OS controls.
5. Ask a fresh session in the workspace for environment, version, unresolved risks and handover. Check against Studio. Do not claim support for clients you haven't tested.

During cloud setup run the [Drafts Mode check](workflow.md#verify-drafts-mode). Device installation and draft readiness are separate. If disabled or uncertain, report the blocker and use **Finish device setup only**. The wizard's manual answer is temporary.

## Workspace preflight

Run `python3 installer/setup.py check --universe U --place P` from the reviewed **user-level installation** or current release checkout, not the project's own copy. Use the verified storage location, including `--home` for custom roots. If only a workspace copy is available, report its version and that freshness is unknown. Do not use the game's `CurrentVersion` as the tool version.

Report missing, outdated, newer or conflicting files. For a check only, stop at reporting. For authorized device setup or upgrade, use `install` from the same reviewed root with identical IDs and storage options, then repeat `check`. Never downgrade or overwrite local edits. Continue read-only Studio checks independently; don't run stale workspace automation. A tool upgrade does not change the game's version or require a save.

## Local onboarding

For verified `0/0` places explain that no cloud registration is needed for local development. Ask only for choices not already made. Indonesian: **Buat experience di Roblox / Lanjut secara lokal / Buka experience yang sudah ada / Batal**.

- **Create:** Guide the developer through Studio File → Publish to create a new private experience. Only the developer publishes. After creation recheck both IDs directly and show the pair before cloud setup.
- **Local:** Have the developer save a local place file. For a new workspace run `python3 installer/setup.py local` once. Report the printed folder and its 32-character ID. Open that workspace; keep notes in `HANDOVER.md`. The workspace does not save the Studio file. To resume, confirm the exact folder with the developer and run `python3 installer/setup.py local --local-id ID`. Never infer identity from `Place1` or `0/0`. No shared rules, commits, versioning, snapshots or cloud saves in local mode.
- **Existing:** Have the developer preserve their work and open the intended experience. Refresh Studio sessions and verify the selected IDs.
- **Cancel:** Stop immediately without changes.

### After cloud registration

When the agent next sees a selected cloud place, check whether the current workspace is under `local/` or the developer identifies an earlier local workspace. Do not scan or automatically select unrelated folders. Confirm the original local ID and the intended experience, place and environment. Review the live configuration and any existing history. Close apps holding the source folder; run from the global skill or reviewed package outside the moving workspace.

Run `python3 installer/setup.py migrate --local-id ID --universe U --place P` with the original `--home` if applicable. Show the preview and ask explicit permission to move this folder to this exact destination. Recheck Studio IDs, then repeat with `--confirm TOKEN` from the preview. Stop on any conflict; never merge or overwrite. Open the new folder and run `check` before normal cloud onboarding and sync. The retained `local.json` records provenance only. Do not upload private notes or assume the place itself was transferred.

## Native dialog fallback

Only for a newly initiated explicitly approved commit with verified scope that MCP cannot submit. Match SHA-256 of the local helper with the reviewed manifest beside SKILL.md. Independently confirm one Studio process, PID, correct place and focused English modal. Never automate a previous or ambiguous operation. Keep Studio focused and run in the background with a 15-second process timeout. Pass arguments literally, never interpolate generated text into shell code.

| OS | Read-only check | Submit once, immediately after READY |
|---|---|---|
| macOS | `osascript automation/macos/Commit.applescript check` | `osascript automation/macos/Commit.applescript submit PID MESSAGE` |
| Windows | `powershell.exe -NoProfile -NonInteractive -Mta -File automation/windows/Commit.ps1 -Mode check` | `powershell.exe -NoProfile -NonInteractive -Mta -File automation/windows/Commit.ps1 -Mode submit -StudioProcessId PID -DialogId TOKEN -Message MESSAGE` |

Require exit code 0, READY and a matching PID. TOKEN is the exact DialogId returned on Windows. Refuse unsupported controls, focus changes or existing text. On failure or timeout provide the message for manual completion. Do not retry. SUBMIT REQUESTED is not confirmation: verify through Studio.
