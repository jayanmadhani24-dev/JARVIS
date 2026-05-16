"""Voice transcription using faster-whisper (base model, int8 quantization)."""

import logging
import queue
import tempfile
import threading
import wave
from pathlib import Path

import pyaudio

logger = logging.getLogger(__name__)

_model = None
_RATE = 16000
_CHUNK = 1024
_CHANNELS = 1
_FORMAT = pyaudio.paInt16
_stop_listening = threading.Event()


def stop_listening() -> None:
    """Signal active recording to stop early."""
    _stop_listening.set()


def _get_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        # tiny.en is ~3-5× faster than base on CPU for English-only speech.
        # Accuracy drop is minor for natural conversational input. Big latency win.
        logger.info("Loading Whisper model (tiny.en, int8 CPU)…")
        _model = WhisperModel("tiny.en", device="cpu", compute_type="int8")
        logger.info("Whisper ready.")
    return _model


def record_until_silence(
    silence_duration: float = 1.5,
    max_duration: float = 30.0,
    energy_threshold: int = 400,
    initial_timeout: float = 6.0,
) -> bytes | None:
    """Record from mic until silence or max_duration. Returns raw PCM bytes or None."""
    pa = pyaudio.PyAudio()
    stream = pa.open(
        format=_FORMAT,
        channels=_CHANNELS,
        rate=_RATE,
        input=True,
        frames_per_buffer=_CHUNK,
    )
    # Drain any stale audio buffered while ARIA was speaking or between sessions.
    # Without this, the next session can pick up audio captured during TTS playback.
    try:
        drain_chunks = int(_RATE / _CHUNK * 0.15)  # ~150ms of stale data
        for _ in range(drain_chunks):
            stream.read(_CHUNK, exception_on_overflow=False)
    except Exception:
        pass

    frames = []
    silent_chunks = 0
    silence_limit = int(_RATE / _CHUNK * silence_duration)
    max_chunks = int(_RATE / _CHUNK * max_duration)
    initial_limit = int(_RATE / _CHUNK * initial_timeout)
    speaking_started = False
    chunks_recorded = 0
    _stop_listening.clear()

    try:
        for _ in range(max_chunks):
            if _stop_listening.is_set():
                break
            data = stream.read(_CHUNK, exception_on_overflow=False)
            frames.append(data)
            chunks_recorded += 1
            rms = _rms(data)
            if rms > energy_threshold:
                speaking_started = True
                silent_chunks = 0
            elif speaking_started:
                silent_chunks += 1
                if silent_chunks >= silence_limit:
                    break
            elif chunks_recorded >= initial_limit:
                # No speech detected within initial_timeout — give up early
                break
    finally:
        stream.stop_stream()
        stream.close()
        pa.terminate()

    if not speaking_started:
        return None
    return b"".join(frames)


def _rms(data: bytes) -> float:
    import struct, math
    count = len(data) // 2
    if count == 0:
        return 0.0
    shorts = struct.unpack(f"{count}h", data)
    mean_sq = sum(s * s for s in shorts) / count
    return math.sqrt(mean_sq)


def transcribe(pcm_data: bytes) -> str:
    """Transcribe raw PCM bytes to text."""
    model = _get_model()
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        tmp_path = f.name
    try:
        with wave.open(tmp_path, "wb") as wf:
            wf.setnchannels(_CHANNELS)
            wf.setsampwidth(2)
            wf.setframerate(_RATE)
            wf.writeframes(pcm_data)
        segments, _ = model.transcribe(
            tmp_path,
            beam_size=1,           # greedy decode — faster, accuracy hit negligible for short utterances
            language="en",
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 250},
        )
        parts = [seg.text for seg in segments if seg.no_speech_prob < 0.6]
        return " ".join(parts).strip()
    finally:
        Path(tmp_path).unlink(missing_ok=True)


def listen_and_transcribe(
    silence_duration: float = 1.5,
    max_duration: float = 30.0,
) -> str | None:
    """Record + transcribe in one call. Returns text or None if silent."""
    pcm = record_until_silence(silence_duration=silence_duration, max_duration=max_duration)
    if pcm is None:
        return None
    return transcribe(pcm) or None
