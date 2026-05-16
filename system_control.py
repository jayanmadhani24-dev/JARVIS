"""System control: open apps, volume, weather, screenshot."""

import logging
import os
import subprocess
import threading
import webbrowser
from datetime import datetime
from pathlib import Path

import config

logger = logging.getLogger(__name__)

_prev_volume: float | None = None
_volume_lock = threading.Lock()


# ── App Launching ─────────────────────────────────────────────────────────────

def _is_process_running(name: str) -> bool:
    """Return True if any running process name contains `name`."""
    try:
        import psutil
        name_lower = name.lower()
        for p in psutil.process_iter(["name"]):
            if name_lower in (p.info["name"] or "").lower():
                return True
    except Exception:
        pass
    return False


def open_app(app: str) -> str:
    """Open an application by name, then verify it launched."""
    import time
    name = app.lower().strip()
    path = config.APP_PATHS.get(name)
    proc = None
    if path and os.path.exists(path):
        proc = subprocess.Popen([path])
    else:
        try:
            proc = subprocess.Popen([name])
        except Exception as e:
            return f"Couldn't open '{app}': {e}"
    # Give the OS up to 1.5s to spawn the process, then confirm
    exe = Path(path).stem if (path and os.path.exists(path)) else name
    for _ in range(3):
        time.sleep(0.5)
        if _is_process_running(exe):
            return f"{app} is open."
    # Process didn't appear in time — still report success (launch was initiated)
    return f"Opening {app}."


def search_google(query: str) -> str:
    url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
    webbrowser.open(url)
    return f"Searching Google for: {query}"


def open_youtube(query: str) -> str:
    url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
    webbrowser.open(url)
    return f"Opening YouTube search for: {query}"


# ── Weather ───────────────────────────────────────────────────────────────────

def get_weather(city: str = None) -> str:
    if not city:
        city = config.USER_CITY
    try:
        import requests
        resp = requests.get(
            f"https://wttr.in/{city.replace(' ', '+')}?format=3",
            timeout=5,
        )
        if resp.status_code == 200:
            return resp.text.strip()
        return f"Could not fetch weather for {city}."
    except Exception as e:
        return f"Weather error: {e}"


# ── Volume Control (pycaw) ────────────────────────────────────────────────────

def _get_volume_interface():
    from ctypes import cast, POINTER
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    devices = AudioUtilities.GetSpeakers()
    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(interface, POINTER(IAudioEndpointVolume))


def volume_up(amount: int = 10) -> str:
    global _prev_volume
    try:
        vol = _get_volume_interface()
        current = vol.GetMasterVolumeLevelScalar()
        with _volume_lock:
            _prev_volume = current
        new = min(1.0, current + amount / 100)
        vol.SetMasterVolumeLevelScalar(new, None)
        return f"Volume increased to {int(new * 100)}%."
    except Exception as e:
        return f"Volume error: {e}"


def volume_down(amount: int = 10) -> str:
    global _prev_volume
    try:
        vol = _get_volume_interface()
        current = vol.GetMasterVolumeLevelScalar()
        with _volume_lock:
            _prev_volume = current
        new = max(0.0, current - amount / 100)
        vol.SetMasterVolumeLevelScalar(new, None)
        return f"Volume decreased to {int(new * 100)}%."
    except Exception as e:
        return f"Volume error: {e}"


def mute_volume() -> str:
    try:
        vol = _get_volume_interface()
        muted = vol.GetMute()
        vol.SetMute(not muted, None)
        return "Muted." if not muted else "Unmuted."
    except Exception as e:
        return f"Mute error: {e}"


def restore_volume() -> str:
    global _prev_volume
    with _volume_lock:
        saved = _prev_volume
    if saved is None:
        return "No previous volume level saved."
    try:
        vol = _get_volume_interface()
        vol.SetMasterVolumeLevelScalar(saved, None)
        return f"Volume restored to {int(saved * 100)}%."
    except Exception as e:
        return f"Volume restore error: {e}"


# ── Screenshot ────────────────────────────────────────────────────────────────

def take_screenshot() -> str:
    """Capture screenshot and save to logs/."""
    try:
        import pyautogui
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = config.LOGS_DIR / f"screenshot_{ts}.png"
        img = pyautogui.screenshot()
        img.save(str(path))
        return f"Screenshot saved to {path}"
    except Exception as e:
        return f"Screenshot error: {e}"


# ── Active Window ─────────────────────────────────────────────────────────────

def get_active_window() -> str:
    """Return the title of the currently focused window."""
    try:
        import ctypes
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(length + 1)
        ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value.strip()
        return f"Active window: {title}" if title else "No active window detected."
    except Exception as e:
        return f"Could not get active window: {e}"


# ── System Media Keys ─────────────────────────────────────────────────────────

def _vk_press(vk: int) -> None:
    import ctypes
    KEYEVENTF_KEYUP = 0x0002
    ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
    ctypes.windll.user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)


def system_play_pause() -> str:
    """Toggle play/pause for any media playing (Spotify, YouTube, etc.)."""
    _vk_press(0xB3)  # VK_MEDIA_PLAY_PAUSE
    return "Toggled play/pause."


def system_next_track() -> str:
    """Skip to next track (system-level media key)."""
    _vk_press(0xB0)  # VK_MEDIA_NEXT_TRACK
    return "Skipped to next track."


def system_prev_track() -> str:
    """Go to previous track (system-level media key)."""
    _vk_press(0xB1)  # VK_MEDIA_PREV_TRACK
    return "Going to previous track."
