import io
import http.client
import threading
import time
import json
import os
import socket
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from bootstrap import fetch, install, update
from automation import clipboard


def single_session(listener):
    # Use real spawn/socket transfer, but only an ephemeral port and synthetic pairing.
    clipboard.ON_DEMAND = listener.getsockname()
    enabled = iter([True, False])
    clipboard.serve_activated(listener,"a"*32+"b"*32,lambda: next(enabled))


class Bootstrap(unittest.TestCase):
    def test_appearance_is_optional(self):
        with patch.object(sys, "platform", "darwin"), patch.object(subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, b"Dark\n", b"")
            self.assertEqual(install.system_appearance(), "dark")
            run.return_value = subprocess.CompletedProcess([], 1, b"", b"domain/default pair does not exist")
            self.assertEqual(install.system_appearance(), "light")
            run.side_effect = subprocess.TimeoutExpired("defaults", 1)
            self.assertIsNone(install.system_appearance())
        registry = MagicMock()
        with patch.object(sys, "platform", "win32"), patch.dict(sys.modules, winreg=registry):
            for value, expected in [(1, "light"), (0, "dark"), (2, None)]:
                registry.QueryValueEx.return_value = value, registry.REG_DWORD
                self.assertEqual(install.system_appearance(), expected)
            registry.QueryValueEx.return_value = 1, registry.REG_SZ
            self.assertIsNone(install.system_appearance())
            registry.QueryValueEx.side_effect = FileNotFoundError()
            self.assertIsNone(install.system_appearance())
            registry.OpenKey.side_effect = PermissionError()
            self.assertIsNone(install.system_appearance())

    def test_windows_upgrade_from_receipt_without_appearance(self):
        profile = self.home / "Player & Team (QA)" / "AppData" / "Local"
        plugins = profile / "Roblox" / "Plugins"
        plugins.mkdir(parents=True)
        receipt = self.home / ".skill-roblox-devflow/installation.json"
        with patch.object(install.platform, "system", return_value="Windows"), \
                patch.dict(os.environ, LOCALAPPDATA=str(profile)), \
                patch.object(install, "system_appearance", return_value=None):
            install.manage(self.home, "install", "opencode")
        state = json.loads(receipt.read_bytes())
        state.pop("initialAppearance", None)
        receipt.write_bytes(install.device.encode(state))
        plugin = plugins / install.MODEL
        self.assertEqual(plugin.read_bytes(), install.model(state["clipboardKey"]))
        with patch.object(install, "system_appearance", return_value="light"):
            self.assertEqual(install.manage(self.home, "verify", "opencode")["filesChangedOrPlanned"], 0)
            install.manage(self.home, "update", "opencode")
        self.assertEqual(plugin.read_bytes(), install.model(state["clipboardKey"], appearance="light"))
        self.assertEqual(install.manage(self.home, "verify", "opencode")["filesChangedOrPlanned"], 0)

    def test_initial_appearance_does_not_change_verified_plugin_bytes(self):
        with patch.object(install, "system_appearance", return_value="dark"):
            self.run_action("install")
        self.assertIn(b'local initialAppearance = "dark"', (self.plugins / install.MODEL).read_bytes())
        with patch.object(install, "system_appearance", return_value="light"):
            self.assertEqual(self.run_action("verify")["filesChangedOrPlanned"], 0)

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
                               if not key.startswith("bootstrap/") and key not in ("studio-plugin/src/init.server.luau","installer/release_notes.py", "installer/promotion.py", "automation/clipboard.py", "references/update-and-validate.md"))]:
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

    def test_companion_instructions_use_installing_interpreter(self):
        self.assertNotIn("companion", self.run_action("install", dry_run=True))
        with patch.object(sys, "executable", r"C:\Program Files\Python\python.exe"):
            for command in ("install", "verify"):
                info = self.run_action(command)["companion"]
                self.assertEqual(info["connection"], "not checked")
                self.assertEqual(info["manualStart"], [
                    sys.executable, str(self.folder / "automation/clipboard.py"), "--places-session"])
                self.assertEqual(info["workingDirectory"], str(self.folder))
        self.assertNotIn("companion", self.run_action("uninstall"))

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
        guide = Path("references/update-and-validate.md")
        self.assertEqual((skill.parent / guide).read_bytes(), (self.folder / guide).read_bytes())
        self.assertEqual(snapshot.read_bytes(), b"preserve")
        self.run_action("verify")
        with self.assertRaisesRegex(ValueError,"changed"):
            update.apply_release(*args)

    def test_workspace_from_older_updater_without_guide(self):
        self.run_action("install")
        guide = Path("references/update-and-validate.md")
        (self.folder / guide).unlink()
        root = self.home / "workspace"
        install.device.install(root, source=self.folder)
        self.assertEqual(install.device.install(root, verify=True, source=self.folder), 0)
        install.device.install(root, source=install.ROOT)
        self.assertTrue((root / ".agents/skills/skill-roblox-devflow" / guide).is_file())

    def test_update_pins_release_before_download(self):
        self.run_action("install")
        with patch.object(fetch, "latest", return_value=("owner/repo","v3.0.1","file","sha256:"+"a"*64)), \
                patch.object(fetch, "download") as download:
            with self.assertRaisesRegex(ValueError,"changed"):
                update.update(self.home, "3.0.0", "a"*64, None)
            download.assert_not_called()

    def test_download_only_verifies_release_and_preserves_existing_files(self):
        self.run_action("install")
        data = b"synthetic release"
        digest = install.device.sha(data)
        name = "skill-roblox-devflow-99.0.0.zip"
        path = self.home / "Downloads" / name
        meta = json.dumps(dict(tag_name="v99.0.0", assets=[dict(name=name,digest="sha256:"+digest)])).encode()
        with patch.object(fetch, "download", side_effect=[meta,b"wrong",meta,data,meta,data,meta,data]), \
                patch.object(update, "apply_release") as apply:
            with self.assertRaisesRegex(ValueError,"checksum"):
                update.download_only(self.home,"99.0.0",digest)
            self.assertFalse(path.exists())
            for _ in range(2):
                update.download_only(self.home,"99.0.0",digest)
                self.assertEqual(path.read_bytes(),data)
            path.write_bytes(b"personal")
            with self.assertRaisesRegex(ValueError,"existing file"):
                update.download_only(self.home,"99.0.0",digest)
            self.assertEqual(path.read_bytes(),b"personal")
            apply.assert_not_called()

    def test_install_downloaded_zip_and_rollback(self):
        from installer import package
        self.run_action("install")
        receipt = self.home / ".skill-roblox-devflow/installation.json"
        state = json.loads(receipt.read_bytes())
        state["version"] = "2.4.0"
        model = self.plugins / install.MODEL
        model.write_bytes(b"previous plugin")
        state["files"][str(model)] = install.device.sha(model.read_bytes())
        receipt.write_bytes(install.device.encode(state))
        version = install.device.VERSION
        name = f"skill-roblox-devflow-{version}.zip"
        package.build(self.home / "Downloads")
        path = self.home / "Downloads" / name
        original = path.read_bytes()
        digest = install.device.sha(original)
        args = self.home,version,digest,None
        write = install.device.write
        def fail_receipt(target,new,old):
            if target == receipt:
                raise PermissionError("locked receipt")
            write(target,new,old)
        with patch.object(fetch,"latest",return_value=("owner/repo","v"+version,name,"sha256:"+digest)), \
                patch.object(fetch,"download",side_effect=AssertionError("ZIP downloaded twice")):
            path.write_bytes(original+b"tampered")
            with self.assertRaisesRegex(ValueError,"checksum mismatch"):
                update.update(*args,downloaded=True)
            path.write_bytes(original)
            with patch.object(install.device,"write",fail_receipt), self.assertRaises(PermissionError):
                update.update(*args,downloaded=True)
            self.assertEqual(model.read_bytes(),b"previous plugin")
            self.assertEqual(json.loads(receipt.read_bytes()),state)
            self.assertEqual(update.update(*args,downloaded=True),0)
            self.assertIn(state["clipboardKey"].encode(),model.read_bytes())
            self.assertEqual(update.installed(self.home),version)
            self.run_action("verify")

    @unittest.skipUnless(sys.platform=="win32","requires Windows cmd.exe and batch pipes")
    def test_windows_mcp_batch_profile_and_reused_connection(self):
        profile = self.home / "Player & Team (QA)"
        folder = profile / "Roblox"
        folder.mkdir(parents=True)
        (folder/"mcp.bat").write_bytes(b'@echo off\r\n"%TEST_PYTHON%" -u fake.py\r\n')
        (folder/"fake.py").write_text('''import json, sys
for line in sys.stdin:
    message = json.loads(line)
    if "id" not in message:
        continue
    result = {"content":[{"text":json.dumps({"sequence":message["id"]})}]}
    print(json.dumps({"jsonrpc":"2.0","id":message["id"],"result":result}))
''', encoding="utf-8")
        with patch.dict(os.environ,LOCALAPPDATA=str(profile),TEST_PYTHON=sys.executable):
            with clipboard.studio_connection() as call:
                self.assertEqual(call("list_roblox_studios"),{"sequence":2})
                self.assertEqual(call("list_roblox_studios"),{"sequence":3})

    @unittest.skipUnless(sys.platform=="win32","requires Windows file sharing semantics")
    def test_windows_locked_plugin_rolls_back_prior_write(self):
        self.run_action("install")
        plugin = self.plugins / install.MODEL
        skill = self.folder / "SKILL.md"
        plan = [(path,path.read_bytes(),b"replacement") for path in (skill,plugin)]
        with plugin.open("rb"), self.assertRaises(PermissionError):
            install.apply(plan,self.home / ".skill-roblox-devflow")
        for path,old,_ in plan:
            self.assertEqual(path.read_bytes(),old)
        self.run_action("verify")

    def test_windows_save_experience_command(self):
        title = "Team & Harbor (QA).rbxl"
        with patch.object(sys,"platform","win32"), patch.dict(os.environ,SystemRoot="C:/Windows"), \
                patch.object(clipboard.subprocess,"run") as run:
            run.return_value = subprocess.CompletedProcess([],0,b"DIALOG REQUESTED\r\n")
            clipboard.request_save_menu(title)
            command = run.call_args.args[0]
            self.assertEqual(Path(command[0]).name,"powershell.exe")
            self.assertEqual(command[-4:],["-Mode","experience","-WindowTitle",title])
            self.assertFalse(run.call_args.kwargs.get("shell"))
            run.return_value = subprocess.CompletedProcess([],1,b"")
            with self.assertRaisesRegex(ValueError,"Inspect Studio"):
                clipboard.request_save_menu(title)
            self.assertEqual(run.call_count,2)

    def test_clipboard_adapters_keep_prompt_out_of_command(self):
        text = "Muat skill-roblox-devflow. Tinjau ‘A’ — $contoh"
        with patch.object(clipboard.subprocess,"run") as run:
            with patch.object(sys,"platform","darwin"):
                clipboard.copy_prompt(text)
            self.assertEqual(run.call_args.args[0], ["/usr/bin/pbcopy"])
            self.assertEqual(run.call_args.kwargs["input"],text.encode())
            with patch.object(sys,"platform","win32"), patch.dict(os.environ,SystemRoot="Windows"):
                clipboard.copy_prompt(text)
            self.assertNotIn(text," ".join(run.call_args.args[0]))
            self.assertEqual(clipboard.base64.b64decode(run.call_args.kwargs["input"]),text.encode())
            self.assertTrue(run.call_args.kwargs["check"])

    def test_session_exits_after_last_renewal(self):
        with clipboard.HTTPServer(("127.0.0.1",0),clipboard.UpdateHandler) as server:
            def renew():
                server.expires = time.monotonic()+60
            with patch.object(clipboard.time,"monotonic",side_effect=[0,1,10,65,66,126]), \
                    patch.object(server,"handle_request",side_effect=renew) as request:
                clipboard.serve_session(server)
                self.assertEqual(request.call_count,2)

    def test_on_demand_workers_reuse_the_same_listener(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1",0))
            listener.listen()
            calls = iter([True,True,False])
            errors = []
            def serve():
                try:
                    clipboard.watch_requests(listener,lambda: next(calls),single_session)
                except Exception as exc:
                    errors.append(exc)
            launcher = threading.Thread(target=serve,daemon=True)
            launcher.start()
            for body in ("prepare","12 connect -"):
                client = http.client.HTTPConnection(*listener.getsockname(),timeout=15)
                try:
                    client.request("POST","/v1/copy" if body=="prepare" else "/v1/places",body,
                                   {"X-DevFlow-Key":"a"*32,"X-DevFlow-Time":str(int(time.time()))})
                    response=client.getresponse()
                    self.assertEqual(response.status,200)
                    data=json.loads(response.read())
                    self.assertEqual(data["proof"],"b"*32)
                    if body=="prepare":
                        self.assertEqual(len(data["ticket"]),32)
                    else:
                        self.assertTrue(data["places"] and data["session"])
                finally:
                    client.close()
            launcher.join(10)
            self.assertFalse(launcher.is_alive())
            self.assertEqual(errors,[])

    def test_windows_opt_in_rollback_and_removal(self):
        registry = MagicMock()
        values = {}
        def query(_,name):
            if name not in values:
                raise FileNotFoundError
            return values[name],registry.REG_SZ
        registry.QueryValueEx.side_effect=query
        registry.SetValueEx.side_effect=lambda _,name,reserved,kind,data: values.update({name:data})
        registry.DeleteValue.side_effect=lambda _,name: values.pop(name)
        executable=self.home/"Python Runtime"/"python.exe"
        executable.parent.mkdir()
        executable.with_name("pythonw.exe").touch()
        label=install.WINDOWS_LAUNCHER
        with patch.dict(sys.modules,winreg=registry),patch.object(sys,"executable",str(executable)), \
                patch.object(clipboard,"windows_marker"),patch.object(clipboard,"windows_ready") as ready, \
                patch.object(clipboard,"windows_listener"),patch.object(clipboard.subprocess,"Popen") as start:
            start.side_effect=OSError("launch failed")
            with self.assertRaises(OSError):
                clipboard.configure_windows(True)
            self.assertFalse(values)
            start.side_effect=None
            start.return_value.poll.return_value=1
            with self.assertRaisesRegex(ValueError,"exited during startup"):
                clipboard.configure_windows(True)
            self.assertFalse(values)
            start.return_value.poll.return_value=None
            ready.return_value=False
            with patch.object(time,"monotonic",side_effect=[0,6]):
                with self.assertRaisesRegex(ValueError,"timed out"):
                    clipboard.configure_windows(True)
            start.return_value.terminate.assert_called_once()
            self.assertFalse(values)
            # The first process is alive but slow to bind. A second enable must reuse it.
            ready.side_effect=[False,False,True,True]
            with patch.object(time,"sleep") as pause:
                clipboard.configure_windows(True)
                self.assertEqual(pause.call_count,2)
                clipboard.configure_windows(True)
            self.assertEqual(start.call_count,4)
            self.assertIn("pythonw.exe\"",values[label])
            self.assertTrue(values[label].endswith('clipboard.py" --windows-launcher'))
            self.assertTrue(clipboard.windows_enabled())
            ready.side_effect=None
            busy=OSError("port busy")
            busy.winerror=10048
            with patch.object(clipboard,"windows_listener",side_effect=busy):
                with self.assertRaisesRegex(ValueError,"Cannot verify"):
                    clipboard.configure_windows(True)
            self.assertEqual(start.call_count,4)
            self.assertTrue(clipboard.windows_enabled())
            clipboard.configure_windows(False)
            self.assertFalse(values)
            values[label]="unrelated"
            for enable in (False,True):
                with self.assertRaisesRegex(ValueError,"differs"):
                    clipboard.configure_windows(enable)
            self.assertEqual(values[label],"unrelated")

    @unittest.skipUnless(sys.platform=="win32","requires native Windows launcher markers")
    def test_windows_launcher_ready_after_delayed_bind(self):
        # No real Startup entry or production port. Exercise cross-process handle lifetime.
        command=str(self.home/"Synthetic Launcher")
        name=clipboard.windows_ready_name(command)
        self.assertFalse(clipboard.windows_ready(command))
        code = """
from automation import clipboard
import sys, time
clipboard.ON_DEMAND = ('127.0.0.1', 0)
time.sleep(1.2)
with clipboard.windows_listener(), clipboard.windows_marker(sys.argv[1]):
    sys.stdin.read()
"""
        with subprocess.Popen([sys.executable,"-B","-c",code,name], stdin=subprocess.PIPE) as child:
            try:
                clipboard.wait_for_launcher(child,command,timeout=10)
                self.assertTrue(clipboard.windows_ready(command))
                self.assertFalse(clipboard.windows_ready(command+" other"))
                with self.assertRaisesRegex(ValueError,"already in progress"):
                    with clipboard.windows_marker(name):
                        self.fail("Duplicate marker acquired")
            finally:
                child.communicate(timeout=5)
        self.assertEqual(child.returncode,0)
        self.assertFalse(clipboard.windows_ready(command))

    @unittest.skipUnless(sys.platform=="win32","requires Windows exclusive socket binding")
    def test_windows_exclusive_listener(self):
        with patch.object(clipboard,"ON_DEMAND",("127.0.0.1",0)),clipboard.windows_listener() as first:
            with patch.object(clipboard,"ON_DEMAND",first.getsockname()),self.assertRaises(OSError):
                clipboard.windows_listener()

    def test_picker_reconnecting_window(self):
        pending = {"studios": [{"id": "local"}]}
        ready = {"studios": [{"id": "local", "mode": "Edit"}]}
        with patch.object(clipboard, "studio_call", side_effect=[pending, ready]) as call:
            self.assertEqual(clipboard.studios()["local"]["mode"], "Edit")
            self.assertEqual([args[0] for args, _ in call.call_args_list],
                             ["list_roblox_studios"] * 2)
        with patch.object(clipboard, "studio_call", return_value=pending):
            with self.assertRaisesRegex(ValueError, "reconnecting"):
                clipboard.studios()

    def test_picker_choices_and_replay(self):
        picker = clipboard.PlacePicker()
        def catalog(name, **args):
            if name=="list_roblox_studios":
                return {"studios":[dict(id="catalog",mode="Unavailable")]}
            self.assertEqual(args["studio_id"],"catalog")
            if args["source"]=="groups":
                rows=[dict(name="Team",group_id=17)]
            elif args["source"]=="group":
                self.assertEqual(args["group_id"],17)
                rows=[dict(name="Arena",universe_id=18)]
            else:
                self.assertEqual(args["universe_id"],18)
                rows=[dict(name="Lobby",universe_id=18,place_id=19)]
            return dict(results=rows,has_more=False)
        with patch.object(clipboard,"studio_call",side_effect=catalog):
            def next_ticket(ticket):
                return picker.select(ticket,12)["items"][-1]["ticket"]
            ticket=next_ticket(next_ticket(next_ticket("owners")))
            with self.assertRaises(ValueError):
                picker.select(ticket,13)
            self.assertEqual(picker.select(ticket,12),(12,"catalog","open",17,18,19))
            with self.assertRaises(ValueError):
                picker.select(ticket,12)

    def test_picker_switch_only_bound_window(self):
        action=(12,"catalog","open",17,18,19)
        marker="a"*32
        for scenario in ("ok","missing","ambiguous","cancelled","stale","other","already"):
            calls=[]
            def mcp(name,**args):
                calls.append((name,args))
                closed=any(k=="close_place" for k,_ in calls)
                opened=any(k=="open_place" for k,_ in calls)
                if name=="list_roblox_studios":
                    windows=[dict(id="catalog",mode="Unavailable"),
                             dict(id="unrelated",mode="Edit",persistedToCloud=False)]
                    if not closed:
                        windows.append(dict(id="local",mode="Edit",persistedToCloud=False))
                        if scenario=="already":
                            windows.append(dict(id="cloud",mode="Edit",placeId=19))
                    elif opened:
                        windows.append(dict(id="new",mode="Edit",universeId=18,placeId=19))
                    else:
                        windows.append(dict(id="new",mode="Unavailable"))
                        if scenario=="other":
                            windows.append(dict(id="extra",mode="Unavailable"))
                    return dict(studios=windows)
                if name=="list_plugin_guis":
                    if scenario=="ambiguous" or (args["studio_id"]=="local" and scenario!="missing"):
                        return ("- plugin_gui_id: edit_user_SkillRobloxDevFlow.rbxmx_DevFlowOpen"+marker+
                                " | plugin: SkillRobloxDevFlow.rbxmx | dataModel: Edit | type: Local")
                    return ""
                if name=="execute_luau":
                    return dict(edit=True,user=12,place=0 if scenario!="stale" else 123,universe=0)
                if name=="close_place":
                    self.assertEqual(args,dict(studio_id="local"))
                    return dict(closed=scenario!="cancelled")
                self.assertEqual(name,"open_place")
                self.assertEqual(args,dict(studio_id="new",universe_id=18,place_id=19))
                return dict(opened=True,studio_id="new")
            with self.subTest(scenario=scenario),patch.object(clipboard,"studio_call",side_effect=mcp):
                if scenario=="ok":
                    clipboard.switch_place(action,marker)
                else:
                    with self.assertRaises(ValueError):
                        clipboard.switch_place(action,marker)
                self.assertEqual(sum(k=="close_place" for k,_ in calls),int(scenario in ("ok","cancelled","other")))
                self.assertEqual(sum(k=="open_place" for k,_ in calls),int(scenario=="ok"))

    def test_collaboration_compare_save_and_readback(self):
        marker="c"*32
        token=("- plugin_gui_id: "+clipboard.DEVFLOW_GUI+
               " | plugin: SkillRobloxDevFlow.rbxmx | dataModel: Edit | type: Local")
        sessions={"s":dict(mode="Edit",universeId=21,placeId=22)}
        for case in ("read","drafts0","drafts1","team0","team1","stale","off","other_edit",
                     "wrong_switch","missing_marker","wrong_marker","owned","account","uncertain","unchanged","pending"):
            clicks=[]
            opened=case=="owned"
            saved=False
            op=case if case in ("read","drafts0","drafts1","team0","team1") else "drafts0"
            before=(case not in ("off","team1"),case not in ("drafts1","team1","stale"))
            bits="-" if op=="read" else "11" if case=="stale" else "".join(str(int(v)) for v in before)
            body=f"12 21 22 {marker} {op} {bits}"
            def call(name,**kwargs):
                nonlocal opened,saved
                self.assertEqual(kwargs["studio_id"],"s")
                if name=="execute_luau":
                    return dict(user=13 if case=="account" else 12,universe=21,place=22,edit=True)
                if name=="list_plugin_guis":
                    return ("" if case=="missing_marker" else token)+("\n"+clipboard.SETTINGS if opened else "")
                if name=="open_plugin":
                    self.assertFalse(opened)
                    opened=True
                    return "Opened"
                if name=="capture_plugin_gui" and kwargs["plugin_gui_id"]==clipboard.DEVFLOW_GUI:
                    class Strip:
                        size=(454,580)
                        def convert(self,mode):
                            return self
                        def getpixel(self,xy):
                            return (56,120 if case=="wrong_marker" and xy==(23,42) else 204,168)
                    return Strip()
                self.assertEqual(kwargs["plugin_gui_id"],clipboard.SETTINGS)
                if name=="capture_plugin_gui":
                    return None
                self.assertEqual(name,"user_mouse_input")
                action=kwargs["actions"][0]
                clicks.append((action["x"],action["y"]))
                if action["x"]==865:
                    saved=True
                    if case=="uncertain":
                        raise ValueError("Lost reply")
                opened=action["x"]==450 or case=="pending"
                return "Success"
            def snapshot(_,dirty):
                state=list(before)
                if dirty or (saved and case!="unchanged"):
                    i=int(op.startswith("drafts")) if case!="wrong_switch" else 0
                    state[i]=not state[i]
                return tuple(state),"changed" if dirty and case=="other_edit" else "same"
            with self.subTest(case=case),patch.object(clipboard,"studios",return_value=sessions), \
                    patch.object(clipboard,"studio_call",side_effect=call), \
                    patch.object(clipboard,"settings_snapshot",side_effect=snapshot),patch.object(time,"sleep"):
                helper=clipboard.Collaboration()
                if case in ("owned","missing_marker","wrong_marker","account","other_edit","wrong_switch","uncertain","pending"):
                    with self.assertRaises(ValueError):
                        helper.request(body)
                else:
                    result=helper.request(body)
                    self.assertEqual((result["team"],result["drafts"]),snapshot(None,False)[0])
                with self.assertRaises(ValueError):
                    helper.request(body)
                self.assertEqual(clicks.count((865,567)),int(case in ("team0","team1","drafts0","drafts1","uncertain","unchanged","pending")))
                if case in ("stale","off","read"):
                    self.assertEqual(clicks,[(710,567)])
                if case in ("owned","missing_marker","wrong_marker","account"):
                    self.assertEqual(clicks,[])

    def test_save_experience_only_bound_unpublished_window(self):
        marker="c"*32
        gui=("- plugin_gui_id: edit_user_SkillRobloxDevFlow.rbxmx_DevFlowSave"+marker+
             " | plugin: SkillRobloxDevFlow.rbxmx | dataModel: Edit | type: Local")
        window=dict(mode="Edit",persistedToCloud=False,name="Place1")
        for case in ("ok","cloud","wrong_account","missing","partial","duplicate"):
            picker=clipboard.PlacePicker()
            sessions={"source":window}
            if case=="duplicate":
                sessions["other"]=dict(window,mode="Play")
            identity=dict(user=13 if case=="wrong_account" else 12,edit=True,
                          place=22 if case=="cloud" else 0,universe=21 if case in ("cloud","partial") else 0)
            with self.subTest(case=case),patch.object(clipboard,"studios",return_value=sessions), \
                    patch.object(clipboard,"studio_call",side_effect=["" if case=="missing" else gui,identity]), \
                    patch.object(clipboard,"request_save_menu") as menu:
                if case=="ok":
                    self.assertEqual(picker.save_dialog(12,marker),{"requested":True})
                    with self.assertRaises(ValueError):
                        picker.save_dialog(12,marker)
                    menu.assert_called_once_with("Place1")
                else:
                    with self.assertRaises(ValueError):
                        picker.save_dialog(12,marker)
                    menu.assert_not_called()

    def test_picker_start_page_fallback(self):
        catalog = dict(id="catalog", mode="Unavailable")
        other = dict(id="other", mode="Edit")
        for scenario in ("closed", "busy", "duplicate", "replaced", "wrong_ids", "wrong_window"):
            windows = [catalog, other]
            if scenario=="busy":
                windows.append(dict(id="source", mode="Edit"))
            elif scenario=="duplicate":
                windows[1] = dict(other, placeId=19)
            elif scenario=="replaced":
                windows[0] = dict(catalog, id="replacement")
            before = {w["id"]:w for w in windows}
            destination = dict(id="catalog", mode="Edit", universeId=18,
                               placeId=20 if scenario=="wrong_ids" else 19)
            reply = dict(opened=True, studio_id="other" if scenario=="wrong_window" else "catalog")
            with self.subTest(scenario=scenario), patch.object(clipboard.time,"sleep"), \
                    patch.object(clipboard,"studios",side_effect=[before]*20+[{"catalog":destination}]), \
                    patch.object(clipboard,"studio_call",return_value=reply) as call:
                def run():
                    clipboard.open_after_close({"catalog","other"},"catalog",18,19)
                if scenario=="closed":
                    run()
                else:
                    with self.assertRaises(ValueError):
                        run()
                if scenario in ("closed","wrong_ids","wrong_window"):
                    call.assert_called_once_with("open_place",studio_id="catalog",universe_id=18,place_id=19)
                else:
                    call.assert_not_called()

    def test_update_and_picker_loopback_isolation(self):
        text = "2.10.0 " + "c"*64 + " global"
        with clipboard.HTTPServer(("127.0.0.1",0), clipboard.UpdateHandler) as server:
            server.pairing = "a"*32 + "b"*32
            def post(content=text, path="/v1/update", **headers):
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
            with patch.object(clipboard.update, "update", return_value=0) as apply:
                with patch.object(clipboard.update,"download_only") as download:
                    self.assertEqual(post(text.replace("global","download")),(200,b"downloaded:2.10.0:"+b"b"*32))
                    download.assert_called_once_with(Path.home(),"2.10.0","c"*64)
                self.assertEqual(post("Load skill-roblox-devflow. Verify ALPHA.", "/v1/copy")[0],403)
                self.assertEqual(post(text+" extra")[0],400)
                apply.assert_not_called()
                self.assertEqual(post(),(200,b"updated:2.10.0:0:"+b"b"*32))
                apply.assert_called_once_with(Path.home(),"2.10.0","c"*64,None,downloaded=False)
                self.assertEqual(post(text.replace("global","install-all"))[0],200)
                apply.assert_called_with(Path.home(),"2.10.0","c"*64,clipboard.update.device.default_home(),downloaded=True)
            path = "/v1/places"
            self.assertEqual(post("12 owners -", path)[0],403)
            server.picker = clipboard.PlacePicker()
            prompt = "Muat skill-roblox-devflow. Periksa proyek — jangan simpan."
            with patch.object(clipboard,"copy_prompt") as copy:
                self.assertEqual(post("prepare","/v1/copy",Origin="https://example.com")[0],403)
                self.assertEqual(post("prepare","/v1/copy",**{"X-DevFlow-Key":"wrong"})[0],403)
                ready = json.loads(post("prepare","/v1/copy")[1])
                self.assertEqual(ready["proof"],"b"*32)
                body = ready["ticket"]+" "+prompt
                self.assertEqual(post(body+"\nextra","/v1/copy")[0],400)
                self.assertEqual(post(ready["ticket"]+" unrelated","/v1/copy")[0],403)
                copy.assert_not_called()
                self.assertTrue(json.loads(post(body,"/v1/copy")[1])["copied"])
                self.assertEqual(post(body,"/v1/copy")[0],403)
                copy.assert_called_once_with(prompt)
                copy.side_effect=OSError()
                ticket=json.loads(post("prepare","/v1/copy")[1])["ticket"]
                self.assertFalse(json.loads(post(ticket+" "+prompt,"/v1/copy")[1])["copied"])
            self.assertEqual(post()[0],403)
            self.assertEqual(post("12 owners -",path,Origin="https://example.com")[0],403)
            self.assertEqual(post("12 owners -",path,Host="example.com")[0],403)
            self.assertEqual(post("12 owners -",path,Host="localhost:1")[0],403)
            self.assertEqual(post("12 owners -",path,**{"X-DevFlow-Key":"invalid"})[0],403)
            self.assertEqual(post("12 12345 -",path)[0],400)
            server.connected = False
            server.expires = time.monotonic()+180
            self.assertEqual(post("12 owners -",path)[0],400)
            self.assertEqual(post("12 connect -",path,**{"X-DevFlow-Key":"invalid"})[0],403)
            self.assertFalse(server.connected)
            with patch.object(clipboard,"studio_call") as studio, patch.object(clipboard.update.install, "system_appearance", return_value="dark"):
                self.assertEqual(json.loads(post("12 connect -",path)[1]),
                                 dict(places=True,session=True,appearance="dark",proof="b"*32))
                studio.assert_not_called()
            self.assertTrue(server.connected)
            self.assertLessEqual(server.expires,time.monotonic()+60)
            action = (12,"catalog","open",17,18,19)
            ticket = server.picker.offer(action)
            marker = "e"*32
            with patch.object(clipboard,"switch_place") as switch:
                content = f"12 {ticket} {marker}"
                status,body = post(content,path,Host=f"localhost:{server.server_port}")
                self.assertEqual(status,200)
                self.assertEqual(json.loads(body),dict(opened=True,proof="b"*32))
                self.assertIn("error",json.loads(post(content,path)[1]))
                switch.assert_called_once_with(action,marker)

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
