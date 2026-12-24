# DevFlow · Download, install and validate

Read both workflows when someone asks to download, install or update Skill Roblox DevFlow, including “download the latest version”, “unduh versi terbaru” and “tolong update DevFlow”. Use the developer's language. The prompts below are reusable instructions, not permission to run every step.

**Check only:** report installed and available versions. **Download only:** stop after verifying the ZIP and reporting its location. **Install or update:** follow the first workflow, then offer the second on Windows. **Validate only:** use the installed build; do not upgrade it. Preserve an explicitly requested version or commit instead of substituting another build.

## Prompt 1 — Download, install or update

On Windows, verify `py -3 --version` before using the examples below. If unavailable or unsuitable, check `python --version` and use `python` for all steps if it provides Python 3.9+. Do not retry an installation just to switch interpreters.

> Help me get the latest stable Skill Roblox DevFlow release from https://github.com/JuandiSyahputro/skill-roblox-devflow. Detect my OS, AI agent and existing installation. Follow the requested scope above. Report the version, verification results and any manual steps. Respond in Bahasa Indonesia.

1. Use the official [stable release](https://github.com/JuandiSyahputro/skill-roblox-devflow/releases/latest), not the development branch. Verify the versioned release ZIP against the GitHub asset SHA-256 before extracting or running anything. Stop on a missing or mismatched digest, conflicting download or unexpected version. Never overwrite a different file. For download only, stop here.
2. Read the verified package's `INSTALL.md` and review the installer. If the request concerns a newer version, read its copy of this guide too, if present. Check Python 3.9+, agent discovery, local command access and the Studio plugin folder. On Windows check Windows PowerShell 5.1, Studio and MCP availability. Report unavailable checks; no game is needed.
3. Use the actual agent: `codex`, `opencode`, `cursor`, `gemini`, `claude` or `generic`. Check existing managed roots before installing. For another client verify it can load `SKILL.md` and reach Studio MCP. Do not assume folder installation proves integration.
4. From the reviewed package use `py -3 bootstrap/install.py` on Windows or `python3 bootstrap/install.py` on macOS. Run `doctor`, then preview `install` for a new device or `update` for an existing managed installation with `--agent <agent> --dry-run`. For v1 follow the migration section in `INSTALL.md`. Show affected files and conflicts; ask before applying the reviewed scope. Preserve pairing, local edits, workspaces, custom rules, memory and history. Never edit, commit, save or publish a game during setup.
5. Run `verify` with the same agent. Report actual version, paths, remaining permissions and restart steps. File verification does not start the Companion. For a paired plugin, explain the manual `--places-session` command from the verified installed directory using the same interpreter. Offer the optional launcher separately; enable it only with explicit consent. Never enable startup just to download. After restart, guide the user to **Enable companion** or **Retry connection**. Report discovery, MCP and Studio connection separately; mark unchecked results unverified. Offer Windows validation and wait for consent unless already requested.

## Prompt 2 — Live Windows compatibility report

> Load skill-roblox-devflow and validate the installed version on Windows. Use a disposable test place and synthetic data. Follow `docs/validation.md` from the matching release or commit. Report results in Bahasa Indonesia.

1. Confirm the test target and account in Studio MCP Edit mode. Stop if the target is ambiguous or production. Request separate approval before shared changes, migration, rollback, commits or saves. Never publish.
2. Check agent discovery and MCP; Windows launcher startup, activation and reconnection; Light/Dark system detection and manual override; English and Indonesian navigation, grouped tools, keyboard controls and display scaling.
3. Check automatic copying, status above every Copy button, manual Ctrl+C and reactivation. Check release detection, reminders, download verification, update review and restart with isolated fixtures. Do not replace the build being tested.
4. Check rules detection, custom rules, concurrent edits, backup and rollback; Team Create and Drafts Mode detection; AutoCommit, AutoSave, Release Manager and native dialog readiness. Record unapproved or inaccessible actions as **NOT TESTED**.
5. Return **Windows Compatibility Report**: Windows build, Studio build, agent and version, DevFlow version and exact tested commit if known, Python and PowerShell versions, language and scaling. For each check give **PASS**, **FAIL** or **NOT TESTED**, evidence, errors, reproduction steps and recommended fixes. Separate simulations from live results. Redact credentials, private IDs, paths and pairing details. Never attest to a build or test you could not verify.
