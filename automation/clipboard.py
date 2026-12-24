"""Paired DevFlow companion. The separate --places mode enables Studio switching."""
import base64
from contextlib import contextmanager
import io
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from zipfile import BadZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bootstrap"))
import update


def console_flags():
    return subprocess.CREATE_NO_WINDOW if os.name=="nt" and sys.executable.lower().endswith("pythonw.exe") else 0


@contextmanager
def studio_connection():
    """Bound the lifetime of one operation, including all its Studio readbacks."""
    cwd = None
    if sys.platform == "darwin":
        command = ["/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP"]
    elif os.name == "nt":
        # Keep profile paths (including spaces and cmd metacharacters) out of /c.
        cwd = Path(os.environ["LOCALAPPDATA"]) / "Roblox"
        command = [str(Path(os.environ["SystemRoot"])/"System32/cmd.exe"), "/d", "/c", r".\mcp.bat"]
    else:
        raise ValueError("Studio requires macOS or Windows.")
    # EOF can terminate StudioMCP before an asynchronous open/close sends its reply.
    with subprocess.Popen(command, cwd=cwd, creationflags=console_flags(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as process:
        deadline = threading.Timer(80, process.kill)
        deadline.start()
        try:
            sequence = 0
            def send(method,params=None):
                nonlocal sequence
                message = dict(method=method)
                if params is not None:
                    sequence += 1
                    message.update(id=sequence,params=params)
                process.stdin.write((json.dumps(dict(message,jsonrpc="2.0"))+"\n").encode())
                process.stdin.flush()
                if params is None:
                    return
                for line in process.stdout:
                    response = json.loads(line)
                    if response.get("id")==sequence:
                        break
                else:
                    raise ValueError("Studio MCP disconnected. Inspect Studio before continuing.")
                reply = response.get("result",{})
                if not reply or reply.get("isError"):
                    raise ValueError(f"Studio could not complete {params.get('name',method)}. Check the Studio window.")
                return reply

            def call(name, **args):
                reply = send("tools/call",dict(name=name,arguments=args))
                if name == "capture_plugin_gui":
                    image = reply["content"][0]
                    if image.get("mimeType") != "image/png":
                        raise ValueError("Unsupported Studio capture.")
                    from PIL import Image
                    return Image.open(io.BytesIO(base64.b64decode(image["data"],validate=True)),formats=["PNG"])
                text = reply["content"][0]["text"]
                if name in ("list_plugin_guis","list_plugin_actions","open_plugin","user_mouse_input"):
                    return text
                return json.loads(text)

            send("initialize",dict(protocolVersion="2025-06-18", capabilities={},
                 clientInfo=dict(name="DevFlow",version=update.device.VERSION)))
            send("notifications/initialized")
            yield call
        finally:
            deadline.cancel()
            try:
                process.communicate(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()


def studio_call(name, **args):
    with studio_connection() as call:
        return call(name,**args)


def studios(call=None):
    # Reconnecting Studio instances can briefly omit mode. Repeat only discovery.
    for _ in range(3):
        sessions = (call or studio_call)("list_roblox_studios")["studios"]
        if all(s.get("mode") for s in sessions):
            return {s["id"]: s for s in sessions}
        time.sleep(0.2)
    raise ValueError("Studio is reconnecting. Inspect the current windows.")


def positive(value):
    if type(value) is not int or not 0 < value < 2**53:
        raise ValueError("Invalid Studio ID.")
    return value


class PlacePicker:
    """Only offer Studio-provided choices. Never take destination IDs from HTTP."""
    def __init__(self):
        self.options = {}
        self.dialogs = set()

    def save_dialog(self, user, marker):
        if marker=="-" or marker in self.dialogs:
            raise ValueError("Missing or already used Save Experience request.")
        self.dialogs.add(marker)
        sessions = studios()
        source = requesting_window(sessions,user,"Save",marker)
        name = sessions[source].get("file") or sessions[source].get("name")
        if (not name or not name.isprintable() or any(c in name for c in "/\\")
                or sum((v.get("file") or v.get("name")) == name for v in sessions.values())!=1):
            raise ValueError("Cannot identify a unique local place.")
        request_save_menu(name)
        return dict(requested=True)

    def offer(self, action):
        ticket = secrets.token_hex(16)
        self.options[ticket] = (time.monotonic()+300, action)
        return ticket

    def select(self, ticket, user):
        now = time.monotonic()
        self.options = {k:v for k,v in self.options.items() if v[0] > now}
        if ticket == "owners":
            starts = [k for k,v in studios().items() if v["mode"] == "Unavailable"]
            if len(starts) != 1:
                raise ValueError("Keep one separate Studio window on the Start Page.")
            action = (user, starts[0], "groups", None, None, 0)
        else:
            if ticket not in self.options:
                raise ValueError("Selection expired. Start again.")
            _, action = self.options[ticket]
        account, start, source, owner, universe, index = action
        if account != user:
            raise ValueError("Studio account changed.")
        if source == "open":
            del self.options[ticket]
            return action
        if len(self.options) > 4000:
            raise ValueError("Too many pending choices. Restart the picker.")
        fields = {}
        if source == "group":
            fields["group_id"] = owner
        elif source == "universe_places":
            fields["universe_id"] = universe
        result = studio_call("list_place", studio_id=start, source=source, page_index=index,
                             page_size=25, **fields)
        items = []
        def add(label, kind, group=None, experience=None, page=0):
            items.append(dict(label=label, ticket=self.offer((user,start,kind,group,experience,page))))
        if source == "groups" and index == 0:
            add("My experiences", "mine")
        for item in result["results"]:
            name = item["name"]
            if source == "groups":
                group = positive(item["group_id"])
                add(f"{name} · {group}", "group", group)
            elif source in ("mine","group"):
                uid = positive(item["universe_id"])
                add(f"{name} · {uid}", "universe_places", owner, uid)
            else:
                if positive(item["universe_id"]) != universe:
                    raise ValueError("Studio returned a different experience.")
                place = positive(item["place_id"])
                add(f"{name} · {place}", "open", owner, universe, place)
        return dict(items=items, more=self.offer((*action[:5],index+1)) if result["has_more"] else "")


def request_save_menu(name):
    """Open only the native menu. No modal fields or confirmation buttons."""
    device = update.device
    windows = sys.platform=="win32"
    if not windows and sys.platform!="darwin":
        raise ValueError("Choose File → Save to Roblox in Studio.")
    helper = "automation/windows/Commit.ps1" if windows else "automation/macos/Commit.js"
    root = Path(__file__).resolve().parents[1]
    manifest = root / device.SKILL / "manifest.json"
    if not manifest.is_file():
        manifest = root / "manifest.json"
    source = (root / helper).read_bytes()
    if device.sha(source)!=json.loads(manifest.read_bytes())["sha256"][helper]:
        raise ValueError("Review the desktop helper checksum.")
    if windows:
        shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        command = [str(shell),"-NoProfile","-NonInteractive","-Mta","-File",str(root / helper),
                   "-Mode","experience","-WindowTitle",name]
    else:
        command = ["/usr/bin/osascript","-l","JavaScript","-","experience",name]
    result = subprocess.run(command,input=None if windows else source,capture_output=True,timeout=12,
                            creationflags=console_flags())
    if result.returncode or result.stdout.strip()!=b"DIALOG REQUESTED":
        raise ValueError("Inspect Studio. If no dialog appeared, use File → Save to Roblox.")


def requesting_window(before,user,operation,marker):
    matches = []
    for sid, info in before.items():
        if info["mode"] != "Edit" or info.get("persistedToCloud") is not False:
            continue
        guis = studio_call("list_plugin_guis", studio_id=sid)
        if any(line.startswith("- plugin_gui_id: edit_user_SkillRobloxDevFlow.rbxmx_DevFlow"+operation+marker+
                               " | plugin: SkillRobloxDevFlow.rbxmx | dataModel: Edit | type: Local")
               for line in guis.splitlines()):
            matches.append(sid)
    if len(matches) != 1:
        raise ValueError("Cannot identify the requesting window. Keep the picker visible.")
    source = matches[0]
    identity = studio_call("execute_luau", studio_id=source, datamodel_type="Edit",
        code='return {user=game:GetService("StudioService"):GetUserId(),place=game.PlaceId,universe=game.GameId,edit=game:GetService("RunService"):IsEdit()}')
    if identity != dict(user=user, place=0, universe=0, edit=True):
        raise ValueError("Source account or place changed.")
    return source


def switch_place(action, marker):
    user, start, _, owner, universe, place = action
    before = studios()
    if before.get(start,{}).get("mode") != "Unavailable":
        raise ValueError("The catalog window changed.")
    if any(s.get("placeId")==place for s in before.values()):
        raise ValueError("This place is already open in Studio.")
    source = requesting_window(before,user,"Open",marker)
    if studio_call("close_place", studio_id=source).get("closed") is not True:
        raise ValueError("Source did not close. Check the Studio save prompt.")
    open_after_close(set(before)-{source}, start, universe, place)


def open_after_close(others, start, universe, place):
    # Give the source time to reconnect before using the original catalog.
    for _ in range(20):
        after = studios()
        candidates = set(after)-others
        if not others <= set(after) or len(candidates)>1 or after[start]["mode"]!="Unavailable":
            raise ValueError("Other Studio windows changed. Open the place manually.")
        if any(s.get("placeId")==place for s in after.values()):
            raise ValueError("This place is already open in Studio.")
        if candidates:
            current = next(iter(candidates))
            if after[current]["mode"] == "Unavailable":
                break
        time.sleep(0.2)
    else:
        if candidates or any(s["mode"]=="Unavailable" for k,s in after.items() if k!=start):
            raise ValueError("Cannot verify the original window. Open the place manually.")
        current = start
        print("Original window closed. Opening in the picker’s Start Page.", flush=True)
    opened = studio_call("open_place", studio_id=current, universe_id=universe, place_id=place)
    if opened.get("opened") is not True:
        raise ValueError("Open not confirmed. Inspect Studio before continuing.")
    target = opened.get("studio_id",current)
    if target in others and target != current:
        raise ValueError("Unexpected Studio window. Inspect Studio.")
    for _ in range(25):
        item = studios().get(target,{})
        if item.get("mode")=="Edit":
            if (item.get("universeId"),item.get("placeId")) != (universe,place):
                raise ValueError("Unexpected destination. Inspect Studio.")
            return
        time.sleep(0.3)
    raise ValueError("Open requested. Verify the destination in Studio.")


SETTINGS = "edit_builtin_GameSettings.rbxm_GameSettingsPlugin"
DEVFLOW_GUI = "edit_user_SkillRobloxDevFlow.rbxmx_SkillRobloxDevFlowSetupV2"


def has_sync_marker(image, marker):
    """Match the single-use mint strip inside the requesting DevFlow widget."""
    if image.size[0]<276 or image.size[1]<44:
        return False
    image = image.convert("RGB")
    for i,char in enumerate(marker):
        r,g,b = image.getpixel((23+i*8,42))
        if abs(r-56)>2 or abs(g-(120+7*int(char,16)))>2 or abs(b-168)>2:
            return False
    return True


# Exact English dark-theme Studio controls, not text, IDs or experience content.
SWITCHES = {
    "55d04cbca2dc2ce47c300f2eca60489753cc804c9e609b89908db6c904469ea6": True,
    "d457e8070b568fd3bad7d940a131e2e08c793301a3bb04058d5f276dc61226e3": False,
}


def settings_snapshot(image, dirty=False):
    if image.size != (960,600):
        raise ValueError("Unsupported Experience Settings size.")
    image = image.convert("RGB")
    def digest(box):
        return update.device.sha(image.crop(box).tobytes())
    if (digest((10,6,180,44)) != "24fd8b26512393ff4493b3f1a9ef4bc22d75c85c74c444f30cabcd92447dc103"
            or digest((215,367,405,501)) != "07a210e2694f0c4ed90645d9caad99797c1f081be63cf7ab2ad26bed72162a0e"):
        raise ValueError("Cannot verify Basic Info and both labels.")
    boxes = [(430,378,470,402),(430,468,470,492)]
    states = tuple(SWITCHES.get(digest(box)) for box in boxes)
    save = (800,550,924,585)
    expected_save = ("2462e6d96a2699093e8f7ccc6d1a0615946a2235a81caa8801ecf90ddfd22008" if dirty else
                     "a0dfcab051c3dfd35b1d3804320ca27b29b729aa85a6136a4af2e1a8340d05a3")
    if None in states or digest(save) != expected_save:
        raise ValueError("Unrecognized switches or unexpected Save state.")
    # Drafts changes replace the caption with Studio's restart warning,
    # increasing the scroll range without moving either switch.
    caption = (420,501,940,534)
    if dirty and digest(caption) not in (
            "96f9ca32d77180c1c3984501bbc8bffc2fd77c57afd47d424df8c88bd07043a0",
            "bd61da165e3088270b6d058e8780a8fc5d04fabf59b1a65f5c7f61400300fadc"):
        raise ValueError("Unrecognized settings warning.")
    # Include the one-pixel right/bottom edges of the button and caption.
    for box in boxes+[(800,550,925,585),(420,501,940,535),(950,0,960,535)]:
        image.paste(0,box)
    return states,update.device.sha(image.tobytes())


class Collaboration:
    """One read or one compare-and-set, no persisted screenshots or retries of clicks."""
    def __init__(self):
        self.used = set()

    def request(self, text, call=None):
        call = call or studio_call
        user,universe,place,marker,operation,expected = text.split()
        ids = tuple(positive(int(v)) for v in (user,universe,place))
        if not re.fullmatch("[0-9a-f]{32}",marker) or marker in self.used:
            raise ValueError("Expired request.")
        if operation == "read":
            if expected != "-":
                raise ValueError("Unexpected state.")
        elif not re.fullmatch("(team|drafts)[01]",operation) or not re.fullmatch("[01]{2}",expected):
            raise ValueError("Invalid switch.")
        self.used.add(marker)
        targets = [sid for sid,v in studios(call).items() if v.get("mode")=="Edit"
                   and (v.get("universeId"),v.get("placeId"))==ids[1:]]
        if len(targets)!=1:
            raise ValueError("Ambiguous Studio target.")
        sid = targets[0]
        def verify(opened):
            identity = call("execute_luau",studio_id=sid,datamodel_type="Edit",
                code='return {user=game:GetService("StudioService"):GetUserId(),place=game.PlaceId,universe=game.GameId,edit=game:GetService("RunService"):IsEdit()}')
            guis = call("list_plugin_guis",studio_id=sid)
            token = ("- plugin_gui_id: "+DEVFLOW_GUI+
                     " | plugin: SkillRobloxDevFlow.rbxmx | dataModel: Edit | type: Local")
            if (identity != dict(user=ids[0],universe=ids[1],place=ids[2],edit=True)
                    or token not in guis.splitlines() or (SETTINGS in guis)!=opened
                    or not has_sync_marker(call("capture_plugin_gui",studio_id=sid,plugin_gui_id=DEVFLOW_GUI),marker)):
                raise ValueError("Check account, requesting window and existing settings.")
        def snapshot(dirty=False):
            return settings_snapshot(call("capture_plugin_gui",studio_id=sid,plugin_gui_id=SETTINGS),dirty)
        def click(x,y):
            actions = [dict(action="mouseButtonClick",mouse_button="left",x=x,y=y)]
            if x==450:
                actions.append(dict(action="moveTo",x=590,y=350))
            if call("user_mouse_input",studio_id=sid,plugin_gui_id=SETTINGS,
                           datamodel_type="Edit",actions=actions)!="Success":
                raise ValueError("Inspect Studio. Do not repeat the action.")
        def open_clean():
            verify(False)
            call("open_plugin",studio_id=sid,plugin_id="GameSettings",
                        data_model="Standalone",plugin_type="Feature",item_id="Toggle",open=True)
            # Only repeat captures while Basic Info is loading, never an action.
            for delay in (.04,.08,.12,.2,.3,.4,.6,.8):
                time.sleep(delay)
                try:
                    return snapshot()
                except ValueError:
                    pass
            raise ValueError("Cannot verify Experience Settings. Inspect Studio.")
        states,base = open_clean()
        current = "".join(str(int(v)) for v in states)
        if operation!="read" and expected==current:
            index = int(operation.startswith("drafts"))
            desired = operation.endswith("1")
            if states[index]!=desired and (not index or states[0]):
                verify(True)
                if snapshot()!=(states,base):
                    raise ValueError("Settings changed.")
                click(450,480 if index else 390)
                changed = list(states)
                changed[index] = desired
                verify(True)
                if snapshot(True)!=(tuple(changed),base):
                    raise ValueError("Unexpected edits. Inspect Studio.")
                click(865,567)
                for delay in (.05,.1,.2,.4,.8):
                    time.sleep(delay)
                    if SETTINGS not in call("list_plugin_guis",studio_id=sid):
                        break
                else:
                    raise ValueError("Save pending. Inspect Studio before continuing.")
                states,base = open_clean()
        if snapshot()!=(states,base):
            raise ValueError("Settings changed during verification.")
        click(710,567)  # Cancel only our clean readback window.
        return dict(team=states[0],drafts=states[1])


def copy_prompt(text):
    """Write plain text via stdin only. Never inspect the current clipboard."""
    if sys.platform == "darwin":
        subprocess.run(["/usr/bin/pbcopy"], input=text.encode("utf-8"), timeout=4,
                       env={**os.environ, "LC_ALL": "en_US.UTF-8"}, check=True, capture_output=True)
    elif sys.platform == "win32":
        shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        command = ("$ErrorActionPreference='Stop'; "
                   "$bytes=[Convert]::FromBase64String([Console]::In.ReadToEnd()); "
                   "Set-Clipboard -Value ([Text.Encoding]::UTF8.GetString($bytes))")
        subprocess.run([str(shell), "-NoProfile", "-NonInteractive", "-STA", "-Command", command],
                       input=base64.b64encode(text.encode("utf-8")), timeout=5,
                       check=True, capture_output=True, creationflags=console_flags())
    else:
        raise OSError("Manual copy required.")


class UpdateHandler(BaseHTTPRequestHandler):
    timeout = 4

    def log_message(self, *args):
        pass  # No logging of headers or URLs.

    def do_POST(self):
        key = self.server.pairing
        picker = getattr(self.server, "picker", None)
        port = self.server.server_port
        collaboration = getattr(self.server,"collaboration",None)
        if (self.path not in ("/v1/copy", "/v1/collaboration" if collaboration else "/v1/places" if picker else "/v1/update")
                or self.headers.get_all("Host") not in ([f"localhost:{port}"], [f"127.0.0.1:{port}"])
                or "Origin" in self.headers or "Transfer-Encoding" in self.headers
                or not secrets.compare_digest(self.headers.get("X-DevFlow-Key", "").encode(), key[:32].encode())):
            self.send_error(403)
            return
        try:
            if abs(time.time() - int(self.headers.get("X-DevFlow-Time", "0"))) > 15:
                raise ValueError
            size = int(self.headers.get("Content-Length", "0"))
            if not 1 <= size <= 2048:
                raise ValueError
            raw = self.rfile.read(size)
            text = raw.decode("utf-8")
            if len(raw) != size or not text.isprintable():
                raise ValueError
            if self.path == "/v1/copy":
                return self.copy_request(text, key[32:])
            if collaboration:
                try:
                    with studio_connection() as call:
                        result = collaboration.request(text,call)
                except (ValueError,OSError,KeyError,TypeError,IndexError,subprocess.SubprocessError):
                    result = dict(error="Inspect Studio before continuing.")
                return self.reply(result,key[32:])
            if picker:
                user, ticket, marker = text.split(" ")
                if ticket == "connect" and marker == "-":
                    positive(int(user))
                    session = hasattr(self.server, "expires")
                    if session:
                        self.server.expires = time.monotonic() + 60
                        self.server.connected = True
                    return self.reply(dict(places=True, session=session, appearance=update.install.system_appearance()),key[32:])
                if hasattr(self.server, "expires") and (
                        not self.server.connected or time.monotonic() >= self.server.expires):
                    raise ValueError
                if not re.fullmatch("owners|save|[0-9a-f]{32}", ticket) or not re.fullmatch("-|[0-9a-f]{32}",marker):
                    raise ValueError
                return self.places(picker,positive(int(user)),ticket,marker,key[32:])
            version, digest, scope = text.split(" ")
            if scope not in ("all", "global", "download", "install-all", "install-global"):
                raise ValueError
        except ValueError:
            self.send_error(400)
            return
        try:
            if scope == "download":
                update.download_only(Path.home(), version, digest)
                result = f"downloaded:{version}:"
            else:
                base = update.device.default_home() if scope in ("all", "install-all") else None
                count = update.update(Path.home(), version, digest, base, downloaded=scope.startswith("install-"))
                result = f"updated:{version}:{count}:"
        except (OSError, ValueError, TypeError, KeyError, BadZipFile) as exc:
            print(f"Update stopped: {exc}", flush=True)
            self.send_error(503)
            return
        self.send_response(200)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write((result + key[32:]).encode())

    def copy_request(self, text, proof):
        # One short-lived ticket per click. A clipboard request never authorizes a place operation.
        now = time.monotonic()
        if text == "prepare":
            ticket = secrets.token_hex(16)
            self.server.pending_copy = (ticket, now + 5)
            return self.reply(dict(ticket=ticket), proof)
        ticket, _, prompt = text.partition(" ")
        expected, expires = getattr(self.server, "pending_copy", ("", 0))
        if (now >= expires or not secrets.compare_digest(ticket.encode(), expected.encode())
                or not prompt.startswith(("Load skill-roblox-devflow. ", "Muat skill-roblox-devflow. "))):
            return self.send_error(403)
        del self.server.pending_copy
        try:
            copy_prompt(prompt)
        except (OSError, KeyError, subprocess.SubprocessError):
            return self.reply(dict(copied=False), proof)
        self.reply(dict(copied=True), proof)

    def places(self, picker, user, ticket, marker, proof):
        try:
            result = picker.save_dialog(user,marker) if ticket=="save" else picker.select(ticket,user)
            if isinstance(result,tuple):
                if marker=="-":
                    raise ValueError("Missing window marker.")
                switch_place(result,marker)
                result = dict(opened=True)
                print("Selected place opened and verified.",flush=True)
        except (ValueError, OSError, KeyError, TypeError, IndexError, subprocess.SubprocessError) as exc:
            message = str(exc) if type(exc) is ValueError else "Studio unavailable. Inspect the current window."
            print("Picker stopped:",message,flush=True)
            result = dict(error=message)
        self.reply(result,proof)

    def reply(self,result,proof):
        try:
            self.send_response(200)
            self.send_header("Content-Type","application/json")
            self.send_header("Cache-Control","no-store")
            self.end_headers()
            self.wfile.write(json.dumps(dict(result,proof=proof)).encode())
        except OSError:
            pass  # Successfully closing the source also closes its plugin request.


def serve_session(server, initial_timeout=180, enabled=None):
    # Wait for an explicit connection, then require a live, opted-in plugin.
    server.connected = False
    server.expires = time.monotonic() + initial_timeout
    server.timeout = 1
    while time.monotonic() < server.expires and (enabled is None or enabled()):
        server.handle_request()


LABEL = "com.skill-roblox-devflow.places"
ON_DEMAND = ("127.0.0.1", 48764)


def windows_command():
    python = Path(sys.executable).with_name("pythonw.exe")
    helper = Path(__file__).resolve()
    command = f'"{python}" -B "{helper}" --windows-launcher'
    if len(command.encode("utf-16-le")) > 520:
        raise ValueError("Windows startup command exceeds 260 characters. Use a shorter installation path.")
    return python, command


def windows_enabled():
    return update.install.windows_launcher() == windows_command()[1]


def windows_worker(listener):
    # Re-read the verified installation after upgrades. No pairing key in the startup entry.
    state = json.loads((Path.home()/".skill-roblox-devflow/installation.json").read_bytes())
    verify_installed_helper(state)
    key = state.get("clipboardKey")
    if not isinstance(key,str) or not re.fullmatch("[0-9a-f]{64}",key):
        raise ValueError("Missing device pairing.")
    serve_activated(listener,key,windows_enabled)


def watch_requests(listener, enabled, worker):
    import multiprocessing
    import select

    # The parent keeps the port reserved. Only one child accepts requests at a time.
    context = multiprocessing.get_context("spawn")
    while enabled():
        if not select.select([listener],[],[],2)[0]:
            continue
        child = context.Process(target=worker,args=(listener,))
        child.start()
        child.join()
        failed = child.exitcode != 0
        child.close()
        if failed:
            raise ValueError("Companion exited unexpectedly. Check the managed installation.")


def windows_listener():
    import socket
    listener = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    try:
        listener.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        listener.bind(ON_DEMAND)
        listener.listen()
        return listener
    except OSError:
        listener.close()
        raise


@contextmanager
def windows_marker(name, *, probe=False):
    """Session-local lifetime marker. Probes must never create a ready marker."""
    import ctypes
    from ctypes import wintypes

    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.CloseHandle.argtypes = [wintypes.HANDLE]
    api.CloseHandle.restype = wintypes.BOOL
    if probe:
        api.OpenMutexW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
        api.OpenMutexW.restype = wintypes.HANDLE
        handle = api.OpenMutexW(0x00100000, False, name)  # SYNCHRONIZE
        if not handle and ctypes.get_last_error() == 2:  # ERROR_FILE_NOT_FOUND
            yield False
            return
    else:
        api.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
        api.CreateMutexW.restype = wintypes.HANDLE
        ctypes.set_last_error(0)
        handle = api.CreateMutexW(None, False, name)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if not probe and ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            raise ValueError("DevFlow launcher operation already in progress. Retry after it finishes.")
        yield True
    finally:
        api.CloseHandle(handle)


def windows_ready_name(command):
    return "Local\\DevFlow.Places.Ready." + update.device.sha(command.encode("utf-8"))


def windows_ready(command):
    with windows_marker(windows_ready_name(command), probe=True) as ready:
        return ready


def wait_for_launcher(process, command, timeout=5):
    deadline = time.monotonic() + timeout
    while process.poll() is None:
        if windows_ready(command) and process.poll() is None:
            return
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise ValueError("Windows launcher readiness timed out. Check localhost:48764.")
        time.sleep(min(0.05, remaining))
    raise ValueError("Windows launcher exited during startup. Check localhost:48764.")


def configure_windows(enable):
    # Serialize the registry check, launch and rollback across setup processes.
    with windows_marker("Local\\DevFlow.Places.Setup"):
        configure_windows_locked(enable)


def configure_windows_locked(enable):
    import winreg

    install = update.install
    python, command = windows_command()
    previous = install.windows_launcher()
    if previous is not None and previous != command:
        raise ValueError("Windows startup entry differs. Inspect it before changing it.")
    if not enable:
        if previous is not None:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,install.WINDOWS_RUN,0,winreg.KEY_SET_VALUE) as key:
                if windows_enabled():
                    winreg.DeleteValue(key,install.WINDOWS_LAUNCHER)
        print("DevFlow startup disabled. The launcher exits after pending requests finish.")
        return
    if not python.is_file():
        raise ValueError("pythonw.exe not found next to Python. Use --places-session instead.")
    if previous is not None and windows_ready(command):
        print("Already registered. Windows launcher is listening. Check the connection in Studio.")
        return
    try:
        with windows_listener():
            pass
    except OSError as exc:
        if getattr(exc,"winerror",None) in (10013,10048):
            raise ValueError("Cannot verify the listener on localhost:48764. Check for a port conflict or an older launcher.") from exc
        raise
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,install.WINDOWS_RUN,0,winreg.KEY_SET_VALUE) as key:
        if install.windows_launcher()!=previous:
            raise ValueError("Windows startup entry changed during setup.")
        if previous is None:
            winreg.SetValueEx(key,install.WINDOWS_LAUNCHER,0,winreg.REG_SZ,command)
        process = None
        try:
            process = subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL)
            wait_for_launcher(process, command)
        except (OSError,ValueError):
            if previous is None and windows_enabled():
                winreg.DeleteValue(key,install.WINDOWS_LAUNCHER)
            if process is not None and process.poll() is None:
                process.terminate()
            raise
        print("DevFlow startup enabled for this Windows account. Check the connection in Studio.")


