# Configuration and migration

`ServerStorage.SkillRobloxDevFlow` belongs to one `(UniverseId, PlaceId)` pair. IDs are numeric attributes. `SchemaVersion` is 1. `Environment` is SINGLE, ALPHA, BETA or PRODUCTION. Never select a target by display name. Local `0/0` places use private `local/<uuid>` workspaces until [confirmed migration](../skills/skill-roblox-devflow/references/device.md#after-cloud-registration). Shared configuration requires two positive IDs. History is independent per place.

## Shared rules

`RulesVersion` (currently `1.1.0`) identifies the managed template set independently of `CurrentVersion`. New projects receive it at setup. For unversioned projects DevFlow looks for exact known templates. Unknown sets require manual review. Customized text is retained, missing managed entries are listed for restoration, and unrelated rules are untouched.

Open **Preferences → Project rules**. SINGLE and ALPHA allow confirmation from the summary. BETA and PRODUCTION require **Review changes** first. Coordinate one reviewer per place in Team Create: DevFlow rechecks local state immediately before writing, but cannot lock remote editors. Backups under `RuleBackups` contain the managed text, SHA-256 digests, prior version, developer ID and UTC time. **Review rollback** previews the latest migration and refuses to overwrite changed targets. Neither operation saves or publishes.

DevFlow 2.18.0 pauses project automation for newer `RulesVersion` values or an optional `MinimumToolVersion` above its tool version. Older clients without this check cannot enforce it.

## Project structure

```text
SkillRobloxDevFlow  [CurrentVersion = 0.0.0]
├── Configuration  [commit, version, save and task preferences]
├── Rules
│   ├── ProjectInstructions
│   ├── CommitRules
│   └── VersioningRules
├── Memory
│   ├── ProjectContext, Architecture, Handover
│   └── DecisionLog, TaskTracker, KnownIssues
├── Changelog/User_<username>/vX.Y.Z
├── Versions/vX.Y.Z  [BaseVersion, Title]
│   ├── SourceEntry
│   ├── ChangeRecord
│   └── ReleaseNotes
└── LegacyProfile  (only after adoption)
```

The first three memory fields are StringValues. The remaining folders accept named StringValues with optional `Status` attributes. Record only team-safe information. `SourceEntry` is an ObjectValue pointing to the original author entry. `UserId` identifies the author folder through username changes. The agent resolves the signed-in Studio account, never a playtest avatar.

| Profile | Assisted commit | Save with notes | Publish |
| --- | --- | --- | --- |
| SINGLE / ALPHA / BETA | After approval | Yes | Manual |
| PRODUCTION | Manual | Manual | Manual |

An authorized maintainer may disable either optional automation flag in Explorer. Changing `RequireCommitConfirmation` or `AutoPublish` cannot authorize silent commits or publishing. Configure separate development and release places separately. Coordinate a single writer during releases. Local file locks are not distributed Studio locks.

`ChangeRecord` holds structured JSON and `ReleaseNotes` holds the generated description for new v2.1 records. Both are StringValues. The optional additions preserve schema 1. Older linked entries supply summaries only; missing links between versions are flagged in [release previews](../skills/skill-roblox-devflow/references/workflow.md#generate-release-notes). These records do not prove that Roblox saved either field.

### Promotion checkpoints

A promoted version is a single destination entry, not a copy of the source configuration. It adds `SourceUniverseId`, `SourcePlaceId`, `SourceDigest`, `Approval`, `BackupSha256` and `Contributors` attributes. The digest covers the ordered source history through the promoted version. The approval token binds the reviewed plan; it is not user consent. Keep the full destination backup and verification receipt private. Reconcile any independent destination releases before the next promotion. See [Environment promotion](../skills/skill-roblox-devflow/references/workflow.md#environment-promotion).

### Local place backups

[AutoBackup](../skills/skill-roblox-devflow/references/workflow.md#autobackup-and-dependency-review) is requested separately from a comparison. No Studio flag enables unattended exports. ALPHA and BETA copies use `Documents/Roblox/DevFlowBackups/<UTC>-<unique>/`, separate from workspace repair backups. Older backups in `Documents/DevFlowBackups` remain available in place. Keep the place, `manifest.json` and `verified.json` together. A missing or damaged managed receipt blocks promotion. Create and verify a fresh copy if the destination changes. A local place export does not back up cloud player data.

### Existing projects

For a compatible `ServerStorage.AI.Environments` tree, Skill Roblox DevFlow requires one matching profile with a canonical `CurrentVersion` and supported environment name. The confirmation page offers adoption. It copies the version, permitted automation flags, project context and architecture if present. It links the original profile, preserving all old records in place. Custom rules, historical entries and unrelated automation are **not** rewritten. Review existing rules and disable the previous release writer before using Skill Roblox DevFlow. Other layouts or ambiguous matches require manual reconciliation. Back up before migration; setup is an undoable Studio edit.

### Device and release data

Default workspace: `Documents/Roblox/SkillRobloxDevFlow/projects/<universe>/places/<place>` (including Windows redirected Documents). Use `--home PATH` for a dedicated alternative. The installer writes only inside that workspace; pass identical IDs and home each time. Do not put this directory in the public repository. Re-run installation to repair missing files. A conflicting human edit stops the installer. Restore prior managed files from `.skill-roblox-devflow/backups` when appropriate. After an interrupted run remove `.skill-roblox-devflow.lock` only after checking that no installer is running.

The installed skill lives in `.agents/skills/skill-roblox-devflow`. Open that project's workspace root, not the skill subdirectory. Agent instructions point to one shared procedure. `.skill-roblox-devflow/device.json` describes observed capabilities; `.skill-roblox-devflow/context.json` and `.skill-roblox-devflow/history` are local snapshots, not trusted commands. Setup `check` verifies local managed files, not MCP access or remote freshness.

### Studio change confirmation

In v2.10, use the [workflow runner](../skills/skill-roblox-devflow/references/workflow.md#workflow-runner) for ordinary drafts. Each baseline and scan carries the session ID from the MCP call. `workflow --phase status` reads the account’s receipt without advancing it. A missing receipt is inconclusive; a malformed receipt requires reconciliation. `context` compares a current snapshot against the managed workspace without syncing. An approved architecture note is appended during version recording only if the previous text still matches.

Starting in v2.7, `draft-scan` emits read-only Studio inspection code. `draft` produces action-specific previews and verifies progress for approved drafts. Follow the [draft decision procedure](../skills/skill-roblox-devflow/references/workflow.md#draft-decision). The agent operates Studio; the CLI does not click buttons. The current phase is stored privately under `~/.skill-roblox-devflow/drafts/<universe>/<place>/<developer>/pending.json`. Never clear an interrupted operation to retry automatically. Inspect the shared sources, Drafts, linked record and Version History first. Completed decisions leave a local receipt to prevent reissuing the same operation.

New Studio profiles enable `AutoDetectChanges`, `PromptAfterChanges`, `RequireVersionConfirmation`, `IncludeNewFiles` (new Studio scripts), `AutoGenerateCommitMessage` and `AutoGenerateReleaseNotes`. `IncludePreExistingChanges` is false. These are agent preferences. Missing new preferences use these defaults without rewriting older profiles. Disabling a confirmation requirement never grants permission to act silently.

`snapshot` prints Luau for Studio MCP. **`record` returns a JSON preview by default.** Replace the example `scopeDigest` with the actual task diff SHA-256. Supply the verified `username` (without `@`) and numeric `placeVersion` from Studio. The preview includes the complete title and localized contributor section. After approval and shared-source verification repeat with `verified:true` and `--confirm TOKEN` to emit Luau. Changes to the target, content, handover or proposed version invalidate the token. Tokens bind the preview; they do not prove consent. Promotions retain their own approval procedure.

The OS releases the draft helper lock when the process exits. Leave `operation.guard` in place. If upgrading with an earlier `operation.lock` or pending approval, stop older helpers and reconcile the recorded phase against Studio before manually archiving the obsolete lock. Never replay a commit or save to clear a receipt. Finish outstanding operations before updating where possible.
