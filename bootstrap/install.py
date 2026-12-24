"""Install or maintain the user-level Skill Roblox DevFlow skill without opening a place."""
import argparse
import json
import os
from pathlib import Path
import platform
import secrets
import subprocess
import sys
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "installer"))
import setup as device

AGENTS = {
    "opencode": ".agents", "codex": ".agents", "gemini": ".agents",
    "cursor": ".agents", "claude": ".claude", "generic": ".agents",
}
HOST_MARKERS = {
    "OPENCODE_SESSION_ID": "opencode", "CLAUDECODE": "claude",
    "CODEX_THREAD_ID": "codex", "GEMINI_CLI": "gemini", "CURSOR_AGENT": "cursor",
}
MODEL = "SkillRobloxDevFlow.rbxmx"
WINDOWS_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
WINDOWS_LAUNCHER = "Skill Roblox DevFlow"
WINDOWS_PERSONALIZE = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"


def windows_launcher():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, WINDOWS_RUN) as key:
            value, kind = winreg.QueryValueEx(key, WINDOWS_LAUNCHER)
    except FileNotFoundError:
        return None
    if kind != winreg.REG_SZ or not value:
        raise ValueError("Unexpected DevFlow startup entry. Inspect it before continuing.")
    return value


def detect(env):
    matches = {agent for var, agent in HOST_MARKERS.items() if env.get(var)}
    return matches.pop() if len(matches) == 1 else "generic"


def plugin_dir(home, system, env):
    if system == "Windows":
        base = env.get("LOCALAPPDATA")
        if not base or not Path(base).is_absolute():
            return None
        return Path(base) / "Roblox" / "Plugins"
    if system == "Darwin":
        return home / "Documents/Roblox/Plugins"
    return None


def system_appearance():
    """Read only the app theme. Unavailable preferences fall back to Studio."""
    try:
        if sys.platform == "darwin":
            result = subprocess.run(["/usr/bin/defaults", "read", "-g", "AppleInterfaceStyle"],
                                    capture_output=True, timeout=1)
            if result.returncode == 0:
                return {b"Dark": "dark", b"Light": "light"}.get(result.stdout.strip())
            # macOS removes this preference in light mode.
            if b"does not exist" in result.stderr:
                return "light"
        elif sys.platform == "win32":
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, WINDOWS_PERSONALIZE) as prefs:
                value, kind = winreg.QueryValueEx(prefs, "AppsUseLightTheme")
                if kind == winreg.REG_DWORD:
                    return {0: "dark", 1: "light"}.get(value)
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def model(clipboard_key=None, source_root=ROOT, appearance=None):
    # Shared by the device installer and the unpaired standalone release.
    tree = ET.Element("roblox", version="4")
    parent = tree
    for index, (kind, name, file) in enumerate([
        ("Script", "SkillRobloxDevFlow", "init.server.luau"),
        ("ModuleScript", "Project", "Project.luau"),
    ]):
        item = ET.SubElement(parent, "Item", {"class": kind, "referent": str(index)})
        props = ET.SubElement(item, "Properties")
        ET.SubElement(props, "string", name="Name").text = name
        if index == 0:
            ET.SubElement(props, "token", name="RunContext").text = "0"
        source = (source_root / "studio-plugin/src" / file).read_text(encoding="utf-8")
        if index == 0 and clipboard_key:
            if len(clipboard_key) != 64 or any(c not in "0123456789abcdef" for c in clipboard_key):
                raise ValueError("Invalid local clipboard pairing")
            source = source.replace('local clipboardKey = ""', f'local clipboardKey = "{clipboard_key}"', 1)
            if appearance in ("dark", "light"):
                source = source.replace('local initialAppearance = ""', f'local initialAppearance = "{appearance}"', 1)
        ET.SubElement(props, "string", name="Source").text = source
        parent = item
    return ET.tostring(tree, encoding="utf-8")


def payload(source=ROOT, version=device.VERSION):
    result = {name.removeprefix(device.SKILL): (source / name).read_bytes()
              for name in device.files()}
    manifest = json.loads(result["manifest.json"])
    if manifest["name"] != "skill-roblox-devflow" or manifest["version"] != version:
        raise ValueError("Skill and installer versions differ")
    actual = {k: device.sha(v) for k, v in result.items() if k.startswith("automation/")}
    if actual != manifest["sha256"]:
        raise ValueError("Helper checksum mismatch")
    return result


