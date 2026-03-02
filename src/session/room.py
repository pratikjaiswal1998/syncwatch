import base64
import json
import secrets


def generate_token() -> str:
    return secrets.token_urlsafe(16)


def encode_room_code(ws_url: str, auth_token: str) -> str:
    data = json.dumps({"url": ws_url, "token": auth_token})
    return base64.urlsafe_b64encode(data.encode()).decode().rstrip("=")


def decode_room_code(code: str) -> tuple:
    padded = code + "=" * (4 - len(code) % 4)
    data = json.loads(base64.urlsafe_b64decode(padded).decode())
    return data["url"], data["token"]
