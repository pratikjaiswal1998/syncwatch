import asyncio
import os
import time
import logging
from pathlib import Path
from typing import Optional, Callable
from urllib.parse import urlparse

from playwright.async_api import async_playwright, BrowserContext, Page

from src.browser.platforms.base import BasePlatform
from src.browser.platforms.youtube import YouTubePlatform
from src.browser.platforms.netflix import NetflixPlatform
from src.browser.platforms.spotify import SpotifyPlatform
from src.browser.setup import find_chrome, find_playwright_chromium
from src.session.state import SyncState

logger = logging.getLogger(__name__)

PLATFORMS = [YouTubePlatform, NetflixPlatform, SpotifyPlatform]
DRIFT_THRESHOLD = 3.0  # seconds

ALLOWED_HOSTS = {
    "youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be",
    "netflix.com", "www.netflix.com",
    "open.spotify.com",
}


def _is_safe_url(url: str) -> bool:
    """Only allow http(s) URLs to known streaming platforms."""
    try:
        parsed = urlparse(url)
    except Exception:
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    return parsed.hostname in ALLOWED_HOSTS


def _chrome_profile_dir() -> Path:
    """Chrome's User Data directory (keeps Netflix/Spotify logins)."""
    return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Google" / "Chrome" / "User Data"


def _syncwatch_profile_dir() -> Path:
    """Standalone profile for Playwright Chromium."""
    base = Path(os.environ.get("APPDATA", Path.home())) / "SyncWatch" / "browser_profile"
    base.mkdir(parents=True, exist_ok=True)
    return base


class BrowserController:
    def __init__(self):
        self._playwright = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
        self._platform: Optional[BasePlatform] = None
        self._poll_task: Optional[asyncio.Task] = None
        self._running = False

        self.on_state_changed: Optional[Callable[[SyncState], None]] = None
        self.on_browser_closed: Optional[Callable[[], None]] = None

    @property
    def is_open(self) -> bool:
        return self._context is not None and self._page is not None

    async def launch(self, url: str = ""):
        if self.is_open:
            await self.close()

        self._playwright = await async_playwright().start()

        chrome = find_chrome()
        try:
            if chrome:
                # System Chrome — reuse its profile to keep Netflix/Spotify logins
                profile = _chrome_profile_dir()
                self._context = await self._playwright.chromium.launch_persistent_context(
                    user_data_dir=str(profile),
                    channel="chrome",
                    headless=False,
                    args=["--no-first-run", "--no-default-browser-check"],
                )
            else:
                # Playwright Chromium — use SyncWatch profile
                chromium = find_playwright_chromium()
                profile = _syncwatch_profile_dir()
                kwargs = dict(
                    user_data_dir=str(profile),
                    headless=False,
                    args=["--no-first-run", "--no-default-browser-check"],
                )
                if chromium:
                    kwargs["executable_path"] = chromium
                self._context = await self._playwright.chromium.launch_persistent_context(**kwargs)
        except Exception as e:
            await self._playwright.stop()
            self._playwright = None
            err = str(e).lower()
            if "user data directory is already in use" in err or "invalid argument" in err:
                browser_name = "Chrome" if chrome else "Chromium"
                raise RuntimeError(
                    f"{browser_name} is already open.\n\n"
                    f"Please close all {browser_name} windows first, then click Open Browser again."
                ) from e
            raise
        self._context.on("close", self._on_context_close)

        self._page = (self._context.pages[0] if self._context.pages
                      else await self._context.new_page())
        self._page.on("close", self._on_page_close)

        if url and _is_safe_url(url):
            await self._page.goto(url)
            await asyncio.sleep(2)
            await self._detect_platform()
        elif url:
            logger.warning(f"Blocked navigation to untrusted URL: {url}")

        self._running = True
        self._poll_task = asyncio.create_task(self._poll_loop())

    async def navigate(self, url: str):
        if self._page and _is_safe_url(url):
            await self._page.goto(url)
            await asyncio.sleep(2)
            await self._detect_platform()
        elif self._page:
            logger.warning(f"Blocked navigation to untrusted URL: {url}")

    async def _detect_platform(self):
        if not self._page:
            return
        url = self._page.url
        self._platform = None
        for PlatformCls in PLATFORMS:
            if PlatformCls.matches_url(url):
                self._platform = PlatformCls(self._page)
                break

    async def get_current_state(self) -> SyncState:
        if not self._page or not self._platform:
            return SyncState(browser_open=self.is_open)
        try:
            url = self._page.url
            if not self._platform.matches_url(url):
                await self._detect_platform()
            if not self._platform:
                return SyncState(url=url, browser_open=True)

            position = await self._platform.get_position()
            is_playing = await self._platform.get_is_playing()
            return SyncState(
                platform=self._platform.NAME,
                url=url,
                position=position,
                is_playing=is_playing,
                browser_open=True,
                captured_at=time.time(),
            )
        except Exception as e:
            logger.debug(f"State poll error: {e}")
            return SyncState(browser_open=self.is_open)

    async def apply_state(self, state: SyncState, threshold: float = DRIFT_THRESHOLD):
        """Sync local browser to a remote state (used on guest side)."""
        if not self._page or not self._platform:
            return
        try:
            current = await self.get_current_state()
            if current.position_drift(state) > threshold:
                await self._platform.seek(state.position)
            if state.is_playing and not current.is_playing:
                await self._platform.play()
            elif not state.is_playing and current.is_playing:
                await self._platform.pause()
        except Exception as e:
            logger.debug(f"Apply state error: {e}")

    async def reset_to_state(self, state: SyncState):
        """Close and reopen browser at the given synced state."""
        await self.launch(url=state.url if state.url else "")
        await asyncio.sleep(3)
        await self._detect_platform()
        if self._platform and state.position > 0:
            await self._platform.seek(state.position)
            if state.is_playing:
                await self._platform.play()

    async def close(self):
        self._running = False
        if self._poll_task:
            self._poll_task.cancel()
            try:
                await self._poll_task
            except asyncio.CancelledError:
                pass
        if self._context:
            try:
                await self._context.close()
            except Exception:
                pass
        if self._playwright:
            try:
                await self._playwright.stop()
            except Exception:
                pass
        self._context = None
        self._page = None
        self._platform = None
        self._playwright = None

    def _on_context_close(self):
        self._context = None
        self._page = None
        self._platform = None
        self._running = False
        if self.on_browser_closed:
            self.on_browser_closed()

    def _on_page_close(self, page):
        if not (self._context and self._context.pages):
            self._on_context_close()

    async def _poll_loop(self):
        while self._running:
            try:
                state = await self.get_current_state()
                if self.on_state_changed:
                    self.on_state_changed(state)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.debug(f"Poll loop error: {e}")
            await asyncio.sleep(1)
