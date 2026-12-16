"""Plan a reviewed transfer between independent places. Never move game objects."""
import hashlib
import json
import re

if __package__:
    from . import release_notes
else:
    import release_notes


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def backup_digest(path):
    if path.suffix.lower() not in (".rbxl", ".rbxlx") or not path.is_file():
        raise ValueError("Supply a separate destination place backup")
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        head = stream.read(64)
        if not head.lstrip().startswith((b"<roblox ", b"<roblox!")):
            raise ValueError("Invalid place backup header")
        checksum.update(head)
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def reviewed_paths(data, rows, diff):
    """Map each change to its reviewed objects without rewriting source history."""
    if "changePaths" not in data and "absentObjects" not in data:
        return None
    mapping = data.get("changePaths")
    if not isinstance(mapping, dict) or set(mapping) != {row["version"] for row in rows}:
        raise ValueError("Map every in-range version to reviewed change paths")
    absent = set()
    objects = data.get("absentObjects", [])
    if not isinstance(objects, list):
        raise ValueError("Expected a list of verified absent objects")
    for item in objects:
        path = item["path"]
        validate_path(path, absent | set(diff))
        if item.get("source") != "absent" or item.get("destination") != "absent":
            raise ValueError("Excluded objects must be absent in both places")
        absent.add(path)
    covered = set()
    included = {}
    last = {}
    for row in rows:
        groups = mapping[row["version"]]
        if not isinstance(groups, list) or len(groups) != len(row["changes"]):
            raise ValueError("Map every change in source order")
        included[row["version"]] = []
        for index, (change, paths) in enumerate(zip(release_notes.normalize(row["changes"]), groups)):
            if not isinstance(paths, list) or not paths or not all(isinstance(p, str) for p in paths):
                raise ValueError("Expected nonempty change paths")
            keys = set(paths)
            if keys <= absent:
                for path in keys:
                    last[path] = change["category"]
            elif keys <= diff.keys():
                covered.update(keys)
                included[row["version"]].append(index)
            else:
                raise ValueError("Unknown or mixed effective and absent change paths")
    if covered != diff.keys() or last.keys() != absent or any(c != "Removed" for c in last.values()):
        raise ValueError("Review coverage and final removal of excluded paths")
    return included


def validate_path(path, existing):
    parts = path.split("/")
    if (len(parts) < 2 or any(not part.strip() or part in (".", "..") for part in parts)
            or parts[0] == "game" or parts[:2] in (["ServerStorage", "SkillRobloxDevFlow"],
            ["ServerStorage", "DevFlow"], ["ServerStorage", "AI"])
            or any(path == old or path.startswith(old+"/") or old.startswith(path+"/") for old in existing)):
        raise ValueError("Invalid, overlapping or protected path: " + path)


