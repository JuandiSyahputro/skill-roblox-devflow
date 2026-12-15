# Skill Roblox DevFlow · Repository instructions

[Overview](README.md) · [Installation](INSTALL.md) · [Skill entry point](SKILL.md) · [Contributing](CONTRIBUTING.md)

## Choose the right task

| User request                              | Where to start                                                                                                                     |
| ----------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| “Install this skill” or “Update Skill Roblox DevFlow”  | Follow [INSTALL.md](INSTALL.md). Install or maintain the user-level tools only. Never modify a game to install the skill.          |
| “Set up this place” or “Review my drafts” | Load the [operational skill](skills/skill-roblox-devflow/SKILL.md) and its references. Verify the selected Studio session in Edit mode.  |
| “Improve Skill Roblox DevFlow”                         | Work in this repository. Keep the root [discovery instructions](SKILL.md) separate from the operational skill that gets installed. |

## When changing this repository

- Use synthetic examples. Keep machine data, private game IDs, credentials, and local project history out of commits.
- Run `python3 -m unittest discover -s tests -v`. Report skipped checks separately from passing tests.
- To build a release, put Rojo on `PATH` and run `python3 installer/package.py`. On Windows, use `py -3` instead of `python3`.
- Follow the [contribution guide](CONTRIBUTING.md) for helper checksums and live tests. Use a disposable development place for Studio validation.
