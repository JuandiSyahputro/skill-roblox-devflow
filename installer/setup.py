"""Skill Roblox DevFlow device installer and Studio MCP command generator (no network access)."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

if __package__:
    from . import promotion, release_notes
else:
    import promotion, release_notes

ROOT = Path(__file__).resolve().parents[1]
SKILL = "skills/skill-roblox-devflow/"
PROFILES = ("SINGLE", "ALPHA", "BETA", "PRODUCTION")
VERSION = "2.18.1"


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
    yield "automation/macos/Commit.js"
    yield "automation/windows/Commit.ps1"
    yield "automation/windows/Test-Commit.ps1"
    yield "skills/skill-roblox-devflow/SKILL.md"
    yield "skills/skill-roblox-devflow/references/workflow.md"
    yield "skills/skill-roblox-devflow/references/device.md"
    yield "skills/skill-roblox-devflow/references/update-and-validate.md"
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
        # A pre-2.18 updater copies only its own allowlist. An installed skill
        # upgraded that way can still set up workspaces using the online guide.
        if (local == "references/update-and-validate.md" and not (source / SKILL / "SKILL.md").is_file()
                and not (source / local).exists() and dest + local not in hashes):
            continue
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
        affected = "\n".join(f"  {path.relative_to(root).as_posix()}" for path, _, _ in pending)
        raise ValueError(f"{status}; installer v{VERSION}; {len(pending)} managed files need installation or repair."
                         f"\nReview before running install with the same IDs and workspace location:\n{affected}")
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


def studio_header(universe, place, *, restored=False):
    check_ids(universe, place)
    source = (ROOT / "studio-plugin/src/Project.luau").read_text(encoding="utf-8")
    return f"""assert(game:GetService("RunService"):IsEdit(), "Use Edit mode")
assert(game.GameId == {0 if restored else universe} and game.PlaceId == {0 if restored else place}, "Wrong Studio target")
local Project = (function()
{source}
end)()
local storage = game:GetService("ServerStorage")
local http = game:GetService("HttpService")
local root = assert(Project.inspect(storage, {universe}, {place}), "Run Skill Roblox DevFlow setup first")
"""


def inventory(universe, place, restored=False):
    """Read-only. Export fingerprints and lookup hints, never script bodies."""
    return studio_header(universe, place, restored=restored) + r'''
local encoder = game:GetService("EncodingService")
local serializer = game:GetService("SerializationService")
local editor = game:GetService("ScriptEditorService")
local reflection = game:GetService("ReflectionService")
local developer = game:GetService("StudioService"):GetUserId()
local opening = game.PlaceVersion
local function hash(bytes)
    local digest = encoder:ComputeBufferHash(bytes, Enum.HashAlgorithm.Sha256)
    local hex = {}
    for i=0,31 do hex[i+1]=string.format("%02x",buffer.readu8(digest,i)) end
    return table.concat(hex)
end
local function path(v)
    local parts = {}
    while v and v ~= game do
        assert(v.Name:find("%S") and not v.Name:find("[/\\%c]") and v.Name~="." and v.Name~="..",
            "Unsupported path component")
        table.insert(parts,1,v.Name)
        v=v.Parent
    end
    assert(v==game,"Unparented reference")
    return table.concat(parts,"/")
end
local roots, objects, scripts, hints, refs, services = {}, {}, {}, {}, {}, {}
local function add(map,key,value)
    map[key] = map[key] or {}
    map[key][value] = true
end
local properties = {}
local function inspect(v)
    local key=path(v)
    assert(not objects[key] and v.Archivable and not v:IsA("PackageLink"), "Review duplicate, non-archivable or packaged object: "..key)
    objects[key]=v.ClassName
    if v:IsA("LuaSourceContainer") then
        local text=v.Source
        assert(editor:GetEditorSource(v)==text, "Pending script: "..key)
        scripts[key]=hash(buffer.fromstring(text))
        for _,method in {"WaitForChild","FindFirstChild"} do
            for name in text:gmatch(method.."%s*%(%s*['\"]([^'\"]+)['\"]") do add(hints,key,name) end
        end
        for service in text:gmatch("GetService%s*%(%s*['\"]([%w_]+)['\"]") do add(services,key,service) end
    end
    properties[v.ClassName]=properties[v.ClassName] or reflection:GetPropertiesOfClass(v.ClassName)
    for _,prop in properties[v.ClassName] do
        if prop.Serialized and prop.Name~="Parent" then
            local ok,value=pcall(function() return v[prop.Name] end)
            if ok and typeof(value)=="Instance" then add(refs,key,path(value)) end
        end
    end
end
local player=game:GetService("StarterPlayer")
for _,parent in {workspace,storage,game:GetService("ServerScriptService"),game:GetService("ReplicatedStorage"),
    game:GetService("ReplicatedFirst"),game:GetService("StarterGui"),game:GetService("StarterPack"),
    player.StarterPlayerScripts,player.StarterCharacterScripts,game:GetService("Teams"),
    game:GetService("Lighting"),game:GetService("SoundService"),game:GetService("MaterialService"),
    game:GetService("LocalizationService"),game:GetService("TextChatService")} do
    for _,v in parent:GetChildren() do
        if v~=root and not (parent==workspace and (v==workspace.CurrentCamera or v:IsA("Terrain"))) then
            inspect(v)
            -- Assign referents in stable child-first order, independent of insertion order.
            local tree=v:GetDescendants()
            for _,child in tree do inspect(child) end
            table.insert(tree,v)
            table.sort(tree,function(a,b) return path(a)>path(b) end)
            roots[path(v)]=hash(serializer:SerializeInstancesAsync(tree))
        end
    end
end
assert(game:GetService("StudioService"):GetUserId()==developer and game.PlaceVersion==opening
    and game:GetService("RunService"):IsEdit(),"Session changed")
local history=Project.history(root,http)
history.developer=developer
history.placeVersion=opening
return http:JSONEncode({history=history,snapshot=Project.snapshot(root),localFile=game.PlaceId==0,
    roots=roots,objects=objects,scripts=scripts,hints=hints,refs=refs,services=services,
    settings={CameraMode=player.CameraMode.Name,CameraMinZoomDistance=player.CameraMinZoomDistance,
        CameraMaxZoomDistance=player.CameraMaxZoomDistance,StreamingEnabled=workspace.StreamingEnabled,
        Gravity=workspace.Gravity,RespawnTime=game:GetService("Players").RespawnTime}})
'''


def release_heading(environment, version, topic, username, whole_words):
    """Mirror the ASCII title and byte budget in Project.record."""
    prefix = f"[{environment}] v{version} "
    suffix = " @" + username
    if len(prefix + suffix) >= 48:
        suffix = ""
    room = 48 - len(prefix + suffix)
    if room <= 0:
        raise ValueError("Version title too long")
    short = " ".join(re.sub(r"[^ -~]", "", topic).split()) or "Update"
    if whole_words and len(short) > room:
        # Send the same shortened topic to Project.record as the preview.
        first = short.split(" & ", 1)[0]
        short = first if len(first) <= room else first[:room + 1].rsplit(" ", 1)[0][:room]
        topic = short
    return prefix + short[:room] + suffix, topic


def studio_command(universe, place, release=None, history=False, confirm=None):
    """Generate reviewed Luau; data is encoded, never interpreted as code."""
    header = studio_header(universe, place)
    if history:
        return header + """local result = Project.history(root, http)
