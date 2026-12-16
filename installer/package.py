"""Build the Studio model and an allowlisted portable distribution."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bootstrap import install
from installer.setup import ROOT, VERSION, SKILL, files, sha


def build(out=ROOT / "dist"):
    out.mkdir(exist_ok=True)
    manifest = json.loads((ROOT / SKILL / "manifest.json").read_bytes())
    if manifest["version"] != VERSION:
        raise ValueError("Installer and skill versions differ")
    for name, expected in manifest["sha256"].items():
        if sha((ROOT / name).read_bytes()) != expected:
            raise ValueError(f"Review helper checksum: {name}")
    # Standalone releases must never contain a device's clipboard pairing key.
    model = out / install.MODEL
    model.write_bytes(install.model())
    archive = out / f"skill-roblox-devflow-{VERSION}.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as bundle:
        bundle.write(model, "dist/" + model.name)
        for name in [*files(), "README.md", "LICENSE", "SECURITY.md", "CHANGELOG.md", "CONTRIBUTING.md",
                      "SKILL.md", "INSTALL.md", "AGENTS.md",
                     "docs/configuration.md", "docs/validation.md", "examples/release.json",
                      "installer/package.py",
                     "tests/test_skill_roblox_devflow.py", "tests/project.luau", "tests/startup.luau", "tests/test_bootstrap.py"]:
            bundle.write(ROOT / name, name)
    with ZipFile(archive) as bundle:
        if bundle.testzip():
            raise ValueError("Invalid ZIP")
    checksum = f"{sha(archive.read_bytes())}  {archive.name}\n"
    Path(str(archive) + ".sha256").write_text(checksum, encoding="ascii")
    print(checksum.strip())


if __name__ == "__main__":
    build()
