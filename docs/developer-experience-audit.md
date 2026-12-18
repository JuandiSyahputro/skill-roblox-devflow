# Developer experience audit

## After v2.11.0: local intake and backup operations

| Task | Previous route | Development checkout |
| --- | --- | --- |
| Configured draft intake with a fresh snapshot | `check`, `context`, `workflow --phase status` | `context --developer D` verifies the workspace and returns its version, delta, base and scoped status together |
| Review a scoped change | Runner and lower-level instructions overlap | One runner preview and one decision for eligible combined actions; no second adapter |
| Find rollback candidates | Inspect each directory and reconcile manifest, receipt and file | One `backups` report; checks still read each matching file |
| Prepare local recovery | Manually copy and recheck the chosen file | One `recover` command bound to the selected ID, profile, place and checksum |

**Measurement:** macOS arm64, 11 alternating pairs of Python `-B` subprocess runs, temporary installed workspace, synthetic ALPHA snapshot with empty memory, no prior snapshot or receipt. Median elapsed time was **435.7 ms → 142.8 ms** for the three-command intake versus combined intake. Captured stdout was **365 → 291 bytes** (the old path length varies). These are local command measurements, not Studio timings or model token counts.

Use the relevant reference section rather than replaying the full workflow in chat. Keep plans and hashes private. A recovery question still uses standalone status; a changed account, session, scope or live state requires fresh evidence. Separate export, promotion and destination commit decisions remain independent.

**Validation boundary:** Synthetic file tests cover retention ties, corrupt and pending copies, scope isolation and independent recovery. PowerShell simulations on macOS exercise the submission decision, including changed controls and lost focus. Windows desktop verification still needs a disposable Studio place: check the exact menu and modal, Documents path, single export, manual fallback and separate reopen before treating native export as stable.

## v2.8.1 → v2.9.0

**Decision:** Make it possible to start work without repeating onboarding. Keep the verification needed for the particular operation. A developer who only wants to read release notes should not have to diagnose script drafts.

## Evidence and limits

Baseline: v2.8.1, macOS. The live wizard showed **Device setup** and **Drafts Mode: Unverified** on a configured cloud place whose local workspace passed verification. The update page reported v2.8.1, Enter selected the full agent prompt without the companion, and Back restored focus. Earlier live tests covered scoped commits and a one-module ALPHA → BETA promotion.

The counts below are walkthroughs of the shipped screens and agent instructions, not timings, user averages or a Windows usability study. Count one button activation (mouse or keyboard) as one wizard action, starting on the relevant home screen. A handoff means sending a prompt from Studio to chat. With manual copying, each handoff adds Copy, switch to chat, Paste and Send; returning to the wizard adds another switch. **Select prompt** is already counted. Exclude scrolling, focus movement, opening the toolbar, permissions, retries and agent-operated checks. Approval counts are separate from wizard actions.

## v2.13.0 candidate updates

**AutoCommit & AutoSave → Select combined prompt** takes two wizard actions and one chat handoff. Individual prompts follow on the same page. Approval is separate. **Check this device** lists the requirements above the workspace prompt. **Team Create** reads the two Studio settings through the optional collaboration companion. Draft readiness is still verified separately before edits. The baseline and proposed layout below describe the earlier design.

## v2.8.1 baseline journeys

| Developer and goal | Wizard actions | Chat handoffs | Other work or interruption |
|---|---:|---:|---|
| First-time user: install with the agent | 0 | 0 from Studio | Send the install request, restart Studio, connect MCP and request a session list. Permissions and installation review vary by machine. |
| First-time user: unpublished place | 2 | 1 | Continue developing locally → Select prompt. Save the place file separately and keep the workspace path. |
| First-time user: configure a new cloud place, then complete the guided agent checks | 12 | 2 | Use this place → environment → Confirm setup, then the 9 actions below. Project setup writes shared configuration. |
| Joining a configured team: guided checks via agent | 9 | 2 | Check Drafts Mode → Ask my agent to check → Select prompt → Back → report result → Connect your agent → Select prompt → Review setup → Finish. The second prompt asks for the first check again. |
| Joining a configured team: direct device-only path | 4 | 1 | Connect your agent → Select prompt → Review setup → Finish device setup only. Already possible, but the UI emphasizes the longer route. |
| Returning developer: acknowledged place, ordinary work from chat | 0 | 0 | No wizard required. A new edit request starts in chat. One combined approval for eligible task-owned drafts and versioning. |
| Returning developer: installed workspace, unacknowledged reminder | 1 per dismissal | 0 | Remind me next time closes the panel without completing onboarding. |
| Team member: review pre-existing drafts | 2 | 1 | Review script drafts → Select prompt. Identify existing paths in chat and approve the reviewed scope separately. |
| Owner: preview release notes | 3 | 1 | Release Manager → Preview release notes → Select prompt. No save approval needed. |
| Owner: preview promotion | 3 | 1 | Release Manager → Compare → Select prompt. Open both places. A preview stops here. |
| Owner: proceed with a scripted ALPHA → BETA promotion | Same initial 3 | Same initial 1 | Export a full destination backup; verify it separately. Approve the transfer, then the exact destination draft. One consolidated checkpoint. Production commits and saves remain manual. |

