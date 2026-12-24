<h1 align="center">Install Skill Roblox DevFlow</h1>

<p align="center">
  <a href="https://github.com/JuandiSyahputro/skill-roblox-devflow/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/JuandiSyahputro/skill-roblox-devflow?color=087f75"></a>
  <a href="https://www.python.org/downloads/"><img alt="Python 3.9 or newer" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&amp;logoColor=white"></a>
</p>

<p align="center">
  <a href="README.md">Overview</a> ·
  <a href="#install-with-your-agent">Install with your agent</a> ·
  <a href="#install-now">Terminal commands</a> ·
  <a href="#upgrade-from-v1">Upgrade from v1</a> ·
  <a href="#maintenance">Update or remove</a>
</p>

Install Skill Roblox DevFlow once on each computer. You can do this before choosing a game. You'll need [Python 3.9 or newer](https://www.python.org/downloads/) and permission to write files on your computer.

**Windows:** Try `py -3 --version`. If it fails (including “No installed Python found!”), check `python --version`. If it reports Python 3.9 or newer, substitute `python` for `py -3` in every command below. Use the same interpreter for setup and the Companion.

After verification, follow [First connection](#first-connection) to start the helper without enabling background startup.

## Install with your agent

**For agents:** First read [update-and-validate.md](skills/skill-roblox-devflow/references/update-and-validate.md) for download, installation, update and Windows validation requests. For “latest”, use the verified stable release ZIP rather than a branch archive. Stop after verification for download-only requests.

Paste this into an AI coding agent that can browse the web, write files, and run commands:

```text
Download and install the latest stable version of
Skill Roblox DevFlow from:
https://github.com/JuandiSyahputro/skill-roblox-devflow

Follow the update-and-validate.md instructions.
Communicate in Bahasa Indonesia.
```

**What happens next?** Your agent should check your computer, preview the changes, install the skill and plugin, and report any missing permissions. When both are ready, [verify your installation](#verify-the-installation) and [set up your first project](README.md#your-first-project).

If you prefer to run the commands yourself, download the versioned ZIP from the [latest release](https://github.com/JuandiSyahputro/skill-roblox-devflow/releases/latest), [verify it](SECURITY.md#verify-a-download), and extract it. Open a terminal in the folder containing this file and [skip to the commands](#install-now).

## Obtain the files

**For agents:** Use the exact repository URL supplied by the developer. This is machine installation only. Do not open, configure, commit, save, or publish a game.

1. Verify the owner and repository. Download and extract the complete GitHub source ZIP into a new temporary folder. Never overwrite an existing checkout or pipe remote code into a shell.
2. Review the installer and files to be installed. A reviewed checkout works without a published release. Copying `SKILL.md` alone is insufficient.
3. Check for Python 3.9+ with its standard library and local file and command access. If something is missing, explain what the developer needs to do. Never silently install other software, grant permissions, or restart applications.

<details>
<summary>Optional: fetch the latest published release from a checkout</summary>

Review `bootstrap/fetch.py`, then run `python3 bootstrap/fetch.py URL NEW_FOLDER`. Replace `URL` with the supplied repository URL and `NEW_FOLDER` with an unused destination. On Windows, use `py -3` instead of `python3`.

The script downloads the latest `vX.Y.Z` release ZIP, checks GitHub's SHA-256 digest, and extracts the files without running them. Supply `--sha256 DIGEST` for an independently trusted pin. If a checksum fails, stop rather than switching downloads. Review the extracted package before continuing.

</details>

## Upgrade from v1

Already have **Roblox DevFlow**? Use the v2 package outside any folder being migrated. Close Studio and finish pending work first. On Windows use `py -3` in place of `python3`. Agents must show each preview and get explicit approval before applying it.

### 1. Migrate the managed installation

```sh
python3 bootstrap/install.py migrate-v1 --dry-run
```

Check the listed skill and plugin destinations. If approved, run:

```sh
python3 bootstrap/install.py migrate-v1 --confirm
python3 bootstrap/install.py verify
```

This replaces the managed `roblox-devflow` skill and `RobloxDevFlow.rbxmx` with `skill-roblox-devflow` and `SkillRobloxDevFlow.rbxmx`. Verified old files and the receipt are backed up by hash under `~/.skill-roblox-devflow/backups`. Previous backups and unrelated files remain intact. If a file is modified, missing, or manually installed, stop and reconcile the old copy first. Reload the agent and Studio after migration.

### 2. Copy each workspace you want to keep

Skip this step if you have no v1 project folders. Choose **one** preview command. Replace the placeholders with your verified IDs:

```sh
python3 installer/setup.py migrate-v1 --universe U --place P
python3 installer/setup.py migrate-v1 --local-id ID
```

The default source is `Documents/Roblox/DevFlow` and the destination is `Documents/Roblox/SkillRobloxDevFlow`. For custom paths use `--from-home OLD_ROOT --home NEW_ROOT`. Stop other writers. Check the paths, then repeat the chosen command with `--confirm TOKEN` from its preview. Open the new folder; the original remains a backup. Notes, snapshots and local history stay on your device.

### 3. Review each cloud place

Back up the place, coordinate with your team and check scripts that reference `ServerStorage.DevFlow`. Open **Skill Roblox DevFlow** in Edit mode. Verify the experience, place, environment and current version. Choose **Confirm folder migration** only when ready to rename that folder to `ServerStorage.SkillRobloxDevFlow`. The wizard keeps the same objects and history. Update external script paths separately. If both folders exist, reconcile them manually. The wizard does not save or publish.

## Install now

Run these commands from the reviewed package root. `doctor` checks your system. `--dry-run` shows planned changes without writing them. **If the preview reports a conflict, stop and review the existing files before continuing.**

**macOS**

```sh
python3 bootstrap/install.py doctor
python3 bootstrap/install.py install --dry-run
python3 bootstrap/install.py install
python3 bootstrap/install.py verify
```

**Windows PowerShell**

```powershell
py -3 bootstrap/install.py doctor
py -3 bootstrap/install.py install --dry-run
py -3 bootstrap/install.py install
py -3 bootstrap/install.py verify
```

### Choose an agent

The installer looks for signals from the running agent. If it can't identify one, it uses the shared folder. When you know the host, specify `--agent` consistently during preview and installation. For example, use `install --agent claude --dry-run` followed by `install --agent claude` for Claude Code.

| Agent | `--agent` value | Skill folder |
| --- | --- | --- |
| OpenCode, Codex, Cursor, Gemini CLI | `opencode`, `codex`, `cursor`, `gemini` | `~/.agents/skills/skill-roblox-devflow` |
| Claude Code | `claude` | `~/.claude/skills/skill-roblox-devflow` |
| Other clients | `generic` | `~/.agents/skills/skill-roblox-devflow` |

`~` means your user home folder. If your agent doesn't discover skills automatically, open the installed `SKILL.md` explicitly. Never overwrite another tool's installation or replace global instructions.

### Find the Studio plugin

The installer builds `SkillRobloxDevFlow.rbxmx` directly from the included source using Python.

| System | Default Studio Plugins folder |
| --- | --- |
| macOS | `~/Documents/Roblox/Plugins` |
| Windows | `%LOCALAPPDATA%\Roblox\Plugins` |

If the folder is missing, the skill can still be installed. Open Studio's **Plugins Folder**, then rerun the install command with `--plugins "ABSOLUTE_PATH"` using that folder's full path. Run `verify` again.

Use `--skip-plugin` for a skill-only first installation. If an earlier `.rbxm` exists, review it and move it out of Plugins before installing `.rbxmx`. Keep only one copy active.

## First connection

`verify` checks files, not the running connection. For a paired installation, the `companion` result lists the installed working directory and manual startup arguments using the Python interpreter that ran setup. If you already use the launcher, skip manual startup.

1. Open a terminal in that installed skill directory, not the downloaded release or game workspace.
2. Run **one** command: macOS `python3 automation/clipboard.py --places-session`; Windows `py -3 automation\clipboard.py --places-session` or `python automation\clipboard.py --places-session` with Python 3.9+.
3. Leave the terminal open. Within three minutes choose **Enable companion** or **Retry connection** in Studio. Allow `localhost:48763` if prompted. For the optional launcher use `localhost:48764`.
4. Confirm **Companion: Active**. If unavailable, check the terminal for errors and stop other manual DevFlow modes sharing port 48763. Use **Close for now** or the title-bar X to dismiss setup and reopen it from Plugins later.

## On-demand startup

The optional launcher lets **Enable companion** and **Copy** start the paired helper without a terminal. This is a separate, per-user choice after a managed installation. Standalone plugins support manual copying only. Run the commands below from the verified installed skill folder, not a checkout or project workspace. No administrator privileges are needed.

### Windows

For OpenCode, open PowerShell and run:

```powershell
Set-Location "$HOME\.agents\skills\skill-roblox-devflow"
py -3 automation\clipboard.py --enable-on-demand
```

For Claude Code, replace `.agents` with `.claude`. Use a Python installation with `pythonw.exe` beside `python.exe`. The command starts the launcher now and adds **Skill Roblox DevFlow** to the current user's Startup apps (`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`). The launcher reserves `127.0.0.1:48764` at sign-in. It waits for requests and shares one worker across Studio windows. Only the worker exits after inactivity.

Setup waits up to five seconds for the launcher to confirm it is listening. Running the command again after success reuses the existing launcher. If another setup is still running, let it finish first. A launcher from an earlier build may still hold the port without reporting readiness. After an upgrade, save your work and sign out and back in to restart that launcher. If the port is still unavailable, inspect the conflict rather than stopping an unknown process.

In Studio choose **Enable companion**, allow `localhost:48764` if prompted, and check the connection. Windows can delay startup after sign-in. If startup is disabled by policy, `pythonw.exe` is unavailable, the quoted startup command exceeds 260 characters, or the port is occupied, use `py -3 automation\clipboard.py --places-session` with a working Python installation on port 48763 instead.

DevFlow follows the Windows **app** color mode until you select **Light** or **Dark**. If the preference is unavailable, Studio supplies the theme. After an upgrade, reopen Studio and restart any manually running helpers. Check **Companion: Active** and the status above **Copy**. Press **Ctrl+C** on the selected prompt if automatic copying fails.

For one-click updates, use the on-demand launcher on 48764 and run `py -3 automation\clipboard.py` from the installed skill directory on 48763. Manual `--places-session` and `--places` occupy the update port; use **Download from GitHub** in that mode. Project rules have a separate [review and rollback](docs/configuration.md#shared-rules).

To remove the launcher before uninstalling, run this from the same installed folder with the same Python interpreter:

```powershell
py -3 automation\clipboard.py --disable-on-demand
```

This removes the matching startup entry. The launcher and its worker exit after pending requests finish. Turning off an entry in Windows Startup apps alone does not remove it. If you changed Python or moved the installation, inspect the existing entry before replacing it.

### macOS on-demand startup

Optional, once per Mac user: from the managed skill folder run `python3 automation/clipboard.py --enable-on-demand`. This installs `~/Library/LaunchAgents/com.skill-roblox-devflow.places.plist`. macOS reserves `127.0.0.1:48764` and launches the places helper when requested. No administrator privileges are required. Choose **Enable companion** in the paired plugin. Allow localhost if Studio asks. Desktop actions may need separate Accessibility permission for the launched process.

To disable or before uninstalling, run `python3 automation/clipboard.py --disable-on-demand` from the same folder. This removes the registration and stops its helper.

## Verify the installation

1. **Files:** Check the `verify` report for the skill folder, plugin path, and notices. A missing plugin path means the plugin still needs setup, even if the skill verified successfully.
2. **Agent:** Ask your agent to load `skill-roblox-devflow`. Try a fresh session if needed.
3. **Studio:** Save your work and restart Studio when convenient. Look for **Plugins → Skill Roblox DevFlow**. [Connect Studio MCP](https://create.roblox.com/docs/studio/mcp) to let the agent list open places.

**For agents:** Report the actual agent, OS, installed paths, verification result, and any missing steps. List Studio sessions only when MCP is available. No running session is required for installation. File checks alone don't verify agent discovery, Studio startup, [desktop permissions](skills/skill-roblox-devflow/references/device.md), or draft submission.

When the developer later requests project setup, load the installed skill and ask which experience and place to configure. Each developer sets up their own device.

## Update an existing installation

Updaters through v2.16.0 may omit the new `references/update-and-validate.md` from the installed skill. Read the guide in the verified ZIP under `skills/skill-roblox-devflow/references/`. To add the local copy, preview and run `bootstrap/install.py update` from that extracted package, then `verify` using the same agent.

**Coming from v2.4.0 or earlier?** Older plugins cannot show the new notification. For a managed v2 installation, obtain a reviewed v2.5.0 or newer package first. Run the command below from that package after the release is published. For v1, use the migration steps above. Standalone users should replace their single plugin with the verified release `.rbxmx`. Move any old `.rbxm` out of Plugins first.

| Platform | Command |
| --- | --- |
| macOS | `python3 bootstrap/update.py` |
| Windows | `py -3 bootstrap\update.py` |

The command shows the installed and latest stable versions and asks before downloading. Add `--check` to compare only, or `--global-only` to exclude workspaces. From v2.5.0 onward you can also run it from your installed skill folder.

**In Studio:** Open **DevFlow updates**. Allow `api.github.com` for release checks. Use **Daily checks: On** to turn off the startup check, or **Check now** at any time. With the [update companion](README.md#optional-update-companion) running, **Download Now** saves the verified ZIP to `~/Downloads`. Review the workspace scope, then choose **Install Now** to install from that ZIP or **Later** to defer. Return through **Review downloaded ZIP**. Restart Studio and any running agent or companion after installation.

By default both paths include existing managed local and cloud workspaces under `Documents/Roblox/SkillRobloxDevFlow`. Custom roots use the separate workspace instructions below. Updates stop on conflicting edits. Close other installers and reconcile the indicated files before retrying. Backups are under `~/.skill-roblox-devflow/backups`.

## Maintenance

From a reviewed package, run `python3 bootstrap/install.py COMMAND` on macOS or `py -3 bootstrap/install.py COMMAND` on Windows. Replace `COMMAND` with one of the following. Preview any write operation with `--dry-run`.

| Command | When to use it |
| --- | --- |
| `verify` | Check the installed files against the receipt and matching package without writing changes. |
| `repair` | Restore missing files from the same version. Reconcile local edits first. |
| `update` | Run from a newer reviewed release or checkout to update the managed skill and plugin. Downgrades are blocked. |
| `uninstall` | Remove only the managed global skill and plugin. Project workspaces, unrelated files, backups, and Studio history remain. |

Existing project workspaces have their own copy of the skill. To refresh one, follow [device setup](skills/skill-roblox-devflow/references/device.md) using the new `installer/setup.py install` with verified IDs and the original storage location.

The receipt and content-addressed backups live under `~/.skill-roblox-devflow/`. Remove a stale `install.lock` only after confirming no install is running. If a local directory is redirected or managed by another installer, resolve the conflict before continuing.
