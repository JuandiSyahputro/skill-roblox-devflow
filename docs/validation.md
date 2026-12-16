# Validation and troubleshooting

For promotion testing use separate disposable ALPHA, BETA and PRODUCTION places. Exercise **Release Manager** with keyboard navigation. Compare a two-change release, cancel first, then verify a separate full backup and approve a scoped transfer. Confirm one destination checkpoint, unchanged destination IDs, flags and prior history, and a matching numeric save with exact title and description. Reject an altered backup, changed source, pending drafts, duplicate transfer and missing readback. Try a second release to check the exclusive baseline. Confirm production requires manual commits and saves. Do not publish.

In a configured cloud test place open **Check Drafts Mode**. Verify the ID pair in the prompt, exercise all four choices and reopen the wizard. It should reset to **Unverified** without changing Studio settings. With a second collaborator still connected after enabling drafts, verify the agent reports restart pending. After everyone exits and rejoins, confirm the switch and session state again. An empty Drafts panel alone must not pass the check.

Run `python3 -m unittest discover -s tests -v`. Tests use temporary directories, a Luau tree double and generated commands. Luau checks are skipped if the binaries are absent. These tests do not install a plugin or submit a real commit.

Before deployment use a **disposable saved development place** and a separate account/session for joining tests.

1. Confirm startup prompts with the right IDs. Cancel: no new folder. Choose another experience: no writes. Select ALPHA, confirm and inspect the schema. Undo, redo and reopen; there should be one configuration. Check the widget at its minimum width.
2. On a second device, confirm the existing version remains intact. Run the setup prompt; compare the local snapshot with Studio. Try a stale snapshot and a modified managed file. Both must stop.
3. For legacy adoption, use a copy. Confirm original logs remain, version and matching flags carry over, a second writer is disabled, and no other place is touched.
4. Test a read-only question, Keep Draft and Review Changes. None should create a version. Test an approved whitespace-only diff with an unrelated draft present. Only the approved row may be selected. Recheck its shared source and the untouched draft. Verify the username folder, SourceEntry, one semantic increment, one save, no publish.
5. On Windows run `automation/windows/Test-Commit.ps1` with Desktop PowerShell 5.1. Check real modal identity and writable ValuePattern using Accessibility Insights if necessary. On macOS verify Accessibility and Automation for the process actually hosting the agent. Use manual completion for unsupported/localized dialogs. Never retry a pending submission.
6. Test PRODUCTION on a disposable profile: both automation steps must remain manual. Simulate a conflicting release and make sure the agent stops before saving. A failed notes edit is not a reason to create a second save.

If the toolbar is missing check the local Plugins folder, restart Studio in Edit mode and inspect Output. If the command says “Wrong Studio target”, refresh the Studio session list; never edit the command to bypass the check. An unsupported schema or duplicate target needs a maintainer's review.
