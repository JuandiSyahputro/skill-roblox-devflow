import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from installer import setup as tool


class SkillRobloxDevFlow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "Workspace with spaces"

    def task(self, *args, fail=False):
        env = dict(os.environ, HOME=str(self.root.parent), USERPROFILE=str(self.root.parent),
                   GIT_CONFIG_NOSYSTEM="1")
        result = subprocess.run([sys.executable,"-B",str(tool.ROOT/"installer/setup.py"),
                                 "task",*args],cwd=self.root,env=env,capture_output=True)
        self.assertEqual(result.returncode != 0,fail,result.stderr)
        return result.stderr if fail else json.loads(result.stdout)

    def test_local_task_confirmation(self):
        self.root.mkdir()
        source = self.root/"Main.luau"
        source.write_text("before")
        self.task("begin","--base","1.2.3")
        self.assertFalse(self.task("status")["changes"])
        source.write_text("after")
        (self.root/".env").write_text("secret")
        self.assertEqual(self.task("status")["changes"],{"Main.luau":"modified"})
        args = ["preview","--path","Main.luau","--kind","minor","--action","version",
                "--summary","Add timer","--tests","Timer test passed"]
        self.task(*args,fail=True)
        args.append("--passed")
        preview = self.task(*args)
        self.assertEqual(preview["version"],"1.3.0")
        self.assertEqual(self.task("history"),[])
        source.write_text("changed again")
        self.task(*args,"--confirm",preview["confirmation"],fail=True)
        token = self.task(*args)["confirmation"]
        self.task(*args,"--kind","major","--confirm",token,fail=True)
        self.task(*args,"--confirm",token)
        self.task(*args,"--confirm",token,fail=True)
        self.assertEqual(self.task("begin")["base"],"1.3.0")
        self.task("keep")
        self.assertEqual(len(self.task("history")),1)

    def draft_case(self):
        release = json.loads((tool.ROOT/"examples/release.json").read_bytes())
        path = "ServerScriptService/Queue"
        flags = dict(AutoCommitScripts=True,RequireCommitConfirmation=True,AutoSaveWithNotes=True)
        live = {k:release[k] for k in ("universe","place","developer","environment")}
        live.update(version=release["base"],studioId="session",flags=flags,placeVersion=15)
        return dict(release=release,studioId="session",flags=flags,placeVersion=15,
                    tests="Timer test passed",testsPassed=True,message="Queue: Add timer",
                    drafts=[dict(path=path,before="a"*64,after="b"*64,origin="selected")],
                    evidence=dict(live=live,active=True,idle=True,pending=[path],
                                  shared={path:"a"*64},editor={path:"b"*64}))

    def test_draft_combined_requires_each_live_result(self):
        data = self.draft_case()
        ev = data["evidence"]
        preview = tool.draft_step(data,self.root)
        self.assertFalse(self.root.exists())
        self.assertEqual(set(preview["actions"]),{"both","version","commit"})
        def step():
            return tool.draft_step(data,self.root,"both",preview["confirmations"]["both"])
        with self.assertRaisesRegex(ValueError,"existing"):
            step()
        ev["selectedExisting"] = preview["selectedExisting"]
        ev["active"] = False
        with self.assertRaisesRegex(ValueError,"active"):
            step()
        ev["active"] = True
        self.assertEqual(step()["next"],"commit-once")
        with self.assertRaisesRegex(ValueError,"not verified"):
            step()
        ev["pending"] = []
        with self.assertRaisesRegex(ValueError,"not verified"):
            step()
        ev["shared"] = ev["editor"]
        record = step()
        self.assertEqual(record["next"],"record-once")
        self.assertIn("Project.record",record["luau"])
        with self.assertRaises(ValueError):
            step()
        ev["live"]["version"] = record["version"]
        ev.update(version=record["version"],versionApproval=record["versionApproval"],
                  scopeDigest=record["scopeDigest"],linked=True,title="[ALPHA] v0.1.0 Queue",description=preview["description"])
        self.assertEqual(step()["next"],"save-once")
        with self.assertRaisesRegex(ValueError,"Version History"):
            step()
        ev.update(saved=True,placeVersion=16)
        ev["live"]["placeVersion"]=16
        self.assertTrue(step()["saved"])
        with self.assertRaisesRegex(ValueError,"already verified"):
            step()

    def test_draft_scoped_commit_and_manual_version(self):
        data = self.draft_case()
        data["drafts"][0]["origin"]="task"
        plan = tool.draft_step(data,self.root)
        token = plan["confirmations"]["commit"]
        with self.assertRaises(ValueError):
            tool.draft_step(data,self.root,"both",token)
        with self.assertRaises(ValueError):
            tool.draft_step(dict(data,message="different"),self.root,"commit",token)
        ev = data["evidence"]
        ev["live"]["developer"]=404
        with self.assertRaises(ValueError):
            tool.draft_step(data,self.root,"commit",token)
        ev["live"]["developer"]=303
        self.assertEqual(tool.draft_step(data,self.root,"commit",token)["next"],"commit-once")
        ev.update(shared=ev["editor"],pending=[])
        result = tool.draft_step(data,self.root,"commit",token)
        self.assertEqual(result,dict(next="complete",action="commit",version=None,saved=False))
        data = self.draft_case()
        data["release"]["environment"]=data["evidence"]["live"]["environment"]="PRODUCTION"
        manual = tool.draft_step(data,self.root)
        self.assertEqual(list(manual["actions"]),["version"])
        self.assertFalse(manual["saveWithVersion"])
        data["evidence"]["selectedExisting"]=manual["selectedExisting"]
        self.assertEqual(tool.draft_step(data,self.root,"version",manual["confirmations"]["version"])["next"],"manual-commit")

    @unittest.skipUnless(shutil.which("git"),"Git unavailable")
    def test_git_task_isolates_other_work(self):
        self.root.mkdir()
        def git(*args):
            return tool.git(self.root,*args)
        git("init")
        git("config","user.name","Example")
        git("config","user.email","test@example.invalid")
        git("config","core.autocrlf","false")
        for name in ("pending","remove","untouched"):
            (self.root/name).write_text("initial")
        git("add",".")
        git("commit","-m","initial")
        (self.root/"pending").write_text("staged")
        git("add","pending")
        (self.root/"other").write_text("already untracked")
        self.task("begin")
        (self.root/"other").write_text("changed too")
        (self.root/"remove").unlink()
        (self.root/"new file.luau").write_text("return true")
        (self.root/"untouched").write_text("different task")
        self.assertIn("other",self.task("status")["excluded"])
        args = ["preview","--path","remove","--path","new file.luau","--action","both",
                "--kind","patch","--tests","passed","--passed","--summary","Replace old script"]
        self.task(*args,"--path","other",fail=True)
        token = self.task(*args)["confirmation"]
        self.task(*args,"--action","commit","--confirm",token,fail=True)
        result = self.task(*args,"--confirm",token)
        self.assertEqual(git("rev-parse","HEAD").strip(),result["commit"])
        self.assertEqual(git("diff","--cached","--name-only").strip(),"pending")
        self.assertEqual(git("show","HEAD:untouched"),"initial")
        self.assertEqual(self.task("history")[0]["version"],"0.0.1")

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

    def test_workspace_version_preflight(self):
        tool.install(self.root)
        manifest = self.root / ".agents/skills/skill-roblox-devflow/manifest.json"
        receipt = self.root / ".skill-roblox-devflow/managed.json"
        for version in ("2.0.0", "2.10.0"):
            data = json.loads(manifest.read_bytes())
            data["version"] = version
            manifest.write_bytes(tool.encode(data))
            hashes = json.loads(receipt.read_bytes())
            hashes[manifest.relative_to(self.root).as_posix()] = tool.sha(manifest.read_bytes())
            receipt.write_bytes(tool.encode(hashes))
            before = manifest.read_bytes()
            if version == "2.0.0":
                with self.assertRaisesRegex(ValueError, "Outdated workspace v2.0.0"):
                    tool.install(self.root, verify=True)
                self.assertEqual(manifest.read_bytes(), before)
                tool.install(self.root)
                self.assertEqual(tool.install(self.root, verify=True), 0)
            else:
                with self.assertRaisesRegex(ValueError, "newer than installer"):
                    tool.install(self.root)
                self.assertEqual(manifest.read_bytes(), before)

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

    def test_release_range_and_reversions(self):
        added = dict(feature="Trial", summary="Added trial", before="absent", after="a"*64)
        removed = dict(feature="Trial", summary="Removed trial", before="a"*64, after="absent")
        fix = dict(feature="Queue", summary="Fixed queue", featureId="Antrean",
                   summaryId="Memperbaiki antrean")
        history = dict(environment="ALPHA", version="0.1.10", entries=[
            dict(version="0.1.10", base="0.1.9", author="Two", changes=[removed, fix]),
            dict(version="0.1.9", base="0.1.8", author="One", changes=[added, fix])])
        result = tool.release_notes.aggregate(history, "0.1.8", "id", tool.semver)
        self.assertEqual(result["versions"], ["0.1.9", "0.1.10"])
        self.assertEqual(result["title"], "[ALPHA] v0.1.10 Antrean")
        self.assertEqual(result["reverted"], ["Trial"])
        self.assertFalse(result["needsTranslation"])
        self.assertEqual(result["description"].count("Diperbaiki\n- Memperbaiki antrean"), 1)
        self.assertIn("@One, @Two", result["description"])
        partial = tool.release_notes.aggregate(history, "0.1.9", "en", tool.semver)
        self.assertIn("Removed\n- Removed trial", partial["description"])
        self.assertNotIn("@One", partial["description"])
        history["entries"][0]["base"] = "0.1.7"
        broken = tool.release_notes.aggregate(history, "0.1.8", "en", tool.semver)
        self.assertFalse(broken["reverted"])
        self.assertIn("Incomplete history", broken["description"])

    def test_history_preview_cli(self):
        import sys
        history = dict(universe=101, place=202, environment="ALPHA", version="0.1.0",
                       entries=[dict(version="0.1.0", summary="Added queue")])
        args = [sys.executable, "-B", str(tool.ROOT / "installer/setup.py"), "notes",
                "--universe", "101", "--place", "202", "--environment"]
        payload = json.dumps(history).encode()
        result = json.loads(subprocess.check_output(args + ["ALPHA"], input=payload))
        self.assertEqual(result["legacyVersions"], ["0.1.0"])
        self.assertIn("Added\n- Added queue", result["description"])
        rejected = subprocess.run(args + ["BETA"], input=payload, capture_output=True)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertFalse(rejected.stdout)

    def test_incomplete_evidence(self):
        history = dict(environment="ALPHA", version="1.0.0", entries=[])
        result = tool.release_notes.aggregate(history, "0.0.0", "en", tool.semver)
        self.assertIn("Insufficient evidence", result["description"])
        for invalid in [{"category":"Other"}, {"before":"absent"}, {"after":"bogus"}]:
            with self.assertRaises(ValueError):
                tool.release_notes.normalize([dict(summary="Added a feature", **invalid)])

    def promotion_fixture(self):
        src = dict(universe=101, place=202, developer=303, environment="ALPHA", placeVersion=9,
                   version="0.1.1", entries=[
                       dict(base="0.1.0", version="0.1.1", author="Two", userId=2,
                            changes=[dict(summary="Fixed queue reset", feature="Queue")]),
                       dict(base="0.0.0", version="0.1.0", author="One", userId=1,
                            changes=[dict(summary="Added queue", feature="Queue")])])
        dst = dict(universe=102, place=204, developer=303, environment="BETA", version="0.0.0",
                   entries=[], flags={"AutoSaveWithNotes":True}, placeVersion=5, handover="")
        return dict(source=src, destination=dst, scope="QueueController only",
                    objects=[dict(path="ServerScriptService/QueueController",source="a"*64,destination="absent")])

    def test_promotion_cli(self):
        import sys
        data = self.promotion_fixture()
        backup = self.root.parent / "test.rbxlx"
        backup.write_bytes(b'<roblox version="4"><Item class="Workspace"/></roblox>')
        args = [sys.executable, "-B", str(tool.ROOT / "installer/setup.py"), "promote",
                "--universe","102","--place","204","--backup",str(backup)]
        preview = json.loads(subprocess.check_output(args, input=tool.encode(data)))
        self.assertEqual(preview["title"], "[BETA] v0.1.1 Queue")
        self.assertEqual(preview["contributors"], ["One","Two"])
        self.assertIn("Fixed queue reset", preview["description"])
        args.extend(["--confirm",preview["confirmation"]])
        self.assertNotEqual(subprocess.run(args, input=tool.encode(data), capture_output=True).returncode, 0)
        data["evidence"] = dict(sourceClean=True,destinationClean=True,backupVerified=True,transferVerified=True)
        data["evidence"]["after"] = {"ServerScriptService/QueueController":"b"*64}
        self.assertNotEqual(subprocess.run(args, input=tool.encode(data), capture_output=True).returncode, 0)
        data["evidence"]["after"]["ServerScriptService/QueueController"]="a"*64
        command = subprocess.check_output(args, input=tool.encode(data)).decode()
        self.assertIn("game.PlaceId == 204", command)
        self.assertIn("game.PlaceVersion == request.promotion.placeVersion", command)
        literal = command.split("local request = http:JSONDecode(")[1].splitlines()[0][:-1]
        request = json.loads(json.loads(literal))
        self.assertEqual(request["promotion"]["backup"], tool.sha(backup.read_bytes()))
        self.assertEqual(request["description"], preview["description"])
        backup.write_bytes(backup.read_bytes()+b"\n")
        self.assertNotEqual(subprocess.run(args, input=tool.encode(data), capture_output=True).returncode, 0)

    def test_protected_transfer_scope(self):
        for path in ("ServerStorage", "ServerStorage/SkillRobloxDevFlow/Memory",
                     "ServerStorage/AI", "ServerStorage/../Rules"):
            data = self.promotion_fixture()
            data["objects"][0]["path"] = path
            with self.assertRaisesRegex(ValueError, "protected"):
                tool.promotion.plan(data, tool.semver, tool.check_ids)

    def test_promotion_checkpoint_and_readback(self):
        data = self.promotion_fixture()
        plan = lambda: tool.promotion.plan(data,tool.semver,tool.check_ids)
        result = plan()
        entry = dict(version=result["version"], base="0.0.0", author="Promoter", userId=303,
                     title=result["title"],description=result["description"],
                     changes=json.loads(result["changeRecord"]), contributors=result["contributors"],
                     approval=result["confirmation"],sourceDigest=result["sourceDigest"])
        live = dict(data["destination"],version=result["version"],entries=[entry],placeVersion=6)
        notes = dict(placeVersion=6,title=result["title"],description=result["description"])
        data["evidence"] = dict(live=live,versionHistory=notes)
        self.assertTrue(tool.promotion.verify(data,result,tool.check_ids)["verified"])
        notes["description"] = "Different"
        with self.assertRaises(ValueError):
            tool.promotion.verify(data,result,tool.check_ids)
        data["destination"]=live
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            plan()
        data["source"]["version"]="0.1.2"
        data["source"]["entries"].append(dict(base="0.1.1",version="0.1.2",userId=2,
                                              author="Two",changes=[dict(summary="Fixed lag")]))
        with self.assertRaisesRegex(ValueError,"prior promotion"):
            plan()
        saved = dict(placeVersion=6,title=result["title"],description=result["description"])
        data["previousSaves"] = {"destination":saved}
        self.assertEqual(plan()["versions"],["0.1.2"])
        data["source"]["entries"][0]["changes"][0]["summary"]="Rewritten"
        with self.assertRaisesRegex(ValueError,"checkpoint"):
            plan()
        data["source"]=live
        data["previousSaves"] = {"source":saved}
        data["destination"]=dict(live,environment="PRODUCTION",place=205,entries=[],version="0.0.0")
        self.assertTrue(plan()["manualSave"])
        self.assertEqual(plan()["contributors"],["One","Two"])
        data["source"]=self.promotion_fixture()["source"]
        with self.assertRaisesRegex(ValueError,"distinct places"):
            plan()

    def test_input_validation(self):
        for uid in (0, -1, 2**53, True, "1"):
            with self.assertRaises(ValueError):
                tool.studio_command(uid,202)
        request = json.loads((tool.ROOT / "examples/release.json").read_bytes())
        with self.assertRaises(ValueError):
            tool.studio_command(101,202,request)
        request.update(scopeDigest="a"*64, summary='test "]]\nerror("bad") --')
        preview = json.loads(tool.studio_command(101,202,request))
        self.assertEqual(preview["version"],"0.1.0")
        with self.assertRaises(ValueError):
            tool.studio_command(101,202,request,confirm=preview["confirmation"])
        request["verified"] = True
        with self.assertRaises(ValueError):
            tool.studio_command(101,202,dict(request,scopeDigest="b"*64),confirm=preview["confirmation"])
        code = tool.studio_command(101,202,request,confirm=preview["confirmation"])
        literal = code.split("local request = http:JSONDecode(")[1].splitlines()[0][:-1]
        decoded = json.loads(json.loads(literal))
        self.assertEqual(decoded["summary"], request["summary"])
        self.assertEqual(json.loads(decoded["changeRecord"]), request["changes"])
        self.assertIn("Added", decoded["description"])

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
        paired = plugin.replace('local clipboardKey = ""', 'local clipboardKey = "' + "a"*32 + "b"*32 + '"')
        self.assertNotEqual(plugin, paired)
        for source in (plugin, paired):
            script.write_text(fixture.replace("-- INSERT_PLUGIN", source), encoding="utf-8")
            subprocess.run(["luau", str(script)], check=True, timeout=10)

    @unittest.skipUnless(shutil.which("luau-compile"), "install Luau CLI for compile checks")
    def test_compile_plugin_and_commands(self):
        request = json.loads((tool.ROOT / "examples/release.json").read_bytes())
        request.update(verified=True,scopeDigest="a"*64,details='Bukti: "berhasil" \\n 🏁')
        paths = list((tool.ROOT / "studio-plugin/src").glob("*.luau"))
        scan = self.root.parent/"draft-scan.luau"
        scan.write_text(tool.draft_scan(101,202),encoding="utf-8")
        paths.append(scan)
        for name, data in (("record",request),("snapshot",None),("history",None)):
            path = self.root.parent / (name+".luau")
            token = json.loads(tool.studio_command(101,202,data))["confirmation"] if data else None
            path.write_text(tool.studio_command(101,202,data,history=name=="history",confirm=token),encoding="utf-8")
            paths.append(path)
        subprocess.run(["luau-compile","--null",*paths],check=True)
