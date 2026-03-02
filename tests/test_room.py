from src.session.room import encode_room_code, decode_room_code, generate_token


def test_encode_decode_roundtrip():
    url = "ws://abc123.ngrok.io"
    token = generate_token()
    code = encode_room_code(url, token)
    decoded_url, decoded_token = decode_room_code(code)
    assert decoded_url == url
    assert decoded_token == token


def test_token_uniqueness():
    assert generate_token() != generate_token()


def test_code_is_string():
    code = encode_room_code("ws://test.ngrok.io", "token123")
    assert isinstance(code, str) and len(code) > 0


def test_decode_invalid_raises():
    import pytest
    with pytest.raises(Exception):
        decode_room_code("not-a-valid-code!!!")