The first-time cloud total excludes machine installation. The 9-action route is an illustrated path, not a requirement. When the team has just enabled drafts, everyone leaving and rejoining is a separate interruption; no UI shortcut can establish that it happened.

## Findings and proposed changes

### P0 — Distinguish three different facts

1. **Project configured** comes from inspecting the shared project and matching both IDs. It does not prove anything about the current computer.
2. **Setup acknowledged** is a local preference keyed by universe, place and Studio account. Only the Finish action sets it. The workspace updater does not. A missing acknowledgment does not mean installation failed, and an existing acknowledgment does not prove the files are current.
3. **Drafts session** is temporary. Reopening the panel calls `device(root)` without the manual status. The startup test explicitly expects this reset. The plugin cannot infer the agent's latest result from a pasted prompt.

The observed BETA screen is consistent with a missing acknowledgment. It does **not** establish that an upgrade erased settings. Preserve the existing keys. Do not derive device health from a dismissal or cache permission to edit across sessions.

### P0 — Remove the duplicate setup request

For a valid configured place, show **Project overview** on manual open. Keep quiet startup for acknowledged places. For an unacknowledged place, show a compact first-run section on the overview: **Check this device** → **Select prompt** → **Done on this device** after reviewing the agent's report. Explain that Done hides the reminder for this account and place. Keep a separate dismissal option.

The single prompt checks identity, workspace and tool versions, then reports Team Create, Drafts Mode and restart evidence separately. If files are missing or conflict, present the specific repair path and scope before changing them. If the developer already has a current report, let them acknowledge directly. Keep a dedicated Drafts check available, especially after a settings change.

**Target:** 9 → 3 wizard actions and 2 → 1 handoffs for the guided team path; 12 → 6 actions for a new cloud project. These are design targets, not measured improvements. Recheck session readiness at edit and commit boundaries.

### P1 — Put the next relevant action first

Illustrative returning-user view, using synthetic data:

```text
Project overview                         ALPHA · v0.4.2
Setup reminder dismissed                 Check this device
Drafts: not checked this session         Check drafts

Review script drafts       Release Manager
Device setup               DevFlow updates
```

Use neutral styling for a check that has not run. Show a warning when drafts are off, restart is pending or an edit is blocked. Label manual answers as manual. Show **Workspace verified** only with fresh matching evidence; otherwise keep the verification result in chat. No new companion dependency or shared game metadata. Make **Back to device setup** return to a correctly named overview. Keep the environment and game version distinct from the installed tool version.

### P1 — Make scope and recovery obvious

- **Existing drafts:** show the selected paths and excluded draft count in the approval preview. Keep task-created and pre-existing changes distinct. Never default to all drafts.
- **Interrupted work:** report the last verified phase, the uncertain step and the next read-only check. Example: “Commit requested. Check Drafts and shared source before continuing.” Do not turn an uncertain submission into a Retry button.
- **Promotion:** show “Compare → Verify backup → Approve transfer → Review destination scripts if needed → Verify save.” Explain the two approvals before transfer. Label PRODUCTION manual actions up front.
- **Errors:** replace generic reopen advice with the exact failing check, what remains safe to do and one next action. Keep raw diagnostics available separately.

### P2 — Language and keyboard consistency

The plugin's wizard strings and generated prompts are English; the agent workflow already accommodates Indonesian. Start with paired English/Indonesian strings for setup, status, recovery and approval labels. Preserve technical names and IDs. Keep manual prompt selection first, keyboard focus on return, and no localhost request for manual copy. Test long labels in a narrow dock.

## Acceptance checks before release

| Scenario | Expected outcome |
|---|---|
| New developer on a configured place | One guided prompt; no repeated project creation or duplicate Drafts question. |
| Workspace present, acknowledgment absent | Acknowledge directly after a current report. Reopening the same place/account after restart does not repeat onboarding. |
| Acknowledged place with missing or outdated files | No false “verified” badge. Agent preflight identifies the mismatch; no silent overwrite. |
| Account, place, universe or session changes | Do not carry a previous session's readiness or apply an old action to a new target. |
| Drafts off, restart pending, or uncertain | Read-only tools remain reachable. Draft-dependent actions wait for fresh evidence. |
| Unpublished place or unavailable companion | Local onboarding works without cloud IDs. Enter selects the entire prompt without a background service. |
| Pre-existing unrelated draft or interrupted commit | Only approved paths are touched; no duplicate submission. |
| Release preview or promotion | Preview is read-only. Backup, separate script approval, single save and manual production controls remain intact. |

Run the existing wizard simulation plus a successful Finish → restart → reopen test, an account-switch test and a missing-workspace test. In disposable Studio places, record actual activations, chat handoffs, approvals, unexpected prompts and recovery steps separately on macOS and Windows. Compare against the table before claiming a reduction.

## Evidence map

- [Installation](../INSTALL.md) and [first project](../README.md#your-first-project): machine setup, MCP connection and recommended onboarding route.
- [Wizard](../studio-plugin/src/init.server.luau): `agentPrompt`, `key`, `releaseManager`, `device`, `show` and `refresh`.
- [Startup simulation](../tests/startup.luau): selection, navigation, update routes, manual status reset and account switch.
- [Device preflight](../skills/skill-roblox-devflow/references/device.md) and [workflow](../skills/skill-roblox-devflow/references/workflow.md): workspace verification, approvals, recovery and promotion.
