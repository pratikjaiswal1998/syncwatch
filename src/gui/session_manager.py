import logging
import traceback
from typing import Optional, Callable

from src.session.state import SyncState
from src.session.room import encode_room_code, generate_token
from src.sync.server import SyncServer
from src.sync.client import SyncClient
from src.sync.tunnel import Tunnel
from src.browser.controller import BrowserController
from src.gui.async_support import AsyncRunner

logger = logging.getLogger(__name__)


class SessionManager:
    """Owns the lifecycle of server, client, tunnel, and browser controller."""

    def __init__(self, async_runner: AsyncRunner):
        self._async = async_runner
        self._server: Optional[SyncServer] = None
        self._client: Optional[SyncClient] = None
        self._tunnel: Optional[Tunnel] = None
        self.browser = BrowserController()
        self.last_remote_state = SyncState()
        self.is_host = False

        # Callbacks — set by the app
        self.on_host_status: Optional[Callable[[str], None]] = None
        self.on_room_code: Optional[Callable[[str], None]] = None
        self.on_host_error: Optional[Callable[[str], None]] = None
        self.on_peer_connected: Optional[Callable[[str], None]] = None
        self.on_peer_disconnected: Optional[Callable[[str], None]] = None
        self.on_guest_connected: Optional[Callable[[str], None]] = None
        self.on_guest_disconnected: Optional[Callable] = None
        self.on_guest_auth_fail: Optional[Callable] = None
        self.on_remote_state: Optional[Callable[[SyncState], None]] = None
        self.on_browser_closed: Optional[Callable] = None

    def setup_browser_callbacks(self):
        def on_state_changed(state: SyncState):
            if self.is_host and self._server:
                self._async.run(self._server.broadcast_state(state))
            elif not self.is_host and self._client:
                self._async.run(self._client.send_state(state))

        self.browser.on_state_changed = on_state_changed
        self.browser.on_browser_closed = lambda: (
            self.on_browser_closed() if self.on_browser_closed else None
        )

    def start_host(self, ngrok_token: str):
        self.is_host = True
        self._async.run(self._start_host_session(ngrok_token))

    async def _start_host_session(self, ngrok_token: str):
        try:
            auth_token = generate_token()
            self._server = SyncServer(auth_token=auth_token)
            self._server.on_peer_connected = self.on_peer_connected
            self._server.on_peer_disconnected = self.on_peer_disconnected
            self._server.on_state_received = self._handle_remote_state

            port = await self._server.start()

            self._tunnel = Tunnel()
            self._tunnel.configure(ngrok_token)
            if self.on_host_status:
                self.on_host_status("Starting tunnel (may download ngrok ~20 MB on first run)\u2026")
            ws_url = await self._async.loop.run_in_executor(None, self._tunnel.open, port)

            room_code = encode_room_code(ws_url, auth_token)
            if self.on_host_status:
                self.on_host_status("Share the code below with your friend")
            if self.on_room_code:
                self.on_room_code(room_code)
        except Exception as e:
            err = traceback.format_exc()
            logger.error(f"Host session error:\n{err}")
            if self.on_host_error:
                self.on_host_error(str(e) or "Unknown error")

    def join_guest(self, ws_url: str, auth_token: str, display_name: str):
        self.is_host = False
        self._client = SyncClient(ws_url, auth_token, display_name)
        self._client.on_connected = self.on_guest_connected
        self._client.on_disconnected = self.on_guest_disconnected
        self._client.on_auth_fail = self.on_guest_auth_fail
        self._client.on_state_received = self._handle_remote_state
        self._async.run(self._client.connect())

    def _handle_remote_state(self, state: SyncState):
        self.last_remote_state = state
        if not self.is_host and self.browser.is_open:
            self._async.run(self.browser.apply_state(state))
        if self.on_remote_state:
            self.on_remote_state(state)

    def open_browser(self) -> "asyncio.Future":
        url = self.last_remote_state.url or ""
        return self._async.run(self.browser.launch(url=url))

    def reset_browser(self):
        self._async.run(self.browser.reset_to_state(self.last_remote_state))

    def end_session(self):
        self._async.run(self._cleanup())

    async def _cleanup(self):
        if self.browser.is_open:
            await self.browser.close()
        if self._client:
            await self._client.disconnect()
            self._client = None
        if self._server:
            await self._server.stop()
            self._server = None
        if self._tunnel:
            await self._async.loop.run_in_executor(None, self._tunnel.close)
            self._tunnel = None
