"""
Build SyncWatch.exe using PyInstaller.

Prerequisites:
    pip install -r requirements.txt

Usage:
    python build.py
"""

import subprocess
import sys

cmd = [
    sys.executable, "-m", "PyInstaller",
    "--onefile",
    "--windowed",
    "--name", "SyncWatch",
    # playwright (driver + install scripts)
    "--hidden-import", "playwright",
    "--hidden-import", "playwright.async_api",
    "--hidden-import", "playwright.sync_api",
    "--hidden-import", "playwright._impl._driver",
    "--hidden-import", "playwright._impl._transport",
    "--collect-all", "playwright",
    # greenlet (playwright dependency)
    "--hidden-import", "greenlet",
    # websockets
    "--hidden-import", "websockets",
    "--hidden-import", "websockets.legacy",
    "--hidden-import", "websockets.legacy.server",
    "--hidden-import", "websockets.legacy.client",
    "--collect-all", "websockets",
    # pyngrok (host-only, auto-downloads ngrok binary on first run)
    "--hidden-import", "pyngrok",
    "--hidden-import", "pyngrok.conf",
    "--hidden-import", "pyngrok.process",
    "--collect-all", "pyngrok",
    "main.py",
]

print("Building SyncWatch.exe …")
result = subprocess.run(cmd, check=False)
if result.returncode == 0:
    print("\nBuild complete -> dist/SyncWatch.exe")
    print("\nThe .exe is fully standalone:")
    print("  - If Chrome is installed, it uses Chrome (keeps Netflix/Spotify logins)")
    print("  - If Chrome is NOT installed, it auto-downloads Chromium on first run (~150 MB)")
    print("  - Host: ngrok binary is auto-downloaded on first run (~20 MB)")
    print("\nJust send the .exe to the other person — no installs needed!")
else:
    print(f"\nBuild failed (exit code {result.returncode})")
