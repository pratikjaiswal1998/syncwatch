import asyncio
import hmac
import websockets
from websockets.server import WebSocketServerProtocol
from typing import Optional, Callable
from src.sync.protocol import MsgType, make, parse
from src.session.state import SyncState
import logging

logger = logging.getLogger(__name__)


class SyncServer:
    def __init__(self, auth_token: str, port: int = 0):
        self.auth_token = auth_token
        self.port = port
        self._clients: dict = {}
        self._host_state = SyncState()
        self._server = None

        self.on_peer_connected: Optional[Callable] = None
        self.on_peer_disconnected: Optional[Callable] = None
        self.on_state_received: Optional[Callable] = None

    async def start(self) -> int:
        self._server = await websockets.serve(self._handler, "localhost", self.port)
        self.port = self._server.sockets[0].getsockname()[1]
        logger.info(f"SyncServer started on port {self.port}")
        return self.port

    async def stop(self):
        if self._server:
            self._server.close()
            await self._server.wait_closed()

    async def _handler(self, ws: WebSocketServerProtocol):
        name = None
        try:
            raw = await asyncio.wait_for(ws.recv(), timeout=10)
            msg = parse(raw)

            if msg.get("type") != MsgType.AUTH or not hmac.compare_digest(
                str(msg.get("token", "")), self.auth_token
            ):
                await ws.send(make(MsgType.AUTH_FAIL))
                return

            name = msg.get("name", "Friend")
            await ws.send(make(MsgType.AUTH_OK, name=name))
            self._clients[name] = ws

            if self.on_peer_connected:
                self.on_peer_connected(name)

            await ws.send(make(MsgType.STATE, **self._host_state.to_dict()))

            async for raw in ws:
                msg = parse(raw)
                if msg["type"] == MsgType.STATE:
                    state = SyncState.from_dict({k: v for k, v in msg.items()
                                                 if k not in ("type", "ts")})
                    if self.on_state_received:
                        self.on_state_received(state)
                elif msg["type"] == MsgType.PING:
                    await ws.send(make(MsgType.PONG))

        except (websockets.exceptions.ConnectionClosed, asyncio.TimeoutError, Exception) as e:
            logger.debug(f"Client handler error: {e}")
        finally:
            if name and name in self._clients:
                del self._clients[name]
            if name and self.on_peer_disconnected:
                self.on_peer_disconnected(name)

    async def broadcast_state(self, state: SyncState):
        self._host_state = state
        if not self._clients:
            return
        msg = make(MsgType.STATE, **state.to_dict())
        await asyncio.gather(
            *[ws.send(msg) for ws in self._clients.values()],
            return_exceptions=True,
        )
