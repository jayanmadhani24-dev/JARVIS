"""Spotify playback control via Spotipy — lazy init, auto-launches Spotify if needed."""

import logging
import os
import subprocess
import time

import config

logger = logging.getLogger(__name__)

_sp = None


def _get_spotify():
    global _sp
    if _sp is None:
        import spotipy
        from spotipy.oauth2 import SpotifyOAuth
        scope = (
            "user-modify-playback-state user-read-playback-state "
            "user-read-currently-playing playlist-read-private"
        )
        _sp = spotipy.Spotify(
            auth_manager=SpotifyOAuth(
                client_id=config.SPOTIFY_CLIENT_ID,
                client_secret=config.SPOTIFY_CLIENT_SECRET,
                redirect_uri=config.SPOTIFY_REDIRECT_URI,
                scope=scope,
                open_browser=True,
                cache_path=str(config.MEMORY_DIR / ".spotify_cache"),
            )
        )
    return _sp


def _active_device_id() -> str | None:
    sp = _get_spotify()
    devices = sp.devices()
    active = [d for d in devices.get("devices", []) if d.get("is_active")]
    if active:
        return active[0]["id"]
    all_devices = devices.get("devices", [])
    if all_devices:
        return all_devices[0]["id"]
    return None


def _ensure_device() -> str | None:
    did = _active_device_id()
    if did:
        return did
    # Try launching Spotify
    spotify_path = config.APP_PATHS.get("spotify", "")
    if os.path.exists(spotify_path):
        subprocess.Popen([spotify_path])
        time.sleep(4)
        return _active_device_id()
    return None


def play_music(query: str) -> str:
    try:
        sp = _get_spotify()
        device_id = _ensure_device()
        results = sp.search(q=query, limit=1, type="track")
        tracks = results.get("tracks", {}).get("items", [])
        if not tracks:
            return f"No Spotify results for '{query}'."
        uri = tracks[0]["uri"]
        name = tracks[0]["name"]
        artist = tracks[0]["artists"][0]["name"]
        sp.start_playback(device_id=device_id, uris=[uri])
        return f"Playing '{name}' by {artist}."
    except Exception as e:
        return f"Spotify error: {e}"


def pause_music() -> str:
    try:
        _get_spotify().pause_playback()
        return "Paused."
    except Exception as e:
        return f"Spotify error: {e}"


def resume_music() -> str:
    try:
        sp = _get_spotify()
        device_id = _ensure_device()
        sp.start_playback(device_id=device_id)
        return "Resumed playback."
    except Exception as e:
        return f"Spotify error: {e}"


def next_track() -> str:
    try:
        _get_spotify().next_track()
        return "Skipped to next track."
    except Exception as e:
        return f"Spotify error: {e}"


def previous_track() -> str:
    try:
        _get_spotify().previous_track()
        return "Went back to previous track."
    except Exception as e:
        return f"Spotify error: {e}"


def what_playing() -> str:
    try:
        sp = _get_spotify()
        current = sp.current_playback()
        if not current or not current.get("item"):
            return "Nothing is playing on Spotify."
        item = current["item"]
        name = item["name"]
        artists = ", ".join(a["name"] for a in item["artists"])
        return f"Now playing: '{name}' by {artists}."
    except Exception as e:
        return f"Spotify error: {e}"


def set_volume(level: int) -> str:
    try:
        level = max(0, min(100, level))
        device_id = _ensure_device()
        _get_spotify().volume(level, device_id=device_id)
        return f"Spotify volume set to {level}%."
    except Exception as e:
        return f"Spotify error: {e}"


def shuffle_on() -> str:
    try:
        _get_spotify().shuffle(True)
        return "Shuffle enabled."
    except Exception as e:
        return f"Spotify error: {e}"


def shuffle_off() -> str:
    try:
        _get_spotify().shuffle(False)
        return "Shuffle disabled."
    except Exception as e:
        return f"Spotify error: {e}"


def list_devices() -> str:
    try:
        sp = _get_spotify()
        devices = sp.devices().get("devices", [])
        if not devices:
            return "No Spotify devices found."
        lines = [f"Found {len(devices)} device(s):"]
        for d in devices:
            active = " (active)" if d.get("is_active") else ""
            lines.append(f"  • {d['name']} [{d['type']}]{active}")
        return "\n".join(lines)
    except Exception as e:
        return f"Spotify error: {e}"
