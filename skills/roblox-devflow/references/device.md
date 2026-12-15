# First installation and handover

Use the reviewed release package or source checkout. Never synthesize personal paths or install permissions. Run from the tool root with Python 3.9+ (`python3` on macOS, `py -3` on Windows). Replace U and P with verified positive IDs. The wizard cannot silently install desktop software.

1. `python3 installer/setup.py doctor` reports the OS, commands on PATH and manual checks. Verify MCP and agent permissions separately. Explain missing prerequisites in the user's language.
2. With device setup authorized: `python3 installer/setup.py install --universe U --place P`. Open the printed project folder in the agent. It contains the skill, instructions for compatible agents and per-device diagnostics. Preserve customized files. If blocked by OneDrive/iCloud redirects or junctions, choose an explicit local `--home PATH` and use it consistently. Keep this directory private.
3. `python3 installer/setup.py check --universe U --place P` verifies managed files and reports the local base hash or `empty`. Refresh with the workflow's snapshot procedure. Verify the final check before marking device setup complete in the plugin. Acknowledgment is local to this Studio account and place, not proof of permissions.
4. For macOS, permit the actual agent host under Accessibility and Automation → System Events. Windows requires Windows PowerShell 5.1 at Studio's privilege level, an unlocked desktop and team-approved execution policy. Test with `powershell.exe -NoProfile -NonInteractive -Mta -File automation/windows/Test-Commit.ps1`. It uses simulated controls. If either integration is unavailable use manual commit. Never bypass OS controls.
5. Ask a fresh session in the workspace for environment, version, unresolved risks and handover. Check against Studio. Do not claim support for clients you haven't tested.

## Native dialog fallback

Only for a newly initiated explicitly approved commit with verified scope that MCP cannot submit. Match SHA-256 of the local helper with the reviewed manifest beside SKILL.md. Independently confirm one Studio process, PID, correct place and focused English modal. Never automate a previous or ambiguous operation. Keep Studio focused and run in the background with a 15-second process timeout. Pass arguments literally, never interpolate generated text into shell code.

| OS | Read-only check | Submit once, immediately after READY |
|---|---|---|
| macOS | `osascript automation/macos/Commit.applescript check` | `osascript automation/macos/Commit.applescript submit PID MESSAGE` |
| Windows | `powershell.exe -NoProfile -NonInteractive -Mta -File automation/windows/Commit.ps1 -Mode check` | `powershell.exe -NoProfile -NonInteractive -Mta -File automation/windows/Commit.ps1 -Mode submit -StudioProcessId PID -DialogId TOKEN -Message MESSAGE` |

Require exit code 0, READY and a matching PID. TOKEN is the exact DialogId returned on Windows. Refuse unsupported controls, focus changes or existing text. On failure or timeout provide the message for manual completion. Do not retry. SUBMIT REQUESTED is not confirmation: verify through Studio.
