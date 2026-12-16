"""Skill Roblox DevFlow device installer and Studio MCP command generator (no network access)."""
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

if __package__:
    from . import promotion, release_notes
else:
    import promotion, release_notes

ROOT = Path(__file__).resolve().parents[1]
SKILL = "skills/skill-roblox-devflow/"
PROFILES = ("SINGLE", "ALPHA", "BETA", "PRODUCTION")
VERSION = "2.5.0"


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
    return docs / "Roblox" / "SkillRobloxDevFlow"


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
    yield "bootstrap/update.py"
    yield "bootstrap/install.py"
    yield "bootstrap/fetch.py"
    yield "studio-plugin/src/init.server.luau"
    yield "installer/setup.py"
    yield "installer/release_notes.py"
    yield "installer/promotion.py"
    yield "studio-plugin/src/Project.luau"
    yield "automation/clipboard.py"
    yield "automation/macos/Commit.applescript"
    yield "automation/windows/Commit.ps1"
    yield "automation/windows/Test-Commit.ps1"
    yield "skills/skill-roblox-devflow/SKILL.md"
    yield "skills/skill-roblox-devflow/references/workflow.md"
    yield "skills/skill-roblox-devflow/references/device.md"
    yield "skills/skill-roblox-devflow/manifest.json"


def install(root, verify=False, *, plan=None, source=ROOT, version=VERSION):
    if check_path(root / ".devflow").exists():
        raise ValueError("Legacy workspace detected. Use migrate-v1 to a separate home.")
    index = root / ".skill-roblox-devflow/managed.json"
    previous = read(index)
    hashes = {} if previous is None else json.loads(previous)
    payload = {}
    dest = ".agents/skills/skill-roblox-devflow/"
    manifest = read(root / dest / "manifest.json")
    installed = None
    if manifest is not None:
        installed = json.loads(manifest)["version"]
        if semver(installed) > semver(version):
            raise ValueError(f"Workspace v{installed} is newer than installer v{version}; update the installer first")
    for name in files():
        local = name.removeprefix(SKILL)
        payload[dest + local] = (source / (name if (source / SKILL / "SKILL.md").is_file() else local)).read_bytes()
    # One authoritative skill. Thin entry points support agents without native discovery.
    pointer = ("For this Roblox workspace use the skill-roblox-devflow skill. If unavailable, read "
               ".agents/skills/skill-roblox-devflow/SKILL.md and its references. Verify live Studio "
               "IDs before work. Never auto-publish or commit without explicit approval.\n")
    for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursor/rules/skill-roblox-devflow.mdc"):
        prefix = "---\nalwaysApply: true\n---\n" if name.endswith(".mdc") else ""
        payload[name] = (prefix + pointer).encode()
    payload[".skill-roblox-devflow/device.json"] = encode({**diagnose(), "version": version})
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
        status = ("Workspace manifest missing" if installed is None else
                  f"Outdated workspace v{installed}" if installed != VERSION else
                  f"Workspace v{installed} needs repair")
        raise ValueError(f"{status}; installer v{VERSION}; {len(pending)} managed files need installation or repair")
    if plan is not None:
        plan.extend((path, old, content) for path, content, old in pending)
        return len(pending)
    for path, content, old in pending:
        if old is not None:
            backup = root / ".skill-roblox-devflow/backups" / sha(old) / path.relative_to(root)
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
    path = root / ".skill-roblox-devflow/context.json"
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
            history = root / ".skill-roblox-devflow/history" / (sha(old) + ".json")
            if read(history) is None:
                write(history, old, None)
        write(path, new, old)
    return sha(new)


def studio_header(universe, place):
    check_ids(universe, place)
    source = (ROOT / "studio-plugin/src/Project.luau").read_text(encoding="utf-8")
    return f"""assert(game:GetService("RunService"):IsEdit(), "Use Edit mode")
assert(game.GameId == {universe} and game.PlaceId == {place}, "Wrong Studio target")
local Project = (function()
{source}
end)()
local storage = game:GetService("ServerStorage")
local http = game:GetService("HttpService")
local root = assert(Project.inspect(storage, game.GameId, game.PlaceId), "Run Skill Roblox DevFlow setup first")
"""


def studio_command(universe, place, release=None, history=False):
    """Generate reviewed Luau; data is encoded, never interpreted as code."""
    header = studio_header(universe, place)
    if history:
        return header + """local result = Project.history(root, http)
result.developer = game:GetService("StudioService"):GetUserId()
result.placeVersion = game.PlaceVersion
return http:JSONEncode(result)"""
    if release is None:
        return header + "return http:JSONEncode(Project.snapshot(root))"
    if "promotion" in release or release["verified"] is not True or release["environment"] not in PROFILES:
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
    changes = release_notes.normalize(release.get("changes", [{"summary": release["summary"]}]))
    language = release.get("language", "en")
    notes = release_notes.render(changes, language)
    if notes["needsTranslation"] or notes["reverted"]:
        raise ValueError("Resolve missing translations or reverted changes before recording")
    record = json.dumps(changes, ensure_ascii=False, separators=(",", ":"))
    if max(len(record.encode()), len(notes["description"].encode())) > 16000:
        raise ValueError("Shorten the release notes before recording")
    release = dict(release, changeRecord=record, noteTopic=notes["topic"],
                   description=notes["description"], language=language)
    release.pop("changes", None)
    return write_command(header, release)


