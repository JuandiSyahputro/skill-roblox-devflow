"""Paired DevFlow companion. Run in a terminal; Ctrl+C stops it."""
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from zipfile import BadZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bootstrap"))
import update


def copy_prompt(text):
    if sys.platform == "darwin":
        command = ["/usr/bin/pbcopy"]
    elif os.name == "nt":
        powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        command = [str(powershell), "-NoProfile", "-NonInteractive", "-STA", "-Command",
                   "$ErrorActionPreference='Stop'; [Console]::InputEncoding=[Text.Encoding]::UTF8; "
                   "Set-Clipboard -Value ([Console]::In.ReadToEnd())"]
    else:
        raise OSError("Unsupported clipboard platform")
    # The prompt is data on stdin, never a command or argument.
    subprocess.run(command, input=text.encode("utf-8"), check=True, timeout=3,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class PromptHandler(BaseHTTPRequestHandler):
    timeout = 4

    def log_message(self, *args):
        pass  # No logging of headers, prompt contents or URLs.

    def do_POST(self):
        key = self.server.pairing
        if (self.path not in ("/v1/copy", "/v1/update") or self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}"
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
            if self.path == "/v1/update":
                version, digest, scope = text.split(" ")
                if scope not in ("all", "global"):
                    raise ValueError
            elif not text.startswith("Load skill-roblox-devflow. "):
                raise ValueError
        except ValueError:
            self.send_error(400)
            return
        try:
            if self.path == "/v1/update":
                count = update.update(Path.home(), version, digest, update.device.default_home() if scope == "all" else None)
                result = f"updated:{version}:{count}:"
            else:
                copy_prompt(text)
                result = "copied:"
        except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, BadZipFile) as exc:
            if self.path == "/v1/update":
                print(f"Update stopped: {exc}", flush=True)
            self.send_error(503)
            return
        self.send_response(200)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write((result + key[32:]).encode())


def main():
    receipt = Path.home() / ".skill-roblox-devflow/installation.json"
    key = json.loads(receipt.read_bytes()).get("clipboardKey")
    if not key or not re.fullmatch("[0-9a-f]{64}", key):
        raise ValueError("Install or update the managed DevFlow plugin first.")
    with HTTPServer(("127.0.0.1", 48763), PromptHandler) as server:
        server.pairing = key
        print("DevFlow companion ready on 127.0.0.1:48763. Press Ctrl+C to stop.", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (ValueError, OSError) as error:
        sys.exit(f"Clipboard unavailable: {error}")
