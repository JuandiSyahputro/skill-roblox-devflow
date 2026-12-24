<h1 align="center">Skill Roblox DevFlow</h1>

<p align="center">
  Set up your first Roblox place, review script changes, and keep a history of what your team shipped.
</p>

<p align="center">
  <a href="https://github.com/JuandiSyahputro/skill-roblox-devflow/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/JuandiSyahputro/skill-roblox-devflow?color=087f75"></a>
  <a href="https://github.com/JuandiSyahputro/skill-roblox-devflow/actions/workflows/check.yml"><img alt="Skill Roblox DevFlow tests on main" src="https://img.shields.io/github/actions/workflow/status/JuandiSyahputro/skill-roblox-devflow/check.yml?branch=main&amp;label=tests"></a>
  <a href="https://www.python.org/downloads/"><img alt="Python 3.9 or newer" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&amp;logoColor=white"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/github/license/JuandiSyahputro/skill-roblox-devflow"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="INSTALL.md">Installation guide</a> ·
  <a href="#your-first-project">Your first project</a> ·
  <a href="#promote-between-environments">Release Manager</a> ·
  <a href="#example-prompts">Example prompts</a> ·
  <a href="#troubleshooting">Troubleshooting</a> ·
  <a href="CHANGELOG.md">What's new</a>
</p>

Skill Roblox DevFlow pairs a **Roblox Studio plugin** with a **skill for your AI coding agent**. The plugin shows a setup wizard inside Studio. The skill tells your agent how to check which place you're editing, explain changes, and prepare version notes.

You can start with an unpublished Baseplate. DevFlow works directly with Roblox Studio. It is in preview and never publishes your game automatically.

