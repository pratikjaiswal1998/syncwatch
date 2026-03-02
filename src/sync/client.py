import asyncio
import websockets
from typing import Optional, Callable
from src.sync.protocol import MsgType, make, parse
from src.session.state import SyncState
import logging

logger = logging.getLogger(__name__)


class SyncClient:
    def __init__(self, ws_url: str, auth_token: str, display_name: str):
        self.ws_url = ws_url
        self.auth_token = auth_token
        self.display_name = display_name
        self._ws = None
        self._running = False

        self.on_connected: Optional[Callable] = None
        self.on_disconnected: Optional[Callable] = None
        self.on_auth_fail: Optional[Callable] = None
        self.on_state_received: Optional[Callable] = None

    async def connect(self):
        self._running = True
        try:
            async with websockets.connect(self.ws_url) as ws:
                self._ws = ws

                await ws.send(make(MsgType.AUTH, token=self.auth_token, name=self.display_name))
                raw = await asyncio.wait_for(ws.recv(), timeout=10)
                msg = parse(raw)

                if msg["type"] == MsgType.AUTH_FAIL:
                    if self.on_auth_fail:
                        self.on_auth_fail()
                    return

                if self.on_connected:
                    self.on_connected(msg.get("name", "Host"))

                async for raw in ws:
                    if not self._running:
                        break
                    msg = parse(raw)
                    if msg["type"] == MsgType.STATE:
                        state = SyncState.from_dict({k: v for k, v in msg.items()
                                                     if k not in ("type", "ts")})
                        if self.on_state_received:
                            self.on_state_received(state)

        except (websockets.exceptions.ConnectionClosed, OSError, Exception) as e:
            logger.debug(f"Client connection error: {e}")
        finally:
            self._ws = None
            if self.on_disconnected:
                self.on_disconnected()

    async def send_state(self, state: SyncState):
        if self._ws:
            try:
                await self._ws.send(make(MsgType.STATE, **state.to_dict()))
            except Exception:
                pass

    async def disconnect(self):
        self._running = False
        if self._ws:
            try:
                await self._ws.close()
            except Exception:
                pass