def verify_installed_helper(state):
    helper = Path(__file__).resolve()
    if state["files"].get(str(helper)) != update.device.sha(helper.read_bytes()):
        raise ValueError("Run this command from the verified installed skill folder.")


def configure_launcher(enable, state):
    import plistlib

    verify_installed_helper(state)
    if sys.platform == "win32":
        return configure_windows(enable)
    if sys.platform != "darwin":
        raise ValueError("On-demand startup requires macOS or Windows.")
    helper = Path(__file__).resolve()
    path = update.device.check_path(Path.home() / "Library/LaunchAgents" / (LABEL + ".plist"))
    domain = f"gui/{os.getuid()}"
    config = plistlib.dumps(dict(
        Label=LABEL, ProgramArguments=[sys.executable, "-B", str(helper), "--activated"],
        Sockets=dict(Places=dict(SockFamily="IPv4", SockType="stream",
                                 SockNodeName=ON_DEMAND[0], SockServiceName=ON_DEMAND[1]))))
    previous = update.device.read(path)
    if previous is not None and previous != config:
        raise ValueError(f"Launcher differs; inspect {path} before changing it.")
    def loaded():
        return subprocess.run(["/bin/launchctl", "print", domain+"/"+LABEL],
                              capture_output=True).returncode == 0
    if previous is None and loaded():
        raise ValueError("A different launcher is already registered.")
    if enable:
        if previous is None:
            update.device.write(path, config, None)
        if not loaded() and subprocess.run(["/bin/launchctl","bootstrap",domain,str(path)]).returncode:
            if previous is None and update.device.read(path)==config:
                path.unlink()
            raise ValueError("Could not register the DevFlow launcher.")
    elif previous is not None:
        if loaded() and subprocess.run(["/bin/launchctl","bootout",domain,str(path)]).returncode:
            raise ValueError("Could not stop the DevFlow launcher.")
        if update.device.read(path)==config:
            path.unlink()
    print("On-demand places:", "enabled" if enable else "disabled", path)


