# Roblox DevFlow Skill

A Studio setup wizard and portable AI agent skill for Team Create. Configure a place once, onboard each developer separately, then use the same draft review, changelog and semantic version workflow across projects. No Git repository is needed for the game.

**v1.3.0 · Preview** — Built for Studio Edit mode. Native submissions require a supported desktop and explicit approval. No automatic publishing. The plugin does not run a background agent.

## Install with one prompt

Paste this prompt into an agent with web, file and command access:

```text
Please install this skill: https://github.com/JuandiSyahputro/roblox-devflow-skill
Follow INSTALL.md, verify the installation, and report any manual steps.
```

**For agents:** [INSTALL.md](INSTALL.md) is the installation entry point. Use the complete package, not just the Markdown file. No project IDs, Studio session or Rojo installation are needed for machine setup. Python 3.9+ is required. OpenCode, Codex, Gemini and Cursor use the shared user skill folder; Claude Code has its own. Detection and filesystem permissions vary by client.

Alternatively run `python3 bootstrap/install.py install` then `python3 bootstrap/install.py verify` from a reviewed checkout. The bootstrap generates `RobloxDevFlow.rbxmx` in an existing Studio Plugins folder. Do not install the binary `.rbxm` alongside it.

## Get started

With the DevFlow window focused, use **↑ / ↓** to move between actions and **Enter** to choose. Activate **Select prompt**, then press **⌘C** on macOS or **Ctrl+C** on Windows to copy the full prompt into your agent.

1. Complete the machine installation above. For manual setup instead, extract the release ZIP or [build the plugin](#build-from-source) and copy only `dist/RobloxDevFlow.rbxm` to Studio's **Plugins Folder**.
2. Restart Studio when ready. On a new Baseplate, choose **Create a cloud experience**, **Continue developing locally**, **Open an existing experience** or **Cancel**. Local mode: save your place to disk and ask your agent to start a local workspace. Keep the printed path. [Resume or migrate later](skills/roblox-devflow/references/device.md#local-onboarding).
3. For cloud places, confirm the experience **and** place IDs in the DevFlow wizard. Pick Single, Alpha, Beta or Production, then confirm setup. Cancel makes no project changes. Already configured? Only follow the device instructions. Each place is independent.
4. Ask your agent with Studio MCP to load the installed `roblox-devflow` skill, or open the extracted package for manual setup. Paste the prompt below. Open the printed project workspace for future sessions.

```text
Initialize Roblox DevFlow. Load the roblox-devflow skill and its references.
List available Studio targets and ask which experience and place I want.
Verify the two IDs in Edit mode, guide me through setup if needed, then
configure only this device. Run doctor, install, check, import a live snapshot
and verify it. Report the workspace path, permissions and untested capabilities.
Do not commit, version, save or publish during onboarding.
```

Bahasa Indonesia: **“Siapkan DevFlow. Baca skills/roblox-devflow/SKILL.md. Tanyakan experience dan place yang dipilih, lalu siapkan perangkat ini dan verifikasi konteks. Jangan commit, simpan, atau publish.”**

## What runs where

| Component | Responsibility |
| --- | --- |
| [Studio plugin](studio-plugin/src) | Detects an unconfigured place, requests confirmation and generates `ServerStorage.DevFlow`. Tracks local acknowledgment per account and place. |
| [Agent skill](skills/roblox-devflow/SKILL.md) | Selects between MCP sessions, generates messages from actual changes, requests approval and verifies shared edits. |
| [Device installer](installer/setup.py) | Creates isolated project folders, installs guidance, checks managed files and generates reviewed Studio commands. |
| [Native helpers](automation) | Fill a verified English commit dialog when the approved operation cannot be completed directly via MCP. |

The wizard only configures the current Studio window. Use the agent to compare multiple sessions. Studio cannot grant desktop permissions or run the installer on its own. Agents must load the skill and have the required tools. Without them, use the manual workflow.

## Example session

> Inspect the pending drafts. Don't modify anything.

> Add a countdown to the lobby and show me the tested diff before committing.

The agent proposes a message and version. Choose **AutoCommit**, **Keep Draft** or **Review Changes**. Once the approved source is shared and the drafts are cleared, the agent records a version, verifies its author and links, and saves with notes if the environment permits it. Studio's numeric place version is separate from the project's `major.minor.patch`.

## Build from source

Use [Rojo 7](https://rojo.space/) and Python 3.9+. Install the [Luau CLI](https://github.com/luau-lang/luau/releases) on PATH for Luau tests.

```sh
python3 -m unittest discover -s tests -v
python3 installer/package.py
```

Windows: substitute `py -3` for `python3`. The packager runs `rojo build`, checks helper hashes and creates `dist/RobloxDevFlow.rbxm` and `dist/roblox-devflow-skill-1.3.0.zip`. Upload the ZIP and `.sha256` as assets on the `v1.3.0` GitHub release; generated binaries and local project data are excluded from source control.

See [configuration and migration](docs/configuration.md), [device setup](skills/roblox-devflow/references/device.md), [versioning procedure](skills/roblox-devflow/references/workflow.md) and [validation checklist](docs/validation.md).

MIT licensed. Independent project; not affiliated with Roblox.
