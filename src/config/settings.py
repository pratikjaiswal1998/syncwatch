import json
import os
from pathlib import Path

try:
    import keyring
    _HAS_KEYRING = True
except ImportError:
    _HAS_KEYRING = False

SETTINGS_PATH = Path(os.environ.get("APPDATA", Path.home())) / "SyncWatch" / "settings.json"
_KEYRING_SERVICE = "SyncWatch"


def load_settings() -> dict:
    data = {}
    if SETTINGS_PATH.exists():
        data = json.loads(SETTINGS_PATH.read_text())
    # Load sensitive values from keyring
    if _HAS_KEYRING:
        token = keyring.get_password(_KEYRING_SERVICE, "ngrok_token")
        if token:
            data["ngrok_token"] = token
    return data


def save_settings(data: dict):
    # Extract sensitive values for keyring
    sensitive = {}
    if "ngrok_token" in data:
        sensitive["ngrok_token"] = data.pop("ngrok_token")

    # Save non-sensitive to file
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_PATH.write_text(json.dumps(data, indent=2))
    _restrict_permissions(SETTINGS_PATH)

    # Save sensitive to keyring
    if _HAS_KEYRING:
        for key, value in sensitive.items():
            keyring.set_password(_KEYRING_SERVICE, key, value)
    else:
        # Fallback: store in file but with restricted permissions
        data.update(sensitive)
        SETTINGS_PATH.write_text(json.dumps(data, indent=2))
        _restrict_permissions(SETTINGS_PATH)


def _restrict_permissions(path: Path):
    """Set file permissions to owner-only on supported platforms."""
    try:
        import stat
        path.chmod(stat.S_IRUSR | stat.S_IWUSR)
    except (OSError, AttributeError):
        pass  # Windows APPDATA is user-scoped by default
