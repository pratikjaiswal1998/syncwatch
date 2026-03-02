import json
import time


class MsgType:
    AUTH = "auth"
    AUTH_OK = "auth_ok"
    AUTH_FAIL = "auth_fail"
    STATE = "state"
    PING = "ping"
    PONG = "pong"
    PEER_LEFT = "peer_left"


def make(msg_type: str, **payload) -> str:
    return json.dumps({"type": msg_type, "ts": time.time(), **payload})


MAX_MSG_SIZE = 65_536  # 64 KB

def parse(raw: str) -> dict:
    if len(raw) > MAX_MSG_SIZE:
        raise ValueError(f"Message exceeds {MAX_MSG_SIZE} byte limit")
    return json.loads(raw)
