# Yandex Music MCP Server

MCP server for creating playlists on Yandex Music. Thin wrapper around [yandex-music-api](https://github.com/MarshalX/yandex-music-api).

## Features

The server exposes three MCP tools:

- `create_playlist(title, visibility="public")` — create a new playlist.
- `search_tracks(query, limit=10)` — search tracks by free-text query, returns `track_id` and `album_id`.
- `add_tracks_to_playlist(kind, tracks)` — append the found tracks to a playlist.

## Installation

```bash
git clone <repo-url> yandex-music-mcp
cd yandex-music-mcp
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Requires Python 3.8+.

## Getting a token

**Recommended — OAuth device flow via `get_token.py`:**

```bash
python get_token.py
```

The script prints a URL (`https://ya.ru/device`) and a short code. Open the URL in any browser, sign in to your Yandex account and enter the code. The access token is then printed to stdout.

One-liner into env:
```bash
export YANDEX_MUSIC_TOKEN=$(python get_token.py)
```

**Caveat:** the script uses the `client_id` of the Yandex Music mobile app (publicly known). Yandex Music has no official public API — this technically violates the ToS, so use at your own risk.

Alternative token sources: https://music-yandex-bot.ru/, browser extensions, Android APK — see the [yandex-music-api docs](https://yandex-music.readthedocs.io/en/main/token.html).

## Running

```bash
YANDEX_MUSIC_TOKEN=<token> python server.py
```

The server speaks MCP over stdio and waits for a client.

## Hooking up to Claude Code / Claude Desktop

Add an entry to your MCP config:

- Claude Code: `~/.claude.json`
- Claude Desktop (macOS): `~/Library/Application Support/Claude/claude_desktop_config.json`
- Claude Desktop (Windows): `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "yandex-music": {
      "command": "/absolute/path/to/yandex-music-mcp/.venv/bin/python",
      "args": ["/absolute/path/to/yandex-music-mcp/server.py"],
      "env": {
        "YANDEX_MUSIC_TOKEN": "<your-token>"
      }
    }
  }
}
```

Replace `/absolute/path/to/yandex-music-mcp` with the directory where you cloned the repo. On Windows use backslashes and `.venv\Scripts\python.exe`.

After editing the config, fully quit and relaunch Claude Desktop (`Cmd+Q` / `Alt+F4`) — closing the window does not reload the config.

## Debugging with MCP Inspector

```bash
YANDEX_MUSIC_TOKEN=<token> npx @modelcontextprotocol/inspector python server.py
```

## Example usage

Ask the LLM: *"Create a playlist 'Classic Rock' and add 5 Queen tracks to it."*
The LLM will chain `create_playlist` → `search_tracks` → `add_tracks_to_playlist`.

## License

MIT. This project is not affiliated with or endorsed by Yandex.
