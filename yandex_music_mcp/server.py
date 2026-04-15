"""MCP server exposing Yandex Music playlist operations."""

from __future__ import annotations

import os
from typing import Optional

from mcp.server.fastmcp import FastMCP
from yandex_music import Client
from yandex_music.exceptions import YandexMusicError

_client: Optional[Client] = None


def client() -> Client:
    global _client
    if _client is None:
        token = os.environ.get("YANDEX_MUSIC_TOKEN")
        if not token:
            raise RuntimeError("YANDEX_MUSIC_TOKEN env var is required")
        _client = Client(token).init()
    return _client


def _owner_login() -> Optional[str]:
    me = client().me
    if me and me.account:
        return me.account.login
    return None


def _playlist_url(kind: int) -> Optional[str]:
    login = _owner_login()
    if not login:
        return None
    return f"https://music.yandex.ru/users/{login}/playlists/{kind}"


def _artists_str(track) -> str:
    return ", ".join(a.name for a in (track.artists or []) if a and a.name)


def _album_id(track) -> Optional[int]:
    if track.albums:
        return track.albums[0].id
    return None


mcp = FastMCP("yandex-music")


@mcp.tool()
def create_playlist(title: str, visibility: str = "public") -> dict:
    """Create a new Yandex Music playlist.

    Args:
        title: Playlist title.
        visibility: "public" or "private".

    Returns:
        dict with kind, title, owner login, url. On failure: {"error": str}.
    """
    if visibility not in ("public", "private"):
        return {"error": "visibility must be 'public' or 'private'"}
    try:
        playlist = client().users_playlists_create(title=title, visibility=visibility)
    except YandexMusicError as exc:
        return {"error": str(exc)}
    if playlist is None:
        return {"error": "Yandex Music returned empty playlist"}
    return {
        "kind": playlist.kind,
        "title": playlist.title,
        "owner": _owner_login(),
        "revision": playlist.revision,
        "url": _playlist_url(playlist.kind) if playlist.kind is not None else None,
    }


@mcp.tool()
def search_tracks(query: str, limit: int = 10) -> dict:
    """Search Yandex Music for tracks by free-text query.

    Args:
        query: Search string (artist, title, or any combination).
        limit: Max number of tracks to return (1-50).

    Returns:
        {"tracks": [{track_id, album_id, title, artists, duration_sec}, ...]}
        On failure: {"error": str}.
    """
    limit = max(1, min(int(limit), 50))
    try:
        result = client().search(query, type_="track")
    except YandexMusicError as exc:
        return {"error": str(exc)}
    if result is None or result.tracks is None:
        return {"tracks": []}

    items = []
    for track in (result.tracks.results or [])[:limit]:
        album_id = _album_id(track)
        if track.id is None or album_id is None:
            continue
        items.append(
            {
                "track_id": track.id,
                "album_id": album_id,
                "title": track.title,
                "artists": _artists_str(track),
                "duration_sec": (track.duration_ms or 0) // 1000,
            }
        )
    return {"tracks": items}


@mcp.tool()
def add_tracks_to_playlist(kind: int, tracks: list[dict]) -> dict:
    """Append tracks to an existing playlist.

    Args:
        kind: Playlist kind returned by create_playlist.
        tracks: List of {"track_id": int, "album_id": int}.

    Returns:
        {"added": int, "failed": [{track_id, reason}], "revision": int, "url": str}.
        On fatal failure: {"error": str}.
    """
    if not tracks:
        return {"error": "tracks list is empty"}

    try:
        playlist = client().users_playlists(kind)
    except YandexMusicError as exc:
        return {"error": f"failed to load playlist: {exc}"}
    if playlist is None or isinstance(playlist, list):
        return {"error": f"playlist kind={kind} not found"}

    revision = playlist.revision or 1
    at = playlist.track_count or 0
    added = 0
    failed: list[dict] = []

    for entry in tracks:
        track_id = entry.get("track_id")
        album_id = entry.get("album_id")
        if track_id is None or album_id is None:
            failed.append({"track_id": track_id, "reason": "track_id/album_id required"})
            continue
        try:
            updated = client().users_playlists_insert_track(
                kind=kind,
                track_id=track_id,
                album_id=album_id,
                at=at,
                revision=revision,
            )
        except YandexMusicError as exc:
            failed.append({"track_id": track_id, "reason": str(exc)})
            continue
        if updated is None:
            failed.append({"track_id": track_id, "reason": "empty response"})
            continue
        revision = updated.revision or (revision + 1)
        at = updated.track_count if updated.track_count is not None else at + 1
        added += 1

    return {
        "added": added,
        "failed": failed,
        "revision": revision,
        "url": _playlist_url(kind),
    }


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
