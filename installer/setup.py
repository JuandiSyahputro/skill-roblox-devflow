"""Skill Roblox DevFlow device installer and Studio MCP command generator (no network access)."""
import argparse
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
import uuid

if __package__:
    from . import promotion, release_notes
else:
    import promotion, release_notes

ROOT = Path(__file__).resolve().parents[1]
SKILL = "skills/skill-roblox-devflow/"
PROFILES = ("SINGLE", "ALPHA", "BETA", "PRODUCTION")
VERSION = "2.7.0"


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
    # The exact proposed record can be reviewed before draft submission.
    # Only the verification result may change between preview and recording.
    approval = sha(encode(dict(release, verified=False)))
    if confirm is None:
        return encode({"confirmation":approval, "base":release["base"],
                       "version":bumped(release["base"], release["kind"]),
                       "environment":release["environment"], "summary":release["summary"],
                       "details":release["details"], "description":notes["description"],
                       "scopeDigest":release["scopeDigest"]}).decode()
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


# Keep the task commands in the installer distributed by the v2.5 updater.
def git(root, *args, optional=False):
    if any(os.environ.get(k) for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")):
        raise ValueError("Use the project's normal Git worktree and index")
    result = subprocess.run(["git", "--literal-pathspecs", *args], cwd=root,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode and not optional:
        raise ValueError(result.stderr.decode(errors="replace") or "Git command failed")
    return result.stdout.decode("utf-8") if not result.returncode else ""


def task_snapshot(root):
    """Fingerprint regular project files; keep source and credentials out of task state."""
    project = next((p for p in (root, *root.parents) if (p / ".git").exists()), None)
    if project and project != root:
        raise ValueError("Start at the Git worktree root")
    files, dirty, identity = {}, set(), None
    if project:
        branch = git(root, "symbolic-ref", "-q", "HEAD", optional=True).strip()
        head = git(root, "rev-parse", "--verify", "--quiet", "HEAD", optional=True).strip()
        identity = {"branch": branch, "head": head}
        status = git(root, "status", "--porcelain=v1", "-z", "--no-renames", "-uall")
        dirty = {line[3:] for line in status.split("\0") if line}
        names = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    else:
        names = []
        def fail(error):
            raise error
        for folder, dirs, children in os.walk(root, onerror=fail):
            parent = Path(folder)
            if parent != root and (parent / ".git").exists():
                dirs.clear()
                continue
            dirs[:] = [d for d in dirs if d not in (".git", ".skill-roblox-devflow", ".venv",
                       "__pycache__", "node_modules") and not (parent / d).is_symlink()]
            for d in dirs:
                check_path(parent / d)
            names.extend((parent / f).relative_to(root).as_posix() for f in children)
    for name in names:
        path = root / name
        if (not name or ".skill-roblox-devflow" in Path(name).parts or path.is_symlink()
                or path.name.lower().startswith(".env") or path.suffix.lower() in (".pem",".key",".p12")
                or path.name in ("id_rsa","id_ed25519","credentials.json") or not path.is_file()):
            continue
        digest = hashlib.sha256()
        with check_path(path).open("rb") as stream:
            for block in iter(lambda: stream.read(1024*1024), b""):
                digest.update(block)
        files[name] = [digest.hexdigest(), path.stat().st_mode & 0o111]
    return {"files": files, "dirty": sorted(dirty), "git": identity}


def task_commit(root, preview, reviewed):
    identity = preview["git"]
    if not identity or not identity["branch"]:
        raise ValueError("Commit requires a Git branch")
    for marker in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply"):
        if (root / git(root, "rev-parse", "--git-path", marker).strip()).exists():
            raise ValueError("Finish the current Git operation first")
    paths = list(preview["changes"])
    if git(root, "diff", "--cached", "--name-only", "-z", "--", *paths):
        raise ValueError("Selected files contain staged changes; review manually")
    added = [p for p in paths if preview["changes"][p]=="added"]
    if added:
        git(root, "add", "--intent-to-add", "--", *added)
    # --only keeps other staged files out of the commit and in the index.
    git(root, "commit", "--only", "-m", preview["message"], "--", *paths)
    commit = git(root, "rev-parse", "HEAD").strip()
    actual = git(root, "diff-tree", "--root", "--no-commit-id", "--no-renames",
                 "--name-only", "-r", "-z", commit).split("\0")
    final = task_snapshot(root)
    if (set(filter(None, actual)) != set(paths) or
            any(final["files"].get(p) != reviewed[p] for p in paths) or
            git(root, "show", "-s", "--format=%B", commit).strip() != preview["message"] or
            git(root, "status", "--porcelain", "-z", "--", *paths) or
            git(root, "show", "-s", "--format=%P", commit).strip() != identity["head"]):
        raise ValueError(f"Inspect commit {commit}; verification failed. Do not retry.")
    return commit


def task_step(root, state, args):
    baseline, history = state / "baseline.json", state / "history.json"
    old = read(baseline)
    prior = read(history)
    records = json.loads(prior) if prior else []
    if args.step == "history":
        return records
    if args.step == "begin":
        if old:
            raise ValueError("Active task found. Review it or use task keep first.")
        base = records[-1]["version"] if records else args.base or "0.0.0"
        semver(base)
        if args.base and base != args.base:
            raise ValueError("Local version changed")
        start = dict(task_snapshot(root), task=uuid.uuid4().hex, base=base,
                     history=sha(prior or b""), root=str(root))
        write(baseline, encode(start), None)
        return {"task": start["task"], "base": base, "git": start["git"], "excluded": start["dirty"]}
    if not old:
        raise ValueError("Run task begin before making changes")
    start = json.loads(old)
    if args.step == "keep":
        baseline.unlink()
        return {"kept": True}
    now = task_snapshot(root)
    if start["root"] != str(root) or start["git"] != now["git"] or start["history"] != sha(prior or b""):
        raise ValueError("Project, Git HEAD or history changed. Review manually.")
    before, after = start["files"], now["files"]
    changed = {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}
    blocked = changed.intersection(start["dirty"])
    for p in changed:
        if p not in after and ((root / p).exists() or (root / p).is_symlink()):
            blocked.add(p)
    eligible = changed - blocked
    changes = {p: "added" if p not in before else "deleted" if p not in after else "modified"
               for p in sorted(eligible)}
    if args.step == "status":
        return {"changes": changes, "excluded": sorted(blocked), "base": start["base"]}
    selected = sorted(set(args.path))
    if not selected or not set(selected) <= eligible:
        raise ValueError("Select only non-empty task changes from status using --path")
    if not args.summary or not args.summary.strip() or not args.tests or not args.tests.strip():
        raise ValueError("Provide a summary and passing test evidence")
    if not args.passed or not args.action or not args.kind:
        raise ValueError("Require passing verification, action and release kind")
    if args.action != "version" and (not now["git"] or not now["git"]["branch"]):
        raise ValueError("Use version only outside a Git branch")
    message = {"minor":"feat", "major":"feat!", "patch":"fix"}[args.kind] + ": " + args.summary.strip()
    if len(message)>200 or not message.isprintable():
        raise ValueError("Use a short single-line message")
    preview = {"task":start["task"], "git":now["git"], "action":args.action, "tests":args.tests,
               "changes":{p:changes[p] for p in selected}, "message":message, "base":start["base"],
               "version":bumped(start["base"],args.kind) if args.action!="commit" else None,
               "notes":"\n".join(f"{changes[p].capitalize()}: {p}" for p in selected)}
    reviewed = {p:after.get(p) for p in selected}
    token = sha(encode([preview, sha(old), reviewed]))
    if not args.confirm:
        return dict(preview, confirmation=token)
    if token != args.confirm:
        raise ValueError("Task changed. Preview and obtain fresh approval.")
    if args.action != "version":
        preview["commit"] = task_commit(root, preview, reviewed)
    if preview["version"]:
        content = encode(records + [preview])
        write(history, content, prior)
        if read(history) != content:
            raise ValueError("Check local history before continuing")
    baseline.unlink()
    return preview


def task_cli(argv):
    parser = argparse.ArgumentParser(description="Review local project changes before committing or versioning")
    parser.add_argument("step", choices=["begin","status","preview","keep","history"])
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--base")
    parser.add_argument("--path", action="append", default=[])
    parser.add_argument("--kind", choices=["major","minor","patch"])
    parser.add_argument("--action", choices=["commit","version","both"])
    parser.add_argument("--summary")
    parser.add_argument("--tests")
    parser.add_argument("--passed", action="store_true")
    parser.add_argument("--confirm")
    args = parser.parse_args(argv)
    root = args.root.resolve(strict=True)
    if not root.is_dir() or root == root.parent or root == Path.home():
        raise ValueError("Select a dedicated project folder")
    state = check_path(Path.home() / ".skill-roblox-devflow/tasks" / sha(str(root).encode()))
    if root in state.parents:
        raise ValueError("Select a project outside DevFlow task storage")
    state.mkdir(parents=True,exist_ok=True)
    lock = state / "task.lock"
    lock.open("x").close()
    try:
        sys.stdout.buffer.write(encode(task_step(root,state,args)))
    finally:
        lock.unlink()


def draft_scan(universe, place):
    """A changed editor buffer is a candidate, never proof of a Drafts row."""
    return studio_header(universe, place) + """
local editor = game:GetService("ScriptEditorService")
local candidates, unreadable = {}, {}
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
return http:JSONEncode({universe=game.GameId,place=game.PlaceId,placeVersion=game.PlaceVersion,
    developer=game:GetService("StudioService"):GetUserId(),environment=root:GetAttribute("Environment"),
    version=root:GetAttribute("CurrentVersion"),flags=root.Configuration:GetAttributes(),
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
    request = dict(release,scopeDigest=digest)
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
    tokens = {action:sha(encode([plan,action])) for action in actions}
    return dict(preview, message=message, tests=data["tests"], drafts=ordered, selectedExisting=existing,
                actions=actions, confirmations=tokens,
                saveWithVersion=not production and flags.get("AutoSaveWithNotes") is True), request


def draft_step(data, state, action=None, confirm=None):
    """Issue each external operation once. Only observed results advance the receipt."""
    preview, request = draft_preview(data)
    if action is None and confirm is None:
        return preview
    if not confirm or preview["confirmations"].get(action) != confirm:
        raise ValueError("Approval does not match the current draft, action or release")
    state.mkdir(parents=True,exist_ok=True)
    path = state / "pending.json"
    lock = state / "operation.lock"
    lock.open("x").close()
    try:
        raw = read(path)
        receipt = json.loads(raw) if raw else None
        evidence = data.get("evidence",{})
        completed = state / (confirm+".done")
        if any(read(state/(token+".done")) is not None for token in preview["confirmations"].values()):
            raise ValueError("This action was already verified; do not repeat")
        live = evidence.get("live",{})
        if (any(live.get(k)!=request[k] for k in ("universe","place","developer","environment"))
                or live.get("studioId")!=data["studioId"] or live.get("flags")!=data["flags"]
                or live.get("version")!=(receipt.get("version",request["base"]) if receipt else request["base"])):
            raise ValueError("Recheck live target, account, policy and version")
        if not receipt:
            if (evidence.get("active") is not True or evidence.get("idle") is not True
                    or live.get("placeVersion")!=data["placeVersion"]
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
            if preview["saveWithVersion"]:
                if receipt["phase"]=="verify-version":
                    prefix = f'[{request["environment"]}] v{receipt["version"]} '
                    if (not evidence.get("title","").startswith(prefix)
                            or not evidence.get("description","").startswith(preview["description"])):
                        raise ValueError("Read back the recorded title and description")
                    receipt.update(phase="verify-save", title=evidence["title"],description=evidence["description"])
                    write(path,encode(receipt),raw)
                    return dict(receipt,next="save-once")
                if (evidence.get("saved") is not True or evidence.get("title") != receipt["title"]
                        or evidence.get("description") != receipt["description"]
                        or type(evidence.get("placeVersion")) is not int
                        or evidence["placeVersion"]<=data["placeVersion"]
                        or evidence["placeVersion"]!=live.get("placeVersion")):
                    raise ValueError("Verify Version History; do not save twice")
        if read(path)!=raw:
            raise ValueError("Concurrent operation")
        write(completed,encode({"action":action,"version":receipt.get("version")}),None)
        path.unlink()
        return {"next":"complete","action":action,"version":receipt.get("version"),
                "saved":receipt["phase"]=="verify-save"}
    finally:
        lock.unlink()


def main():
    if sys.argv[1:2] == ["task"]:
        return task_cli(sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["doctor", "local", "migrate", "migrate-v1", "install", "check", "snapshot", "sync", "record", "draft-scan", "draft", "history", "notes", "promote", "verify-promotion"])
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
    if args.confirm is not None and args.command not in ("migrate", "promote", "record", "draft"):
        parser.error("--confirm is only valid for migration, promotion or recording")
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
        sys.stdout.buffer.write(draft_scan(args.universe,args.place).encode())
        return
    data = None
    if args.command in ("sync", "record", "draft", "notes", "promote", "verify-promotion"):
        data = json.loads(args.input.read_text(encoding="utf-8-sig") if args.input else sys.stdin.buffer.read())
    if args.command == "draft":
        release = data["release"]
        if (args.universe,args.place) != (release["universe"],release["place"]):
            raise ValueError("Wrong draft target")
        state = check_path(Path.home()/".skill-roblox-devflow/drafts"/str(args.universe)/str(args.place)/str(release["developer"]))
        sys.stdout.buffer.write(encode(draft_step(data,state,args.action,args.confirm)))
        return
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
        sys.stdout.buffer.write(studio_command(args.universe, args.place, data, args.command == "history", args.confirm).encode("utf-8"))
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
