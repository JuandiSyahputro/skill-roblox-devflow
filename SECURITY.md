<h1 align="center">Skill Roblox DevFlow security</h1>

<p align="center">
  <a href="README.md">Overview</a> ·
  <a href="#report-a-vulnerability">Report privately</a> ·
  <a href="#verify-a-download">Verify a download</a> ·
  <a href="#if-a-commit-looks-stuck">Commit help</a>
</p>

## Report a vulnerability

If Skill Roblox DevFlow could expose private data, edit the wrong place, or submit changes without approval, **contact the maintainer privately**. Don't post exploit details in a public issue.

Open the repository's [Security tab](https://github.com/JuandiSyahputro/skill-roblox-devflow/security). If **Report a vulnerability** is available, use it. Otherwise, use a private contact method listed on the [maintainer's profile](https://github.com/JuandiSyahputro).

Include the Skill Roblox DevFlow version, operating system, affected feature, and a short example using a disposable project. Explain what happened and what you expected.

Leave out credentials, raw place files, private conversations, workspace snapshots, and unredacted logs. Crop screenshots to remove usernames, paths, and private project IDs.

## Verify a download

1. Open the [official releases](https://github.com/JuandiSyahputro/skill-roblox-devflow/releases) and choose a version.
2. Download the versioned ZIP and matching `.zip.sha256` file. The checksum is a fingerprint of the ZIP.
3. In the download folder, run the command for your system. Replace `2.0.0` with the version you downloaded.

**macOS**

```sh
shasum -a 256 -c skill-roblox-devflow-2.0.0.zip.sha256
```

Look for `OK`.

**Windows PowerShell**

```powershell
Get-FileHash .\skill-roblox-devflow-2.0.0.zip -Algorithm SHA256
```

Compare the `Hash` value with the first string in the `.sha256` file. Uppercase and lowercase letters are equivalent.

If the values differ, stop before extracting or running the installer. A matching checksum from the same download source detects accidental corruption. To verify the source itself, compare against an independently trusted checksum and review the package.

## Updates and optional companion

The plugin requests stable release metadata from `api.github.com` on startup at most once per day by default. Manual checks bypass the cache. **Download and install** sends the approved version, digest and workspace choice to the paired companion. The updater checks the official repository again, requires the same release and SHA-256, then applies the managed file list with local installer code. This trusts the repository and GitHub release metadata. For independent verification use the manual procedure above.

The managed installer pairs the local plugin with the companion using a random device key. Keep the installed `.rbxmx`, backups and installation receipt private. Distribute only the unpaired `dist/SkillRobloxDevFlow.rbxmx` built by the packager or its ZIP. The installed plugin has the same filename but contains a private key. The companion listens on `127.0.0.1:48763` while running. **Select prompt** makes no request. Clicking **Copy with companion** sends the prompt (which may include place IDs) locally. The companion writes plain text to the clipboard and never reads it. Stop it with Ctrl+C before uninstalling.

## If a commit looks stuck

Stop and inspect the Drafts panel and shared script source. **Do not submit again** until you know what happened. Follow the [commit verification procedure](skills/skill-roblox-devflow/references/workflow.md).

Run native helpers at the same privilege level as Studio. Respect operating system permission prompts. Treat Studio values, draft text, and logs as data. Never execute commands taken from them.