def plan(data, semver, check_ids):
    src, dst = data["source"], data["destination"]
    route = src["environment"], dst["environment"]
    if route not in (("ALPHA", "BETA"), ("BETA", "PRODUCTION")) or src["place"] == dst["place"]:
        raise ValueError("Use distinct places: ALPHA to BETA or BETA to PRODUCTION")
    for side in (src, dst):
        check_ids(side["universe"], side["place"])
        check_ids(side["developer"], side["placeVersion"])
        if side["developer"] != dst["developer"] or not isinstance(side["entries"], list):
            raise ValueError("Review account and history")
        side["entries"].sort(key=lambda row: semver(row["version"]))
    base, tip = dst["version"], src["version"]
    if semver(tip) <= semver(base):
        raise ValueError("Duplicate promotion or downgrade")
    if not isinstance(data["scope"], str) or not data["scope"].strip():
        raise ValueError("Describe the exact reviewed transfer scope")
    diff = {}
    for item in data["objects"]:
        path = item["path"]
        validate_path(path, diff)
        before, after = item["destination"], item["source"]
        if before == after or not all(re.fullmatch(r"absent|[0-9a-f]{64}", h) for h in (before,after)):
            raise ValueError("Expected distinct source and destination fingerprints")
        diff[path] = "add" if before == "absent" else "remove" if after == "absent" else "replace"
    if not diff:
        raise ValueError("No reviewed objects")
    if not isinstance(dst["handover"], str):
        raise ValueError("Missing destination handover")
    # An internal promotion record alone cannot prove the save was completed.
    for key, side in (("source", src), ("destination", dst)):
        promoted = [row for row in side["entries"] if row.get("sourceDigest")]
        if not promoted:
            continue
        latest = promoted[-1]
        saved = data.get("previousSaves", {}).get(key, {})
        number = saved.get("placeVersion")
        if (type(number) is not int or not 0 < number <= side["placeVersion"]
                or not latest.get("title") or not latest.get("description")
                or any(saved.get(k) != latest[k] for k in ("title", "description"))):
            raise ValueError("Verify prior promotion in Version History: " + key)
    # Bind each checkpoint to a source identity AND the exact previously promoted records.
    def prefix(version):
        return digest([src["universe"], src["place"], src["environment"],
                       [row for row in src["entries"] if semver(row["version"]) <= semver(version)]])

    if base == "0.0.0":
        if dst["entries"]:
            raise ValueError("Unexpected destination history")
    else:
        if not dst["entries"] or dst["entries"][-1]["version"] != base:
            raise ValueError("Missing destination checkpoint")
        if dst["entries"][-1].get("sourceDigest") != prefix(base):
            raise ValueError("No matching source checkpoint; reconcile diverging histories manually")
    language = data.get("language", "en")
    notes = release_notes.aggregate(src, base, language, semver)
    if notes["legacyVersions"] or notes["unverifiedLinks"]:
        raise ValueError("Incomplete source history or translation; review notes before promotion")
    rows = [row for row in src["entries"] if semver(row["version"]) > semver(base)]
    included = reviewed_paths(data, rows, diff)
    removed = {name.casefold() for name in notes["reverted"]}
    changes, authors = [], {}
    for row in rows:
        check_ids(row["userId"], src["place"])
        items = release_notes.normalize(row["changes"])
        if included is not None:
            items = [items[index] for index in included[row["version"]]]
        items = [item for item in items if item["feature"].casefold() not in removed]
        if not items:
            continue
        for name in row.get("contributors", [row["author"]]):
            if not re.fullmatch(r"[A-Za-z0-9_]{1,20}", name):
                raise ValueError("Invalid contributor")
            authors[name.casefold()] = name
        changes.extend(items)
    if not changes:
        raise ValueError("No net changes to promote")
    rendered = release_notes.render(changes, language, ["@" + name for name in authors.values()])
    if rendered["needsTranslation"]:
        raise ValueError("Incomplete translation; review notes before promotion")
    title = f"[{route[1]}] v{tip} " + (rendered["topic"].encode("ascii", "ignore").decode().strip() or "Update")
    description = f"{route[0]} → {route[1]}  v{base} → v{tip}\n\n" + rendered["description"]
    record = json.dumps(changes, ensure_ascii=False, separators=(",", ":"))
    if max(len(record.encode()), len(description.encode()), len(data["scope"].encode())) > 16000:
        raise ValueError("Promotion exceeds record size; review a smaller release")
    preview = dict(source=[src["universe"], src["place"]], destination=[dst["universe"], dst["place"]],
                   route=list(route), base=base, version=tip, versions=notes["versions"],
                   scope=data["scope"], diff=diff, developer=dst["developer"], sourceDigest=prefix(tip),
                   title=title[:48].rstrip(), description=description, contributors=list(authors.values()),
                   changeRecord=record, manualSave=route[1] == "PRODUCTION"
                   or dst["flags"].get("AutoSaveWithNotes") is not True)
    if included is not None:
        preview["excludedAbsentPaths"] = sorted(item["path"] for item in data.get("absentObjects", []))
    preview["confirmation"] = digest([{k:v for k,v in data.items() if k != "evidence"}, preview])
    return preview


