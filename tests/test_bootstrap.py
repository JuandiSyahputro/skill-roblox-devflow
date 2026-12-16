import io
import http.client
import threading
import time
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from bootstrap import fetch, install, update
from automation import clipboard


class Bootstrap(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.plugins = self.home / "Studio Plugins"
        self.plugins.mkdir()
        self.folder = self.home / ".agents/skills/skill-roblox-devflow"

    def run_action(self, command, **kwargs):
        return install.manage(self.home, command, "opencode", self.plugins, **kwargs)

    def test_rebrand_requires_consent_and_preserves_unmanaged_files(self):
        folder = self.folder.with_name("roblox-devflow")
        plugin = self.plugins / "RobloxDevFlow.rbxmx"
        receipt = self.home / ".roblox-devflow/installation.json"
        receipt.parent.mkdir()
        files = {}
        for path in [plugin, *(folder / key for key in install.payload()
                               if not key.startswith("bootstrap/") and key not in ("studio-plugin/src/init.server.luau","installer/release_notes.py", "installer/promotion.py", "automation/clipboard.py"))]:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"previous")
            files[str(path)] = install.device.sha(b"previous")
        receipt.write_bytes(install.device.encode(dict(version="1.3.0", roots=[".agents"],
                                                      plugins=str(self.plugins), files=files)))
        personal = folder / "notes.txt"
        personal.write_text("retain")
        self.run_action("migrate-v1", dry_run=True)
        self.assertFalse(self.folder.exists())
        for command in ("install", "migrate-v1"):
            with self.assertRaises(ValueError):
                self.run_action(command)
        plugin.write_bytes(b"edited")
        with self.assertRaises(ValueError):
            self.run_action("migrate-v1", confirm=True)
        self.assertTrue(receipt.exists())
        plugin.write_bytes(b"previous")
        self.run_action("migrate-v1", confirm=True)
        self.run_action("verify")
        self.assertFalse(plugin.exists() or receipt.exists() or (folder / "SKILL.md").exists())
        self.assertEqual(personal.read_text(), "retain")
        backup = self.home / ".skill-roblox-devflow/backups" / files[str(plugin)]
        self.assertEqual(backup.read_bytes(), b"previous")

    def test_user_lifecycle(self):
        self.run_action("install", dry_run=True)
        self.assertFalse(self.folder.exists())
        self.assertFalse(list(self.plugins.iterdir()))
        self.run_action("install")
        self.assertEqual(self.run_action("install")["filesChangedOrPlanned"], 0)
        self.run_action("verify")
        missing = self.folder / "SKILL.md"
        missing.unlink()
        with self.assertRaises(ValueError):
            self.run_action("verify")
        self.assertEqual(self.run_action("repair")["filesChangedOrPlanned"], 1)
        extra = self.folder / "personal.txt"
        extra.write_text("keep me")
        # The installed skill can independently initialize a separate place.
        home = self.home / "data"
        args = [sys.executable, "-B", str(self.folder / "installer/setup.py"), "install",
                "--home", str(home), "--universe", "101", "--place", "202"]
        subprocess.run(args, check=True, capture_output=True)
        self.run_action("uninstall")
        self.assertTrue((home / "projects/101/places/202/AGENTS.md").exists())
        self.assertEqual(extra.read_text(), "keep me")
        self.assertFalse(missing.exists())
        self.assertFalse((self.plugins / install.MODEL).exists())

    def test_upgrade_preserves_edits_and_refuses_downgrade(self):
        self.run_action("install")
        receipt = self.home / ".skill-roblox-devflow/installation.json"
        state = json.loads(receipt.read_bytes())
        state["version"] = "1.0.0"
        receipt.write_bytes(install.device.encode(state))
        self.run_action("update")
        self.assertEqual(json.loads(receipt.read_bytes())["version"], install.device.VERSION)
        custom = self.folder / "references/workflow.md"
        custom.write_text("edited locally")
        for command in ("update", "uninstall", "repair"):
            with self.assertRaisesRegex(ValueError, "modified"):
                self.run_action(command)
        self.assertEqual(custom.read_text(), "edited locally")
        state["version"] = "999.0.0"
        receipt.write_bytes(install.device.encode(state))
        with self.assertRaisesRegex(ValueError, "downgrade"):
            self.run_action("update")

    def test_other_plugin_and_unmanaged_files_are_preserved(self):
        old = self.plugins / "SkillRobloxDevFlow.rbxm"
        old.write_bytes(b"manual")
        with self.assertRaisesRegex(ValueError, "Another plugin"):
            self.run_action("install")
        self.assertFalse(self.folder.exists())
        old.unlink()
        unknown = self.plugins / install.MODEL
        unknown.write_bytes(b"manual")
        with self.assertRaisesRegex(ValueError, "Unmanaged"):
            self.run_action("install")
        self.assertFalse(self.folder.exists())

    def test_rollback(self):
        original = install.device.write
        def fail_plugin(path, new, old):
            if path.name == install.MODEL:
                raise PermissionError("test failure")
            original(path, new, old)
        with patch.object(install.device, "write", fail_plugin), self.assertRaises(PermissionError):
            self.run_action("install")
        self.assertFalse((self.folder / "SKILL.md").exists())
        self.assertFalse((self.home / ".skill-roblox-devflow/installation.json").exists())

    def test_detection_and_adapters(self):
        self.assertEqual(install.detect({"CLAUDECODE":"1"}), "claude")
        self.assertEqual(install.detect({}), "generic")
        self.assertEqual(install.plugin_dir(self.home, "Windows", {"LOCALAPPDATA":str(self.home)}),
                         self.home / "Roblox/Plugins")
        with patch.object(install, "plugin_dir", return_value=None):
            status = install.manage(self.home, "install", "claude")
        self.assertTrue(status["notices"])
        self.assertTrue((self.home / ".claude/skills/skill-roblox-devflow/SKILL.md").is_file())
        self.run_action("install")
        self.assertTrue((self.folder / "SKILL.md").is_file())
        self.run_action("verify")

    def test_plugin_source_round_trip(self):
        root = ET.fromstring(install.model())
        for path, kind, file in (("Item", "Script", "init.server.luau"),
                                 ("Item/Item", "ModuleScript", "Project.luau")):
            node = root.find(path)
            self.assertEqual(node.get("class"), kind)
            self.assertEqual(node.find("Properties/string[@name='Source']").text,
                             (install.ROOT / "studio-plugin/src" / file).read_text(encoding="utf-8"))

    def test_standalone_package(self):
        from installer import package
        out = self.home / "dist"
        package.build(out)
        model = (out / "SkillRobloxDevFlow.rbxmx").read_bytes()
        self.assertEqual(model, install.model())
        self.assertIn(b'local clipboardKey = ""', model)
        archive = out / f"skill-roblox-devflow-{install.device.VERSION}.zip"
        with ZipFile(archive) as bundle:
            self.assertEqual(bundle.read("dist/SkillRobloxDevFlow.rbxmx"), model)
            self.assertNotIn("default.project.json", bundle.namelist())
            self.assertNotIn("dist/SkillRobloxDevFlow.rbxm", bundle.namelist())
        self.assertEqual(Path(str(archive) + ".sha256").read_text().split()[0],
                         install.device.sha(archive.read_bytes()))

    def test_clipboard_pairing(self):
        self.run_action("install")
        receipt = self.home / ".skill-roblox-devflow/installation.json"
        key = json.loads(receipt.read_bytes())["clipboardKey"]
        self.assertEqual(len(key), 64)
        self.assertIn(key.encode(), (self.plugins / install.MODEL).read_bytes())
        self.assertNotIn(key.encode(), install.model())
        self.assertNotIn(key.encode(), (self.folder / "automation/clipboard.py").read_bytes())
        self.run_action("update")
        self.assertEqual(key, json.loads(receipt.read_bytes())["clipboardKey"])

    def test_smart_update_preflight_and_apply(self):
        self.run_action("install")
        receipt = self.home / ".skill-roblox-devflow/installation.json"
        old = json.loads(receipt.read_bytes())
        old["version"] = "2.4.0"
        receipt.write_bytes(install.device.encode(old))
        base = self.home / "data"
        root = base / "projects/101/places/202"
        install.device.install(root)
        snapshot = root / ".skill-roblox-devflow/snapshot.json"
        snapshot.write_bytes(b"preserve")
        skill = root / ".agents/skills/skill-roblox-devflow/SKILL.md"
        original = skill.read_bytes()
        skill.write_bytes(b"edited")
        args = self.home, install.ROOT, install.device.VERSION, base
        with self.assertRaisesRegex(ValueError,"overwrite"):
            update.apply_release(*args)
        self.assertEqual(update.installed(self.home), "2.4.0")
        self.assertEqual(skill.read_bytes(), b"edited")
        skill.unlink()
        self.assertEqual(update.apply_release(*args), 1)
        self.assertEqual(skill.read_bytes(), original)
        self.assertEqual(snapshot.read_bytes(), b"preserve")
        self.run_action("verify")
        with self.assertRaisesRegex(ValueError,"changed"):
            update.apply_release(*args)

    def test_update_pins_release_before_download(self):
        self.run_action("install")
        with patch.object(fetch, "latest", return_value=("owner/repo","v3.0.1","file","sha256:"+"a"*64)), \
                patch.object(fetch, "download") as download:
            with self.assertRaisesRegex(ValueError,"changed"):
                update.update(self.home, "3.0.0", "a"*64, None)
            download.assert_not_called()

    def test_clipboard_loopback(self):
        text = "Load skill-roblox-devflow. Verify ALPHA → BETA."
        with clipboard.HTTPServer(("127.0.0.1",0), clipboard.PromptHandler) as server, \
                patch.object(clipboard, "copy_prompt") as copy:
            server.pairing = "a"*32 + "b"*32
            def post(content=text, path="/v1/copy", **headers):
                thread = threading.Thread(target=server.handle_request, daemon=True)
                thread.start()
                client = http.client.HTTPConnection(*server.server_address,timeout=3)
                try:
                    client.request("POST",path,content.encode(),{
                        "X-DevFlow-Key":"a"*32, "X-DevFlow-Time":str(int(time.time())), **headers})
                    result = client.getresponse()
                    return result.status, result.read()
                finally:
                    client.close()
                    thread.join(3)
            self.assertEqual(post(**{"X-DevFlow-Key":"invalid"})[0],403)
            self.assertEqual(post(Origin="https://example.com")[0],403)
            self.assertEqual(post(**{"X-DevFlow-Time":"0"})[0],400)
            self.assertEqual(post("unrelated")[0],400)
            self.assertEqual(post(text+"\nmore")[0],400)
            self.assertEqual(post(text+"a"*2048)[0],400)
            copy.assert_not_called()
            self.assertEqual(post(),(200,b"copied:"+b"b"*32))
            copy.assert_called_once_with(text)
            copy.side_effect = OSError("Clipboard busy")
            self.assertEqual(post()[0],503)
            with patch.object(clipboard.update, "update", return_value=0) as apply:
                request = "2.10.0 " + "c"*64 + " global"
                self.assertEqual(post(request,"/v1/update",Origin="https://example.com")[0],403)
                self.assertEqual(post(request,"/v1/update",**{"X-DevFlow-Key":"invalid"})[0],403)
                self.assertEqual(post(request+" extra","/v1/update")[0],400)
                apply.assert_not_called()
                self.assertEqual(post(request,"/v1/update"),(200,b"updated:2.10.0:0:"+b"b"*32))
                apply.assert_called_once_with(Path.home(),"2.10.0","c"*64,None)

    def test_release_fetch_is_data_only(self):
        repo = "https://github.com/example/skill-roblox-devflow"
        for bad, pin in ((False, None), (False, "0"*64), (True, None)):
            archive = io.BytesIO()
            with ZipFile(archive, "w") as bundle:
                bundle.writestr("bootstrap/install.py", "raise Exception('not for execution')")
                if bad:
                    bundle.writestr("../outside", "bad")
            body = archive.getvalue()
            data = {"tag_name":"v2.0.0", "assets":[{
                "name":"skill-roblox-devflow-2.0.0.zip", "digest":"sha256:" + install.device.sha(body)}]}
            target = self.home / ("bad" if bad or pin else "valid")
            with patch.object(fetch, "download", side_effect=[json.dumps(data), body]):
                if bad or pin:
                    with self.assertRaises(ValueError):
                        fetch.fetch(repo, target, pin)
                    self.assertFalse(target.exists())
                else:
                    fetch.fetch(repo, target)
                    self.assertTrue((target / "bootstrap/install.py").exists())