result.developer = game:GetService("StudioService"):GetUserId()
result.placeVersion = game.PlaceVersion
return http:JSONEncode(result)"""
    if release is None:
        return header + "return http:JSONEncode(Project.snapshot(root))"
    if "promotion" in release or release["environment"] not in PROFILES:
        raise ValueError("Invalid ordinary release")
    if not re.fullmatch("[0-9a-f]{64}", release.get("scopeDigest","")):
        raise ValueError("Supply the SHA-256 of the reviewed task diff")
    if release["kind"] not in ("patch", "minor", "major"):
        raise ValueError("Invalid release type")
    semver(release["base"])
    check_ids(release["universe"], release["place"])
    if (release["universe"], release["place"]) != (universe, place):
        raise ValueError("Release target mismatch")
    if type(release["developer"]) is not int or release["developer"] <= 0:
        raise ValueError("Missing verified Studio developer ID")
    username = release.get("username")
    if not isinstance(username, str) or not re.fullmatch(r"[A-Za-z0-9_]{1,20}", username):
        raise ValueError("Supply the verified Studio username")
    if type(release.get("placeVersion")) is not int or release["placeVersion"] < 0:
        raise ValueError("Supply the verified Studio placeVersion")
    if not isinstance(release["previousHandover"], str):
        raise ValueError("Missing prior handover")
    architecture = release.get("architectureNote")
    if "architectureNote" in release or "previousArchitecture" in release:
        prior = release.get("previousArchitecture")
        if (not isinstance(prior, str) or not isinstance(architecture, str)
                or not architecture.strip() or architecture in prior.splitlines()
                or len(architecture.splitlines()) != 1 or len(architecture.encode()) > 512
                or len((prior + "\n" + architecture).encode()) > 16000):
            raise ValueError("Review the current architecture and one new concise note")
    for k in ("summary", "details", "handover"):
        if not isinstance(release[k], str) or not release[k].strip():
            raise ValueError("Missing " + k)
        if len(release[k].encode("utf-8")) > 16000:
            raise ValueError(k + " exceeds 16000 UTF-8 bytes")
    changes = release_notes.normalize(release.get("changes", [{"summary": release["summary"]}]))
    language = release.get("language", "en")
    notes = release_notes.render(changes, language)
    if notes["needsTranslation"] or notes["reverted"]:
        raise ValueError("Resolve missing translations or reverted changes before recording")
    record = json.dumps(changes, ensure_ascii=False, separators=(",", ":"))
    # Project.record appends the verified contributor; send only the body.
    description = notes["description"] + "\n\n" + release_notes.contributor_block(language, ["@" + username])
    if max(len(record.encode()), len(description.encode())) > 16000:
        raise ValueError("Shorten the release notes before recording")
    version = bumped(release["base"], release["kind"])
    title, topic = release_heading(release["environment"], version, notes["topic"], username,
                                   release.get("wholeWordTitle") is True)
    release = dict(release, changeRecord=record, noteTopic=topic,
                   description=notes["description"], language=language)
    release.pop("changes", None)
    # The exact proposed record can be reviewed before draft submission.
    # Only the verification result may change between preview and recording.
    approval = sha(encode([dict(release, verified=False), title, description]))
    if confirm is None:
        return encode({"confirmation":approval, "base":release["base"],
                       "version":version, "title":title,
                       "environment":release["environment"], "summary":release["summary"],
                       "details":release["details"], "description":description,
                        "scopeDigest":release["scopeDigest"],
                        **({"architectureNote": architecture} if architecture else {})}).decode()
    if confirm != approval or release.get("verified") is not True:
        raise ValueError("Verify shared changes and confirm the exact release preview")
    release["versionApproval"] = approval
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
else
    assert(game.PlaceVersion == request.placeVersion, "Place changed since approval")
    assert(username == request.username, "Studio username changed")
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


def bumped(base, kind):
    parts = list(semver(base))
    index = ("major", "minor", "patch").index(kind)
    parts[index] += 1
    parts[index+1:] = [0] * (2-index)
    result = ".".join(map(str, parts))
    semver(result)
    return result


def draft_scan(universe, place, paths=()):
    """A changed editor buffer is a candidate, never proof of a Drafts row."""
    if len(set(paths)) != len(paths) or any("/" not in p or not p.isprintable()
            or any(not part.strip() or part in (".","..") for part in p.split("/")) for p in paths):
        raise ValueError("Supply unique slash-separated Studio paths")
    literal = json.dumps(json.dumps(list(paths), ensure_ascii=False), ensure_ascii=False)
    return studio_header(universe, place) + f"local paths = http:JSONDecode({literal})\n" + """
local editor = game:GetService("ScriptEditorService")
local studio = game:GetService("StudioService")
local developer = studio:GetUserId()
local username = game:GetService("Players"):GetNameFromUserIdAsync(developer)
assert(studio:GetUserId() == developer and game:GetService("RunService"):IsEdit(), "Studio session changed")
local candidates, unreadable = {}, {}
local sharedHashes, editorHashes = {}, {}
local function digest(source)
    local hash = game:GetService("EncodingService"):ComputeBufferHash(buffer.fromstring(source), Enum.HashAlgorithm.Sha256)
    assert(buffer.len(hash)==32, "Unexpected digest")
    local bytes = {}
    for i=0,31 do bytes[i+1]=string.format("%02x",buffer.readu8(hash,i)) end
    return table.concat(bytes)
