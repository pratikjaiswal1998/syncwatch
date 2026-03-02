import time
from src.session.state import SyncState


def test_to_dict_from_dict():
    s = SyncState(platform="youtube", url="https://youtube.com/watch?v=abc", position=42.5, is_playing=True)
    s2 = SyncState.from_dict(s.to_dict())
    assert s2.platform == s.platform
    assert s2.url == s.url
    assert s2.position == s.position
    assert s2.is_playing == s.is_playing


def test_json_roundtrip():
    s = SyncState(platform="netflix", url="https://netflix.com/watch/123", position=100.0)
    s2 = SyncState.from_json(s.to_json())
    assert s2.platform == s.platform
    assert s2.position == s.position


def test_from_dict_ignores_extra_keys():
    data = {"platform": "spotify", "url": "https://open.spotify.com", "position": 30.0,
            "is_playing": False, "browser_open": True, "captured_at": time.time(),
            "unexpected_key": "should_be_ignored"}
    s = SyncState.from_dict(data)
    assert s.platform == "spotify"


def test_position_drift_no_platform():
    assert SyncState().position_drift(SyncState()) == 0.0


def test_position_drift_paused():
    now = time.time()
    a = SyncState(platform="youtube", position=100.0, is_playing=False, captured_at=now)
    b = SyncState(platform="youtube", position=95.0, is_playing=False, captured_at=now)
    assert abs(a.position_drift(b) - 5.0) < 0.1


def test_position_drift_mismatched_platform():
    now = time.time()
    a = SyncState(platform="youtube", position=100.0, captured_at=now)
    b = SyncState(platform="netflix", position=95.0, captured_at=now)
    assert a.position_drift(b) == 0.0
