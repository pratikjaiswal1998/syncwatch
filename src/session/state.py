from dataclasses import dataclass, field, fields, asdict
import time
import json


@dataclass
class SyncState:
    platform: str = ""
    url: str = ""
    position: float = 0.0
    is_playing: bool = False
    browser_open: bool = False
    captured_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "SyncState":
        valid = {f.name for f in fields(cls)}
        filtered = {k: v for k, v in data.items() if k in valid}
        # Coerce types at the network boundary to prevent injection
        if "position" in filtered:
            try:
                filtered["position"] = float(filtered["position"])
            except (TypeError, ValueError):
                filtered["position"] = 0.0
        if "is_playing" in filtered:
            filtered["is_playing"] = bool(filtered["is_playing"])
        if "captured_at" in filtered:
            try:
                filtered["captured_at"] = float(filtered["captured_at"])
            except (TypeError, ValueError):
                filtered["captured_at"] = time.time()
        for str_field in ("platform", "url"):
            if str_field in filtered:
                filtered[str_field] = str(filtered[str_field])[:2048]
        if "browser_open" in filtered:
            filtered["browser_open"] = bool(filtered["browser_open"])
        return cls(**filtered)

    def to_json(self) -> str:
        return json.dumps(self.to_dict())

    @classmethod
    def from_json(cls, s: str) -> "SyncState":
        return cls.from_dict(json.loads(s))

    def position_drift(self, other: "SyncState") -> float:
        """Returns absolute position difference, accounting for elapsed playback time."""
        if not self.platform or self.platform != other.platform:
            return 0.0
        elapsed = time.time() - other.captured_at
        expected = other.position + (elapsed if other.is_playing else 0.0)
        return abs(self.position - expected)
