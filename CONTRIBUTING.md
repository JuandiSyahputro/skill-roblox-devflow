<h1 align="center">Contributing to Skill Roblox DevFlow</h1>

<p align="center">
  <a href="https://github.com/JuandiSyahputro/skill-roblox-devflow/actions/workflows/check.yml"><img alt="Skill Roblox DevFlow tests on main" src="https://img.shields.io/github/actions/workflow/status/JuandiSyahputro/skill-roblox-devflow/check.yml?branch=main&amp;label=tests"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/github/license/JuandiSyahputro/skill-roblox-devflow"></a>
</p>

<p align="center">
  <a href="README.md">Overview</a> ·
  <a href="#report-a-bug">Report a bug</a> ·
  <a href="#submit-a-change">Submit a change</a> ·
  <a href="SECURITY.md">Security</a>
</p>

New to the project? A confusing setup step is a good first contribution. Tell us where you got stuck, or suggest the wording you wish you'd seen.

## Report a bug

[Open a bug report](https://github.com/JuandiSyahputro/skill-roblox-devflow/issues/new/choose) and include:

- Your operating system, agent, Studio version, and Skill Roblox DevFlow version.
- The steps to reproduce the problem in a disposable project.
- What you expected, what happened, and the last step that worked.

For example: “On a new Baseplate, I selected the local prompt and pressed ↓. I expected the next button to be highlighted, but the cursor stayed in the text box.”

Remove personal details and private project data. If the issue could expose data or trigger an unauthorized action, [report it privately](SECURITY.md).

## Submit a change

1. Fork the repository and create a branch for one change.
2. Edit the relevant files. Use synthetic names, IDs, and examples.
3. Check your work using the steps below.
4. Open a pull request describing the problem, the change, and how you verified it. Mention anything you couldn't test.

| I want to improve… | Start here |
| --- | --- |
| First-time setup | [README.md](README.md) and [INSTALL.md](INSTALL.md) |
| The Studio wizard | [Plugin source](studio-plugin/src) |
| How the AI agent handles drafts | [Operational skill](skills/skill-roblox-devflow/SKILL.md) and [workflow](skills/skill-roblox-devflow/references/workflow.md) |
| Installation or updates | [Machine installer](bootstrap) and [workspace installer](installer) |
| Native commit dialogs | [Desktop helpers](automation) |

## Check your work

**Release requirement:** Before tagging or publishing, require a successful [Windows release readiness](docs/validation.md#windows-release-sign-off) job for the exact release commit. The linked policy documents the one-time v2.18.0 exception for deferred live testing.

For documentation, preview the Markdown and follow the links. For code changes, use Python 3.9+ and the [Luau CLI](https://github.com/luau-lang/luau/releases). Run these commands from the repository root:

```sh
python3 -m unittest discover -s tests -v
python3 installer/package.py
```

On Windows, replace `python3` with `py -3`. If Luau checks are skipped, make sure `luau` and `luau-compile` are on your `PATH`. Keep generated files in `dist/` out of commits.

**Studio changes:** Use the [validation checklist](docs/validation.md) in a disposable development place. Never run integration tests against production. Record the OS and Studio version, and distinguish simulated checks from live results.

**Desktop helper changes:** Have the helper reviewed and update its SHA-256 checksum in the [skill manifest](skills/skill-roblox-devflow/manifest.json) before packaging.
