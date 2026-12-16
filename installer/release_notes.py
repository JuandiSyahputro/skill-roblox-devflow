"""Pure, offline rendering of verified changes. No Studio writes or translation service."""
import re


HEADINGS = {
    "Added": "Ditambahkan", "Improved": "Ditingkatkan", "Changed": "Diubah",
    "Fixed": "Diperbaiki", "Removed": "Dihapus", "Performance": "Kinerja",
    "Security": "Keamanan", "UI/UX": "Antarmuka", "Breaking Changes": "Perubahan Tidak Kompatibel",
    "Known Issues": "Masalah yang Diketahui",
}
VERBS = {
    "Added": "add|added|introduce|introduced|tambah|menambahkan|ditambahkan",
    "Removed": "remove|removed|delete|deleted|hapus|menghapus|dihapus",
    "Fixed": "fix|fixed|repair|repaired|perbaiki|memperbaiki|diperbaiki",
    "Improved": "improve|improved|enhance|enhanced|tingkatkan|ditingkatkan",
    "Performance": "optimize|optimized|optimalkan|optimasi",
}


def clean(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 1000:
        raise ValueError("Expected a short, nonempty change description")
    return " ".join(value.split())


def normalize(changes):
    if not isinstance(changes, list) or not 1 <= len(changes) <= 100:
        raise ValueError("Expected 1–100 verified changes")
    result = []
    for item in changes:
        if not isinstance(item, dict):
            raise ValueError("Invalid change")
        text = clean(item["summary"])
        category = item.get("category")
        if category is None:
            category = next((k for k, verbs in VERBS.items()
                             if re.match(r"^(?:" + verbs + r")\b", text, re.I)), "Changed")
        if category not in HEADINGS:
            raise ValueError("Invalid change category")
        change = {"category": category, "summary": text, "feature": clean(item.get("feature", text))}
        for field in ("summaryId", "featureId"):
            if field in item:
                change[field] = clean(item[field])
        if "before" in item or "after" in item:
            for field in ("before", "after"):
                value = item.get(field)
                if not isinstance(value, str) or not re.fullmatch(r"absent|[a-f0-9]{64}", value):
                    raise ValueError("Supply both feature fingerprints or neither")
                change[field] = value
            if change["before"] == change["after"]:
                raise ValueError("No effective change in feature fingerprints")
        result.append(change)
    return result


def contributor_block(language, contributors):
    return ("Kontributor" if language == "id" else "Contributors") + "\n" + ", ".join(contributors)


def render(changes, language, contributors=(), collapse=True):
    if language not in ("en", "id"):
        raise ValueError("Use en or id")
    indonesian = language == "id"
    by_feature = {}
    for change in changes:
        by_feature.setdefault(change["feature"].casefold(), []).append(change)
    sections, features, reverted = {}, [], []
    needs_translation = False
    for group in by_feature.values():
        first, last = group[0], group[-1]
        # Only cancel a proven round trip, never two similar-sounding sentences.
        if (collapse and "before" in first and first["before"] == last.get("after")
                and all(a.get("after") == b.get("before") and "after" in a
                        for a, b in zip(group, group[1:]))):
            reverted.append(first["feature"])
            continue
        for item in group:
            text = item["summary"]
            feature = item["feature"]
            if indonesian:
                needs_translation |= "summaryId" not in item
                text = item.get("summaryId", text)
                feature = item.get("featureId", text)
            sections.setdefault(item["category"], {}).setdefault((item["feature"].casefold(), text.casefold()), text)
            if feature not in features:
                features.append(feature)
    blocks = []
    for category, heading in HEADINGS.items():
        if category in sections:
            lines = ["- " + text for text in sections[category].values()]
            blocks.append("\n".join([heading if indonesian else category, *lines]))
    if not blocks:
        blocks.append("Tidak ada perubahan bersih." if indonesian else "No net changes.")
    if contributors:
        blocks.append(contributor_block(language, contributors))
    topic = " & ".join(features[:2]) or ("Ringkasan" if indonesian else "Summary")
    return {"topic": topic, "description": "\n\n".join(blocks),
            "reverted": reverted, "needsTranslation": needs_translation}


def aggregate(history, since, language, semver):
    """Aggregate an exclusive baseline through the exported tip, in numeric version order."""
    start, end = semver(since), semver(history["version"])
    if start > end:
        raise ValueError("Baseline is newer than the current version")
    entries = history["entries"]
    if not isinstance(entries, list):
        raise ValueError("Invalid history")
    records, gaps, legacy, changes, authors = [], [], [], [], {}
    cursor = since
    for entry in sorted(entries, key=lambda row: semver(row["version"])):
        version = entry["version"]
        if semver(version) <= start:
            continue
        if semver(version) > end or semver(version) <= semver(cursor):
            raise ValueError("Duplicate or out-of-range history entry")
        a, b, c = semver(cursor)
        consolidated = re.fullmatch(r"[a-f0-9]{64}", entry.get("sourceDigest", "")) and entry.get("approval")
        if entry.get("base") != cursor or (not consolidated and semver(version) not in (
                (a, b, c + 1), (a, b + 1, 0), (a + 1, 0, 0))):
            gaps.append(version)
        cursor = version
        records.append(version)
        if "changes" not in entry:
            legacy.append(version)
            # Pre-2.1 linked entries have a verified summary but no category evidence.
            if entry.get("summary"):
                changes.extend(normalize([{"summary": entry["summary"][:1000]}]))
        else:
            changes.extend(normalize(entry["changes"]))
        author = entry.get("author")
        for name in entry.get("contributors", []):
            if re.fullmatch(r"[A-Za-z0-9_]{1,20}", name):
                authors[name.casefold()] = "@" + name
        if author and re.fullmatch(r"[A-Za-z0-9_]{1,20}", author):
            authors[entry.get("userId") or author] = "@" + author
    if cursor != history["version"]:
        gaps.append(history["version"])
    result = render(changes, language, list(dict.fromkeys(authors.values())), collapse=not gaps and not legacy)
    prefix = f'[{history["environment"]}] v{history["version"]} '
    topic = result.pop("topic").encode("ascii", "ignore").decode().strip() or "Update"
    result["title"] = (prefix + topic)[:48].rstrip()
    heading = f'{history["environment"]}  v{since} → v{history["version"]}'
    if gaps or legacy:
        heading += "\n" + ("Riwayat tidak lengkap." if language == "id" else "Incomplete history.")
        if not changes:
            result["description"] = "Data tidak cukup." if language == "id" else "Insufficient evidence."
    result["description"] = heading + "\n\n" + result["description"]
    result.update(versions=records, legacyVersions=legacy, unverifiedLinks=gaps)
    return result