def write_command(header, release):
    # Double JSON encoding, UTF-8 kept literal. Escape control bytes as JSON first.
    literal = json.dumps(json.dumps(release, ensure_ascii=False), ensure_ascii=False)
    return header + f"""local request = http:JSONDecode({literal})
local studio = game:GetService("StudioService")
local id = studio:GetUserId()
assert(id == request.developer, "Studio account changed")
local username = game:GetService("Players"):GetNameFromUserIdAsync(id)
assert(studio:GetUserId() == id and game:GetService("RunService"):IsEdit())
assert(Project.inspect(storage, game.GameId, game.PlaceId) == root)
if request.promotion then
    assert(game.PlaceVersion == request.promotion.placeVersion, "Destination save changed")
    request.promotion.contributors = http:JSONEncode(request.promotion.contributors)
end
return http:JSONEncode(Project.record(root, request, id, username, os.date("!%Y-%m-%dT%H:%M:%SZ")))"""


def local_workspace(home, local_id=None):
    if local_id is None:
        local_id = uuid.uuid4().hex
        root = check_path(home / "local" / local_id)
        root.mkdir(parents=True, exist_ok=False)
        install(root)
        write(root / ".skill-roblox-devflow/local.json", encode({"localId": local_id}), None)
        write(root / "HANDOVER.md", b"# Local Skill Roblox DevFlow notes\n", None)
    else:
        if not re.fullmatch("[0-9a-f]{32}", local_id):
            raise ValueError("Invalid local workspace ID")
        root = check_path(home / "local" / local_id)
        if read(root / ".skill-roblox-devflow/local.json") != encode({"localId": local_id}):
            raise ValueError("Local workspace missing, moved or mismatched")
    install(root, True)
    return root


def migrate(home, local_id, universe, place, confirmation):
    check_ids(universe, place)
    if not local_id:
        raise ValueError("Specify the original --local-id")
    source = local_workspace(home, local_id)
    target = check_path(home / "projects" / str(universe) / "places" / str(place))
    if target.exists() or read(source / ".skill-roblox-devflow/context.json") is not None:
        raise ValueError("Workspace conflict: reconcile manually")
    token = f"{local_id}:{universe}:{place}"
    if confirmation is None:
        return f"Preview: {source} -> {target}\nAfter explicit approval use --confirm {token}"
    if confirmation != token:
        raise ValueError("Confirmation does not match source and destination")
    target.parent.mkdir(parents=True, exist_ok=True)
    lock = source / ".skill-roblox-devflow.lock"
    lock.open("x").close()
    try:
        # Move the complete tree on the same filesystem, never merge or delete on failure.
        if target.exists():
            raise ValueError("Destination already exists")
        source.rename(target)
        lock = target / ".skill-roblox-devflow.lock"
    finally:
        lock.unlink()
    return f"Migrated {local_id} to {target}. Reopen this folder and run check."


