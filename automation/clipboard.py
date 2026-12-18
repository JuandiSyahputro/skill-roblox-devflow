"""Paired DevFlow update companion. Keep the legacy filename for upgrades."""
import json
from pathlib import Path
import re
import secrets
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from zipfile import BadZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bootstrap"))
import update


class UpdateHandler(BaseHTTPRequestHandler):
    timeout = 4

    def log_message(self, *args):
        pass  # No logging of headers or URLs.

    def do_POST(self):
        key = self.server.pairing
        if (self.path != "/v1/update" or self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}"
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
            version, digest, scope = text.split(" ")
            if scope not in ("all", "global"):
                raise ValueError
        except ValueError:
            self.send_error(400)
            return
        try:
            count = update.update(Path.home(), version, digest, update.device.default_home() if scope == "all" else None)
            result = f"updated:{version}:{count}:"
        except (OSError, ValueError, TypeError, KeyError, BadZipFile) as exc:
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
    with HTTPServer(("127.0.0.1", 48763), UpdateHandler) as server:
        server.pairing = key
        print("DevFlow companion ready on 127.0.0.1:48763. Press Ctrl+C to stop.", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (ValueError, OSError) as error:
        sys.exit(f"Update companion unavailable: {error}")
