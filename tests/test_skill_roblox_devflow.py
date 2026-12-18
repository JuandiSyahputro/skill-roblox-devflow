import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from installer import setup as tool


class SkillRobloxDevFlow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "Workspace with spaces"

    def inventory_case(self, env="BETA"):
        snap = dict(universe=11, place=22 if env=="BETA" else 23, version="0.1.0",
                    environment=env, flags={})
        path = "Workspace/Stage"
        return dict(snapshot=snap, history=dict(snap, developer=33, placeVersion=44, entries=[]),
                    localFile=False, studioId=env, objects={path:"Folder"}, roots={path:"a"*64},
                    scripts=[], settings={"Gravity":190}, hints=[], refs=[], services=[])

    def test_backup_requires_separate_matching_reopen(self):
        cloud = self.inventory_case()
        self.root.mkdir()
        original = self.root/"copy.rbxlx"
        original.write_bytes(b'<roblox version="4"><Item class="Workspace"/></roblox>')
        args = SimpleNamespace(universe=11,place=22,environment="BETA",backup=original,pid=None,window=None)
        with patch.object(tool,"default_home",return_value=self.root/"Roblox"/"Workspaces"):
            first = tool.backup(args,cloud["history"])
            second = tool.backup(args,cloud["history"])
        self.assertNotEqual(first["directory"],second["directory"])
        file = Path(first["directory"])/first["file"]
        self.assertEqual(original.read_bytes(),file.read_bytes())
        with self.assertRaisesRegex(ValueError,"Reopen"):
            tool.check_backup_receipt(file,cloud["history"],first["sha256"])
        restored = dict(cloud,localFile=True,file=file.name,history=dict(cloud["history"],placeVersion=0))
        with self.assertRaisesRegex(ValueError,"sessions"):
            tool.verify_backup(file,cloud,restored)
        restored["studioId"]="local"
        with self.assertRaisesRegex(ValueError,"settings"):
            tool.verify_backup(file,cloud,dict(restored,settings={"Gravity":50}))
        self.assertFalse((file.parent/"verified.json").exists())
        self.assertEqual(tool.verify_backup(file,cloud,restored)["restore"],"compared")
        tool.check_backup_receipt(file,cloud["history"],first["sha256"])
        with self.assertRaises(ValueError):
            tool.check_backup_receipt(file,dict(cloud["history"],placeVersion=45),first["sha256"])
        file.write_bytes(file.read_bytes().replace(b'4',b'5'))
        with self.assertRaises(ValueError):
            tool.verify_backup(file,cloud,restored)

    def test_retention_and_recovery(self):
        cloud = self.inventory_case()
        self.root.mkdir()
        source = self.root / "source.rbxlx"
        source.write_bytes(b'<roblox version="4"><Item class="Workspace"/></roblox>')
        args = SimpleNamespace(universe=11, place=22, environment="BETA", backup=source, pid=None, window=None)
        scope = (11, 22, "BETA")
        with patch.object(tool, "default_home", return_value=self.root/"Roblox"/"Workspaces"):
            self.assertEqual(tool.backup_catalog(scope)["backups"], [])
            for day in (1, 2, 2, 3, 4):
                with patch.object(tool.time, "strftime", return_value=f"2026010{day}T120000Z"):
                    record = tool.backup(args, cloud["history"])
                path = Path(record["directory"]) / record["file"]
                if day != 3:
                    restored = dict(cloud, localFile=True, studioId="local", file=path.name,
                                    history=dict(cloud["history"], placeVersion=0))
                    tool.verify_backup(path, cloud, restored)
            path.write_bytes(b"broken")
            report = tool.backup_catalog(scope, 1)
            self.assertEqual(report["inspect"], [path.parent.name])
            rows = report["backups"]
            self.assertEqual([r["retention"] for r in rows], ["protect","protect","protect","review"])
            self.assertEqual(report["reviewBytes"], source.stat().st_size)
            self.assertFalse(tool.backup_catalog((11, 23, "BETA"))["backups"])
            for key, digest in ((rows[0]["id"], rows[0]["sha256"]), ("../escape", "a"*64),
                                (rows[-1]["id"], "0"*64), (path.parent.name, record["sha256"])):
                with self.assertRaises(ValueError):
                    tool.recover_copy(scope, key, digest)
            original = path.parent.parent / rows[-1]["id"] / rows[-1]["file"]
            for _ in range(2):
                result = tool.recover_copy(scope, rows[-1]["id"], rows[-1]["sha256"])
                copy = Path(result["file"])
                self.assertEqual(copy.read_bytes(), source.read_bytes())
                copy.write_bytes(b"working changes")
                self.assertEqual(original.read_bytes(), source.read_bytes())
            self.assertEqual(tool.backup_catalog(scope, 1), report)
            base = self.root / "Roblox" / "DevFlowBackups"
            self.assertEqual(original.parent.parent, base)
            legacy = self.root / "DevFlowBackups" / original.parent.name
            legacy.parent.mkdir()
            original.parent.rename(legacy)
            self.assertTrue(tool.backup_catalog(scope, 1)["backups"][-1]["legacy"])
            restored = tool.recover_copy(scope, legacy.name, rows[-1]["sha256"])
            self.assertEqual(Path(restored["file"]).parent.parent, base)
            self.assertEqual((legacy / original.name).read_bytes(), source.read_bytes())
            shutil.copytree(legacy, original.parent)
            self.assertIn(legacy.name, tool.backup_catalog(scope)["inspect"])
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                tool.recover_copy(scope, legacy.name, rows[-1]["sha256"])
            with self.assertRaises(ValueError):
                tool.backup_catalog(scope, 0)

    def test_windows_export_never_retries_uncertain_request(self):
        with patch.object(tool.sys, "platform", "win32"), patch.dict(os.environ, SystemRoot="C:/Windows"), \
                patch.object(tool.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout=b"")) as run:
            with self.assertRaisesRegex(ValueError, "do not resubmit"):
                tool.local_copy(12, "Example - Roblox Studio", self.root)
            run.assert_called_once()
            command = run.call_args.args[0]
            self.assertIn("-File", command)
            self.assertIn("backup", command)
            self.assertIn("Example - Roblox Studio", command)
            self.assertNotIn("-ExecutionPolicy", command)

    def test_backup_truncation_and_wrong_format(self):
        self.root.mkdir()
        for name,raw in (("place.rbxl",b"<roblox!\x89\xff\r\n\x1a\n"+bytes(18)),
                         ("place.rbxlx",b'<roblox version="4"><Item class="Workspace"/>'),
                         ("model.rbxlx",b'<roblox version="4"><Item class="Folder"/></roblox>')):
            path = self.root/name
            path.write_bytes(raw)
            with self.subTest(name=name),self.assertRaises(ValueError):
                tool.promotion.copy_digest(path)

    def test_managed_backup_cannot_fall_back_to_manual(self):
        history = self.inventory_case()["history"]
        folder = self.root / "DevFlowBackups" / "copy"
        folder.mkdir(parents=True)
        file = folder / "copy.rbxlx"
        file.write_bytes(b'<roblox version="4"><Item class="Workspace"/></roblox>')
        checksum = tool.promotion.copy_digest(file)
        record = dict(history, file=file.name, bytes=file.stat().st_size, sha256=checksum,
                      restore="pending", historyDigest=tool.promotion.digest(history))
        receipt = dict(record, restore="compared", roots=1, objects=2, inventoryDigest="a"*64)
        for manifest, verified in ((None,None), ({},receipt), (record,dict(receipt, inventoryDigest="x")),
                                   (record,dict(receipt,roots=3)), (dict(record,place=99),dict(receipt,place=99))):
            if manifest is not None:
                (folder/"manifest.json").write_bytes(tool.encode(manifest))
                (folder/"verified.json").write_bytes(tool.encode(verified))
            with self.subTest(manifest=manifest), self.assertRaisesRegex(ValueError,"Reopen"):
                tool.check_backup_receipt(file,history,checksum)

    def test_backup_cli_rejects_conflicting_options_before_export(self):
        for args in (["inventory","--confirm","token"], ["dependencies","--action","commit"],
                     ["backup","--local-id","other"], ["verify-backup","--phase","start"]):
            result = subprocess.run([sys.executable,"-B",str(tool.ROOT/"installer/setup.py"),*args],
                                    input=b"",capture_output=True)
            with self.subTest(args=args):
                self.assertEqual(result.returncode,2)
                self.assertIn(b"workflow or workspace",result.stderr)

    def test_manual_promotion_requires_complete_file_and_real_digest(self):
        args = [sys.executable,"-B",str(tool.ROOT/"installer/setup.py"),"promote",
                "--universe","102","--place","204"]
        data = self.promotion_fixture()
        file = self.root.parent/"partial.rbxlx"
        file.write_bytes(b'<roblox version="4"><Item class="Workspace"/>')
        for extra in ([], ["--backup",str(file)]):
            result = subprocess.run(args+extra, input=tool.encode(dict(data,backupSha256=tool.sha(file.read_bytes()))),
                                    capture_output=True)
            self.assertNotEqual(result.returncode,0)
            self.assertNotIn(b"confirmation",result.stdout)

    def test_dependency_preview_flags_nested_changes_and_invalid_hints(self):
        a,b = self.inventory_case("ALPHA"),self.inventory_case()
        script = "Workspace/Stage/Clock"
        target = "Workspace/Stage/Target"
        for scan in (a,b):
            scan["objects"][script] = "Script"
            scan["scripts"] = {script:"a"*64}
            scan["objects"][target] = "Part"
        b["scripts"][script] = "b"*64
        b["objects"][target] = "Folder"
        b["objects"]["Workspace/Stage/Local"] = "Folder"
        b["roots"]["Workspace/Stage"] = "f"*64
        a["refs"] = {script:{target:True}}
        review = tool.promotion.dependencies(a,b)
        self.assertEqual(review["destinationOnly"],["Workspace/Stage/Local"])
        self.assertEqual(review["classConflicts"],{target:["Folder","Part"]})
        self.assertEqual(review["changedScripts"],[script])
        self.assertEqual(review["changedReferences"],[script])
        for hints in ({script:"Target"}, {target:{"Clock":True}}, {script:{"Target":False}}):
            with self.assertRaisesRegex(ValueError,"inventory hints"):
                tool.promotion.dependencies(dict(a,hints=hints),b)

    def test_dependency_preview_keeps_ambiguous_and_target_only_objects(self):
        a,b = self.inventory_case("ALPHA"),self.inventory_case()
        script = "ServerScriptService/Clock"
        a["objects"].update({script:"Script","Workspace/Stage/Label":"Part",
                             "Workspace/Label":"Part","Workspace/Stage/Timer":"Part"})
        a["roots"].update({script:"b"*64,"Workspace/Label":"c"*64})
        a["scripts"]={script:"d"*64}
        a["hints"]={script:{"Label":True,"Timer":True,"Generated":True}}
        a["refs"]={script:{"Workspace/Stage/Timer":True}}
        b["roots"].update({"Workspace/Local":"f"*64,"Workspace/Stage":"e"*64})
        b["objects"]["Workspace/Local"]="Folder"
        result=tool.promotion.dependencies(a,b)
        self.assertEqual(result["preserve"],["Workspace/Local"])
        self.assertEqual(result["reviewChanged"],["Workspace/Stage"])
        self.assertEqual(result["missingCandidates"],result["missingReferences"])
        self.assertEqual(len(result["ambiguous"][script]["Label"]),2)
        self.assertEqual(result["unresolved"][script],["Generated"])
        self.assertNotIn("confirmation",result)
        del a["scripts"][script]
        with self.assertRaisesRegex(ValueError,"Incomplete"):
            tool.promotion.dependencies(a,b)

    def test_retired_task_command_leaves_old_history_alone(self):
        self.root.mkdir()
        home = self.root.parent
        state = home / ".skill-roblox-devflow/tasks" / tool.sha(str(self.root).encode())
        state.mkdir(parents=True)
        history = state / "history.json"
        history.write_text('[{"version":"1.2.3"}]')
        result = subprocess.run([sys.executable, "-B", str(tool.ROOT/"installer/setup.py"), "task", "begin"],
                                cwd=self.root, env=dict(os.environ, HOME=str(home), USERPROFILE=str(home)),
                                capture_output=True)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(list(state.iterdir()), [history])
        self.assertEqual(history.read_text(), '[{"version":"1.2.3"}]')

    def draft_case(self):
        release = json.loads((tool.ROOT/"examples/release.json").read_bytes())
        path = "ServerScriptService/Queue"
        flags = dict(AutoCommitScripts=True,RequireCommitConfirmation=True,AutoSaveWithNotes=True)
        live = {k:release[k] for k in ("universe","place","developer","username","environment")}
        live.update(version=release["base"],studioId="session",flags=flags,placeVersion=15)
        return dict(release=release,studioId="session",flags=flags,placeVersion=15,
                    tests="Timer test passed",testsPassed=True,message="Queue: Add timer",
                    drafts=[dict(path=path,before="a"*64,after="b"*64,origin="selected")],
                    evidence=dict(live=live,active=True,idle=True,pending=[path],
                                  shared={path:"a"*64},editor={path:"b"*64}))

    def workflow_case(self):
        data = self.draft_case()
        ev = data["evidence"]
        scan = dict(ev["live"], shared=ev["shared"], editor=ev["editor"],
                    unreadable=[], handover="", architecture="Prior")
        path = data["drafts"][0]["path"]
        release = {k:data["release"][k] for k in ("summary","details","changes","kind","handover")}
        release["architectureNote"] = "Queue owns the countdown."
        return dict(scan=scan, studioId=scan["studioId"], scope={path:"task"},
                    baseline=dict(scan, editor=scan["shared"]),
                    checks={"L2":dict(passed=True,result="Timer passed")}, release=release,
                    message=data["message"], ui=dict(active=True, idle=True, pending=[path]))

    def test_workflow_title_keeps_complete_feature_and_both_changes(self):
        data = self.workflow_case()
        data["release"]["changes"] = [
            dict(category="Fixed",feature="Queue countdown",summary="Fixed the timer."),
            dict(category="Changed",feature="Notification display",summary="Updated labels.")]
        result = tool.workflow(data,self.root,"preview")
        self.assertEqual(result["preview"]["title"],"[ALPHA] v0.1.0 Queue countdown @Example")
        self.assertIn("Updated labels.",result["preview"]["description"])
        plan = result["plan"]
        del plan["release"]["wholeWordTitle"]
        self.assertEqual(tool.draft_preview(plan)[0]["title"],"[ALPHA] v0.1.0 Queue countdown & Notifi @Example")

    def test_workflow_preview_recovery_and_verified_save(self):
        data = self.workflow_case()
        preview = tool.workflow(data,self.root,"preview")
        data["plan"] = preview["plan"]
        token = preview["preview"]["confirmations"]["both"]
        self.assertEqual(tool.workflow_status(self.root)["phase"],"no-pending-receipt")
        self.assertFalse(self.root.exists())
        def run(phase):
            return tool.workflow(data,self.root,phase,"both",token)
        self.assertEqual(run("start")["next"],"commit-once")
        pending = self.root/"pending.json"
        raw = pending.read_bytes()
        self.assertEqual(tool.workflow_status(self.root)["phase"],"verify-commit")
        with self.assertRaisesRegex(ValueError,"phase"):
            run("start")
        self.assertEqual(pending.read_bytes(),raw)
        scan = data["scan"]
        scan["shared"] = scan["editor"]
        data["ui"]["pending"] = []
        record = run("verify-commit")
        self.assertEqual(record["next"],"record-once")
        scan.update(version=record["version"],handover=data["release"]["handover"])
        scan["record"] = dict(version=record["version"],base="0.0.0",linked=True,scopeDigest=record["scopeDigest"],
                              versionApproval=record["versionApproval"],title=preview["preview"]["title"],
                              description=preview["preview"]["description"],
                              changes=json.dumps(tool.release_notes.normalize(data["release"]["changes"])))
        with self.assertRaisesRegex(ValueError,"Architecture"):
            run("verify-version")
        scan["architecture"] += "\n" + data["release"]["architectureNote"]
        scan["record"]["base"] = "0.0.1"
        with self.assertRaisesRegex(ValueError,"base version"):
            run("verify-version")
        scan["record"]["base"] = "0.0.0"
        saved = run("verify-version")
        self.assertEqual(saved["next"],"save-once")
        data["ui"]["history"] = dict(version=17,title=saved["title"],description="",refreshed=True)
        data["saveResult"] = dict(version=17,status="Saved",notesSaved=True)
        with self.assertRaisesRegex(ValueError,"History"):
            run("verify-save")
        data["ui"]["history"]["description"] = saved["description"]
        raw = pending.read_bytes()
        with self.assertRaisesRegex(ValueError,"History"):
            run("verify-save")
        scan["placeVersion"] = 17
        data["saveResult"] = None
        with self.assertRaisesRegex(ValueError,"History"):
            run("verify-save")
        self.assertEqual(pending.read_bytes(),raw)
        scan["placeVersion"] = 15
        data["saveResult"] = dict(version=17,status="Saved",notesSaved=True,location="TeamCreate")
        self.assertEqual(run("verify-save")["metrics"],dict(scripts=1,verifiedSaves=1))
        with self.assertRaises(ValueError):
            run("start")

    def test_workflow_scope_and_test_evidence(self):
        data = self.workflow_case()
        token = tool.workflow(data,self.root,"preview")["preview"]["confirmations"]["both"]
        data["plan"] = tool.workflow(data,self.root,"preview")["plan"]
        data["studioId"] = "another"
        with self.assertRaisesRegex(ValueError,"target"):
            tool.workflow(data,self.root,"start","both",token)
        data["studioId"] = "session"
        for key,value in [("scope",{}),("checks",{"L4":dict(passed=False,result="failed")}),
                          ("checks",{}),("checks",{"L6":{}})]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                tool.workflow(dict(data,**{key:value}), self.root,"preview")
        data["scan"]["unreadable"] = ["Unclear"]
        with self.assertRaisesRegex(ValueError,"unreadable"):
            tool.workflow(data,self.root,"preview")
        self.assertFalse((self.root/"pending.json").exists())

    def test_corrupt_receipts_never_restart_a_commit(self):
        data = self.workflow_case()
        review = tool.workflow(data,self.root,"preview")
        data["plan"] = review["plan"]
        token = review["preview"]["confirmations"]["both"]
        self.root.mkdir()
        receipt = self.root/"pending.json"
        for raw in (b"", b"null", b"{}", b'{"phase":"verify-commit"}', b'{"phase":"unknown"}'):
            receipt.write_bytes(raw)
            with self.subTest(raw=raw):
                with self.assertRaisesRegex(ValueError, "receipt"):
                    tool.workflow_status(self.root)
                with self.assertRaisesRegex(ValueError, "receipt"):
                    tool.workflow(data,self.root,"start","both",token)
                self.assertEqual(receipt.read_bytes(),raw)

    def test_workflow_rejects_stale_baseline_and_disabled_review(self):
        for key, value in (("studioId","old-session"),("architecture","previous"),("handover","old"),
                           ("verifiedAbsent","ServerScriptService/Queue"),("editor",{})):
            data = self.workflow_case()
            data["baseline"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                tool.workflow(data,self.root,"preview")
        for key in ("AutoDetectChanges","PromptAfterChanges"):
            data = self.workflow_case()
            data["scan"]["flags"][key] = False
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,"policy"):
                tool.workflow(data,self.root,"preview")
        self.assertFalse(self.root.exists())

    def test_workflow_distinguishes_existing_and_new_scripts(self):
        data = self.workflow_case()
        path = next(iter(data["scope"]))
        data["baseline"]["editor"] = data["scan"]["editor"]
        with self.assertRaisesRegex(ValueError,"separate review"):
            tool.workflow(data,self.root,"preview")
        data["scope"][path] = "selected"
        self.assertEqual(tool.workflow(data,self.root,"preview")["preview"]["selectedExisting"],[path])
        data["scope"][path] = "task"
        data["baseline"].update(editor={},shared={})
        data["scan"]["shared"][path] = tool.sha(b"")
        with self.assertRaisesRegex(ValueError,"Missing baseline"):
            tool.workflow(data,self.root,"preview")
        data["baseline"]["verifiedAbsent"] = [path]
        self.assertEqual(tool.workflow(data,self.root,"preview")["metrics"]["scripts"],1)
        data["scan"]["flags"]["IncludeNewFiles"] = False
        with self.assertRaisesRegex(ValueError,"excluded"):
            tool.workflow(data,self.root,"preview")

    def test_combined_intake_reads_only_selected_account(self):
        current = dict(schema=1, universe=101, place=202, environment="ALPHA", version="1.0.1",
                       memory={}, rules={}, flags={})
        workspace = self.root/"projects/101/places/202"
        workspace.mkdir(parents=True)
        tool.install(workspace)
        receipts = self.root/".skill-roblox-devflow/drafts/101/202"
        (receipts/"77").mkdir(parents=True)
        (receipts/"77/operation.lock").touch()
        for developer, expected in (("77","legacy-lock"), ("78","no-pending-receipt")):
            result = subprocess.run([sys.executable, "-B", str(tool.ROOT/"installer/setup.py"), "context",
                                     "--universe","101","--place","202","--home",str(self.root),"--developer",developer],
                                    input=tool.encode(current), capture_output=True,
                                    env=dict(os.environ, HOME=str(self.root), USERPROFILE=str(self.root)))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["workflow"]["phase"], expected)
        self.assertFalse((receipts/"78").exists())
        self.assertTrue((receipts/"77/operation.lock").exists())

    def test_context_delta_detects_removal_and_drift(self):
        current = dict(schema=1,universe=101,place=202,environment="ALPHA",version="1.0.1",
                       memory={"Architecture":{"text":"Updated"}},rules={},flags={})
        raw = tool.encode(dict(current, memory={"Old":{}}, rules={"Rules":"Review"}))
        delta = tool.context_delta(raw,current,101,202)
        self.assertEqual(delta["changed"],dict(memory=["Architecture","Old"],rules=["Rules"],flags=[]))
        with self.assertRaises(ValueError):
            tool.context_delta(raw,dict(current,version="1.0.0"),101,202)

    def test_draft_rejects_oversized_release_before_commit(self):
        for field in ("summary", "details", "handover"):
            data = self.draft_case()
            data["release"][field] = "🏁" * 4000
            self.assertIn("both", tool.draft_step(data, self.root)["actions"])
            data["release"][field] += "x"
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                tool.draft_step(data, self.root)
        self.assertFalse(self.root.exists())

    def test_draft_localized_title_and_contributor(self):
        data = self.draft_case()
        data["release"]["language"] = "id"
        preview = tool.draft_step(data, self.root)
        self.assertEqual(preview["title"], "[ALPHA] v0.1.0 Hitung mundur antrean @Example")
        self.assertTrue(preview["description"].endswith("\n\nKontributor\n@Example"))
        data["release"]["changes"][0]["featureId"] = "é" + "X" * 80
        self.assertEqual(tool.draft_step(data, self.root)["title"],
                         "[ALPHA] v0.1.0 " + "X" * 24 + " @Example")
        data["release"]["changes"][0]["featureId"] = "🏁"
        self.assertEqual(tool.draft_step(data, self.root)["title"], "[ALPHA] v0.1.0 Update @Example")

    def test_draft_lock_contention_and_crash_recovery(self):
        self.root.mkdir()
        code = ("import os, sys\nfrom pathlib import Path\nfrom installer.setup import draft_lock\n"
                "with draft_lock(Path(sys.argv[1])):\n    os._exit(17)")
        def other_process():
            return subprocess.run([sys.executable, "-B", "-c", code, str(self.root)],
                                  cwd=tool.ROOT, capture_output=True)
        with tool.draft_lock(self.root):
            blocked = other_process()
            self.assertIn(b"active helper", blocked.stderr)
        receipt = self.root / "pending.json"
        receipt.write_bytes(b'{"phase":"verify-commit"}')
        self.assertEqual(other_process().returncode, 17)
        with tool.draft_lock(self.root):
            self.assertEqual(receipt.read_bytes(), b'{"phase":"verify-commit"}')
        legacy = self.root / "operation.lock"
        legacy.touch()
        with self.assertRaisesRegex(ValueError, "reconcile pending.json"):
            with tool.draft_lock(self.root):
                self.fail("Legacy operation must not be bypassed")
        self.assertTrue(legacy.exists())

    def test_draft_combined_requires_each_live_result(self):
        self.check_combined_save(False)

    def test_team_create_retains_opening_version(self):
        self.check_combined_save(True)

    def check_combined_save(self, stale):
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
        pending = self.root / "pending.json"
        before = pending.read_bytes()
        ev["live"]["placeVersion"] = 16
        with self.assertRaisesRegex(ValueError, "placeVersion"):
            step()
        self.assertEqual(pending.read_bytes(), before)
        ev["live"]["placeVersion"] = 15
        record = step()
        self.assertEqual(record["next"],"record-once")
        self.assertIn("Project.record",record["luau"])
        self.assertIn("game.PlaceVersion == request.placeVersion", record["luau"])
        with self.assertRaises(ValueError):
            step()
        ev["live"]["version"] = record["version"]
        ev.update(version=record["version"],versionApproval=record["versionApproval"],
                  scopeDigest=record["scopeDigest"],linked=True,title="[ALPHA] v0.1.0 Queue countdown @Example",
                  description="Added\n- Added a countdown showing the remaining queue time.\n\nContributors\n@Example")
        before = pending.read_bytes()
        for field, value in (("placeVersion", 16), ("placeVersion", None), ("username", "Another"),
                             ("flags", {})):
            previous = ev["live"][field]
            ev["live"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                step()
            ev["live"][field] = previous
        for field, value in (("title", "[ALPHA] v0.1.0 Unrelated @Example"),
                             ("description", ev["description"] + " EXTRA"),
                             ("description", ev["description"].replace("@Example", "@Another"))):
            previous = ev[field]
            ev[field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "exact approved"):
                step()
            ev[field] = previous
        self.assertEqual(pending.read_bytes(), before)
        self.assertEqual(step()["next"],"save-once")
        with self.assertRaisesRegex(ValueError,"Version History"):
            step()
        ev.update(saved=True,placeVersion=16)
        ev["live"]["placeVersion"]=16
        ev["title"] += " EXTRA"
        with self.assertRaisesRegex(ValueError, "exact approved"):
            step()
        ev["title"] = preview["title"]
        if stale:
            ev["live"]["placeVersion"] = 15
            ev["placeVersion"] = 18
            result = dict(status="Saved", notesSaved=True, version=18)
            before = pending.read_bytes()
            for bad in (None, {}, dict(result, version=17), dict(result, status="Failed"),
                        dict(result, notesSaved=False), dict(result, notesTruncated=True)):
                ev["saveResult"] = bad
                with self.subTest(result=bad), self.assertRaisesRegex(ValueError, "Version History"):
                    step()
            ev["saveResult"] = result
            ev["live"]["placeVersion"] = 17
            with self.assertRaisesRegex(ValueError, "Version History"):
                step()
            self.assertEqual(pending.read_bytes(), before)
            ev["live"]["placeVersion"] = 15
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

    def test_device_check_reports_missing_files_without_writing(self):
        args = [sys.executable, "-B", str(tool.ROOT/"installer/setup.py"), "check",
                "--home", str(self.root), "--universe", "101", "--place", "202"]
        result = subprocess.run(args, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"Workspace manifest missing", result.stderr)
        self.assertFalse(self.root.exists())
        workspace = self.root / "projects/101/places/202"
        tool.install(workspace)
        missing = workspace / ".agents/skills/skill-roblox-devflow/SKILL.md"
        missing.unlink()
        result = subprocess.run(args, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b".agents/skills/skill-roblox-devflow/SKILL.md", result.stderr)
        self.assertNotIn(b"AGENTS.md", result.stderr)
        self.assertFalse(missing.exists())

    def test_workspace_version_preflight(self):
        tool.install(self.root)
        manifest = self.root / ".agents/skills/skill-roblox-devflow/manifest.json"
        receipt = self.root / ".skill-roblox-devflow/managed.json"
        for version in ("2.0.0", "99.10.0"):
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

    def scoped_promotion(self):
        data = self.promotion_fixture()
        path = "ServerStorage/Temporary"
        live = data["objects"][0]["path"]
        src = data["source"]
        src["version"] = "0.1.2"
        src["entries"].append(dict(base="0.1.1", version="0.1.2", author="Three", userId=3,
            changes=[dict(feature="Cleanup", summary="Removed temporary module"),
                     dict(feature="Controller", summary="Added controller", featureId="Pengendali",
                          summaryId="Menambahkan pengendali")]))
        data["absentObjects"] = [dict(path=path, source="absent", destination="absent")]
        data["changePaths"] = {"0.1.0":[[path]], "0.1.1":[[path]], "0.1.2":[[path], [live]]}
        return data

    def test_promotion_excludes_verified_absent_history(self):
        data = self.scoped_promotion()
        plan = lambda: tool.promotion.plan(data, tool.semver, tool.check_ids)
        preview = plan()
        self.assertEqual(preview["title"], "[BETA] v0.1.2 Controller")
        self.assertEqual(preview["description"],
                         "ALPHA → BETA  v0.0.0 → v0.1.2\n\nAdded\n- Added controller\n\nContributors\n@Three")
        self.assertEqual(preview["versions"], ["0.1.0", "0.1.1", "0.1.2"])
        self.assertEqual(preview["excludedAbsentPaths"], ["ServerStorage/Temporary"])
        self.assertEqual(preview["diff"], {"ServerScriptService/QueueController":"add"})
        self.assertEqual([c["feature"] for c in json.loads(preview["changeRecord"])], ["Controller"])
        data["language"] = "id"
        self.assertIn("Menambahkan pengendali", plan()["description"])
        data["language"] = "en"
        data["source"]["entries"][0]["changes"][0]["summary"] = "Added corrected fixture"
        changed = plan()
        self.assertNotEqual(changed["sourceDigest"], preview["sourceDigest"])
        self.assertNotEqual(changed["confirmation"], preview["confirmation"])
        del data["changePaths"], data["absentObjects"]
        self.assertIn("Removed temporary module", plan()["description"])

    def test_promotion_rejects_incomplete_or_conflicting_path_evidence(self):
        for case in ("missing", "partial", "mixed", "unknown", "overlap", "present", "not_removed", "uncovered"):
            with self.subTest(case=case), self.assertRaises(ValueError):
                data = self.scoped_promotion()
                groups = data["changePaths"]["0.1.2"]
                if case == "missing":
                    del data["changePaths"]["0.1.0"]
                elif case == "partial":
                    groups.pop()
                elif case == "mixed":
                    groups[0].extend(groups[1])
                elif case == "unknown":
                    groups[0] = ["ServerStorage/Unknown"]
                elif case == "overlap":
                    data["absentObjects"][0]["path"] = data["objects"][0]["path"] + "/Child"
                elif case == "present":
                    data["absentObjects"][0]["destination"] = "b"*64
                elif case == "not_removed":
                    data["source"]["entries"][-1]["changes"][0]["category"] = "Changed"
                else:
                    data["objects"].append(dict(path="Workspace/Other", source="c"*64, destination="absent"))
                tool.promotion.plan(data, tool.semver, tool.check_ids)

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

    def test_promotion_stale_session_matches_reopened_receipt(self):
        data = self.promotion_fixture()
        backup = self.root.parent / "prior.rbxlx"
        backup.write_bytes(b'<roblox version="4"><Item class="Workspace"/></roblox>')
        data["backupSha256"] = tool.sha(backup.read_bytes())
        preview = tool.promotion.plan(data, tool.semver, tool.check_ids)
        entry = dict(version=preview["version"], base=preview["base"], userId=303, author="Promoter",
                     changes=json.loads(preview["changeRecord"]), approval=preview["confirmation"],
                     **{key:preview[key] for key in ("title","description","contributors","sourceDigest")})
        live = dict(data["destination"], version=preview["version"], entries=[entry])
        history = dict(placeVersion=8, title=entry["title"], description=entry["description"])
        result = dict(status="Saved", location="TeamCreate", version=8, notesSaved=True)
        data["evidence"] = dict(live=live, versionHistory=history, saveResult=result)
        args = [sys.executable, "-B", str(tool.ROOT / "installer/setup.py"), "verify-promotion",
                "--universe", "102", "--place", "204"]
        missing = subprocess.run(args, input=tool.encode(data), capture_output=True)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn(b"--backup", missing.stderr)
        args.extend(["--backup", str(backup)])
        receipt = json.loads(subprocess.check_output(args, input=tool.encode(data)))
        self.assertTrue(receipt["verified"])
        self.assertEqual(receipt["placeVersion"], 8)
        self.assertEqual(live["placeVersion"], 5)
        live["placeVersion"] = 8
        del data["evidence"]["saveResult"]
        self.assertEqual(json.loads(subprocess.check_output(args, input=tool.encode(data))), receipt)

    def test_stale_promotion_requires_independent_consistent_evidence(self):
        data = self.promotion_fixture()
        preview = tool.promotion.plan(data, tool.semver, tool.check_ids)
        entry = dict(version=preview["version"], base=preview["base"], userId=303,
                     changes=json.loads(preview["changeRecord"]), approval=preview["confirmation"],
                     **{key:preview[key] for key in ("title","description","contributors","sourceDigest")})
        live = dict(data["destination"], version=preview["version"], entries=[entry])
        history = dict(placeVersion=8, title=entry["title"], description=entry["description"])
        result = dict(status="Saved", location="TeamCreate", version=8, notesSaved=True)
        verify = lambda: tool.promotion.verify(data, preview, tool.check_ids)
        for bad in (None, {}, dict(result, location="Local"), dict(result, version=7),
                    dict(result, version=8.0), dict(result, status="Failed"),
                    dict(result, notesSaved=False), dict(result, notesTruncated=True)):
            data["evidence"] = dict(live=live, versionHistory=history, saveResult=bad)
            with self.subTest(result=bad), self.assertRaises(ValueError):
                verify()
        data["evidence"]["saveResult"] = result
        for target, key, value in ((live, "placeVersion", 7), (live, "placeVersion", 4),
                                   (history, "title", "Other"), (history, "description", "Other"),
                                   (history, "placeVersion", 8.0), (entry, "approval", "f"*64),
                                   (preview, "manualSave", True)):
            previous, target[key] = target[key], value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                verify()
            target[key] = previous
        result["version"] = history["placeVersion"] = live["placeVersion"]
        with self.assertRaises(ValueError):
            verify()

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
            mode = "local managed = true\n" if source == paired else "local managed = false\n"
            script.write_text(mode + fixture.replace("-- INSERT_PLUGIN", source), encoding="utf-8")
            subprocess.run(["luau", str(script)], check=True, timeout=10)

    @unittest.skipUnless(shutil.which("luau-compile"), "install Luau CLI for compile checks")
    def test_compile_plugin_and_commands(self):
        request = json.loads((tool.ROOT / "examples/release.json").read_bytes())
        request.update(verified=True,scopeDigest="a"*64,details='Bukti: "berhasil" \\n 🏁')
        paths = list((tool.ROOT / "studio-plugin/src").glob("*.luau"))
        scan = self.root.parent/"draft-scan.luau"
        scan.write_text(tool.draft_scan(101,202,['ServerScriptService/Queue "試"']),encoding="utf-8")
        paths.append(scan)
        for name, data in (("record",request),("snapshot",None),("history",None)):
            path = self.root.parent / (name+".luau")
            token = json.loads(tool.studio_command(101,202,data))["confirmation"] if data else None
            path.write_text(tool.studio_command(101,202,data,history=name=="history",confirm=token),encoding="utf-8")
            paths.append(path)
        subprocess.run(["luau-compile","--null",*paths],check=True)
