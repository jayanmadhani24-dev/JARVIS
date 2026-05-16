"""Wake word detection using OpenWakeWord ('hey_jarvis' model)."""

import logging
import time
import threading

import numpy as np
import pyaudio

logger = logging.getLogger(__name__)

_RATE = 16000
_CHUNK = 1280  # 80ms at 16kHz — required by openwakeword
_CHANNELS = 1
_FORMAT = pyaudio.paInt16

_oww_model = None


def _get_model():
    global _oww_model
    if _oww_model is None:
        from openwakeword.model import Model
        logger.info("Loading OpenWakeWord model…")
        _oww_model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
        logger.info("Wake word model ready.")
    return _oww_model


def wait_for_wake_word(keyword: str = "jarvis", threshold: float = 0.35) -> None:
    """Block until the wake word is detected.

    threshold of 0.35 is more permissive than the OWW default 0.5 — better
    for natural-volume speech in normal home environments. False-positive
    rate is still acceptable since "Hey Jarvis" is a phonetically distinct phrase.
    """
    try:
        model = _get_model()
    except Exception as e:
        logger.error("Wake word model failed to load: %s — install with: pip install openwakeword", e)
        raise

    pa = pyaudio.PyAudio()
    stream = pa.open(
        format=_FORMAT,
        channels=_CHANNELS,
        rate=_RATE,
        input=True,
        frames_per_buffer=_CHUNK,
    )
    logger.info("Listening for wake word '%s' (threshold %.2f)…", keyword, threshold)
    _last_high_score = 0.0
    try:
        while True:
            try:
                data = stream.read(_CHUNK, exception_on_overflow=False)
                audio = np.frombuffer(data, dtype=np.int16)
                scores = model.predict(audio)
                for _name, score in scores.items():
                    if score >= threshold:
                        logger.info("Wake word detected (score=%.2f)", score)
                        return
                    # Surface "almost detected" events to help debug volume/diction issues
                    if score > 0.2 and score > _last_high_score:
                        _last_high_score = score
                        logger.info("Wake word near-miss (score=%.2f) — speak slightly louder or closer to mic", score)
            except OSError as e:
                logger.warning("Mic glitch: %s — retrying", e)
                time.sleep(0.1)
    finally:
        stream.stop_stream()
        stream.close()
        pa.terminate()


def check_voice_activity(threshold_rms: int = 400, duration: float = 0.3) -> bool:
    """Return True if voice is detected for `duration` seconds (for interruption detection)."""
    pa = pyaudio.PyAudio()
    stream = pa.open(
        format=_FORMAT,
        channels=_CHANNELS,
        rate=_RATE,
        input=True,
        frames_per_buffer=_CHUNK,
    )
    chunks_needed = int(_RATE / _CHUNK * duration)
    try:
        for _ in range(chunks_needed):
            data = stream.read(_CHUNK, exception_on_overflow=False)
            rms = _rms(data)
            if rms < threshold_rms:
                return False
        return True
    except Exception:
        return False
    finally:
        stream.stop_stream()
        stream.close()
        pa.terminate()


def _rms(data: bytes) -> float:
    import struct, math
    count = len(data) // 2
    if count == 0:
        return 0.0
    shorts = struct.unpack(f"{count}h", data)
    mean_sq = sum(s * s for s in shorts) / count
    return math.sqrt(mean_sq)