def activated_places(key):
    import ctypes
    import socket

    lib = ctypes.CDLL(None)
    fds = ctypes.POINTER(ctypes.c_int)()
    count = ctypes.c_size_t()
    result = lib.launch_activate_socket(b"Places",ctypes.byref(fds),ctypes.byref(count))
    if result:
        raise OSError(result, os.strerror(result))
    try:
        if count.value != 1:
            raise ValueError("Expected a single loopback socket.")
        listener = socket.socket(fileno=fds[0])
    finally:
        lib.free.restype = None
        lib.free(fds)
    serve_activated(listener,key)


def serve_activated(listener,key,enabled=None):
    with listener, HTTPServer(ON_DEMAND, UpdateHandler, bind_and_activate=False) as server:
        if listener.getsockname() != ON_DEMAND:
            raise ValueError("Unexpected launcher address.")
        server.socket.close()
        server.socket = listener
        server.server_name,server.server_port = ON_DEMAND
        server.pairing = key
        server.picker = PlacePicker()
        serve_session(server, initial_timeout=10, enabled=enabled)


def main():
    receipt = Path.home() / ".skill-roblox-devflow/installation.json"
    state = json.loads(receipt.read_bytes())
    key = state.get("clipboardKey")
    if sys.argv[1:] == ["--disable-on-demand"]:
        return configure_launcher(False,state)
    if not key or not re.fullmatch("[0-9a-f]{64}", key):
        raise ValueError("Install or update the managed DevFlow plugin first.")
    if sys.argv[1:] == ["--enable-on-demand"]:
        return configure_launcher(True,state)
    if sys.argv[1:] == ["--windows-launcher"] and sys.platform=="win32":
        verify_installed_helper(state)
        if windows_enabled():
            # Advertise readiness only after listen() and withdraw it before closing.
            with windows_listener() as listener, windows_marker(windows_ready_name(windows_command()[1])):
                watch_requests(listener,windows_enabled,windows_worker)
        return
    if sys.argv[1:] == ["--activated"] and sys.platform=="darwin":
        return activated_places(key)
    if sys.argv[1:] not in ([],["--places"],["--places-session"],["--collaboration"]):
        raise ValueError("Use --places-session, --places, --collaboration or no options for updates.")
    with HTTPServer(("127.0.0.1", 48763), UpdateHandler) as server:
        server.pairing = key
        if sys.argv[1:]==["--collaboration"]:
            try:
                import PIL.Image
            except ImportError:
                raise ValueError("Install Pillow in this Python environment for --collaboration.")
            server.collaboration = Collaboration()
            print("Collaboration enabled. DevFlow switches can save Studio settings.",flush=True)
        elif sys.argv[1:]:
            server.picker = PlacePicker()
            if sys.argv[1:] == ["--places-session"]:
                print("Select Enable companion in DevFlow within 3 minutes. Ctrl+C to stop.", flush=True)
                return serve_session(server)
            print("Place picker enabled. Keep one other Studio window at the Start Page.",flush=True)
        print("DevFlow companion ready on 127.0.0.1:48763. Press Ctrl+C to stop.", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (ValueError, OSError) as error:
        sys.exit(f"DevFlow companion unavailable: {error}")
