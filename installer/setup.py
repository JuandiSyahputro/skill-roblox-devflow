"""DevFlow device installer and Studio MCP command generator (no network access)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sys
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[1]
SKILL = "skills/roblox-devflow/"
PROFILES = ("SINGLE", "ALPHA", "BETA", "PRODUCTION")
VERSION = "1.3.0"


def default_home():
    if os.name == "nt":
        import winreg
        key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as registry:
            docs = Path(os.path.expandvars(winreg.QueryValueEx(registry, "Personal")[0]))
            if not docs.is_absolute() or not docs.is_dir():
                raise ValueError("Supply --home for this machine")
    else:
        docs = Path.home() / "Documents"
    return docs / "Roblox" / "DevFlow"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def check_ids(universe, place):
    for value in (universe, place):
        if type(value) is not int or not 0 < value < 2**53:
            raise ValueError("Use exact, positive Roblox IDs")


def check_path(path):
    for item in (path, *path.parents):
        if item.is_symlink() or (os.name == "nt" and item.exists() and
                                 getattr(item.lstat(), "st_file_attributes", 0) & 0x400):
            raise ValueError(f"Use a direct path, not a link or junction: {item}")
    return path


def read(path):
    return path.read_bytes() if check_path(path).exists() else None


def write(path, content, old):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(content)
    try:
        if read(path) != old:
            raise ValueError(f"Concurrent edit: {path}")
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def diagnose():
    return {
        "version": VERSION, "os": platform.system(), "architecture": platform.machine(),
        "python": platform.python_version(),
        "onPath": {k: bool(shutil.which(k)) for k in
                   ("code", "opencode", "claude", "codex", "cursor", "gemini", "powershell.exe", "osascript")},
        "manualChecks": ["Studio MCP Edit access", "Verify Studio account and target",
                         "macOS: Accessibility and System Events" if sys.platform == "darwin"
                         else "Windows: Desktop PowerShell 5.1 and same interactive desktop"
                         if os.name == "nt" else "Native submission unavailable"],
    }


def files():
    yield "installer/setup.py"
    yield "studio-plugin/src/Project.luau"
    yield "automation/macos/Commit.applescript"
    yield "automation/windows/Commit.ps1"
    yield "automation/windows/Test-Commit.ps1"
    yield "skills/roblox-devflow/SKILL.md"
    yield "skills/roblox-devflow/references/workflow.md"
    yield "skills/roblox-devflow/references/device.md"
    yield "skills/roblox-devflow/manifest.json"


def install(root, verify=False):
    index = root / ".devflow/managed.json"
    previous = read(index)
    hashes = {} if previous is None else json.loads(previous)
    payload = {}
    dest = ".agents/skills/roblox-devflow/"
    for name in files():
        local = name.removeprefix(SKILL)
        payload[dest + local] = (ROOT / (name if (ROOT / SKILL / "SKILL.md").is_file() else local)).read_bytes()
    # One authoritative skill. Thin entry points support agents without native discovery.
    pointer = ("For this Roblox workspace use the roblox-devflow skill. If unavailable, read "
               ".agents/skills/roblox-devflow/SKILL.md and its references. Verify live Studio "
               "IDs before work. Never auto-publish or commit without explicit approval.\n")
    for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursor/rules/devflow.mdc"):
        prefix = "---\nalwaysApply: true\n---\n" if name.endswith(".mdc") else ""
        payload[name] = (prefix + pointer).encode()
    payload[".devflow/device.json"] = encode(diagnose())
    pending = []
    for name, content in payload.items():
        path = root / name
        old = read(path)
        if old != content:
            if old is not None and hashes.get(name) != sha(old):
                raise ValueError(f"Refusing to overwrite {path}. Reconcile manually.")
            pending.append((path, content, old))
    new = encode({name: sha(content) for name, content in payload.items()})
    if previous != new:
        pending.append((index, new, previous))
    if verify and pending:
        raise ValueError(f"{len(pending)} managed files need installation or repair")
    for path, content, old in pending:
        if old is not None:
            backup = root / ".devflow/backups" / sha(old) / path.relative_to(root)
            if read(backup) is None:
                write(backup, old, None)
        write(path, content, old)
    return len(pending)


def semver(value):
    if not isinstance(value, str) or not re.fullmatch(r"(0|[1-9][0-9]{0,7})(\.(0|[1-9][0-9]{0,7})){2}", value):
        raise ValueError("Expected a canonical major.minor.patch")
    return tuple(map(int, value.split(".")))


def sync(root, universe, place, data, base):
    check_ids(data["universe"], data["place"])
    if (data["universe"], data["place"]) != (universe, place) or data["schema"] != 1:
        raise ValueError("Snapshot belongs to a different target or schema")
    if data["environment"] not in PROFILES or not isinstance(data["memory"], dict):
        raise ValueError("Invalid profile or memory")
    semver(data["version"])
    path = root / ".devflow/context.json"
    old = read(path)
    if (sha(old) if old is not None else "empty") != base:
        raise ValueError("Snapshot changed; reconcile before syncing")
    if old:
        prior = json.loads(old)
        if any(data[k] != prior[k] for k in ("environment", "universe", "place")):
            raise ValueError("Profile changed")
        if semver(data["version"]) < semver(prior["version"]):
            raise ValueError("Stale snapshot")
    new = encode(data)
    if old != new:
        if old:
            history = root / ".devflow/history" / (sha(old) + ".json")
            if read(history) is None:
                write(history, old, None)
        write(path, new, old)
    return sha(new)


def studio_command(universe, place, release=None):
    """Generate reviewed Luau; data is encoded, never interpreted as code."""
    check_ids(universe, place)
    source = (ROOT / "studio-plugin/src/Project.luau").read_text(encoding="utf-8")
    header = f"""assert(game:GetService("RunService"):IsEdit(), "Use Edit mode")
