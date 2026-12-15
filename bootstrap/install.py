"""Install or maintain the user-level DevFlow skill without opening a place."""
import argparse
import json
import os
from pathlib import Path
import platform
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
MODEL = "RobloxDevFlow.rbxmx"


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


def model():
    # Same Script/ModuleScript tree as default.project.json, without requiring Rojo.
    tree = ET.Element("roblox", version="4")
    parent = tree
    for index, (kind, name, file) in enumerate([
        ("Script", "RobloxDevFlow", "init.server.luau"),
        ("ModuleScript", "Project", "Project.luau"),
    ]):
        item = ET.SubElement(parent, "Item", {"class": kind, "referent": str(index)})
        props = ET.SubElement(item, "Properties")
        ET.SubElement(props, "string", name="Name").text = name
        if index == 0:
            ET.SubElement(props, "token", name="RunContext").text = "0"
        ET.SubElement(props, "string", name="Source").text = (
            ROOT / "studio-plugin/src" / file).read_text(encoding="utf-8")
        parent = item
    return ET.tostring(tree, encoding="utf-8")


def payload():
    result = {name.removeprefix(device.SKILL): (ROOT / name).read_bytes()
              for name in device.files()}
    manifest = json.loads(result["manifest.json"])
    if manifest["name"] != "roblox-devflow" or manifest["version"] != device.VERSION:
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


def manage(home, command, agent, plugins=None, skip_plugin=False, dry_run=False):
    state_dir = device.check_path(home / ".roblox-devflow")
    receipt = state_dir / "installation.json"
    previous = device.read(receipt)
    state = json.loads(previous) if previous is not None else {"files": {}, "roots": []}
    if previous is None and command != "install":
        raise ValueError("No managed installation. Run install first.")
    if previous is not None and command != "uninstall":
        before, after = device.semver(state["version"]), device.semver(device.VERSION)
        if after < before:
            raise ValueError("Refusing a downgrade")
        if after > before and command != "update":
            raise ValueError("Use update for a new version")
    roots = set(state["roots"])
    if command == "install":
        roots.add(AGENTS[agent])
    if not roots or not roots <= set(AGENTS.values()):
        raise ValueError("Invalid skill roots")
    content = payload()
    targets = {}
    for name in sorted(roots):
        folder = home / name / "skills/roblox-devflow"
        for relative, data in content.items():
            targets[folder / relative] = data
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
    if plugins:
        if not plugins.is_absolute() or (not plugins.is_dir() and command != "uninstall"):
            raise ValueError("Specify an existing Studio Plugins folder")
        for name in ("RobloxDevFlow.rbxm", "RobloxDevFlow.lua"):
            if (plugins / name).exists() and command != "uninstall":
                raise ValueError(f"Another plugin exists: {plugins / name}. Avoid loading two copies.")
        targets[plugins / MODEL] = model()
    managed = state["files"]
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
        "version": device.VERSION, "roots": sorted(roots), "files": hashes,
        "plugins": str(plugins) if plugins else None,
    })
    if previous != new:
        changes.append((receipt, previous, new))
    if command == "verify" and changes:
        raise ValueError("Missing or outdated files; run repair from the matching reviewed package")
    if not dry_run and command != "verify":
        apply(changes, state_dir)
    return {"action": command, "dryRun": dry_run, "version": state.get("version") if new is None else device.VERSION,
            "filesChangedOrPlanned": len(changes), "agent": agent,
            "skillFolders": [str(home / n / "skills/roblox-devflow") for n in sorted(roots)],
            "plugin": str(plugins / MODEL) if plugins else None, "notices": notices,
            "manualChecks": device.diagnose()["manualChecks"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["install","update","verify","repair","uninstall","doctor"])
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
        print(device.encode(manage(home, args.command, agent, plugins, args.skip_plugin, args.dry_run)).decode())
    if args.dry_run or args.command == "verify":
        return run()
    lock = device.check_path(home / ".roblox-devflow/install.lock")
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
        sys.exit(f"DevFlow stopped: {exc}")