def upgrade_workspace(source, target, confirmation=None):
    """Copy one verified v1 workspace. Keep the source intact for rollback."""
    source, target = check_path(source), check_path(target)
    if target.exists() or source in target.parents:
        raise ValueError("Choose a separate, unused destination")
    index = source / ".devflow/managed.json"
    raw = read(index)
    if not raw or (source / ".devflow.lock").exists():
        raise ValueError("Missing v1 workspace receipt or active workspace lock")
    old = json.loads(raw)
    moves = {".devflow": ".skill-roblox-devflow",
             ".agents/skills/roblox-devflow": ".agents/skills/skill-roblox-devflow",
             ".cursor/rules/devflow.mdc": ".cursor/rules/skill-roblox-devflow.mdc"}
    for name in moves.values():
        if check_path(source / name).exists():
            raise ValueError("Mixed workspace versions; reconcile manually")
    for path in source.rglob("*"):
        check_path(path)
    for name, digest in old.items():
        path = Path(os.path.abspath(source / name))
        if source not in path.parents or not path.is_file() or sha(read(path)) != digest:
            raise ValueError(f"Review modified or invalid v1 file: {name}")
    token = sha(encode([str(source), str(target), sha(raw)]))
    if confirmation is None:
        return f"Preview: copy {source} -> {target}; retain original. After approval use --confirm {token}"
    if confirmation != token:
        raise ValueError("Wrong migration confirmation")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        stage = Path(temp) / "workspace"
        shutil.copytree(source, stage, symlinks=True)
        for path in stage.rglob("*"):
            check_path(path)
        if (stage / ".devflow.lock").exists() or read(stage / ".devflow/managed.json") != raw:
            raise ValueError("Source changed during migration")
        for before, after in moves.items():
            (stage / before).rename(stage / after)
        updated = {}
        for name, digest in old.items():
            for before, after in moves.items():
                if name == before or name.startswith(before + "/"):
                    name = after + name[len(before):]
                    break
            updated[name] = digest
        write(stage / ".skill-roblox-devflow/managed.json", encode(updated), raw)
        install(stage)
        install(stage, True)
        if target.exists():
            raise ValueError("Destination already exists")
        stage.rename(target)
    return f"Verified workspace: {target}. Original retained at {source}."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["doctor", "local", "migrate", "migrate-v1", "install", "check", "snapshot", "sync", "record", "history", "notes", "promote", "verify-promotion"])
    parser.add_argument("--backup", type=Path, help="Verified destination .rbxl or .rbxlx backup")
    parser.add_argument("--since", default="0.0.0", help="Exclusive version baseline for notes")
    parser.add_argument("--language", choices=["en","id"], default="en", help="Aggregate notes language")
    parser.add_argument("--environment", choices=PROFILES, help="Required profile for aggregate notes")
    parser.add_argument("--from-home", type=Path, help="Previous v1 storage root for migrate-v1")
    parser.add_argument("--local-id", help="Resume or migrate an existing local workspace")
    parser.add_argument("--confirm", help="Exact migration or promotion token after approval")
    parser.add_argument("--universe", type=int)
    parser.add_argument("--place", type=int)
    parser.add_argument("--home", type=Path, help="Skill Roblox DevFlow storage root")
    parser.add_argument("--input", type=Path, help="Read JSON from this file instead of stdin")
    parser.add_argument("--base", help="Snapshot hash from check, or empty")
    args = parser.parse_args()
    if args.command == "migrate-v1":
        if args.local_id is not None:
            if not re.fullmatch("[0-9a-f]{32}", args.local_id) or args.universe is not None or args.place is not None:
                parser.error("Supply a local ID or a cloud ID pair, not both")
            relative = Path("local") / args.local_id
        else:
            check_ids(args.universe, args.place)
            relative = Path("projects") / str(args.universe) / "places" / str(args.place)
        source = Path(os.path.abspath(args.from_home or default_home().with_name("DevFlow"))) / relative
        target = Path(os.path.abspath(args.home or default_home())) / relative
        print(upgrade_workspace(source, target, args.confirm))
        return
    if args.confirm is not None and args.command not in ("migrate", "promote"):
        parser.error("--confirm is only valid for migration or promotion")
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
    if args.command in ("sync", "record", "notes", "promote", "verify-promotion"):
        data = json.loads(args.input.read_text(encoding="utf-8-sig") if args.input else sys.stdin.buffer.read())
    if args.command in ("promote", "verify-promotion"):
        dst = data["destination"]
        if (args.universe, args.place) != (dst["universe"], dst["place"]):
            raise ValueError("Wrong promotion destination")
        if args.backup:
            checksum = promotion.backup_digest(check_path(args.backup))
            if data.get("backupSha256", checksum) != checksum:
                raise ValueError("Backup mismatch")
            data["backupSha256"] = checksum
        preview = promotion.plan(data, semver, check_ids)
        if args.command == "verify-promotion":
            sys.stdout.buffer.write(encode(promotion.verify(data, preview, check_ids)))
        elif args.confirm is None:
            preview.pop("changeRecord")
            preview["backupSha256"] = data.get("backupSha256") if args.backup else None
            sys.stdout.buffer.write(encode(preview))
        else:
            if not args.backup:
                raise ValueError("Supply a verified destination backup")
            request = promotion.request(data, preview, args.confirm, args.backup)
            sys.stdout.buffer.write(write_command(studio_header(args.universe, args.place), request).encode())
        return
    if args.command == "notes":
        check_ids(data["universe"], data["place"])
        if (data["universe"], data["place"], data["environment"]) != (args.universe, args.place, args.environment) or not args.environment:
            raise ValueError("Verify history IDs and supply the matching --environment")
        sys.stdout.buffer.write(encode(release_notes.aggregate(data, args.since, args.language, semver)))
        return
    if args.command in ("snapshot", "record", "history"):
        if args.command == "record" and not isinstance(data, dict):
            raise ValueError("Expected a release object")
        sys.stdout.buffer.write(studio_command(args.universe, args.place, data, args.command == "history").encode("utf-8"))
        return
    home = Path(os.path.abspath(args.home or default_home()))
    root = check_path(home / "projects" / str(args.universe) / "places" / str(args.place))
    if not args.home and not root.exists() and (home.with_name("DevFlow") / root.relative_to(home)).exists():
        raise ValueError("Existing v1 workspace. Preview migrate-v1 before setup.")
    if args.command == "check":
        install(root, True)
        current = read(root / ".skill-roblox-devflow/context.json")
        print(root, "workspace:", VERSION, "snapshot:", sha(current) if current else "empty")
        return
    root.mkdir(parents=True, exist_ok=True)
    lock = root / ".skill-roblox-devflow.lock"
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
        sys.exit(f"Skill Roblox DevFlow stopped: {exc}")