assert(game.GameId == {universe} and game.PlaceId == {place}, "Wrong Studio target")
local Project = (function()
{source}
end)()
local storage = game:GetService("ServerStorage")
local http = game:GetService("HttpService")
local root = assert(Project.inspect(storage, game.GameId, game.PlaceId), "Run DevFlow setup first")
"""
    if release is None:
        return header + "return http:JSONEncode(Project.snapshot(root))"
    if release["verified"] is not True or release["environment"] not in PROFILES:
        raise ValueError("Verify shared work before recording")
    if release["kind"] not in ("patch", "minor", "major"):
        raise ValueError("Invalid release type")
    semver(release["base"])
    check_ids(release["universe"], release["place"])
    if (release["universe"], release["place"]) != (universe, place):
        raise ValueError("Release target mismatch")
    if type(release["developer"]) is not int or release["developer"] <= 0:
        raise ValueError("Missing verified Studio developer ID")
    if not isinstance(release["previousHandover"], str):
        raise ValueError("Missing prior handover")
    for k in ("summary", "details", "handover"):
        if not isinstance(release[k], str) or not release[k].strip():
            raise ValueError("Missing " + k)
    # Double JSON encoding, UTF-8 kept literal. Escape control bytes as JSON first.
    literal = json.dumps(json.dumps(release, ensure_ascii=False), ensure_ascii=False)
    return header + f"""local request = http:JSONDecode({literal})
