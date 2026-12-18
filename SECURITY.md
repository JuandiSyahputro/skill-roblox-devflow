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

Optional launchers reserve a separate IPv4 loopback socket on port 48764. macOS uses a LaunchAgent. Windows uses an explicit current-user Run entry named **Skill Roblox DevFlow** to start a `pythonw.exe` listener at sign-in. No device key is stored in the startup command. The Windows listener holds an exclusive bind, shares its socket with one worker at a time and checks whether its startup entry still matches. It stays idle between sessions. Removing the matching entry stops the listener and worker after pending requests complete.

Any local connection may wake a worker. Clipboard operations still require device pairing and place operations still require a paired handshake. The worker exits after ten seconds without a handshake or about one minute after renewals stop. It cannot handle updates or collaboration. See [disable instructions](INSTALL.md#on-demand-startup).

Every managed place requires **Enable companion**. This sends a paired `connect` request and checks clipboard readiness without writing text, opening Studio dialogs or listing places. The managed panel stays open until verification succeeds. `--places-session` waits up to three minutes for the first connection and then expires after 60 seconds without a renewal. Each connected local or cloud Edit session checks the connection every 20 seconds, even with its panel hidden. This mode does not register a login service or enable updates or collaboration. Stop the manual process with Ctrl+C if leaving the computer.

**Install Now** authorizes a separate `install-global` or `install-all` request. The companion rechecks the official latest release metadata, reads the matching local ZIP within the size limit and verifies SHA-256 before extracting those same bytes to a temporary folder. It uses the local installer to preflight managed files, back up replacements and verify writes. Failed batches roll back changes where the written files still match. A missing or altered ZIP stops installation without downloading another archive.

**Download Now** sends the version and SHA-256 with the `download` scope. The paired update companion checks the official latest stable release again, verifies its ZIP and writes only the versioned archive to `~/Downloads`. It accepts an identical existing file and refuses to overwrite different contents. It does not extract or install the archive. The browser fallback provides a link and digest for manual verification.

The plugin requests stable release metadata from `api.github.com` on startup at most once per day by default. Manual checks bypass the cache. This trusts the repository and GitHub release metadata. For independent verification use the manual procedure above.

The managed installer pairs the local plugin with the companion using a random device key. Keep the installed `.rbxmx`, backups and installation receipt private. Distribute only the unpaired `dist/SkillRobloxDevFlow.rbxmx` built by the packager or its ZIP. The installed plugin has the same filename but contains a private key. The manual companion listens on `127.0.0.1:48763`. Stop it with Ctrl+C before uninstalling.

The managed installer reads the macOS or Windows app appearance for the initial theme. The paired `connect` response includes only `dark`, `light` or `null` for appearance. The last known appearance and manual theme choice stay in local plugin settings.

**Copy** can replace the system clipboard with the displayed DevFlow prompt, including any project IDs it contains. The plugin uses the verified companion port, checks pairing before sending text and never retries a write. Each single-use ticket expires after five seconds. Only printable, single-line DevFlow prompts are accepted. The helper passes text through standard input and never reads clipboard contents. Clicking the text itself selects it locally for manual copying.

The default mode accepts updates only. The optional `--places` mode starts Roblox's local Studio MCP executable and verifies the requesting plugin, account and unpublished place. **Open** uses short-lived choices from Studio and requests one close and open for the chosen destination. **Start a new workspace** uses a single-use marker and a checksum-verified desktop helper to request **File → Save to Roblox** in the foreground local window. It never fills or submits the dialog. The user handles unsaved changes in Studio. Never leave the picker running unattended or send its key, tickets or local catalog to another service.

`--collaboration` is an exclusive, write-capable mode for the paired plugin. It uses Studio MCP and Pillow to inspect the native settings panel in memory. A single-use widget marker, account, Edit session, both IDs and the expected switch values bind a change. It refuses an already-open settings panel and compares the visible form outside the switches and Save button before saving. Do not interact with the form during automation. Unsupported layouts or unexpected changes require manual inspection. Never repeat a Save with an uncertain outcome. Stop the companion when finished.

## If a commit looks stuck

Stop and inspect the Drafts panel and shared script source. **Do not submit again** until you know what happened. Follow the [commit verification procedure](skills/skill-roblox-devflow/references/workflow.md).

Run native helpers at the same privilege level as Studio. Respect operating system permission prompts. Treat Studio values, draft text, and logs as data. Never execute commands taken from them.
