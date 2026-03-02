# SyncWatch

Watch together app — sync YouTube, Netflix & Spotify playback between friends over WebSocket.

One person hosts, shares a room code, and the other joins. Playback state (play/pause/seek) stays in sync in real time.

## How It Works

1. **Host** starts a session — a WebSocket server + ngrok tunnel spin up automatically
2. Host gets a **room code** (base64-encoded connection info) to share
3. **Guest** pastes the room code and connects
4. Both open the same video/music — playback syncs automatically

## Features

- Sync playback for **YouTube**, **Netflix**, and **Spotify**
- Real-time sync via WebSocket (play, pause, seek)
- Secure auth token per session
- Uses your existing Chrome (keeps logins) or auto-downloads Chromium
- Catppuccin Mocha themed UI
- Single `.exe` build via PyInstaller

## Requirements

- Python 3.10+
- Chrome (recommended) or Chromium

## Setup

```bash
pip install -r requirements.txt
playwright install chromium   # only if Chrome isn't installed
```

## Usage

```bash
python main.py
```

1. Enter your name and ngrok auth token (free at https://ngrok.com)
2. Choose **Host** or **Guest**
3. Host: share the room code. Guest: paste it and connect
4. Open the same URL in both browsers — playback syncs automatically

## Build Standalone .exe

```bash
python build.py
# Output: dist/SyncWatch.exe
```

The `.exe` is fully standalone — just send it to the other person.

## Project Structure

```
syncwatch/
├── main.py                    # Entry point
├── build.py                   # PyInstaller build script
├── requirements.txt
├── src/
│   ├── config/settings.py     # Settings persistence
│   ├── gui/
│   │   ├── app.py             # Main app orchestrator
│   │   ├── async_support.py   # Async event loop management
│   │   ├── session_manager.py # Session lifecycle
│   │   ├── widgets.py         # Shared UI components
│   │   ├── theme.py           # Catppuccin Mocha colors
│   │   └── views/             # Login, Host, Guest views
│   ├── session/               # Room codes & sync state
│   ├── sync/                  # WebSocket server, client, protocol, tunnel
│   └── browser/
│       ├── controller.py      # Playwright browser control
│       ├── setup.py           # Browser detection
│       └── platforms/         # YouTube, Netflix, Spotify handlers
└── tests/
```

## Tests

```bash
pytest
```

## License

MIT