end
for _,path in paths do
    local node = game
    for _,name in string.split(path,"/") do
        local found
        for _,child in node:GetChildren() do
            if child.Name == name then
                assert(not found, "Ambiguous path: "..path)
                found = child
            end
        end
        node = assert(found, "Missing path: "..path)
    end
    assert(node:IsA("LuaSourceContainer") and not node:IsDescendantOf(root), "Invalid script")
    local source, current = node.Source, editor:GetEditorSource(node)
    sharedHashes[path] = digest(source)
    editorHashes[path] = if source==current then sharedHashes[path] else digest(current)
end
for _,class in {"Workspace","ReplicatedFirst","ReplicatedStorage","ServerScriptService","ServerStorage",
    "StarterGui","StarterPack","StarterPlayer","SoundService","Lighting","TextChatService","Teams"} do
    local service = game:FindFirstChildOfClass(class)
    if not service then continue end
    for _,item in service:GetDescendants() do
        if item:IsA("LuaSourceContainer") and not item:IsDescendantOf(root) then
            local ok,shared,buffer = pcall(function()
                return item.Source,editor:GetEditorSource(item)
            end)
            if not ok then
                table.insert(unreadable,item:GetFullName())
            elseif shared ~= buffer then
                table.insert(candidates,{path=item:GetFullName(),sharedBytes=#shared,editorBytes=#buffer})
            end
        end
    end
end
local version = root:GetAttribute("CurrentVersion")
local record = Project.currentRecord(root, developer)
assert(studio:GetUserId()==developer and game:GetService("RunService"):IsEdit())
return http:JSONEncode({universe=game.GameId,place=game.PlaceId,placeVersion=game.PlaceVersion,
    developer=developer,username=username,environment=root:GetAttribute("Environment"),
    version=version,flags=root.Configuration:GetAttributes(),record=record,
    handover=root.Memory.Handover.Value, architecture=root.Memory.Architecture.Value,
    shared=sharedHashes,editor=editorHashes,
    candidates=candidates,unreadable=unreadable})"""


def draft_preview(data):
    """Bind one agent decision to a reviewed Studio draft set, not a chat turn."""
    release, flags = data["release"], data["flags"]
    check_ids(release["universe"], release["place"])
    if (not isinstance(data["studioId"], str) or not data["studioId"].strip()
            or type(data["placeVersion"]) is not int or data["placeVersion"]<0):
        raise ValueError("Verify the Edit session")
    message = data["message"]
    if not isinstance(message, str) or not message.strip() or len(message)>200 or not message.isprintable():
        raise ValueError("Review the exact commit message")
    if data["testsPassed"] is not True or not data["tests"].strip():
        raise ValueError("Test the reviewed draft before requesting approval")
    if release.get("verified") is not False or not isinstance(flags, dict):
        raise ValueError("Pending drafts require an unverified release preview and live flags")
    if any(flags.get(k, True) is not True for k in ("AutoDetectChanges", "PromptAfterChanges")):
        raise ValueError("Automatic draft review disabled by project policy; review manually")
    scope, existing = {}, []
    for item in data["drafts"]:
        path = item["path"]
        parts = path.split("/")
        if (len(parts)<2 or path in scope or any(not s.strip() or s in (".","..") for s in parts)
                or parts[:2] in (["ServerStorage","SkillRobloxDevFlow"],["ServerStorage","DevFlow"],["ServerStorage","AI"])):
            raise ValueError("Ambiguous or protected draft path")
        before, after = item["before"], item["after"]
        if before == after or not all(re.fullmatch("[a-f0-9]{64}", v) for v in (before,after)):
            raise ValueError("Expected different shared and editor SHA-256 values")
        if item["origin"] == "selected":
            existing.append(path)
        elif item["origin"] != "task":
            raise ValueError("Exclude unrelated drafts; explicitly select existing drafts")
        scope[path] = {"path":path,"before":before,"after":after}
    if not scope:
        raise ValueError("No reviewed drafts")
    ordered = [scope[p] for p in sorted(scope)]
    digest = sha(json.dumps(ordered,ensure_ascii=False,separators=(",",":")).encode())
    if release.get("placeVersion", data["placeVersion"]) != data["placeVersion"]:
        raise ValueError("Release and draft placeVersion differ")
    request = dict(release,scopeDigest=digest,placeVersion=data["placeVersion"])
    preview = json.loads(studio_command(request["universe"],request["place"],request))
    preview.pop("confirmation")
    production = request["environment"]=="PRODUCTION"
    commit = (not production and flags.get("AutoCommitScripts") is True
              and flags.get("RequireCommitConfirmation") is True
              and flags.get("AutoGenerateCommitMessage",True) is True)
    version = (flags.get("RequireVersionConfirmation",True) is True
               and flags.get("AutoGenerateReleaseNotes",True) is True)
    actions = {}
    if commit and version:
        actions["both"] = "AutoCommit + AutoVersioning"
    if commit:
        actions["commit"] = "AutoCommit only"
    if version:
        actions["version"] = "AutoVersioning after manual commit"
    if not actions:
        raise ValueError("Manual completion required by project policy")
    plan = {k:data[k] for k in ("studioId","placeVersion","flags","message","tests","testsPassed","drafts","release")}
    tokens = {action:sha(encode([plan,preview,action])) for action in actions}
    return dict(preview, message=message, tests=data["tests"], drafts=ordered, selectedExisting=existing,
                actions=actions, confirmations=tokens,
                saveWithVersion=not production and flags.get("AutoSaveWithNotes") is True), request


@contextmanager
def draft_lock(state):
    # Never unlink the guard: all processes must lock the same file even after a crash.
    with check_path(state / "operation.guard").open("a+b") as guard:
        try:
            if os.name == "nt":
                import msvcrt
                guard.seek(0)
                msvcrt.locking(guard.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError("Cannot lock draft state. Check for an active helper; do not resubmit.") from exc
        if check_path(state / "operation.lock").exists():
            raise ValueError("Legacy operation.lock found. Stop old helpers and reconcile pending.json "
                             "with Studio before archiving the old lock; do not resubmit.")
        yield


def draft_step(data, state, action=None, confirm=None, expected_phase=None):
    """Issue each external operation once. Only observed results advance the receipt."""
    preview, request = draft_preview(data)
    if action is None and confirm is None:
        return preview
    if not confirm or preview["confirmations"].get(action) != confirm:
        raise ValueError("Approval does not match the current draft, action or release")
    state.mkdir(parents=True,exist_ok=True)
    path = state / "pending.json"
    with draft_lock(state):
        raw = read(path)
        receipt = pending_receipt(raw)
        if expected_phase and expected_phase != (receipt["phase"] if receipt else "start"):
            raise ValueError("Workflow phase changed; inspect status before continuing")
        evidence = data.get("evidence",{})
        completed = state / (confirm+".done")
        if any(read(state/(token+".done")) is not None for token in preview["confirmations"].values()):
            raise ValueError("This action was already verified; do not repeat")
        live = evidence.get("live",{})
        if (any(live.get(k)!=request[k] for k in ("universe","place","developer","username","environment"))
                or live.get("studioId")!=data["studioId"] or live.get("flags")!=data["flags"]
                or live.get("version")!=(receipt.get("version",request["base"]) if receipt else request["base"])):
            raise ValueError("Recheck live target, account, policy and version")
        verifying_save = receipt is not None and receipt["phase"] == "verify-save"
        if (type(live.get("placeVersion")) is not int or
                (not verifying_save and live["placeVersion"] != data["placeVersion"])):
            raise ValueError("Studio placeVersion changed or missing. Reconcile the pending operation before continuing.")
        if not receipt:
            if (evidence.get("active") is not True or evidence.get("idle") is not True
                    or evidence.get("shared")!={d["path"]:d["before"] for d in data["drafts"]}
                    or evidence.get("editor")!={d["path"]:d["after"] for d in data["drafts"]}
                    or sorted(evidence.get("pending",[])) != sorted(d["path"] for d in data["drafts"])):
                raise ValueError("Verify active Drafts Mode, idle dialog and exact selected pending rows")
            if evidence.get("selectedExisting",[]) != preview["selectedExisting"]:
                raise ValueError("Explicit approval required for each existing draft")
            receipt = {"approval":confirm,"action":action,"phase":"verify-commit",
                       "paths":sorted(evidence["pending"]),"scopeDigest":preview["scopeDigest"]}
            write(path,encode(receipt),None)
            return dict(receipt,next="manual-commit" if action=="version" else "commit-once",
                        message=preview["message"])
        if receipt["approval"] != confirm or receipt["action"] != action:
            raise ValueError("Another approved operation is pending; reconcile it before continuing")
        if (receipt["scopeDigest"] != preview["scopeDigest"]
                or receipt["paths"] != [item["path"] for item in preview["drafts"]]
                or (receipt["phase"] != "verify-commit" and receipt["version"] != preview["version"])
                or (receipt["phase"] == "verify-save" and not preview["saveWithVersion"])):
            raise ValueError("Pending receipt differs from the approved scope; reconcile before continuing")
        expected = {d["path"]:d["after"] for d in data["drafts"]}
        if (evidence.get("pending") != [] or evidence.get("shared") != expected
                or evidence.get("editor") != expected or evidence.get("idle") is not True):
            raise ValueError("Commit not verified. Inspect Drafts and shared sources; do not resubmit.")
        if receipt["phase"] == "verify-commit" and action != "commit":
            request["verified"] = True
            u,p = request["universe"],request["place"]
            token = json.loads(studio_command(u,p,request))["confirmation"]
            code = studio_command(u,p,request,confirm=token)
            receipt.update(phase="verify-version",version=preview["version"],versionApproval=token)
            write(path,encode(receipt),raw)
            return dict(receipt,next="record-once",luau=code)
        if action != "commit":
            if (evidence.get("version") != receipt["version"] or evidence.get("linked") is not True
                    or evidence.get("versionApproval") != receipt["versionApproval"]
                    or evidence.get("scopeDigest") != receipt["scopeDigest"]):
                raise ValueError("Verify the linked Studio version before continuing; do not record twice")
            if (evidence.get("title") != preview["title"]
                    or evidence.get("description") != preview["description"]):
                raise ValueError("Read back the exact approved title and description; do not repeat the operation")
            if preview["saveWithVersion"]:
                if receipt["phase"]=="verify-version":
                    receipt.update(phase="verify-save", title=evidence["title"],description=evidence["description"])
                    write(path,encode(receipt),raw)
                    return dict(receipt,next="save-once")
                promotion.verify_save_versions(data["placeVersion"], live["placeVersion"],
                                               evidence.get("placeVersion"), evidence.get("saveResult"))
                if (evidence.get("saved") is not True or evidence.get("title") != receipt["title"]
                        or evidence.get("description") != receipt["description"]):
                    raise ValueError("Verify Version History; do not save twice")
        if read(path)!=raw:
            raise ValueError("Concurrent operation")
        write(completed,encode({"action":action,"version":receipt.get("version")}),None)
        path.unlink()
        return {"next":"complete","action":action,"version":receipt.get("version"),
                "saved":receipt["phase"]=="verify-save"}


CHECKS = {"L1": "static", "L2": "simulation", "L3": "play",
          "L4": "multiplayer", "L5": "device"}
RECOVERY = {
    "verify-commit": "Inspect the dialog, selected Drafts rows and both source hashes.",
    "verify-version": "Read the linked version, author, task digest, notes and memory.",
    "verify-save": "Compare the original save response with refreshed Version History.",
}


def pending_receipt(raw):
    if raw is None:
        return None
    try:
        receipt = json.loads(raw)
        phase = receipt["phase"]
        if (phase not in RECOVERY or receipt["action"] not in ("both", "commit", "version")
                or (phase != "verify-commit" and receipt["action"] == "commit")
                or not isinstance(receipt["paths"], list) or not receipt["paths"]
                or not all(isinstance(p, str) and p for p in receipt["paths"])):
            raise ValueError
        hashes = [receipt["approval"], receipt["scopeDigest"]]
        if phase != "verify-commit":
            semver(receipt["version"])
            hashes.append(receipt["versionApproval"])
        if phase == "verify-save" and not all(isinstance(receipt[k], str) and receipt[k]
                                              for k in ("title", "description")):
            raise ValueError
        if not all(re.fullmatch("[0-9a-f]{64}", value) for value in hashes):
            raise ValueError
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Invalid pending receipt; reconcile with Studio without resubmitting") from exc
    return receipt


def scoped_status(args):
    check_ids(args.developer, args.place)
    state = Path.home()/".skill-roblox-devflow/drafts"/str(args.universe)/str(args.place)/str(args.developer)
    return workflow_status(check_path(state))


def workflow_status(state):
    """Never acquire a writing lock or infer success from an absent receipt."""
    raw = read(state / "pending.json")
    if (state / "operation.lock").exists():
        return dict(phase="legacy-lock", check="Reconcile the older operation with the developer.")
    if raw is None:
        return dict(phase="no-pending-receipt", check="Verify Studio before starting a new operation.")
    receipt = pending_receipt(raw)
    if read(state / (receipt["approval"] + ".done")) is not None:
        raise ValueError("Both pending and completed receipts exist; reconcile without resubmitting")
    phase = receipt["phase"]
    return dict(phase=phase, paths=receipt["paths"], action=receipt["action"],
                check=RECOVERY[phase], replay=False)


def check_baseline(baseline, scan, scope):
    for key in ("studioId","universe","place","developer","username","environment","version","flags",
                "placeVersion","handover","architecture"):
        if baseline[key] != scan[key]:
            raise ValueError(f"Baseline {key} changed; reconcile Studio before review")
    if baseline["unreadable"] != []:
        raise ValueError("Incomplete baseline; resolve unreadable scripts")
    absent = baseline.get("verifiedAbsent", [])
    if not isinstance(absent, list) or not all(isinstance(p, str) for p in absent):
        raise ValueError("Supply exact verified absent paths as a list")
    # An empty Luau table may arrive as [] instead of {}.
    if any(not isinstance(baseline[k], dict) and baseline[k] != [] for k in ("shared", "editor")):
        raise ValueError("Invalid baseline source maps")
    if set(baseline["shared"]) != set(baseline["editor"]) or set(absent) & set(baseline["shared"]):
        raise ValueError("Conflicting baseline source evidence")
    for path, origin in scope.items():
        if path not in baseline["shared"] and path not in baseline["editor"]:
            if (origin != "task" or scan["shared"][path] != sha(b"")
                    or scan["flags"].get("IncludeNewFiles",True) is not True
                    or path not in absent):
                raise ValueError(f"Missing baseline or excluded new script: {path}")
            continue
        if baseline["shared"][path] != scan["shared"][path]:
            raise ValueError(f"Shared source changed: {path}")
        expected = scan["shared"] if origin == "task" else scan["editor"]
        if baseline["editor"][path] != expected[path]:
            raise ValueError(f"Existing or changed draft requires separate review: {path}")


def workflow(data, state, phase, action=None, confirm=None):
    """Adapt separate MCP observations to the one-shot draft state machine."""
    scan, session = data["scan"], data["studioId"]
    if scan.get("studioId") != session:
        raise ValueError("Scan target differs from current Studio session")
    if scan["unreadable"] != []:
        raise ValueError("Resolve unreadable scripts before review")
    identity = {key:scan[key] for key in ("universe","place","developer","username","environment","placeVersion")}
    live = dict(identity, studioId=session, version=scan["version"], flags=scan["flags"])
    if phase == "preview":
        if action or confirm or read(state/"pending.json") is not None or (state/"operation.lock").exists():
            raise ValueError("Inspect workflow status before a new preview")
        tests = data["checks"]
        if not isinstance(tests, dict) or not tests or not tests.keys() <= CHECKS.keys():
            raise ValueError("Supply executed checks by level L1–L5")
        for check in tests.values():
            if check["passed"] is not True or not isinstance(check["result"], str) or not check["result"].strip():
                raise ValueError("Resolve failed or incomplete checks before review")
        results = "; ".join(f"{k} {CHECKS[k]}: {tests[k]['result']}" for k in sorted(tests))
        scope = data["scope"]
        if (not isinstance(scope, dict) or not scope
                or any(not isinstance(scan[k], dict) or set(scope) != set(scan[k]) for k in ("shared","editor"))):
            raise ValueError("Scan exactly the reviewed paths")
        check_baseline(data["baseline"], scan, scope)
        drafts = [dict(path=p, origin=scope[p], before=scan["shared"][p], after=scan["editor"][p])
                  for p in sorted(scope)]
        release = dict(data["release"])
        if not release.keys() <= {"kind","summary","details","handover","changes","language","architectureNote"}:
            raise ValueError("Use only release content; identity comes from the scan")
        if not isinstance(release.get("changes"), list) or not release["changes"] or not release["details"].strip():
            raise ValueError("Supply structured changes and test gaps before review")
        # Keep older pending plans on their original title and approval algorithm.
        release.update(identity, base=scan["version"], previousHandover=scan["handover"],
                       verified=False, wholeWordTitle=True)
        if "architectureNote" in release:
            release["previousArchitecture"] = scan["architecture"]
        release["details"] = "\n".join([release["details"], data["message"], ", ".join(sorted(scope)), results])
        plan = dict(studioId=session, flags=scan["flags"], placeVersion=scan["placeVersion"],
                    drafts=drafts, release=release, tests=results, testsPassed=True, message=data["message"])
        preview, _ = draft_preview(plan)
        return dict(plan=plan, preview=preview, metrics=dict(scripts=len(scope), checks=sorted(tests),
                    existing=len(preview["selectedExisting"])))

    if phase not in ("start", *RECOVERY) or not action or not confirm:
        raise ValueError("Use an explicit phase and the approved action and token")
    plan, ui = data["plan"], data["ui"]
    release = plan["release"]
    after_record = phase in ("verify-version", "verify-save")
    if scan["handover"] != release["handover" if after_record else "previousHandover"]:
        raise ValueError("Handover changed; reconcile the live record")
    if "architectureNote" in release:
        expected = release["previousArchitecture"]
        if after_record:
            expected = (expected + "\n" if expected else "") + release["architectureNote"]
        if scan["architecture"] != expected:
            raise ValueError("Architecture changed; review team memory")
    evidence = dict(live=live, shared=scan["shared"], editor=scan["editor"],
                    pending=ui["pending"], idle=ui["idle"])
    if phase == "start":
        evidence.update(active=ui["active"], selectedExisting=ui.get("selectedExisting", []))
    if after_record:
        record = scan["record"]
        if not isinstance(record, dict) or record.get("base") != release["base"]:
            raise ValueError("Verify the linked record and its base version; do not record twice")
        for key in ("version","linked","scopeDigest","versionApproval","title","description"):
            evidence[key] = record[key]
        if json.loads(record["changes"]) != release_notes.normalize(release["changes"]):
            raise ValueError("Linked change record differs from the reviewed changes")
    if phase == "verify-save":
        history = ui["history"]
        if any(history[k] != evidence[k] for k in ("title","description")):
            raise ValueError("Refresh Version History and compare both notes; do not save again")
        result = data.get("saveResult")
        if (not isinstance(result, dict) or
                (live["placeVersion"] == plan["placeVersion"] and result.get("location") != "TeamCreate")):
            raise ValueError("Reconcile original save response with Version History; do not save twice")
        evidence.update(placeVersion=history["version"], saved=history["refreshed"], saveResult=result)
    result = draft_step(dict(plan, evidence=evidence), state, action, confirm, expected_phase=phase)
    if result["next"] == "complete":
        result["metrics"] = dict(scripts=len(plan["drafts"]), verifiedSaves=int(result["saved"]))
    return result


def context_delta(raw, snapshot, universe, place):
    """Compare data only. The caller must still read current rules and relevant memory."""
    prior = json.loads(raw) if raw else {}
    for item in (snapshot, prior) if prior else (snapshot,):
        if item["schema"] != 1 or (item["universe"], item["place"]) != (universe,place):
            raise ValueError("Unexpected snapshot target")
        semver(item["version"])
    if snapshot["environment"] not in PROFILES or (prior and (
            prior["environment"] != snapshot["environment"] or
            semver(prior["version"]) > semver(snapshot["version"]))):
        raise ValueError("Reconcile the environment and version before continuing")
    changed = {}
    for key in ("memory","rules","flags"):
        old, new = prior.get(key,{}), snapshot[key]
        changed[key] = sorted(k for k in old.keys() | new.keys()
                              if k not in old or k not in new or old[k] != new[k])
    return dict(base=sha(raw) if raw else "empty", version=snapshot["version"],
                changed=changed, latestChanged=prior.get("latest") != snapshot.get("latest"))


def local_copy(pid, window, folder):
    """Request one local copy from an independently mapped Studio process."""
    if sys.platform not in ("darwin", "win32") or not pid or pid < 1 or not window:
        raise ValueError("Use a verified Studio PID and exact window title or supply --backup")
    windows = sys.platform == "win32"
    helper = "automation/windows/Commit.ps1" if windows else "automation/macos/Commit.js"
    manifest = ROOT / SKILL / "manifest.json"
    if not manifest.is_file():
        manifest = ROOT / "manifest.json"
    source = (ROOT / helper).read_bytes()
    if sha(source) != json.loads(manifest.read_bytes())["sha256"][helper]:
        raise ValueError("Review backup helper checksum")
    name = "DevFlow-" + uuid.uuid4().hex + ".rbxl"
    path = check_path(folder / name)
    if path.exists():
        raise ValueError("Export path already exists")
    if windows:
        shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        command = [str(shell), "-NoProfile", "-NonInteractive", "-Mta", "-File", str(ROOT / helper),
                   "-Mode", "backup", "-StudioProcessId", str(pid), "-WindowTitle", window, "-CopyName", name]
    else:
        command = ["/usr/bin/osascript", "-l", "JavaScript", "-", "backup", str(pid), window, name]
    print(f"Local export requested: {path}. If interrupted, inspect before retrying.", file=sys.stderr, flush=True)
    try:
        result = subprocess.run(command, input=None if windows else source, stdout=subprocess.PIPE, timeout=30)
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Inspect the open dialog and export path; do not retry") from exc
    if result.returncode or result.stdout.strip() != ("COPY REQUESTED: " + name).encode():
        raise ValueError("Inspect Studio and complete Download a Copy manually; do not resubmit")
    for _ in range(120):
        if check_path(path).is_file():
            try:
                digest = promotion.copy_digest(path)
            except ValueError:
                pass  # Studio may still be writing the last chunk.
            else:
                time.sleep(0.3)
                if digest == promotion.copy_digest(check_path(path)):
                    return path
        time.sleep(0.25)
    raise ValueError(f"Local copy unconfirmed. Inspect {path}; do not resubmit")


def backup_roots():
    roblox = default_home().parent
    return check_path(roblox / "DevFlowBackups"), roblox.parent / "DevFlowBackups"


def backup(args, history):
    check_ids(args.universe, args.place)
    check_ids(history["developer"], history["placeVersion"])
    version, env = history["version"], history["environment"]
    semver(version)
    if (env not in ("ALPHA", "BETA") or env != args.environment or
            (args.universe, args.place) != (history["universe"], history["place"])):
        raise ValueError("Verify the ALPHA/BETA history export against the requested target")
    if args.backup and (args.pid is not None or args.window is not None):
        raise ValueError("Use an existing file OR request a local copy")
    base, _ = backup_roots()
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    source = check_path(args.backup.absolute()) if args.backup else local_copy(args.pid, args.window, default_home().parent.parent)
    digest = promotion.copy_digest(source)
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    folder = Path(tempfile.mkdtemp(prefix=stamp + "-", dir=base))
    target = folder / f"{env}-v{version}-{args.place}-{stamp}{source.suffix.lower()}"
    with source.open("rb") as src, target.open("xb") as dst:
        shutil.copyfileobj(src, dst)
    if promotion.copy_digest(target) != digest or promotion.copy_digest(source) != digest:
        raise ValueError("Copy changed during export; inspect both files")
    record = {key: history[key] for key in ("universe", "place", "environment", "placeVersion", "version", "developer")}
    record.update(file=target.name, sha256=digest, bytes=target.stat().st_size, createdUtc=stamp,
                  historyDigest=promotion.digest(history), restore="pending")
    write(folder / "manifest.json", encode(record), None)
    if not args.backup and promotion.copy_digest(check_path(source)) == digest:
        source.unlink()
    return dict(record, directory=str(folder))


def verify_backup(path, cloud, restored):
    path = check_path(path.absolute())
    manifest = json.loads(read(path.parent / "manifest.json"))
    result = promotion.verify_copy(path, manifest, cloud, restored)
    receipt = path.parent / "verified.json"
    previous = read(receipt)
    if previous is None:
        write(receipt, encode(result), None)
    elif json.loads(previous) != result:
        raise ValueError("Backup verification changed; keep the existing receipt and reconcile")
    return result


def check_backup_receipt(path, history, checksum):
    """Never treat a pending AutoBackup as a verified local restore."""
    path = check_path(path.absolute())
    manifest = read(path.parent / "manifest.json")
    managed = (any(parent.name.casefold() == "devflowbackups" for parent in path.parents)
               or re.fullmatch(r"(ALPHA|BETA)-v\d+\.\d+\.\d+-\d+-\d{8}T\d{6}Z", path.stem, re.I))
    if not managed and manifest is None and not (path.parent / "verified.json").exists():
        # Legacy developer-supplied copy; the manual reopen procedure still applies.
        return
    record = json.loads(manifest or b"{}")
    if (not isinstance(record, dict) or record.get("historyDigest") != promotion.digest(history)
            or any(record.get(k) != history[k] for k in ("universe","place","environment","version","developer","placeVersion"))):
        raise ValueError("Reopen and verify the exact destination backup before promotion")
    validate_receipt(path, record, checksum)


def validate_receipt(path, record, checksum):
    verified = json.loads(read(path.parent / "verified.json") or b"{}")
    if (not isinstance(record, dict) or not isinstance(verified, dict)
            or record.get("file") != path.name or record.get("sha256") != checksum
            or record.get("restore") != "pending" or record.get("bytes") != path.stat().st_size
            or verified.get("restore") != "compared"
            or not isinstance(verified.get("inventoryDigest"), str)
            or not re.fullmatch(r"[a-f0-9]{64}", verified["inventoryDigest"])
            or any(type(verified.get(k)) is not int for k in ("roots", "objects"))
            or not 0 < verified["roots"] <= verified["objects"]
            or any(verified.get(k) != v for k, v in record.items() if k != "restore")):
        raise ValueError("Reopen and verify the exact destination backup before promotion")


def inspect_copy(folder, scope):
    record = json.loads(read(check_path(folder) / "manifest.json") or b"{}")
    if not isinstance(record, dict):
        raise ValueError("Invalid manifest")
    check_ids(record["universe"], record["place"])
    if (record["universe"], record["place"], record["environment"]) != scope:
        return None
    check_ids(record["developer"], record["placeVersion"])
    semver(record["version"])
    stamp = record["createdUtc"]
    time.strptime(stamp, "%Y%m%dT%H%M%SZ")
    stem = f"{scope[2]}-v{record['version']}-{scope[1]}-{stamp}"
    if (not folder.name.startswith(stamp + "-") or record["file"] not in (stem+".rbxl", stem+".rbxlx")
            or record["restore"] != "pending" or not re.fullmatch("[a-f0-9]{64}", record["historyDigest"])):
        raise ValueError("Invalid backup identity")
    path = check_path(folder / record["file"])
    digest = promotion.copy_digest(path)
    if digest != record["sha256"] or path.stat().st_size != record["bytes"]:
        raise ValueError("Backup changed")
    verified = check_path(folder / "verified.json").exists()
    if verified:
        validate_receipt(path, record, digest)
    return dict(id=folder.name, file=path.name, sha256=digest, bytes=record["bytes"],
                createdUtc=stamp, placeVersion=record["placeVersion"], version=record["version"],
                status="verified" if verified else "pending")


def backup_catalog(scope, keep=3):
    check_ids(*scope[:2])
    if keep < 1 or scope[2] not in ("ALPHA", "BETA"):
        raise ValueError("Use ALPHA or BETA and keep at least one recovery point")
    base, legacy = backup_roots()
    rows, issues = [], []
    identifiers = {item.name for root in (base, legacy) if check_path(root).exists()
                   for item in root.iterdir() if re.fullmatch(r"\d{8}T\d{6}Z-[\w-]+", item.name)}
    for identifier in sorted(identifiers, reverse=True):
        if (base / identifier).exists() and (legacy / identifier).exists():
            issues.append(identifier)
            continue
        folder = (base if (base / identifier).exists() else legacy) / identifier
        try:
            row = inspect_copy(folder, scope)
        except (OSError, ValueError, TypeError, LookupError, OverflowError):
            issues.append(folder.name)
            continue
        if row:
            row["legacy"] = folder.parent == legacy
            rows.append(row)
    verified = [r for r in rows if r["status"] == "verified"]
    # Directory suffixes are random: protect all ties at the cutoff.
    cutoff = verified[min(keep, len(verified))-1]["createdUtc"] if verified else None
    for row in rows:
        row["retention"] = ("protect" if row["status"] != "verified" or row["createdUtc"] >= cutoff
                            else "review")
    return dict(backups=rows, inspect=issues, reviewBytes=sum(r["bytes"] for r in rows if r["retention"] == "review"))


def recover_copy(scope, identifier, checksum):
    check_ids(*scope[:2])
    if scope[2] not in ("ALPHA", "BETA") or not re.fullmatch(r"\d{8}T\d{6}Z-[\w-]+", identifier):
        raise ValueError("Invalid backup selection")
    base, legacy = backup_roots()
    matches = [root / identifier for root in (base, legacy) if check_path(root / identifier).exists()]
    if len(matches) != 1:
        raise ValueError("Missing or ambiguous backup ID")
    folder = matches[0]
    row = inspect_copy(folder, scope)
    if not row or row["status"] != "verified" or row["sha256"] != checksum:
        raise ValueError("Select an exact verified backup ID and SHA-256")
    source = folder / row["file"]
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = Path(tempfile.mkdtemp(prefix="recovery-", dir=base)) / source.name
    with source.open("rb") as src, target.open("xb") as dst:
        shutil.copyfileobj(src, dst)
    if promotion.copy_digest(target) != checksum or inspect_copy(folder, scope) != row:
        raise ValueError("Recovery changed during copy; inspect both files")
    return dict(file=str(target), sha256=checksum, status="open-separately")


def main():
    if sys.argv[1:2] in (["backups"], ["recover"]):
        recover = sys.argv[1] == "recover"
        parser = argparse.ArgumentParser(prog=f"setup.py {sys.argv[1]}", allow_abbrev=False)
        parser.add_argument("--universe", type=int, required=True)
        parser.add_argument("--place", type=int, required=True)
        parser.add_argument("--environment", choices=["ALPHA", "BETA"], required=True)
        if recover:
            parser.add_argument("--id", required=True)
            parser.add_argument("--sha256", required=True)
        else:
            parser.add_argument("--keep", type=int, default=3)
        args = parser.parse_args(sys.argv[2:])
        scope = (args.universe, args.place, args.environment)
        result = recover_copy(scope, args.id, args.sha256) if recover else backup_catalog(scope, args.keep)
        sys.stdout.buffer.write(encode(result))
        return
    parser = argparse.ArgumentParser(description=__doc__, epilog="Also: backups --help, recover --help")
    parser.add_argument("command", choices=["doctor", "local", "migrate", "migrate-v1", "install", "check", "context", "snapshot", "sync", "record", "draft-scan", "draft", "workflow", "history", "notes", "promote", "verify-promotion", "backup", "inventory", "dependencies", "verify-backup"])
    parser.add_argument("--pid", type=int, help="Independently verified Studio process for local copy")
    parser.add_argument("--window", help="Exact verified Studio window title")
    parser.add_argument("--restored", action="store_true", help="Inspect a separately opened local backup")
    parser.add_argument("--phase", choices=["preview","status","start",*RECOVERY])
    parser.add_argument("--developer", type=int, help="Verified Studio account for workflow status")
    parser.add_argument("--path", action="append", default=[], help="Exact Studio script path for draft-scan; repeat per script")
    parser.add_argument("--action", choices=["commit","version","both"], help="Approved Studio draft choice")
    parser.add_argument("--backup", type=Path, help="Verified destination .rbxl or .rbxlx backup")
    parser.add_argument("--since", default="0.0.0", help="Exclusive version baseline for notes")
    parser.add_argument("--language", choices=["en","id"], default="en", help="Aggregate notes language")
    parser.add_argument("--environment", choices=PROFILES, help="Required profile for aggregate notes")
    parser.add_argument("--from-home", type=Path, help="Previous v1 storage root for migrate-v1")
    parser.add_argument("--local-id", help="Resume or migrate an existing local workspace")
    parser.add_argument("--confirm", help="Exact preview token after approval")
    parser.add_argument("--universe", type=int)
    parser.add_argument("--place", type=int)
    parser.add_argument("--home", type=Path, help="Skill Roblox DevFlow storage root")
    parser.add_argument("--input", type=Path, help="Read JSON from this file instead of stdin")
    parser.add_argument("--base", help="Snapshot hash from check, or empty")
    args = parser.parse_args()
    if (args.pid is not None or args.window is not None) and args.command != "backup":
        parser.error("--pid and --window require backup")
    if args.restored and args.command != "inventory":
        parser.error("--restored requires inventory")
    if args.command in ("backup", "inventory", "dependencies", "verify-backup"):
        if any(v is not None for v in (args.confirm, args.action, args.phase, args.developer,
                                       args.local_id, args.from_home, args.home, args.base)) or args.path:
            parser.error("Backup and inventory commands do not accept workflow or workspace options")
        if args.command in ("dependencies", "verify-backup") and any(
                v is not None for v in (args.universe, args.place, args.environment)):
            parser.error("Use the identities in the supplied inventories")
        if args.command == "inventory" and (args.input or args.environment):
            parser.error("Inventory requires only the ID pair and optional --restored")
    if args.backup and args.command not in ("backup", "verify-backup", "promote", "verify-promotion"):
        parser.error("Unexpected --backup")
    if args.command == "inventory":
        print(inventory(args.universe, args.place, args.restored))
        return
    if args.command in ("dependencies", "verify-backup"):
        data = json.loads(args.input.read_bytes() if args.input else sys.stdin.buffer.read())
        if args.command == "dependencies":
            result = promotion.dependencies(data["source"], data["destination"])
        else:
            if not args.backup:
                parser.error("verify-backup requires --backup FILE")
            result = verify_backup(args.backup, data["cloud"], data["restored"])
        sys.stdout.buffer.write(encode(result))
        return
    if args.command == "backup":
        data = json.loads(args.input.read_bytes() if args.input else sys.stdin.buffer.read())
        sys.stdout.buffer.write(encode(backup(args, data)))
        return
    if args.phase and args.command != "workflow":
        parser.error("--phase is only valid with workflow")
    if args.developer is not None and args.phase != "status" and args.command != "context":
        parser.error("--developer requires context or workflow --phase status")
    if args.phase in ("status", "preview") and (args.action or args.confirm is not None):
        parser.error("Read-only phases do not accept --action or --confirm")
    if args.path and args.command != "draft-scan":
        parser.error("--path is only valid with draft-scan")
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
    if args.confirm is not None and args.command not in ("migrate", "promote", "record", "draft", "workflow"):
        parser.error("--confirm requires migration, promotion, recording or a draft operation")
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
    if args.command=="draft-scan":
        sys.stdout.buffer.write(draft_scan(args.universe,args.place,args.path).encode())
        return
    if args.command == "workflow" and not args.phase:
        parser.error("workflow requires --phase")
    if args.command == "workflow" and args.phase == "status":
        sys.stdout.buffer.write(encode(scoped_status(args)))
        return
    data = None
    if args.command in ("sync", "context", "record", "draft", "workflow", "notes", "promote", "verify-promotion"):
        data = json.loads(args.input.read_text(encoding="utf-8-sig") if args.input else sys.stdin.buffer.read())
    if args.command in ("draft","workflow"):
        release = data["release"] if args.command == "draft" else data["scan"]
        check_ids(release["developer"], release["place"])
        if (args.universe,args.place) != (release["universe"],release["place"]):
            raise ValueError("Wrong draft target")
        state = check_path(Path.home()/".skill-roblox-devflow/drafts"/str(args.universe)/str(args.place)/str(release["developer"]))
        result = (draft_step(data,state,args.action,args.confirm) if args.command=="draft"
                  else workflow(data,state,args.phase,args.action,args.confirm))
        sys.stdout.buffer.write(encode(result))
        return
    if args.command in ("promote", "verify-promotion"):
        dst = data["destination"]
        if (args.universe, args.place) != (dst["universe"], dst["place"]):
            raise ValueError("Wrong promotion destination")
        if args.command == "verify-promotion" and not args.backup:
            raise ValueError("Supply the verified destination backup with --backup")
        if args.backup:
            checksum = promotion.copy_digest(check_path(args.backup))
            check_backup_receipt(args.backup, data["destination"], checksum)
            if data.get("backupSha256", checksum) != checksum:
                raise ValueError("Backup mismatch")
            data["backupSha256"] = checksum
        elif data.get("backupSha256") is not None:
            raise ValueError("Supply --backup FILE to bind a backup digest")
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
        sys.stdout.buffer.write(studio_command(args.universe, args.place, data, args.command == "history", args.confirm).encode("utf-8"))
        return
    home = Path(os.path.abspath(args.home or default_home()))
    root = check_path(home / "projects" / str(args.universe) / "places" / str(args.place))
    if not args.home and not root.exists() and (home.with_name("DevFlow") / root.relative_to(home)).exists():
        raise ValueError("Existing v1 workspace. Preview migrate-v1 before setup.")
    if args.command in ("check","context"):
        install(root, True)
        current = read(root / ".skill-roblox-devflow/context.json")
        if args.command == "context":
            result = context_delta(current, data, args.universe, args.place)
            if args.developer is not None:
                result["workspaceVersion"] = VERSION
                result["workflow"] = scoped_status(args)
            sys.stdout.buffer.write(encode(result))
            return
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