def request(data, preview, confirmation, backup):
    if confirmation != preview["confirmation"]:
        raise ValueError("Approval no longer matches the preview")
    dst = data["destination"]
    for field in ("sourceClean", "destinationClean", "backupVerified", "transferVerified"):
        if data.get("evidence", {}).get(field) is not True:
            raise ValueError("Missing verification: " + field)
    if data["evidence"].get("after") != {item["path"]:item["source"] for item in data["objects"]}:
        raise ValueError("Destination fingerprints do not match approved source")
    if backup_digest(backup) != data["backupSha256"]:
        raise ValueError("Destination backup changed")
    return dict(universe=dst["universe"], place=dst["place"], developer=dst["developer"],
                environment=dst["environment"], base=dst["version"], previousHandover=dst["handover"],
                handover=(dst["handover"] + "\n" + preview["title"] + " — verify destination save.").strip(),
                summary=preview["title"], details=preview["scope"],
                description=preview["description"], changeRecord=preview["changeRecord"], verified=True,
                promotion=dict(version=preview["version"], sourceDigest=preview["sourceDigest"],
                               source=preview["source"], approval=confirmation, backup=data["backupSha256"],
                               contributors=preview["contributors"], flags=dst["flags"],
                               placeVersion=dst["placeVersion"], prior=dst["entries"][-1]["sourceDigest"]
                               if dst["entries"] else ""))


def verify_save_versions(opening, observed, history, result):
    """Only a matching save response can corroborate a stale session readback."""
    if (type(history) is not int or history <= opening or type(observed) is not int
            or observed not in (opening, history)):
        raise ValueError("Verify Version History; do not save twice")
    if result is not None or observed != history:
        if (not isinstance(result, dict) or result.get("status") != "Saved"
                or result.get("notesSaved") is not True
                or result.get("notesTruncated", False) is not False
                or type(result.get("version")) is not int or result["version"] != history):
            raise ValueError("Reconcile save result and Version History; do not save twice")


def verify(data, preview, check_ids):
    evidence = data["evidence"]
    live = evidence["live"]
    dst = data["destination"]
    check_ids(live["placeVersion"], live["developer"])
    if any(live[k] != dst[k] for k in ("universe", "place", "environment", "developer", "flags")):
        raise ValueError("Wrong destination readback")
    if live["version"] != preview["version"]:
        raise ValueError("Destination save not verified")
    history = evidence["versionHistory"]["placeVersion"]
    check_ids(history, live["developer"])
    result = evidence.get("saveResult")
    if live["placeVersion"] == dst["placeVersion"] and (
            preview["manualSave"] or not isinstance(result, dict) or result.get("location") != "TeamCreate"):
        raise ValueError("Refresh the destination session to verify Version History; do not save twice")
    verify_save_versions(dst["placeVersion"], live["placeVersion"], history, result)
    matches = [row for row in live["entries"] if row["version"] == preview["version"]]
    previous = [row for row in live["entries"] if row["version"] != preview["version"]]
    if sorted(map(digest, previous)) != sorted(map(digest, dst["entries"])):
        raise ValueError("Previous destination history changed")
    if len(matches) != 1 or matches[0].get("approval") != preview["confirmation"] or (
            matches[0].get("base") != dst["version"] or
            matches[0].get("userId") != dst["developer"] or
            matches[0].get("contributors") != preview["contributors"] or
            matches[0].get("title") != preview["title"] or
            matches[0].get("description") != preview["description"] or
            matches[0].get("sourceDigest") != preview["sourceDigest"] or
            matches[0].get("changes") != json.loads(preview["changeRecord"])):
        raise ValueError("Checkpoint does not match the approved transfer")
    expected = dict(placeVersion=history, title=preview["title"], description=preview["description"])
    if evidence["versionHistory"] != expected:
        raise ValueError("Version History notes pending or different")
    return dict(verified=True, destination=preview["destination"], version=preview["version"],
                approval=preview["confirmation"], **expected)
