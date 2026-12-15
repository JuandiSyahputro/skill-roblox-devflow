import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from installer import setup as tool


class DevFlow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "Workspace with spaces"

    def test_install_repair_and_local_changes(self):
        self.assertGreater(tool.install(self.root), 0)
        self.assertEqual(tool.install(self.root), 0)
        skill = self.root / ".agents/skills/roblox-devflow"
        for name, checksum in json.loads((skill / "manifest.json").read_bytes())["sha256"].items():
            self.assertEqual(tool.sha((skill / name).read_bytes()), checksum)
        (skill / "SKILL.md").unlink()
        self.assertEqual(tool.install(self.root), 1)
        instructions = self.root / "AGENTS.md"
        instructions.write_text("human changes")
        with self.assertRaises(ValueError):
            tool.install(self.root)
        self.assertEqual(instructions.read_text(), "human changes")

    def test_no_cross_place_sync_or_regression(self):
        snap = dict(universe=101, place=202, schema=1, environment="SINGLE", version="1.0.0", memory={})
        key = tool.sync(self.root,101,202,snap,"empty")
        for change in ({"place":203}, {"version":"0.9.9"}, {"environment":"BETA"}, {"schema":2}):
            with self.assertRaises(ValueError):
                tool.sync(self.root,101,202,{**snap, **change},key)
        with self.assertRaises(ValueError):
            tool.sync(self.root,101,202,snap,"empty")
        tool.sync(self.root,101,202,{**snap,"version":"1.0.1"},key)
        self.assertEqual(json.loads((self.root / ".devflow/history" / (key+".json")).read_bytes()), snap)

    def test_input_validation(self):
        for uid in (0, -1, 2**53, True, "1"):
            with self.assertRaises(ValueError):
                tool.studio_command(uid,202)
        request = json.loads((tool.ROOT / "examples/release.json").read_bytes())
        with self.assertRaises(ValueError):
            tool.studio_command(101,202,request)
        request.update(verified=True, summary='test "]]\nerror("bad") --')
        code = tool.studio_command(101,202,request)
        literal = code.split("local request = http:JSONDecode(")[1].splitlines()[0][:-1]
        self.assertEqual(json.loads(json.loads(literal)), request)

    @unittest.skipUnless(shutil.which("luau"), "install Luau CLI for project tests")
    def test_tree_and_release_lifecycle(self):
        module = (tool.ROOT / "studio-plugin/src/Project.luau").read_text(encoding="utf-8")
        mock = (tool.ROOT / "tests/project.luau").read_text(encoding="utf-8")
        script = self.root.parent / "test.luau"
        script.write_text(mock.replace("-- INSERT_PROJECT",module),encoding="utf-8")
        subprocess.run(["luau",str(script)],check=True)

    @unittest.skipUnless(shutil.which("luau-compile"), "install Luau CLI for compile checks")
    def test_compile_plugin_and_commands(self):
        request = json.loads((tool.ROOT / "examples/release.json").read_bytes())
        request.update(verified=True,details='Bukti: "berhasil" \\n 🏁')
        paths = list((tool.ROOT / "studio-plugin/src").glob("*.luau"))
        for name, data in (("record",request),("snapshot",None)):
            path = self.root.parent / (name+".luau")
            path.write_text(tool.studio_command(101,202,data),encoding="utf-8")
            paths.append(path)
        subprocess.run(["luau-compile","--null",*paths],check=True)
