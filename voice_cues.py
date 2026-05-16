"""Pre-rendered voice acknowledgments — Jarvis-style time-aware greetings.

Each phrase is synthesized ONCE per voice and cached as MP3. On wake we pick a
phrase appropriate to the time of day and play the cached file directly — no
edge-tts round-trip, so the ack is effectively instant.
"""

import asyncio
import hashlib
import logging
import random
import threading
from datetime import datetime
from pathlib import Path

import config

logger = logging.getLogger(__name__)

# Phrases grouped by time of day. ARIA picks one at random from the matching bucket.
# Calling the user "boss" — Jarvis-like, no "sir".
TIME_CUES: dict[str, list[str]] = {
    "morning":   ["Morning, boss.",   "Good morning, boss.",   "Yes, boss?"],
    "afternoon": ["Afternoon, boss.", "Good afternoon, boss.", "Yes, boss?"],
    "evening":   ["Evening, boss.",   "Good evening, boss.",   "Yes, boss?"],
    "night":     ["Hello, boss.",     "Hey boss.",             "Yes, boss?"],
}

CACHE_DIR = config.MEMORY_DIR / "voice_cache"
_cached_by_slot: dict[str, list[Path]] = {}
_cache_lock = threading.Lock()


def _current_slot() -> str:
    h = datetime.now().hour
    if 5 <= h < 12:  return "morning"
    if 12 <= h < 17: return "afternoon"
    if 17 <= h < 21: return "evening"
    return "night"


def _phrase_path(voice: str, phrase: str) -> Path:
    slug = hashlib.md5(phrase.encode()).hexdigest()[:8]
    safe_voice = voice.replace("/", "_").replace("\\", "_")
    return CACHE_DIR / safe_voice / f"{slug}.mp3"


async def _synth(text: str, voice: str) -> bytes:
    """Synthesize one phrase via edge-tts."""
    import edge_tts
    com = edge_tts.Communicate(text, voice)
    audio = b""
    async for chunk in com.stream():
        if chunk["type"] == "audio":
            audio += chunk["data"]
    return audio


def ensure_cached() -> None:
    """Generate missing cue audio for the current voice. Safe to call repeatedly."""
    global _cached_by_slot
    try:
        from tts import _get_voice
        voice = _get_voice()
    except Exception:
        voice = "en-GB-RyanNeural"

    voice_dir = CACHE_DIR / voice.replace("/", "_").replace("\\", "_")
    voice_dir.mkdir(parents=True, exist_ok=True)

    by_slot: dict[str, list[Path]] = {}
    total_new = 0
    for slot, phrases in TIME_CUES.items():
        slot_files = []
        for phrase in phrases:
            p = _phrase_path(voice, phrase)
            if not p.exists():
                try:
                    loop = asyncio.new_event_loop()
                    audio = loop.run_until_complete(_synth(phrase, voice))
                    loop.close()
                    if audio:
                        p.write_bytes(audio)
                        total_new += 1
                        logger.info("Cached cue '%s'", phrase)
                except Exception as e:
                    logger.warning("Cue synth failed for '%s': %s", phrase, e)
                    continue
            if p.exists():
                slot_files.append(p)
        if slot_files:
            by_slot[slot] = slot_files

    with _cache_lock:
        _cached_by_slot = by_slot
    logger.info("Voice cues ready: %d slots, %d new files", len(by_slot), total_new)


def play_cue() -> bool:
    """Play a time-appropriate cue. Blocks ~400-700ms until done. Returns True if played."""
    slot = _current_slot()
    with _cache_lock:
        candidates = _cached_by_slot.get(slot) or []
        if not candidates:
            # Fallback: any cached cue from any slot
            for slot_files in _cached_by_slot.values():
                candidates = slot_files
                if candidates:
                    break
        if not candidates:
            return False
        cue = random.choice(candidates)

    try:
        import pygame
        if not pygame.mixer.get_init():
            try:
                pygame.mixer.pre_init(frequency=24000, size=-16, channels=1, buffer=1024)
                pygame.mixer.init()
            except Exception as e:
                logger.warning("pygame mixer init failed in voice_cues: %s", e)
                return False

        sound = pygame.mixer.Sound(str(cue))
        channel = sound.play()
        if not channel:
            return False
        while channel.get_busy():
            pygame.time.wait(20)
        return True
    except Exception as e:
        logger.debug("Cue playback failed: %s", e)
        return False
