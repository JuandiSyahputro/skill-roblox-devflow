"""Fetch a public GitHub release for review. No remote code is executed."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile

LIMIT = 16 * 1024 * 1024


def download(url):
    request = Request(url, headers={"User-Agent": "skill-roblox-devflow-bootstrap"})
    with urlopen(request, timeout=30) as response:
        if not response.geturl().startswith("https://"):
            raise ValueError("Expected HTTPS")
        data = response.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("Download too large")
    return data


def latest(repo):
    match = re.fullmatch(r"https://github\.com/([A-Za-z0-9-]+/[A-Za-z0-9_.-]+)/?", repo)
    if not match or match[1].split("/")[1] in (".", ".."):
        raise ValueError("Expected https://github.com/OWNER/REPOSITORY")
    slug = match[1]
    release = json.loads(download(f"https://api.github.com/repos/{slug}/releases/latest"))
    tag = release["tag_name"]
    if release.get("draft") or release.get("prerelease") or not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise ValueError("Expected a stable vX.Y.Z release")
    name = f"skill-roblox-devflow-{tag[1:]}.zip"
    assets = [a for a in release["assets"] if a["name"] == name]
    if len(assets) != 1:
        raise ValueError("Missing or ambiguous release ZIP")
    checksum = assets[0].get("digest") or ""
    return slug, tag, name, checksum


def verified_zip(repo, expected=None, approved_tag=None):
    slug, tag, name, checksum = latest(repo)
    if approved_tag and (tag != approved_tag or checksum != "sha256:" + expected):
        raise ValueError("Release changed. Check again before updating.")
    if not expected and not re.fullmatch(r"sha256:[0-9a-f]{64}", checksum):
        raise ValueError("Provide a trusted --sha256 for this release")
    data = download(f"https://github.com/{slug}/releases/download/{tag}/{name}")
    digest = hashlib.sha256(data).hexdigest()
    if (expected and digest != expected.lower()) or (checksum and checksum != "sha256:" + digest):
        raise ValueError("Release checksum mismatch")
    return tag, name, digest, data


def fetch(repo, destination, expected=None, approved_tag=None):
    tag, _, digest, data = verified_zip(repo, expected, approved_tag)
    extract_release(data, destination)
    return {"tag": tag, "sha256": digest, "review": str(destination)}


def extract_release(data, destination):
    with ZipFile(io.BytesIO(data)) as archive:
        infos = archive.infolist()
        if len(infos) > 100 or sum(i.file_size for i in infos) > LIMIT:
            raise ValueError("Unexpected release size")
        names = set()
        for info in infos:
            parts = info.filename.split("/")
            if any(not re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", p) or p.endswith(".")
                   or re.fullmatch(r"(?i:con|prn|aux|nul|com[0-9]|lpt[0-9])", p.split(".")[0])
                   for p in parts) or info.filename.lower() in names:
                raise ValueError("Invalid archive path")
            names.add(info.filename.lower())
        if "bootstrap/install.py" not in names:
            raise ValueError("No bootstrap entry point")
        destination.mkdir(parents=True, exist_ok=False)
        for info in infos:
            path = destination / info.filename
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as out:
                out.write(archive.read(info))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository")
    parser.add_argument("destination", type=Path)
    parser.add_argument("--sha256")
    args = parser.parse_args()
    try:
        print(json.dumps(fetch(args.repository, args.destination, args.sha256), indent=2))
    except (OSError, ValueError, KeyError, TypeError, BadZipFile) as exc:
        sys.exit(f"Download stopped: {exc}")
