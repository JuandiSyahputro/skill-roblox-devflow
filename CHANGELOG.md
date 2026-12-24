<h1 align="center">What's new in Skill Roblox DevFlow</h1>

<p align="center">
  <a href="https://github.com/JuandiSyahputro/skill-roblox-devflow/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/JuandiSyahputro/skill-roblox-devflow?color=087f75"></a>
</p>

<p align="center">
  <a href="README.md">Overview</a> ·
  <a href="INSTALL.md#maintenance">How to update</a> ·
  <a href="https://github.com/JuandiSyahputro/skill-roblox-devflow/releases">All downloads</a>
</p>

These versions track the **Skill Roblox DevFlow tools**. Updating Skill Roblox DevFlow doesn't change your game's version or publish your place.

## 2.18.1 — Companion first launch (unreleased)

- Windows on-demand setup now waits for the launcher to start listening before reporting success. Running setup again reuses the ready launcher. A busy port alone no longer counts as a successful start.
- [Issue #11](https://github.com/JuandiSyahputro/skill-roblox-devflow/issues/11): close setup before connecting or after a failed attempt. Losing a connection no longer reopens a hidden panel. Managed features still require activation.
- Use `python` on Windows when `py -3` cannot find Python 3.9+. Paired installation and verification reports include the actual interpreter and helper path for manual startup.
- English and Indonesian setup screens explain the separate helper, manual session and optional launcher.

## 2.18.0 — Companion first and shared rules

**Windows validation exception for v2.18.0 only:** Automated Windows checks are required before publication. Live Roblox Studio validation on Windows is pending and will follow release. Report issues with the Windows and Studio builds and reproduction steps.

- Agent-assisted downloads and updates now use [update-and-validate.md](skills/skill-roblox-devflow/references/update-and-validate.md). Download-only requests stop at ZIP verification. Windows users can request a live compatibility report.
- Accept verified installations written by older updaters without appearance metadata. Fall back to the Studio theme if the Windows app preference becomes unavailable.
- Check stable releases after activation, before project rules. Defer a release for 24 hours, resume a verified download or restart after installation.
- Review shared rules separately. Preserve custom text, back up managed rules before approved changes, and review rollback from Project rules. Pause automation for newer requirements.
- Each activation enables Smart Clipboard. A status line above each prompt’s **Copy** button confirms success or explains how to copy manually. Manual-only mode lasts until the next activation.
- The footer offers **Light / Dark** (**Terang / Gelap**). The default follows the system until you choose a mode. Switching keeps the current screen, scroll position and form values.
- Studio Slate pairs mist gray and graphite themes with blue actions, grouped navigation, compact project tools, labeled setup steps, version comparisons and distinct prompt fields.
- Every managed place opens with **Enable companion**, including configured cloud projects with dismissed device reminders. The wizard verifies the paired place and clipboard connections before continuing.
- The header shows red **Inactive**, amber **Checking…** or green **Active**. The managed panel stays open until connected and returns if the connection drops.
- Reopening the panel in the same connected place does not repeat activation. The first save can assign cloud IDs without interrupting setup. Opening another place requires a new connection.
- Standalone plugins explain their pairing requirement and keep a manual-only path.

## 2.16.0 — Windows on-demand companion

- Opt in once per Windows account to start the launcher at sign-in. **Enable companion** and **Copy** can then wake the paired helper without a terminal.
- Multiple Studio windows share one worker. It exits about a minute after the last connected local place stops renewing. The launcher remains available until disabled.
- Companion settings now show the Windows startup entry and commands to enable and remove it.

## 2.15.1 — Smart Clipboard and companion settings

- Under **Workspace → Companion settings**, verify Smart Clipboard without copying anything, switch to manual copy for this account on this device, or view the helper and plugin paths.

### Smart Clipboard

- **Copy** (Indonesian: **Salin**) copies the displayed prompt through the paired companion. Each automation prompt has its own button.
- Click the text to copy manually with Ctrl+C or ⌘C. If automatic copying fails, the prompt stays selected and shows the keyboard shortcut.

### One-click companion on macOS

- The optional macOS launcher starts the places helper on demand. **Enable companion** now goes straight to workspace selection after a verified connection without an agent prompt.

### Companion onboarding and session lifecycle

- Unpublished places now offer **Enable companion**, manual setup, language switching and local file locations before workspace selection.
- **Enable companion** checks the paired helper. If the launcher is unavailable, follow the terminal instructions and retry.
- New `--places-session` mode waits three minutes for a connection and exits about one minute after the last connected local place stops checking in. Manual `--places` still runs until stopped.

## 2.13.0 — Team Create and Studio onboarding

- Add **Install Now** to install from the verified ZIP without a second download. **Later** keeps the download available for review. Remove **Skip this version** and **Remind me tomorrow** from the update page.
- Add **Download Now** for verified ZIP downloads through the paired update companion, with a manual GitHub link fallback. Show the Roblox place name instead of Studio's session placeholder.
- Replace **Review script drafts** with **AutoCommit & AutoSave**. The first AI prompt combines commit, versioning and save with one approval. Individual prompts remain available in English and Indonesian. PRODUCTION stays manual.
- **Continue developing locally → Start a new workspace** requests Studio’s Save Experience dialog with the paired helper. After saving, choose SINGLE, ALPHA, BETA or PRODUCTION, review the choice and confirm before installing rules. **Help** explains each environment in English and Indonesian. Existing configurations are reused.
- **Resume a workspace** checks the local ID format before asking the agent to verify the original folder.
- Switch between English and Indonesian from the unpublished-place screen. Keyboard focus advances through the place picker; Back restores navigation after a failed request.
- Plan a private experience with a name, personal or group owner, and environment. **Create** guides you through publishing in Studio. DevFlow suggests the chosen environment when the owner matches in the same session.
- Browse personal and group experiences by owner and place. The managed plugin's experimental **Open** action uses the optional `--places` companion and opens the selection in the picker’s Studio Start Page if the original window closes.
- Connect to the companion through `localhost` on Studio builds that reject numeric loopback addresses. The helper still listens only on the local computer.
- **Team Create** reads both Studio switches on entry through the optional `--collaboration` companion. On/Off requests one setting change with automatic Save and readback. No manual status reports. Drafts controls require Team Create.
- Show progress inside DevFlow instead of opening a separate progress window. Reuse one Studio MCP connection per collaboration request to reduce the time Experience Settings is visible.

## 2.12.0 — Workflow efficiency and AutoBackup improvements

- Combine workspace verification, context changes and interrupted-operation status with `context --developer`. Existing approval and recovery rules still apply.
- Store new backups in `Documents/Roblox/DevFlowBackups/`. The `backups` report also checks older folders in `Documents/DevFlowBackups/`. Retention protects the latest three verified copies by default and flags older copies for review without deleting files.
- Use `recover` with the exact backup ID and SHA-256 to create a separate local working copy.
- Add experimental Windows export for compatible English Studio dialogs. Manual `.rbxl` and `.rbxlx` import remains available.
- Remove **Copy with companion** and clipboard access. Use **Select prompt** and ⌘C or Ctrl+C. The optional companion still supports direct update installation.

## 2.11.0 — AutoBackup and dependency review

- Request a local ALPHA or BETA copy on macOS or import a full place export on any platform.
- Compare a separately reopened backup with the cloud inventory and keep SHA-256 receipts.
- Flag missing objects, references, script lookups, service use and selected setting differences before promotion.

## 2.10.0 — Intelligent Development Workflow

- Collect scoped Studio source fingerprints and linked version evidence in one read-only scan.
- Prepare a review from test results and a release summary. Check each approved phase against fresh evidence, and inspect interrupted operations without replaying them.
- Compare live context with the workspace, append reviewed architecture notes with conflict detection and report test coverage by level.

## 2.9.0 — Developer Experience

- Open configured places on Project overview. Check the workspace and draft readiness with one agent prompt. Dismiss reminders separately from session verification.
- Identify files needing repair during read-only workspace checks. Inspect interrupted operations without repeating a commit or save.
- Review promotion steps before transfer, including backup verification and separate script approvals.
- Switch the overview, device checks, recovery and release guidance between English and Indonesian.

## 2.8.1 — Optional companion

- Select prompts for manual copying by default. Only **Copy with companion** and its retry contact the local clipboard service.
- Managed installations can now request an update review through the agent directly from the update screen. **Install with companion** remains available for direct installation.

## 2.8.0 — Studio Only & Reliability

- Promotion previews can exclude removed objects verified absent in both places, even when their feature names changed. Titles, notes, contributors and destination records use the reviewed changes; checkpoints retain the full source history.
- macOS AutoCommit processes AppKit events after activation and message entry so cached focus state can refresh. It requires agreement with Accessibility and stops on focus loss.

- **Breaking:** Removed the `task` CLI, Git commits, local source tracking, private source versioning and hybrid Rojo workflows. Existing history under `~/.skill-roblox-devflow/tasks/` stays on disk. Unpublished Studio places still support local workspaces and handovers.
- Python now builds the unpaired standalone `SkillRobloxDevFlow.rbxmx` without Rojo. Replace the old standalone `.rbxm` rather than loading both. Managed installations should use the updater.
- Release previews require a verified `username` and numeric `placeVersion`. DevFlow checks release size before commit, stops on place-version drift and verifies the full title and localized description before saving.
- Draft helper locks now release on process exit. Pending receipts remain on disk to prevent duplicate submissions. Reconcile outstanding operations before upgrading; old approval tokens cannot be reused.
- Draft saves and automated BETA promotions can now be verified when Team Create still reports the opening version. The save response must match refreshed Version History. Manual promotions still require an updated Studio readback.

## 2.7.0 — Draft decisions

- Read macOS commit dialogs directly through Accessibility. For new approved commits, activate only the verified Studio process and recheck the modal before submission.
- Find Windows commit dialogs in the background and request focus once for the verified window. Stop if Windows denies activation or the controls change.

- Close and verify the Experience Settings window after agent checks. Preserve windows already open and any unsaved changes.

- Ask about AutoCommit and AutoVersioning after Studio script tasks. Keep the approved scope across replies, check shared source before versioning and verify each requested step.
- Start a fresh review of explicitly selected existing drafts from **Release tools → Review script drafts**. Unrelated drafts remain excluded.

## 2.6.0 — Smart Task Completion

- Review task-owned changes and test results in agent chat. Choose commit, version, both, review or keep as applicable.
- Track new, modified and deleted files with or without Git. Store local version history separately and preserve unrelated staged files.
- Studio `record` now previews first. Provide the reviewed scope digest and confirm the preview after verifying shared changes. Existing promotion approvals are unchanged.

## 2.5.0 — Smart Updater and guided setup

- Check stable releases daily or on demand, read the changelog and choose when to install. Use the paired companion or `bootstrap/update.py` to verify the download, back up managed files and refresh workspaces.

- Copy prompts with one click using the optional paired macOS or Windows companion. Manual selection remains available.

- Follow project and device setup with progress indicators, clear environment descriptions and separate agent prompts. Use Back or Left Arrow to review choices.

- Check Windows desktop session, elevation and UI Automation access before opening a commit dialog.
- Check macOS System Events and Accessibility window access separately from commit controls.
- Allow a verified Studio PID when multiple processes are running. Refuse ambiguous targets.

## 2.4.0 — Environment Promotion and Release Manager

This release combines the planned v2.3.0 promotion workflow and v2.4.0 Studio interface. Users can upgrade directly from v2.1.0.

- Compare ALPHA → BETA and BETA → PRODUCTION using recorded changes and reviewed object fingerprints.
- Bind confirmation to both histories, intended scope and destination backup. Preserve the source semantic version, contributor credits and destination configuration.
- Check saved title and description against Version History readback. Block duplicate promotions, downgrades and diverging checkpoints.
- Browse local release records, copy comparison prompts and review rollback steps in the Studio wizard.

## 2.1.0 — Drafts Mode verification and automated release notes

- Generate categorized titles and descriptions from verified changes with English and Indonesian summaries.
- Preview accumulated notes from linked versions, credit contributors and flag incomplete history. Omit proven reversions and deduplicate repeated summaries.

- Inspect **Team Create** and **Enable Drafts Mode** visually via Studio MCP during onboarding, with a guided manual fallback.
- Detect outdated workspace tools separately from the game version and refuse downgrades.
- Distinguish the saved setting from the active collaboration session. Require fresh evidence before draft edits and AutoCommit.

## 2.0.0 — Skill Roblox DevFlow

The repository and agent skill now use `skill-roblox-devflow`. The Studio plugin, default workspace folder and shared configuration use `SkillRobloxDevFlow`. The command `Load skill-roblox-devflow` selects the new skill.

**Breaking change:** [Upgrade from v1](INSTALL.md#upgrade-from-v1) to move a managed installation, copy individual project workspaces, and review each Studio folder rename. Existing game versions and historical release assets retain their original values.

## 1.3.0 — Keyboard setup and copyable prompts

Use **↑ / ↓** to move through the wizard and **Enter** to choose. The highlighted action scrolls into view. Moving past the last action takes you back to the first.

Choose **Select prompt**, then press **⌘C** on macOS or **Ctrl+C** on Windows. Prompts for a cloud place include its IDs so you can paste them straight into your agent.

[Download v1.3.0](https://github.com/JuandiSyahputro/skill-roblox-devflow/releases/tag/v1.3.0)

## 1.2.1 — Edit mode startup

- Fixed a startup issue that left the wizard hidden in Edit mode.
- The wizard refreshes when Studio supplies the place IDs. If you dismiss it, it stays closed. Check **Output** for setup status.

[Download v1.2.1](https://github.com/JuandiSyahputro/skill-roblox-devflow/releases/tag/v1.2.1)

## 1.2.0 — Local onboarding preview

- Start with an unpublished Baseplate. Choose cloud setup, local development, an existing experience, or cancel.
- Create and reopen a separate workspace for each local project.
- Preview a [workspace move](skills/skill-roblox-devflow/references/device.md#after-cloud-registration) after cloud registration. Skill Roblox DevFlow asks for confirmation, keeps your notes, and stops if the destination already exists.

## 1.1.0 — Universal bootstrap preview

- Install the skill once per computer, then set up each place separately.
- Generate the Studio plugin with Python, without installing Rojo.
- Detect the agent, download a release, verify files, repair missing files, update, or uninstall.

[Download v1.1.0](https://github.com/JuandiSyahputro/skill-roblox-devflow/releases/tag/v1.1.0)

## 1.0.0 — Preview

- Added per-place Studio setup and explicit legacy adoption.
- Added portable agent skill, private device configuration and versioned snapshots.
- Added assisted draft submission helpers for macOS and Windows.
- Added version, username and handover checks for Studio release records.
- Native validation in a separate development place is required before rollout.
