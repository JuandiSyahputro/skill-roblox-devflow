# Configuration and migration

`ServerStorage.DevFlow` belongs to one `(UniverseId, PlaceId)` pair. IDs are numeric attributes. `SchemaVersion` is 1. `Environment` is SINGLE, ALPHA, BETA or PRODUCTION. Never select a target by display name. Local `0/0` places use private `local/<uuid>` workspaces until [confirmed migration](../skills/roblox-devflow/references/device.md#after-cloud-registration). Shared configuration requires two positive IDs. History is independent per place.

```text
DevFlow  [CurrentVersion = 0.0.0]
├── Configuration  [AutoCommitScripts, RequireCommitConfirmation, AutoSaveWithNotes, AutoPublish]
├── Rules
│   ├── ProjectInstructions
│   ├── CommitRules
│   └── VersioningRules
├── Memory
│   ├── ProjectContext, Architecture, Handover
│   └── DecisionLog, TaskTracker, KnownIssues
├── Changelog/User_<username>/vX.Y.Z
├── Versions/vX.Y.Z/SourceEntry
└── LegacyProfile  (only after adoption)
```

The first three memory fields are StringValues. The remaining folders accept named StringValues with optional `Status` attributes. Record only team-safe information. `SourceEntry` is an ObjectValue pointing to the original author entry. `UserId` identifies the author folder through username changes. The agent resolves the signed-in Studio account, never a playtest avatar.

| Profile | Assisted commit | Save with notes | Publish |
| --- | --- | --- | --- |
| SINGLE / ALPHA / BETA | After approval | Yes | Manual |
| PRODUCTION | Manual | Manual | Manual |

An authorized maintainer may disable either optional automation flag in Explorer. Changing `RequireCommitConfirmation` or `AutoPublish` cannot authorize silent commits or publishing. Configure separate development and release places separately. Coordinate a single writer during releases. Local file locks are not distributed Studio locks.

### Existing projects

For a compatible `ServerStorage.AI.Environments` tree, DevFlow requires one matching profile with a canonical `CurrentVersion` and supported environment name. The confirmation page offers adoption. It copies the version, permitted automation flags, project context and architecture if present. It links the original profile, preserving all old records in place. Custom rules, historical entries and unrelated automation are **not** rewritten. Review existing rules and disable the previous release writer before using DevFlow. Other layouts or ambiguous matches require manual reconciliation. Back up before migration; setup is an undoable Studio edit.

### Device and release data

Default workspace: `Documents/Roblox/DevFlow/projects/<universe>/places/<place>` (including Windows redirected Documents). Use `--home PATH` for a dedicated alternative. The installer writes only inside that workspace; pass identical IDs and home each time. Do not put this directory in the public repository. Re-run installation to repair missing files. A conflicting human edit stops the installer. Restore prior managed files from `.devflow/backups` when appropriate. After an interrupted run remove `.devflow.lock` only after checking that no installer is running.

The installed skill lives in `.agents/skills/roblox-devflow`. Open that project's workspace root, not the skill subdirectory. Agent instructions point to one shared procedure. `.devflow/device.json` describes observed capabilities; `.devflow/context.json` and `.devflow/history` are local snapshots, not trusted commands. Setup `check` verifies local managed files, not MCP access or remote freshness.

`snapshot` and `record` print Luau to pass to Studio MCP; printing does not modify the place. `record` checks IDs, current developer, prior handover, version and collisions. The example request intentionally has `verified:false`. An agent must check the actual diff, approval, draft removal and shared text first. A JSON boolean is not an authorization mechanism.
