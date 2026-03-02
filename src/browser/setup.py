"""Browser detection, auto-install, and first-run setup for standalone .exe distribution."""

import os
import subprocess
import logging
import threading
import tkinter as tk
from tkinter import messagebox
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

_CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.join(
        os.environ.get("LOCALAPPDATA", ""),
        r"Google\Chrome\Application\chrome.exe",
    ),
]


def find_chrome() -> Optional[str]:
    """Return path to system Chrome if installed, else None."""
    for p in _CHROME_PATHS:
        if os.path.isfile(p):
            return p
    return None


def find_playwright_chromium() -> Optional[str]:
    """Return path to Playwright-managed Chromium, or None."""
    pw_path = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "ms-playwright"
    if not pw_path.exists():
        return None
    for d in sorted(pw_path.iterdir(), reverse=True):
        if d.name.startswith("chromium-"):
            exe = d / "chrome-win" / "chrome.exe"
            if exe.exists():
                return str(exe)
    return None


def has_browser() -> bool:
    """True if Chrome or Playwright Chromium is available."""
    return find_chrome() is not None or find_playwright_chromium() is not None


def install_chromium() -> bool:
    """Download Playwright Chromium (~150 MB). Returns True on success."""
    try:
        from playwright._impl._driver import compute_driver_executable, get_driver_env
        driver = str(compute_driver_executable())
        env = get_driver_env()
        env.update(os.environ)
        result = subprocess.run(
            [driver, "install", "chromium"],
            env=env,
            capture_output=True,
            text=True,
            timeout=600,
        )
        if result.returncode == 0:
            logger.info("Chromium installed successfully")
            return True
        logger.error(f"Chromium install failed: {result.stderr}")
        return False
    except Exception as e:
        logger.error(f"Chromium install error: {e}")
        return False


def ensure_browser() -> bool:
    """Check for a browser and offer to download Chromium if missing.

    Shows tkinter dialogs for user interaction. Returns True if a browser
    is available (either found or successfully downloaded).
    """
    if find_chrome() or find_playwright_chromium():
        return True

    root = tk.Tk()
    root.withdraw()
    answer = messagebox.askyesno(
        "Browser Required",
        "SyncWatch needs a browser to work.\n\n"
        "Google Chrome was not found on this computer.\n"
        "Would you like to download Chromium (~150 MB)?\n\n"
        "This is a one-time download.",
    )
    if not answer:
        messagebox.showinfo(
            "Chrome Alternative",
            "You can also install Google Chrome from:\n"
            "https://www.google.com/chrome\n\n"
            "Then restart SyncWatch.",
        )
        root.destroy()
        return False

    root.deiconify()
    root.title("SyncWatch")
    root.geometry("380x120")
    root.resizable(False, False)
    tk.Label(
        root,
        text="Downloading Chromium browser...\nThis is a one-time setup and may take a minute.",
        font=("Segoe UI", 11),
        justify="center",
    ).pack(expand=True)
    root.update()

    result = [False]

    def _do_install():
        result[0] = install_chromium()

    t = threading.Thread(target=_do_install)
    t.start()
    while t.is_alive():
        root.update()
        t.join(timeout=0.1)

    root.destroy()

    if not result[0]:
        err_root = tk.Tk()
        err_root.withdraw()
        messagebox.showerror(
            "Download Failed",
            "Could not download Chromium.\n\n"
            "Please install Google Chrome instead:\n"
            "https://www.google.com/chrome",
        )
        err_root.destroy()
        return False

    return True