def apply(changes, state_dir):
    """Preflight happens before this point. Roll back a failed batch if still safe."""
    done = []
    try:
        for path, old, new in changes:
            if old is not None:
                backup = state_dir / "backups" / device.sha(old)
                if device.read(backup) is None:
                    device.write(backup, old, None)
                if device.read(backup) != old:
                    raise ValueError("Backup verification failed")
            if new is None:
                if device.read(path) != old:
                    raise ValueError(f"Concurrent edit: {path}")
                path.unlink()
            else:
                device.write(path, new, old)
            done.append((path, old, new))
            if device.read(path) != new:
                raise ValueError(f"Readback failed: {path}")
    except Exception:
        for path, old, new in reversed(done):
            if device.read(path) == new:
                if old is None:
                    path.unlink()
                else:
                    device.write(path, old, new)
        raise


def manage(home, command, agent, plugins=None, skip_plugin=False, dry_run=False, confirm=False,
           *, source=ROOT, version=device.VERSION, plan=None):
    state_dir = device.check_path(home / ".skill-roblox-devflow")
    if command=="uninstall" and (home / "Library/LaunchAgents/com.skill-roblox-devflow.places.plist").exists():
        raise ValueError("Run python3 automation/clipboard.py --disable-on-demand from the installed skill folder before uninstalling.")
    if command=="uninstall" and sys.platform=="win32" and home==Path.home() and windows_launcher() is not None:
        raise ValueError("Run py -3 automation\\clipboard.py --disable-on-demand from the installed skill folder before uninstalling. If py -3 fails, use python (3.9+).")
    receipt = state_dir / "installation.json"
    previous = device.read(receipt)
    legacy = home / ".roblox-devflow/installation.json"
    old_receipt = device.read(legacy)
    migrating = command == "migrate-v1"
    if migrating:
        if previous is not None or old_receipt is None:
            raise ValueError("Migration requires one managed v1 installation and no v2 receipt")
        if device.read(legacy.parent / "install.lock") is not None:
            raise ValueError("Another installer is active")
        if not dry_run and not confirm:
            raise ValueError("Preview with --dry-run, then approve with --confirm")
        previous = old_receipt
    elif old_receipt is not None:
        raise ValueError("Found a v1 installation. Preview migrate-v1 --dry-run first.")
    state = json.loads(previous) if previous is not None else {"files": {}, "roots": []}
    if previous is None and command != "install":
        raise ValueError("No managed installation. Run install first.")
    if previous is not None and command != "uninstall":
        before, after = device.semver(state["version"]), device.semver(version)
        if after < before:
            raise ValueError("Refusing a downgrade")
        if migrating and before[0] != 1:
            raise ValueError("Expected a v1 receipt")
        if after > before and command != "update" and not migrating:
            raise ValueError("Use update for a new version")
    roots = set(state["roots"])
    if command == "install":
        roots.add(AGENTS[agent])
    if not roots or not roots <= set(AGENTS.values()):
        raise ValueError("Invalid skill roots")
    content = payload(source, version)
    targets = {}
    old_paths = set()
    for name in sorted(roots):
        folder = home / name / "skills/skill-roblox-devflow"
        old_folder = folder.with_name("roblox-devflow")
        if not migrating and (old_folder / "SKILL.md").exists():
            raise ValueError(f"Review the unmanaged legacy skill: {old_folder}")
        for relative, data in content.items():
            targets[folder / relative] = data
            if not relative.startswith("bootstrap/") and relative not in (
                    "studio-plugin/src/init.server.luau", "installer/release_notes.py", "installer/promotion.py", "automation/clipboard.py",
                    "references/update-and-validate.md"):
                old_paths.add(old_folder / relative)
    notices = []
    prior_plugin = state.get("plugins")
    if prior_plugin:
        if plugins and str(plugins) != prior_plugin:
            raise ValueError("Plugin folder changed. Review the previous installation first.")
        plugins = Path(prior_plugin)
    elif skip_plugin or command != "install":
        plugins = None
    elif plugins is None:
        plugins = plugin_dir(home, platform.system(), os.environ)
        if not plugins or not plugins.is_dir():
            notices.append("Plugin not installed. Open Studio's Plugins Folder and rerun install --plugins PATH.")
            plugins = None
    clipboard_key = None
    initial_appearance = state.get("initialAppearance")
    if plugins:
        if not plugins.is_absolute() or (not plugins.is_dir() and command != "uninstall"):
            raise ValueError("Specify an existing Studio Plugins folder")
        for name in ("SkillRobloxDevFlow.rbxm", "SkillRobloxDevFlow.lua", "RobloxDevFlow.rbxm", "RobloxDevFlow.lua"):
            if (plugins / name).exists() and command != "uninstall":
                raise ValueError(f"Another plugin exists: {plugins / name}. Avoid loading two copies.")
        # Only the installed plugin and its private receipt share this pairing.
        clipboard_key = state.get("clipboardKey") or secrets.token_hex(32)
        # Verify against the installed bytes, even after the OS changes appearance.
        if command in ("install", "update", "migrate-v1") and initial_appearance is None:
            initial_appearance = system_appearance()
        targets[plugins / MODEL] = model(clipboard_key, source, initial_appearance)
        old_plugin = plugins / "RobloxDevFlow.rbxmx"
        if not migrating and old_plugin.exists() and command != "uninstall":
            raise ValueError(f"Review the legacy plugin: {old_plugin}")
        old_paths.add(old_plugin)
    managed = state["files"]
    retire = []
    if migrating:
        if set(managed) != {str(p) for p in old_paths}:
            raise ValueError("Unexpected v1 receipt paths. Review manually.")
        for path in sorted(old_paths):
            data = device.read(path)
            if data is None or device.sha(data) != managed[str(path)]:
                raise ValueError(f"Missing or modified v1 file: {path}")
            retire.append((path, data, None))
        retire.append((legacy, old_receipt, None))
        managed, previous = {}, None
        notices.append("Back up and retire only verified v1 files. Migrate project folders and Studio places separately.")
    if set(managed) - {str(p) for p in targets}:
        raise ValueError("Unrecognized receipt paths. Review before changing files.")
    changes, hashes, problems = [], {}, []
    for path, data in targets.items():
        key = str(path)
        old = device.read(path)
        if old is not None and managed.get(key) != device.sha(old):
            problems.append(f"Unmanaged or modified file: {path}")
            continue
        if command == "uninstall":
            if old is not None:
                changes.append((path, old, None))
            continue
        hashes[key] = device.sha(data)
        if data != old:
            changes.append((path, old, data))
    if problems:
        raise ValueError("\n".join(problems))
    new = None if command == "uninstall" else device.encode({
        "version": version, "roots": sorted(roots), "files": hashes,
        "plugins": str(plugins) if plugins else None,
        "clipboardKey": clipboard_key,
        # Older updaters can install current sources without this optional field.
        **({"initialAppearance": initial_appearance}
           if initial_appearance is not None or "initialAppearance" in state else {}),
    })
    if previous != new:
        changes.append((receipt, previous, new))
    changes.extend(retire)
    if command == "verify" and changes:
        raise ValueError("Missing or outdated files; run repair from the matching reviewed package")
    if plan is not None:
        plan.extend(changes)
    elif not dry_run and command != "verify":
        apply(changes, state_dir)
    result = {"action": command, "dryRun": dry_run, "version": state.get("version") if new is None else version,
            "filesChangedOrPlanned": len(changes), "agent": agent,
            "skillFolders": [str(home / n / "skills/skill-roblox-devflow") for n in sorted(roots)],
            "plugin": str(plugins / MODEL) if plugins else None, "notices": notices,
            "manualChecks": device.diagnose()["manualChecks"]}
    if plugins and command != "uninstall" and not dry_run and plan is None:
        # Use the interpreter that actually ran setup, even without the Windows py launcher.
        root = AGENTS[agent] if AGENTS[agent] in roots else sorted(roots)[0]
        folder = home / root / "skills/skill-roblox-devflow"
        result["companion"] = {
            "connection": "not checked",
            "workingDirectory": str(folder),
            "manualStart": [sys.executable, str(folder / "automation/clipboard.py"), "--places-session"],
            "nextStep": "If no launcher is configured, start the helper separately. In Studio choose Enable companion or Retry connection within three minutes.",
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["install","update","verify","repair","uninstall","doctor","migrate-v1"])
    parser.add_argument("--confirm", action="store_true", help="Approve migration of verified v1 files")
    parser.add_argument("--agent", choices=["auto", *AGENTS], default="auto")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--plugins", type=Path, help="Existing Studio Plugins folder")
    group.add_argument("--skip-plugin", action="store_true", help="Install only the skill on first setup")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    home = Path.home()
    agent = detect(os.environ) if args.agent == "auto" else args.agent
    if args.command == "doctor":
        print(device.encode({**device.diagnose(), "agent": agent,
              "pluginCandidate": str(plugin_dir(home, platform.system(), os.environ) or "unknown")}).decode())
        return
    plugins = Path(os.path.abspath(args.plugins.expanduser())) if args.plugins else None
    def run():
        print(device.encode(manage(home, args.command, agent, plugins, args.skip_plugin, args.dry_run, args.confirm)).decode())
    if args.dry_run or args.command == "verify":
        return run()
    lock = device.check_path(home / ".skill-roblox-devflow/install.lock")
    lock.parent.mkdir(exist_ok=True)
    lock.open("x").close()
    try:
        run()
    finally:
        lock.unlink()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as exc:
        sys.exit(f"Skill Roblox DevFlow stopped: {exc}")
