"""Check the official stable release and update managed DevFlow tools."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import re
import sys
import tempfile
from zipfile import BadZipFile

if __package__:
    from . import fetch, install
else:
    import fetch
    import install

device = install.device
REPO = "https://github.com/JuandiSyahputro/skill-roblox-devflow"


def installed(home):
    receipt = device.read(home / ".skill-roblox-devflow/installation.json")
    if not receipt:
        raise ValueError("Use the managed installer first. For v1, follow INSTALL.md migration.")
    return json.loads(receipt)["version"]


def workspaces(base):
    device.check_path(base)
    for pattern in ("projects/*/places/*", "local/*"):
        for root in sorted(base.glob(pattern)):
            if pattern.startswith("projects"):
                if not all(re.fullmatch("[1-9][0-9]*", p.name) for p in (root, root.parent.parent)):
                    continue
            elif not re.fullmatch("[0-9a-f]{32}", root.name):
                continue
            if device.read(root / ".skill-roblox-devflow/managed.json") is not None:
                yield root


def apply_release(home, source, version, base):
    # Interpret the ZIP with the local installer. Never import downloaded code.
    if f'VERSION = "{version}"' not in (source / "installer/setup.py").read_text(encoding="utf-8").splitlines():
        raise ValueError("Incompatible installer. Review the release manually.")
    state = home / ".skill-roblox-devflow"
    with ExitStack() as locks:
        def acquire(path):
            device.check_path(path).open("x").close()
            locks.callback(path.unlink)

        acquire(state / "install.lock")
        if device.semver(version) <= device.semver(installed(home)):
            raise ValueError("Installation changed. Check again.")
        plan = []
        install.manage(home, "update", "generic", source=source, version=version, plan=plan)
        roots = list(workspaces(base)) if base else []
        for root in roots:
            acquire(root / ".skill-roblox-devflow.lock")
            device.install(root, plan=plan, source=source, version=version)
        # One backup and readback transaction for both global and workspace files.
        install.apply(plan, state)
        return len(roots)


def validate_request(home, version, digest):
    if device.semver(version) <= device.semver(installed(home)):
        raise ValueError("This version is already installed or newer.")
    if not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("Missing GitHub SHA-256. Review the release manually.")


def download_only(home, version, digest):
    validate_request(home, version, digest)
    _, name, _, data = fetch.verified_zip(REPO, digest, "v" + version)
    target = device.check_path(home / "Downloads" / name)
    target.parent.mkdir(exist_ok=True)
    if not target.exists():
        with target.open("xb") as out:
            out.write(data)
    if not target.is_file() or target.stat().st_size != len(data) or device.read(target) != data:
        raise ValueError("Check the existing file in Downloads. No files were replaced.")


def update(home, version, digest, base, *, downloaded=False):
    validate_request(home, version, digest)
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "release"
        if downloaded:
            # The plugin supplies neither a path nor an extraction destination.
            _, tag, name, checksum = fetch.latest(REPO)
            if tag != "v" + version or checksum != "sha256:" + digest:
                raise ValueError("Release changed. Check again before updating.")
            path = device.check_path(home / "Downloads" / name)
            if not path.is_file():
                raise ValueError("Missing downloaded release.")
            with path.open("rb") as archive:
                data = archive.read(fetch.LIMIT + 1)
            if len(data) > fetch.LIMIT or device.sha(data) != digest:
                raise ValueError("Downloaded release checksum mismatch.")
            fetch.extract_release(data, source)
        else:
            fetch.fetch(REPO, source, digest, "v" + version)
        return apply_release(home, source, version, base)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Only compare versions")
    parser.add_argument("--global-only", action="store_true", help="Leave workspaces alone")
    args = parser.parse_args()
    home = Path.home()
    current = installed(home)
    _, tag, _, checksum = fetch.latest(REPO)
    print(f"Installed: v{current} | Latest stable: {tag}\n{REPO}/releases/tag/{tag}")
    if device.semver(current) >= device.semver(tag[1:]):
        print("No newer stable release.")
        return
    if args.check:
        return
    base = None if args.global_only else device.default_home()
    print("Update the managed skill, helpers and installed plugin. Backups are automatic.")
    if base:
        print(f"Include managed workspaces under {base}")
    if input(f"Download and install {tag}? [y/N] ").strip().lower() not in ("y", "yes"):
        return
    count = update(home, tag[1:], checksum.removeprefix("sha256:"), base)
    print(f"Verified {tag} and {count} workspace(s). Restart Studio, your agent and companion.")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, OSError, ValueError, KeyError, TypeError, BadZipFile) as exc:
        sys.exit(f"Update stopped: {exc}")
