import asyncio
import hmac
import json
import time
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
        self._clients: dict[int, dict] = {}
        self._host_state = SyncState()
        self._server = None
        self._failed_auths = 0
        self._lockout_until = 0.0

        self.on_peer_connected: Optional[Callable] = None
        self.on_peer_disconnected: Optional[Callable] = None
        self.on_state_received: Optional[Callable] = None

    async def start(self) -> int:
        self._server = await websockets.serve(
            self._handler,
            "localhost",
            self.port,
            max_size=65_536,
            max_connections=5,
            ping_interval=20,
            ping_timeout=10,
        )
        self.port = self._server.sockets[0].getsockname()[1]
        logger.info(f"SyncServer started on port {self.port}")
        return self.port

    async def stop(self):
        if self._server:
            self._server.close()
            await self._server.wait_closed()

    async def _handler(self, ws: WebSocketServerProtocol):
        name = None
        client_id = id(ws)
        try:
            if time.monotonic() < self._lockout_until:
                await ws.send(make(MsgType.AUTH_FAIL))
                return

            raw = await asyncio.wait_for(ws.recv(), timeout=10)
            msg = parse(raw)

            if msg.get("type") != MsgType.AUTH or not hmac.compare_digest(
                str(msg.get("token", "")), self.auth_token
            ):
                await ws.send(make(MsgType.AUTH_FAIL))
                self._failed_auths += 1
                if self._failed_auths >= 10:
                    self._lockout_until = time.monotonic() + 30
                    self._failed_auths = 0
                return

            self._failed_auths = 0

            name = msg.get("name", "Friend")

            for existing in self._clients.values():
                if existing["name"] == name:
                    await ws.send(make(MsgType.AUTH_FAIL))
                    return

            await ws.send(make(MsgType.AUTH_OK, name=name))
            self._clients[client_id] = {"ws": ws, "name": name}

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

        except websockets.exceptions.ConnectionClosed:
            logger.debug(f"Client disconnected: {name or 'unknown'}")
        except asyncio.TimeoutError:
            logger.debug("Client auth timed out")
        except json.JSONDecodeError:
            logger.warning("Malformed JSON from client")
        except Exception:
            logger.warning("Unexpected error in client handler", exc_info=True)
        finally:
            if client_id in self._clients:
                del self._clients[client_id]
            if name and self.on_peer_disconnected:
                self.on_peer_disconnected(name)

    async def broadcast_state(self, state: SyncState):
        self._host_state = state
        if not self._clients:
            return
        msg = make(MsgType.STATE, **state.to_dict())
        await asyncio.gather(
            *[c["ws"].send(msg) for c in self._clients.values()],
            return_exceptions=True,
        )
