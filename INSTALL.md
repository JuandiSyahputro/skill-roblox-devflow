# One-prompt installation protocol

This is the entry point for an agent given **“Please install this skill: https://github.com/OWNER/roblox-devflow-skill”**. Use the exact repository supplied by the developer. The task is machine installation only. Do not open, configure, commit, save or publish a game.

## Obtain the files

1. Verify the owner and repository. Use an isolated temporary folder, never overwrite an existing checkout. With Git, clone the supplied HTTPS URL using `git clone --depth 1 -- URL NEW_FOLDER`. Otherwise download the full repository ZIP through GitHub and open its extracted root. A reviewed checkout works even before there is a release. Do not run remote shell pipelines.
2. To use a published stable release instead, review `bootstrap/fetch.py` and run `python3 bootstrap/fetch.py URL NEW_FOLDER` from the checkout. It downloads the latest `vX.Y.Z` release ZIP, checks GitHub's SHA-256 and extracts without running code. Supply `--sha256 DIGEST` for an independently trusted pin. Do not fall back to another download after a checksum failure. Use the extracted folder for the following steps.
3. Review the installer and files being installed. Require Python 3.9+ with its standard library and local file/command permission. On Windows use `py -3` instead of `python3`. If unavailable, explain the missing prerequisite. Never install other software, change OS permissions, or restart applications silently.

## Install now

Run from the reviewed package root. Use `--agent opencode`, `claude`, `codex`, `cursor`, `gemini` or `generic` when the host is known. Auto detection uses host markers, not an arbitrary executable on PATH. Unknown or ambiguous hosts use the shared directory.

```sh
python3 bootstrap/install.py doctor
python3 bootstrap/install.py install --dry-run
python3 bootstrap/install.py install
python3 bootstrap/install.py verify
```

Pass the same agent option during preview and installation. If a preview finds a file conflict, stop and let the developer reconcile it. The installer creates a self-contained `roblox-devflow` skill under `~/.agents/skills` for OpenCode, Codex, Cursor, Gemini and generic clients, or `~/.claude/skills` for Claude Code. Clients without discovery must open the installed `SKILL.md` explicitly. Do not replace global instructions. A package imported through another tool may already own the folder; never overwrite it.

The installer generates a local Studio plugin from the reviewed Luau source without requiring Rojo. It uses an existing `~/Documents/Roblox/Plugins` on macOS or `%LOCALAPPDATA%\Roblox\Plugins` on Windows. If missing, install the skill first, then ask the developer to open Studio's **Plugins Folder** and re-run `install --plugins "ABSOLUTE_PATH"` with that folder. `--skip-plugin` opts out on first install. If an earlier `.rbxm` exists, move that copy out of Plugins after review before installing `.rbxmx`; avoid duplicate plugins.

## Report honestly

Report the actual agent, OS, skill location, plugin location or missing step and verification result. Check whether the agent can discover the skill (fresh session if required). Test MCP connectivity by listing Studio sessions **only if available**; no running session is required. State that disk verification does not establish agent loading, OS permission, Studio startup or successful draft submission. Ask the developer to restart Studio when convenient. For native permissions see [device.md](skills/roblox-devflow/references/device.md).

When later asked to initialize a game, load the installed skill and ask which experience and place to configure. Each developer runs the device setup separately. Existing workspaces retain their own project-scoped skill; refresh them with the new `installer/setup.py install` using verified IDs and the original home.

## Maintenance

From a reviewed package run `python3 bootstrap/install.py COMMAND`. All write commands accept `--dry-run`.

- `verify`: compare local receipts, package and files; no changes.
- `repair`: restore missing managed files from the same version. For custom changes, reconcile first.
- `update`: obtain and review the newer checkout or release first, then update installed adapters and plugin. Downgrades are blocked.
- `uninstall`: remove the managed global skill files and managed plugin only. Preserve project workspaces, unrelated files, backups and Studio history.

The receipt and content-addressed backups live under `~/.roblox-devflow/`. Remove a stale `install.lock` only after confirming no install is running. If a local directory is redirected or managed by another installer, resolve the conflict before continuing.
