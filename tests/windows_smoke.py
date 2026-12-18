"""Native integration check for disposable Windows runners only."""
import os
from pathlib import Path
import secrets
import subprocess
import sys
from unittest.mock import patch

from automation import clipboard
from bootstrap import install


def main():
    if sys.platform != "win32" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
        raise RuntimeError("This test replaces the clipboard on a disposable Windows CI runner only.")
    import winreg

    path = r"Software\DevFlowTest-" + secrets.token_hex(16)
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as key:
        try:
            with patch.object(install, "WINDOWS_PERSONALIZE", path):
                for value, expected in ((0, "dark"), (1, "light"), (2, None)):
                    winreg.SetValueEx(key, "AppsUseLightTheme", 0, winreg.REG_DWORD, value)
                    if install.system_appearance() != expected:
                        raise RuntimeError("Incorrect Windows appearance")
        finally:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)

    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    # Compare in PowerShell to avoid reading clipboard data into CI logs.
    for prompt in ("Load skill-roblox-devflow. Check A & B.",
                   "Muat skill-roblox-devflow. Periksa ‘proyek’ — $contoh."):
        clipboard.copy_prompt(prompt)
        subprocess.run([str(shell), "-NoProfile", "-NonInteractive", "-STA", "-Command",
                        "$ErrorActionPreference='Stop'; "
                        "if ((Get-Clipboard -Raw) -cne $env:DEVFLOW_EXPECTED) { exit 1 }"],
                       env={**os.environ, "DEVFLOW_EXPECTED": prompt}, check=True, timeout=10)


if __name__ == "__main__":
    main()
