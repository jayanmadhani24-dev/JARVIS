"""Text-to-speech via Microsoft Edge TTS — natural neural voices, same interface as before."""

import asyncio
import io
import logging
import queue
import re
import threading

logger = logging.getLogger(__name__)

DEFAULT_VOICE = "en-GB-RyanNeural"   # British male — closest to Jarvis

_tts_queue: queue.Queue = queue.Queue()
_stop_event = threading.Event()
_worker_thread: threading.Thread | None = None
_speaking = False
_speaking_lock = threading.Lock()
_pygame_ready = False


def _clean_text(text: str) -> str:
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"```[\s\S]*?```", "", text)
    text = re.sub(r"`[^`]+`", "", text)
    text = re.sub(r"\*{1,2}([^*]+)\*{1,2}", r"\1", text)
    text = re.sub(r"#{1,6}\s?", "", text)
    text = re.sub(r"\{[^}]+\}", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


_settings_cache: dict = {}
_settings_mtime: float = 0.0


def _get_settings() -> dict:
    """Read user_settings.json, cached and invalidated by mtime."""
    global _settings_cache, _settings_mtime
    try:
        import json, config
        path = config.MEMORY_DIR / "user_settings.json"
        mtime = path.stat().st_mtime
        if mtime != _settings_mtime:
            _settings_cache = json.loads(path.read_text("utf-8"))
            _settings_mtime = mtime
        return _settings_cache
    except Exception:
        return _settings_cache or {}


def _get_voice() -> str:
    return _get_settings().get("tts_voice") or DEFAULT_VOICE


def _get_engine() -> str:
    return _get_settings().get("tts_engine") or "edge"


async def _synthesize_elevenlabs(text: str, voice_id: str, api_key: str) -> bytes:
    try:
        import httpx
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        headers = {"xi-api-key": api_key, "Content-Type": "application/json"}
        payload = {
            "text": text,
            "model_id": "eleven_turbo_v2_5",
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.82, "style": 0.3},
        }
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.post(url, headers=headers, json=payload)
            r.raise_for_status()
            return r.content
    except ImportError:
        logger.warning("httpx not installed — ElevenLabs TTS unavailable. Run: pip install httpx")
        return b""
    except Exception as e:
        logger.warning("ElevenLabs TTS failed: %s", e)
        return b""


def _init_pygame() -> bool:
    global _pygame_ready
    if _pygame_ready:
        return True
    try:
        import pygame
        pygame.mixer.pre_init(frequency=24000, size=-16, channels=1, buffer=1024)
        pygame.mixer.init()
        _pygame_ready = True
        return True
    except Exception as e:
        logger.error("pygame init failed: %s — install with: pip install pygame", e)
        return False


async def _synthesize(text: str, voice: str) -> bytes:
    try:
        import edge_tts
        communicate = edge_tts.Communicate(text, voice)
        audio = b""
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio += chunk["data"]
        return audio
    except ImportError:
        logger.error("edge-tts not installed — run: pip install edge-tts")
        return b""
    except Exception as e:
        logger.warning("edge-tts synthesis failed: %s", e)
        return b""


def _fallback_speak(text: str) -> None:
    """Fall back to pyttsx3 if edge-tts/pygame unavailable."""
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty("rate", 175)
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        logger.warning("Fallback TTS also failed: %s", e)


def _worker() -> None:
    global _speaking
    pygame_ok = _init_pygame()

    while True:
        item = _tts_queue.get()
        if item is None:
            break

        _stop_event.clear()
        with _speaking_lock:
            _speaking = True

        try:
            if not pygame_ok:
                _fallback_speak(item)
                continue

            import pygame

            loop = asyncio.new_event_loop()
            engine = _get_engine()
            if engine == "elevenlabs":
                import config as _cfg
                s = _get_settings()
                api_key = s.get("elevenlabs_api_key") or _cfg.ELEVENLABS_API_KEY
                voice_id = s.get("elevenlabs_voice_id") or "21m00Tcm4TlvDq8ikWAM"  # Rachel
                audio_bytes = loop.run_until_complete(_synthesize_elevenlabs(item, voice_id, api_key))
                if not audio_bytes:
                    audio_bytes = loop.run_until_complete(_synthesize(item, _get_voice()))
            else:
                audio_bytes = loop.run_until_complete(_synthesize(item, _get_voice()))
            loop.close()

            if _stop_event.is_set() or not audio_bytes:
                if not audio_bytes:
                    _fallback_speak(item)
                continue

            # Play via pygame
            sound = pygame.mixer.Sound(io.BytesIO(audio_bytes))
            channel = sound.play()
            while channel and channel.get_busy() and not _stop_event.is_set():
                pygame.time.wait(50)
            if _stop_event.is_set():
                pygame.mixer.stop()

        except Exception as e:
            logger.warning("TTS worker error: %s", e)
            try:
                _fallback_speak(item)
            except Exception:
                pass
        finally:
            with _speaking_lock:
                _speaking = False

        _tts_queue.task_done()


def start_worker() -> None:
    global _worker_thread
    if _worker_thread is None or not _worker_thread.is_alive():
        _worker_thread = threading.Thread(target=_worker, daemon=True, name="tts-worker")
        _worker_thread.start()


def speak(text: str) -> None:
    """Queue text for speaking."""
    clean = _clean_text(text)
    if not clean:
        return
    start_worker()
    _tts_queue.put(clean)


def stop() -> None:
    """Interrupt current speech and clear the queue."""
    _stop_event.set()
    try:
        while True:
            _tts_queue.get_nowait()
            _tts_queue.task_done()
    except queue.Empty:
        pass
    try:
        import pygame
        pygame.mixer.stop()
    except Exception:
        pass
    with _speaking_lock:
        global _speaking
        _speaking = False


def is_speaking() -> bool:
    with _speaking_lock:
        return _speaking or not _tts_queue.empty()


def list_voices() -> list[str]:
    """Return curated voice options for the settings page."""
    return [
        "en-GB-RyanNeural",        # British male — Jarvis-like (default)
        "en-US-ChristopherNeural", # American male
        "en-US-AriaNeural",        # American female — matches ARIA name
        "en-US-JennyNeural",       # American female, warm
        "en-GB-SoniaNeural",       # British female
        "en-IN-PrabhatNeural",     # Indian male
        "en-IN-NeerjaNeural",      # Indian female
        "en-AU-WilliamNeural",     # Australian male
    ]
