import logging
import sys

from src.browser.setup import ensure_browser

logging.basicConfig(level=logging.WARNING)

if __name__ == "__main__":
    if not ensure_browser():
        sys.exit(1)

    from src.gui.app import SyncWatchApp
    app = SyncWatchApp()
    app.run()
