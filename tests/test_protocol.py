from src.sync.protocol import MsgType, make, parse


def test_make_parse_roundtrip():
    raw = make(MsgType.PING)
    msg = parse(raw)
    assert msg["type"] == MsgType.PING
    assert "ts" in msg


def test_make_with_payload():
    raw = make(MsgType.AUTH, token="secret", name="Alice")
    msg = parse(raw)
    assert msg["type"] == MsgType.AUTH
    assert msg["token"] == "secret"
    assert msg["name"] == "Alice"


def test_state_message():
    raw = make(MsgType.STATE, platform="youtube", url="https://youtube.com", position=42.0, is_playing=True)
    msg = parse(raw)
    assert msg["platform"] == "youtube"
    assert msg["position"] == 42.0


def test_auth_ok():
    raw = make(MsgType.AUTH_OK, name="Host")
    msg = parse(raw)
    assert msg["type"] == MsgType.AUTH_OK
    assert msg["name"] == "Host"
