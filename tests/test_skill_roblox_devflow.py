import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from installer import setup as tool


class SkillRobloxDevFlow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "Workspace with spaces"

    def test_install_repair_and_local_changes(self):
        self.assertGreater(tool.install(self.root), 0)
        self.assertEqual(tool.install(self.root), 0)
        skill = self.root / ".agents/skills/skill-roblox-devflow"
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
        self.assertEqual(json.loads((self.root / ".skill-roblox-devflow/history" / (key+".json")).read_bytes()), snap)

    def test_local_resume_and_confirmed_move(self):
        source = tool.local_workspace(self.root)
        other = tool.local_workspace(self.root)
        self.assertNotEqual(source, other)
        self.assertEqual(tool.local_workspace(self.root, source.name), source)
        (source / "HANDOVER.md").write_text("keep local")
        dest = self.root / "projects/101/places/202"
        preview = tool.migrate(self.root, source.name, 101, 202, None)
        token = preview.split()[-1]
        self.assertFalse(dest.exists())
        for uid, pid, approval in [(101, 203, token), (0, 0, token), (101, 202, "yes")]:
            with self.assertRaises(ValueError):
                tool.migrate(self.root, source.name, uid, pid, approval)
        self.assertTrue(source.exists())
        tool.migrate(self.root, source.name, 101, 202, token)
        self.assertFalse(source.exists())
        self.assertEqual((dest / "HANDOVER.md").read_text(), "keep local")
        self.assertEqual(tool.install(dest, True), 0)
        with self.assertRaises(ValueError):
            tool.migrate(self.root, other.name, 101, 202, f"{other.name}:101:202")
        self.assertTrue(other.exists())

    def test_local_identity_checks(self):
        source = tool.local_workspace(self.root)
        for bad in ("../local", "", "0"*32):
            with self.assertRaises(ValueError):
                tool.local_workspace(self.root, bad)
        (source / ".skill-roblox-devflow/local.json").write_text("{}")
        with self.assertRaises(ValueError):
            tool.migrate(self.root, source.name, 101, 202, None)

    def test_v1_workspace_upgrade(self):
        source, target = self.root / "original", self.root / "new"
        paths = [".agents/skills/roblox-devflow/SKILL.md", ".cursor/rules/devflow.mdc",
                 ".devflow/device.json", "AGENTS.md"]
        for name in paths:
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"v1")
        index = source / ".devflow/managed.json"
        index.write_bytes(tool.encode({name: tool.sha(b"v1") for name in paths}))
        (source / ".devflow/context.json").write_bytes(b"snapshot")
        token = tool.upgrade_workspace(source, target).split()[-1]
        self.assertFalse(target.exists())
        with self.assertRaises(ValueError):
            tool.upgrade_workspace(source, target, "wrong")
        (source / "AGENTS.md").write_bytes(b"custom")
        with self.assertRaises(ValueError):
            tool.upgrade_workspace(source, target, token)
        (source / "AGENTS.md").write_bytes(b"v1")
        tool.upgrade_workspace(source, target, token)
        self.assertEqual((target / ".skill-roblox-devflow/context.json").read_bytes(), b"snapshot")
        self.assertTrue(index.exists())
        self.assertEqual(tool.install(target, True), 0)
        with self.assertRaises(ValueError):
            tool.upgrade_workspace(source, target, token)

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

    @unittest.skipUnless(shutil.which("luau"), "install Luau CLI for startup test")
    def test_edit_startup_without_loaded_event(self):
        plugin = (tool.ROOT / "studio-plugin/src/init.server.luau").read_text(encoding="utf-8")
        fixture = (tool.ROOT / "tests/startup.luau").read_text(encoding="utf-8")
        script = self.root.parent / "startup.luau"
        script.write_text(fixture.replace("-- INSERT_PLUGIN", plugin), encoding="utf-8")
        subprocess.run(["luau", str(script)], check=True, timeout=10)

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