**Upgrading from Roblox DevFlow v1?** [Preview the v2 migration](INSTALL.md#upgrade-from-v1) before installing. The skill ID is now `skill-roblox-devflow`.

## Quick start

### 1. Check what you need

- [Roblox Studio](https://create.roblox.com/) on macOS or Windows.
- [Python 3.9 or newer](https://www.python.org/downloads/) to run the installer.
- An AI coding agent that can access the web, write local files, and run commands. The installer recognizes OpenCode, Claude Code, Codex, Cursor, and Gemini CLI.

### 2. Install once per computer

Copy this into **your AI agent's chat**:

```text
Download and install the latest stable version of
Skill Roblox DevFlow from:
https://github.com/JuandiSyahputro/skill-roblox-devflow

Follow the update-and-validate.md instructions.
Communicate in Bahasa Indonesia.
```

The [installation guide for agents](skills/skill-roblox-devflow/references/update-and-validate.md) covers both new installations and updates. Change the last line to request another language. Your agent should report where it installed the skill and plugin. If it couldn't find Studio's **Plugins Folder**, [follow these steps](#troubleshooting) before continuing.

<details>
<summary>Bahasa Indonesia — salin perintah instalasi</summary>

```text
Unduh dan instal versi stabil terbaru Skill Roblox DevFlow dari:
https://github.com/JuandiSyahputro/skill-roblox-devflow

Ikuti petunjuk dalam update-and-validate.md.
Gunakan bahasa Indonesia.
```

</details>

<details>
<summary>Prefer to install manually?</summary>

Download the **skill-roblox-devflow-…zip** asset from the [latest release](https://github.com/JuandiSyahputro/skill-roblox-devflow/releases/latest), extract it, and open a terminal in the folder containing `INSTALL.md`.

**macOS**

```sh
python3 bootstrap/install.py install
python3 bootstrap/install.py verify
```

**Windows PowerShell**

If `py -3 --version` fails, check `python --version`. With Python 3.9 or newer, replace `py -3` with `python` throughout these instructions.

```powershell
py -3 bootstrap/install.py install
py -3 bootstrap/install.py verify
```

The installer creates a paired `SkillRobloxDevFlow.rbxmx` in your Studio Plugins folder. For plugin-only installation, use the unpaired `.rbxmx` from the release instead. Keep only one copy active.

See [INSTALL.md](INSTALL.md) for agent selection, custom folders, updates, repair, and removal.

</details>

### 3. Connect your agent to Studio

Save any open work, restart Studio, and open a **Baseplate** or an existing place. Stay in **Edit mode** (stop any playtest). The **Skill Roblox DevFlow / Setup** window should appear. You can also open it from **Plugins → Skill Roblox DevFlow**.

For your agent to see and work with the open place, connect it using [Studio MCP](https://create.roblox.com/docs/studio/mcp). MCP is the connection between your agent and Studio. Check it by asking:

```text
List the Roblox Studio places you can see in Edit mode. Don't change anything.
```

**You're connected when your agent lists the place you opened.** A new Baseplate may appear as `Place1` with both IDs set to `0`. That's normal for a local place.

## Your first project

The **Light / Dark** switch is in the footer on every screen. DevFlow starts with the system appearance detected at installation, then follows macOS or Windows while connected. Before reconnecting it uses the last known appearance. If no system preference is available, it uses Studio’s theme. Choosing either mode saves that choice across places on this device.

The managed plugin connects to a separate local helper. Installing and verifying the files does not start it. [Start a manual session](INSTALL.md#first-connection) or configure the optional launcher, then choose **Enable companion** in each place. If verification fails, follow the instructions and choose **Retry connection**. **Close for now** hides the panel without activating anything. Reopen it from Plugins when ready. The unpaired standalone plugin offers **Continue in manual mode**.

After connecting, choose the row that matches what you see in Studio:

| Your starting point | What to do in the wizard |
| --- | --- |
| **New Baseplate** | Choose **Continue developing locally → Start a new workspace**. With the paired helper, keep Studio in front to open **Save Experience**. Otherwise use **File → Save to Roblox**. Click **Save** in Studio. When both IDs arrive, choose **SINGLE**, **ALPHA**, **BETA** or **PRODUCTION**. Use **Help** to compare them. Review the place IDs and choose **Confirm setup** to install the rules. |
| **Offline notes only** | Save the local place file in Studio and ask your agent to create a local workspace. Keep its folder path and 32-character ID. |
| **Returning to local work** | Open the saved place file. Choose **Continue developing locally → Resume a workspace**, paste the ID from the last folder in the workspace path, and send the prompt. Confirm the folder with your agent before resuming. |
| **Switch from a local place to a cloud place** | Choose **Open an existing experience** → **Select Owner** → **Select Experience** → **Place** → **Open**. Follow [place picker setup](#place-picker) first. |
| **Ready to put a local game on Roblox** | Choose **Create a cloud experience**, enter a name, select your personal account or a group, and choose an environment. **Create** shows instructions. In Studio’s Publish dialog, paste the name, choose the same owner and keep access private. Studio checks group permissions. Verify both IDs and confirm the environment in DevFlow. If you have a local workspace, [preview its migration](skills/skill-roblox-devflow/references/device.md#after-cloud-registration) before device setup. |
| **Existing cloud place** | On first opening an unconfigured place, check both IDs on **Choose an environment**. For a single development place, select **SINGLE**. Review the settings before you choose **Confirm setup**. |
| **Joining a team that already uses Skill Roblox DevFlow** | Choose **Check this device → Copy** and send the prompt to your agent. After workspace verification, choose **Done on this device**. |

> [!TIP]
> With the wizard focused, use **↑ / ↓** to move, **Enter** to choose and **←** to go back. Choose **Copy** below a prompt. When **Copied!** appears, paste into your agent's chat. To copy manually, click the prompt text and press **Ctrl+C** or **⌘C**. The text stays selected if the helper is unavailable.

The **workspace** is a folder on your computer for Skill Roblox DevFlow instructions and notes. Open it in your agent next time. Keep saving your actual place file in Studio.

Configured places continue to **Project overview** after activation. Each successful activation turns on Smart Clipboard. The text above each **Copy** button shows the current mode, confirms a successful copy, or explains when to press Ctrl+C or ⌘C. Under **Workspace → Companion settings**, **Use manual copy only** applies to the current session until you activate the companion again.

Already verified this workspace? Choose **Already checked — dismiss reminder**. This only hides the startup reminder for this account and place. Use **Check this device** again after changing computers or installations. Choose **Bahasa Indonesia** or **English** on the overview to switch the dashboard, device checks, recovery and release guidance.

If a commit or save was interrupted, choose **Check an interrupted operation**. Send the read-only prompt to your agent before retrying. It compares local receipts with Studio and reports what was verified and what is still uncertain.

<details>
<summary>Which environment should I choose?</summary>

Use **SINGLE** for one development place. If your team has separate places for development, testing, and live players, follow its **ALPHA**, **BETA**, and **PRODUCTION** assignments. Each place has its own setup and history.

On new development profiles, assisted commits require approval and verified changes can be saved automatically with notes. **PRODUCTION** uses manual commits and saves. [Compare environment settings](docs/configuration.md).

</details>

## Update DevFlow

For an agent-assisted update, use the [download and Windows validation guide](skills/skill-roblox-devflow/references/update-and-validate.md). A short request is enough when the agent has loaded this skill:

```text
Load skill-roblox-devflow. Download the latest stable DevFlow, preview the update and offer Windows validation after installation.
```

The Studio **Ask my agent to update** prompt points to the same guide. **Download Now** uses the companion directly without invoking an AI agent.

After Companion activation (or standalone manual entry), DevFlow checks the stable release before reviewing shared project rules. Daily checks reuse a result for 24 hours. **Remind me later** pauses the startup prompt for that version for 24 hours. Offline checks let setup continue. A previously verified download opens the installation review directly.

Tool installation and [project rules migration](docs/configuration.md#shared-rules) require separate decisions. Reopen **Project rules** from Preferences to review deferred changes or roll back the last migration.

Open **DevFlow updates → Check now**. When a newer stable release is available, **Download Now** uses the paired [update companion](#optional-update-companion) to save the verified ZIP in your home folder’s `Downloads` directory. No AI agent or installation is required to download the ZIP this way. If the companion is unavailable, check Downloads first, then copy the GitHub link into your browser if needed. Standalone plugins offer **Download from GitHub** for manual download.

After downloading, review the scope and choose **Install Now**. This rechecks the latest release and installs from the existing ZIP. **Exclude workspaces** limits the update to the global tools and plugin. **Later** returns to the update page, where **Review downloaded ZIP** resumes installation for the same release. Save your work and restart Studio after verification. For older versions, standalone plugins or terminal updates, see [Update an existing installation](INSTALL.md#update-an-existing-installation).

## Place picker

On an unpublished place, choose **Bahasa Indonesia** or **English** and see **How it works & file locations** before choosing a workspace. **Enable companion** connects to the manual helper or wakes the companion through the [optional Windows or macOS launcher](INSTALL.md#on-demand-startup). A verified connection takes you directly to workspace selection. Revisit **Companion settings** to change your choice.

For manual startup, run `python3 automation/clipboard.py --places-session` (Windows: `py -3 automation\clipboard.py --places-session`) from the installed skill folder. Stop other manual modes first; they share a port. Allow `localhost:48763` if prompted and choose **Retry connection** within three minutes.

Session mode exits about a minute after the last connected place stops checking in. Closing only the plugin panel does not close the place. Manual `--places` mode requires Ctrl+C. Opening **Save Experience** uses the English Studio File menu and desktop accessibility, and does not require a second window. For **Open an existing experience**, keep exactly one other Studio window on the **Start Page** with the same account. Studio MCP lists personal and group experiences there.

Choose an owner, experience and place. **Back** leaves the current place open. **Open** requests a switch in the initiating window. If Studio closes that window, the helper uses the same Start Page that supplied the choices. Handle Studio's save prompt yourself. The helper checks the destination IDs and reports the result in its terminal. If interrupted, inspect Studio before continuing. Choices expire after five minutes. Already-open destinations are blocked. Stop the picker with Ctrl+C. Without the helper, save your local work and open the place from Studio Home.

## Optional update companion

For one-click downloads or direct installation from Studio, use the managed plugin and run the following command from the installed skill folder. **Ask my agent to update** remains an optional review path.

Use the on-demand places companion on port 48764 alongside the update helper on 48763. If you use manual `--places` or `--places-session`, it occupies 48763; use the GitHub link or the agent update path instead.

| Computer | Command |
| --- | --- |
| Mac | `python3 automation/clipboard.py` |
| Windows | `py -3 automation\clipboard.py` |

Keep that terminal open during installation. If Studio asks, allow the plugin to connect to `localhost:48763` on your computer. Stop the companion with **Ctrl+C** in its terminal after verification.

## Team Create and Drafts Mode

Use the managed plugin in a configured cloud place. Stop other companion modes. From the installed skill folder, use a Python environment with Pillow (`python3 -m pip install Pillow`) and run `python3 automation/clipboard.py --collaboration`. On Windows use `py -3` instead of `python3`. Keep Studio MCP enabled and close Experience Settings first.

Open **Plugins → Skill Roblox DevFlow → Team Create**. While the indicator runs inside DevFlow, Studio briefly opens **Experience Settings → Basic Info** to read both switches. The highlighted value is the saved setting. Choosing the other value requests an immediate change, Save and readback. Keep DevFlow open and leave Studio untouched until the switches return. Reopen the panel to refresh changes made elsewhere. Turning off Team Create can disconnect collaborators. Drafts controls require Team Create. After a Drafts Mode change everyone must leave and rejoin before relying on the new behavior.

The companion currently recognizes the tested English dark 960×600 settings panel. If the layout differs, Studio asks for confirmation, or verification fails, inspect **File → Experience Settings → Basic Info** manually before taking further action. Standalone installations use that same manual path. The agent separately verifies session readiness before draft edits and AutoCommit. [Roblox collaboration guide](https://create.roblox.com/docs/projects/collaboration#drafts-mode)

## Preview release notes

In a configured cloud place, choose **Project overview → Release Manager → Preview release notes**. Copy the prompt to your agent, or ask:

```text
Generate an English title and description for all recorded ALPHA changes.
Show added, removed and fixed features, contributors and any missing history.
```

```text
Buat judul dan deskripsi versi dari perubahan ALPHA sejak v0.3.0 dalam bahasa Indonesia.
```

DevFlow groups verified changes, removes repeated summaries and omits proven reversions. Older notes may have incomplete coverage. A preview doesn't save or move your game to BETA.

For new verified changes, DevFlow stores both fields in the project. Studio's MCP save accepts a title only. The agent checks the matching **Window → Version History** entry and reports whether the description was added or still needs manual entry. [Release workflow](skills/skill-roblox-devflow/references/workflow.md#generate-release-notes)

## Promote between environments

Starting in **v2.4.0**, Environment Promotion and Release Manager ship together.

Under **Project overview**, choose **Release Manager** to review recorded releases, inspect rollback guidance, or copy a comparison prompt. Open both configured places in separate Studio sessions and ask:

```text
Preview ALPHA to BETA. Show the exact changes, contributors and version notes.
```

```text
Bandingkan BETA dengan PRODUCTION. Tampilkan perubahan dan rencana pencadangan.
```

Promotion keeps the source semantic version and creates one consolidated destination record. Start with an empty destination history or an earlier matching promotion checkpoint. The agent checks a full destination backup and asks before transferring the reviewed objects. **Keep the two places separate**: Save As can replace the destination's DevFlow data. Production commits and saves are manual.

The agent coordinates Studio edits and checks the destination's Version History. The CLI alone does not copy a game or publish it. [Detailed workflow](skills/skill-roblox-devflow/references/workflow.md#environment-promotion)

**AutoBackup:** Ask for “Compare ALPHA and BETA and back up both places.” The agent can request a local `.rbxl` copy on macOS (English Studio, Documents selected), or check a manually exported `.rbxl` or `.rbxlx` on any platform. This checkout stores new backups in `Documents/Roblox/DevFlowBackups` and still recognizes v2.11.0 backups in `Documents/DevFlowBackups`. These files contain private game content. The agent reopens the files separately, compares their inventories and flags dependencies for review. [Coverage and commands](skills/skill-roblox-devflow/references/workflow.md#autobackup-and-dependency-review)

**Backup management:** Ask “Which BETA backups are verified? Keep the newest three” for a read-only retention report, or select a backup to [make a separate recovery copy](skills/skill-roblox-devflow/references/workflow.md#retention-and-recovery). Native Windows export is experimental; manual import remains available.

## Example prompts

Start with a question that won't change your game:

```text
Which place am I editing? Summarize the project and suggest one next step.
Don't change anything.
```

Try a small change:

```text
Add a countdown to the lobby. Show me what changed and how you tested it.
Wait for my approval before committing.
```

## Finish a development task

DevFlow keeps a short review in chat. The agent can compare live project memory with your workspace, propose an architecture note for the team and report exactly what ran: **L1** static checks, **L2** simulation, **L3** Play, **L4** multiplayer, **L5** device checks. These labels are independent. If something stops mid-task, ask **“Check where my last operation stopped without retrying it.”** The [workflow runner](skills/skill-roblox-devflow/references/workflow.md#workflow-runner) distinguishes a pending commit, version record or save.

After a successful change in a configured Studio place, your agent asks what to do in **agent chat**. It lists the changed Studio objects, test results, a message and a suggested version. For example:

> Updated `ServerScriptService/Rewards` and `ServerScriptService/Main`. Reward tests passed.
>
> **Proposed:** `Rewards: Add daily rewards` · `1.2.3 → 1.3.0`
>
> **AutoCommit + AutoVersioning**, **AutoCommit only**, **AutoVersioning after manual commit**, **Review diff**, **Change version**, or **Keep Draft**?

Choose **Review diff** to inspect the changes. **Keep Draft** leaves the work in place without a commit or version. Approval applies to the reviewed task only. A different scope or version needs fresh approval.

- **Studio:** After a script task the agent compares editor and shared text and checks the Drafts panel. Choose **AutoCommit + AutoVersioning** to share the reviewed scripts, verify them and record one release, **AutoCommit only** to stop after sharing, or **AutoVersioning after manual commit** to commit yourself first. The agent must carry out the choice or identify the blocked step. Production commits and saves remain manual.
- **AutoCommit & AutoSave:** From **Project overview**, choose **Copy** below the combined prompt and paste the copied text into your AI chat. Review the selected drafts, commit message, version and save notes together. One explicit approval authorizes the eligible agent workflow to commit, verify, record the version, save with notes and verify Version History. For individual actions, **AutoCommit** commits selected drafts and **AutoSave** saves verified shared changes, reusing a matching unsaved version or proposing a new one. PRODUCTION remains manual.
- **Existing drafts:** Ask your agent in chat to review the exact paths. Review the changes before approving any action.

The agent follows the [Studio draft workflow](skills/skill-roblox-devflow/references/workflow.md#draft-decision) before editing. Refresh existing managed workspaces and start a new agent session after updating.

## Troubleshooting

| Problem | Try this |
| --- | --- |
| No Skill Roblox DevFlow button in Studio | Open Studio's **Plugins Folder**. Give that folder's path to your agent and ask it to rerun installation with `--plugins`. Restart Studio when ready. |
| My agent can't find the skill | Start a fresh agent session or ask it to read `SKILL.md` from the installation folder it reported. |
| My agent can't see my place | Stop the playtest, check the [Studio MCP connection](https://create.roblox.com/docs/studio/mcp), and ask the agent to list open places again. |
| I see `0` for both IDs | Choose **Continue developing locally**. Cloud setup becomes available after you register the experience on Roblox. |
| The commit dialog needs manual input | Use the reviewed message to finish the pending commit once. Ask the agent to verify it before continuing. See [desktop permissions](skills/skill-roblox-devflow/references/device.md). |
| AutoCommit reports missing permissions or multiple Studio processes | Ask your agent: “Check AutoCommit permissions for the selected Studio window without committing.” The [Windows and macOS checks](skills/skill-roblox-devflow/references/device.md#read-only-permission-diagnostics) support a verified process ID. |

Still stuck? [Open an issue](https://github.com/JuandiSyahputro/skill-roblox-devflow/issues/new/choose) with your OS, agent, and the last step that worked. Remove private project details first.

## Guides and contributing

- [Install, update, or uninstall](INSTALL.md) · [Project settings and migration](docs/configuration.md)
- [Draft review and versioning](skills/skill-roblox-devflow/references/workflow.md) · [Studio validation checklist](docs/validation.md)
- [Contributing](CONTRIBUTING.md) · [Report a security issue](SECURITY.md)
- [Skill entry point](SKILL.md) · [Repository instructions for agents](AGENTS.md)

<details>
<summary>Build from source</summary>

Use Python 3.9+ to build the plugin and the [Luau CLI](https://github.com/luau-lang/luau/releases) for the full test suite. From the repository root, run:

```sh
python3 -m unittest discover -s tests -v
python3 installer/package.py
```

On Windows, replace `python3` with `py -3`. The packager checks helper hashes and writes the plugin, versioned ZIP, and SHA-256 checksum to `dist/`.

Source: [Studio plugin](studio-plugin/src) · [Agent skill](skills/skill-roblox-devflow/SKILL.md) · [Device installer](installer/setup.py) · [Native helpers](automation)

</details>

[MIT license](LICENSE) · Independent project, not affiliated with Roblox.