local studio = game:GetService("StudioService")
local id = studio:GetUserId()
assert(id == request.developer, "Studio account changed")
local username = game:GetService("Players"):GetNameFromUserIdAsync(id)
assert(studio:GetUserId() == id and game:GetService("RunService"):IsEdit())
assert(Project.inspect(storage, game.GameId, game.PlaceId) == root)
return http:JSONEncode(Project.record(root, request, id, username, os.date("!%Y-%m-%dT%H:%M:%SZ")))"""


def local_workspace(home, local_id=None):
    if local_id is None:
        local_id = uuid.uuid4().hex
        root = check_path(home / "local" / local_id)
        root.mkdir(parents=True, exist_ok=False)
        install(root)
        write(root / ".devflow/local.json", encode({"localId": local_id}), None)
        write(root / "HANDOVER.md", b"# Local DevFlow notes\n", None)
    else:
        if not re.fullmatch("[0-9a-f]{32}", local_id):
            raise ValueError("Invalid local workspace ID")
        root = check_path(home / "local" / local_id)
        if read(root / ".devflow/local.json") != encode({"localId": local_id}):
            raise ValueError("Local workspace missing, moved or mismatched")
    install(root, True)
    return root


def migrate(home, local_id, universe, place, confirmation):
    check_ids(universe, place)
    if not local_id:
        raise ValueError("Specify the original --local-id")
    source = local_workspace(home, local_id)
    target = check_path(home / "projects" / str(universe) / "places" / str(place))
    if target.exists() or read(source / ".devflow/context.json") is not None:
        raise ValueError("Workspace conflict: reconcile manually")
    token = f"{local_id}:{universe}:{place}"
    if confirmation is None:
        return f"Preview: {source} -> {target}\nAfter explicit approval use --confirm {token}"
    if confirmation != token:
        raise ValueError("Confirmation does not match source and destination")
    target.parent.mkdir(parents=True, exist_ok=True)
    lock = source / ".devflow.lock"
    lock.open("x").close()
    try:
        # Move the complete tree on the same filesystem, never merge or delete on failure.
        if target.exists():
            raise ValueError("Destination already exists")
        source.rename(target)
        lock = target / ".devflow.lock"
    finally:
        lock.unlink()
    return f"Migrated {local_id} to {target}. Reopen this folder and run check."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["doctor", "local", "migrate", "install", "check", "snapshot", "sync", "record"])
    parser.add_argument("--local-id", help="Resume or migrate an existing local workspace")
    parser.add_argument("--confirm", help="Exact migration preview token after approval")
    parser.add_argument("--universe", type=int)
    parser.add_argument("--place", type=int)
    parser.add_argument("--home", type=Path, help="DevFlow storage root")
    parser.add_argument("--input", type=Path, help="Read JSON from this file instead of stdin")
    parser.add_argument("--base", help="Snapshot hash from check, or empty")
    args = parser.parse_args()
    if args.confirm is not None and args.command != "migrate":
        parser.error("--confirm is only valid for migrate")
    if args.local_id is not None and args.command not in ("local", "migrate"):
        parser.error("Local workspaces cannot use cloud commands")
    if args.command in ("local", "migrate"):
        home = Path(os.path.abspath(args.home or default_home()))
        if args.command == "local":
            if args.universe is not None or args.place is not None:
                parser.error("Local mode does not accept cloud IDs")
            print("Local workspace:", local_workspace(home, args.local_id))
        else:
            print(migrate(home, args.local_id, args.universe, args.place, args.confirm))
        return
    if args.command == "doctor":
        print(encode(diagnose()).decode())
        return
    check_ids(args.universe, args.place)
    data = None
    if args.command in ("sync", "record"):
        data = json.loads(args.input.read_text(encoding="utf-8-sig") if args.input else sys.stdin.buffer.read())
    if args.command in ("snapshot", "record"):
        if args.command == "record" and not isinstance(data, dict):
            raise ValueError("Expected a release object")
        sys.stdout.buffer.write(studio_command(args.universe, args.place, data).encode("utf-8"))
        return
    home = Path(os.path.abspath(args.home or default_home()))
    root = check_path(home / "projects" / str(args.universe) / "places" / str(args.place))
    if args.command == "check":
        install(root, True)
        current = read(root / ".devflow/context.json")
        print(root, "snapshot:", sha(current) if current else "empty")
        return
    root.mkdir(parents=True, exist_ok=True)
    lock = root / ".devflow.lock"
    lock.open("x").close()
    try:
        if args.command == "install":
            print(root, "files updated:", install(root))
        else:
            print("snapshot:", sync(root, args.universe, args.place, data, args.base))
    finally:
        lock.unlink()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as exc:
        sys.exit(f"DevFlow stopped: {exc}")
