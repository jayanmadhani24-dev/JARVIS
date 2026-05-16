"""ARIA main server — voice loop + stdin bridge to Electron UI."""

import io
import logging
import re
import sys
import threading
import time

# Ensure UTF-8 buffered stdout for Electron
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", line_buffering=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stderr)],
)
logger = logging.getLogger("aria")

import config
from command_router import route
from tts import speak, stop as stop_tts, is_speaking
from clipboard_manager import set_last_reply
from morning_briefing import setup_morning_schedule


def _send(msg: str, msg_type: str = "reply") -> None:
    """Send a line to Electron's stdout listener."""
    if msg_type == "status":
        print(f"__status__:{msg}", flush=True)
    else:
        # Use \x01 as newline marker — won't collide with literal "\n" in user text.
        safe_msg = msg.replace("\n", "\x01")
        print(f"__reply__:{safe_msg}", flush=True)


def _send_chunk(delta: str) -> None:
    """Stream a partial reply token to the renderer."""
    if not delta:
        return
    safe = delta.replace("\n", "\x01")
    print(f"__chunk__:{safe}", flush=True)


def _send_chunk_end() -> None:
    print("__chunk_end__", flush=True)


def _send_notification(title: str, body: str, speak_aloud: bool = False) -> None:
    """Push a native Windows notification via Electron, optionally speaking the body."""
    safe_title = (title or "JARVIS").replace("|", "/").replace("\n", " ")
    safe_body  = (body or "").replace("|", "/").replace("\n", " ")
    print(f"__notify__:{safe_title}|{safe_body}", flush=True)
    if speak_aloud and not is_speaking():
        try:
            if title and title.lower() == "reminder":
                speak(f"Reminder. {body}")
            elif title:
                speak(f"{title}. {body}")
            else:
                speak(body)
        except Exception as e:
            logger.debug("Notification TTS failed: %s", e)


class _StreamingSpeaker:
    """Buffers streamed text and dispatches it to TTS one sentence at a time.

    The result: JARVIS starts speaking the first sentence within ~0.5s instead of
    waiting for the entire response to finish generating.
    """
    _SENT_RE = re.compile(r"(.+?[.!?]+)(?:\s+|$)", re.DOTALL)

    def __init__(self, is_active_fn=None) -> None:
        self._buf = ""
        self._spoken_any = False
        self._is_active = is_active_fn or (lambda: True)

    def feed(self, delta: str) -> None:
        if not self._is_active():
            return
        self._buf += delta
        while True:
            if len(self._buf) < 18:
                break
            m = self._SENT_RE.match(self._buf)
            if not m:
                break
            sentence = m.group(1).strip()
            self._buf = self._buf[m.end():]
            if sentence and self._is_active():
                speak(sentence)
                self._spoken_any = True

    def flush(self) -> None:
        tail = self._buf.strip()
        self._buf = ""
        if tail and self._is_active():
            speak(tail)
            self._spoken_any = True

    @property
    def spoken_any(self) -> bool:
        return self._spoken_any


# ── Request generation counter — cancels stale streams ──────────────────────
# When a new _handle_message starts, it bumps this counter. Older in-flight
# requests check this and drop their chunks instead of writing them to the UI.

_request_gen_lock = threading.Lock()
_current_request_gen = 0


def _claim_new_request() -> int:
    """Claim a new request generation and signal older ones to stop."""
    global _current_request_gen
    with _request_gen_lock:
        _current_request_gen += 1
        return _current_request_gen


def _is_request_current(gen: int) -> bool:
    return gen == _current_request_gen


_URL_RE = re.compile(r"https?://[^\s<>'\"]+")
_URL_CACHE: dict[str, str] = {}


def _fetch_url_text(url: str, max_chars: int = 6000) -> str:
    """Fetch a URL and return cleaned main text. Cached per-process."""
    if url in _URL_CACHE:
        return _URL_CACHE[url]
    try:
        import requests
        from bs4 import BeautifulSoup
    except ImportError:
        logger.warning("requests / beautifulsoup4 not installed — URL fetch disabled.")
        return ""
    try:
        resp = requests.get(
            url,
            timeout=10,
            headers={"User-Agent": "Mozilla/5.0 (compatible; ARIA/1.0)"},
        )
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "aside"]):
            tag.decompose()
        title = (soup.title.string.strip() if soup.title and soup.title.string else url)
        text = soup.get_text(separator="\n", strip=True)
        text = re.sub(r"\n{3,}", "\n\n", text)
        result = f"Title: {title}\n\n{text}"[:max_chars]
        _URL_CACHE[url] = result
        return result
    except Exception as e:
        logger.warning("URL fetch failed for %s: %s", url, e)
        return ""


def _inject_url_context(text: str) -> str:
    """If user message has URLs, fetch and append their content as context."""
    urls = _URL_RE.findall(text)
    if not urls:
        return text
    seen, ordered = set(), []
    for u in urls:
        u = u.rstrip(".,;:!?)\"'")
        if u not in seen:
            seen.add(u)
            ordered.append(u)
    blocks = []
    for u in ordered[:3]:  # cap at 3 URLs to avoid huge prompts
        content = _fetch_url_text(u)
        if content:
            blocks.append(f"--- Content from {u} ---\n{content}\n--- end ---")
    if not blocks:
        return text
    return text + "\n\n" + "\n\n".join(blocks)


def _handle_message(text: str) -> None:
    """Process one user message (typed or transcribed)."""
    text = text.strip()
    if not text:
        return

    if text == "__stop__":
        stop_tts()
        try:
            from voice import stop_listening
            stop_listening()
        except ImportError:
            pass
        _send("idle", "status")
        return

    if text == "__listen__":
        _listen_direct()
        return

    if text == "__transcribe__":
        _transcribe_direct()
        return

    if text == "__new_chat__":
        from brain import clear_history
        clear_history()
        logger.info("Conversation history cleared.")
        return

    if text.startswith("__forget_fact__:"):
        fact = text.split(":", 1)[1].strip()
        try:
            from memory_manager import forget_fact
            forget_fact(fact)
            logger.info("Forgot fact via UI: %s", fact[:40])
        except Exception as e:
            logger.warning("forget_fact failed: %s", e)
        return

    if text.startswith("__truncate__:"):
        try:
            n = int(text.split(":", 1)[1])
            from brain import truncate_history
            truncate_history(n)
            logger.info("History truncated to %d entries.", n)
        except (ValueError, IndexError) as e:
            logger.warning("Bad __truncate__ value: %s", e)
        return

    image_path = None
    file_paths: list[str] = []
    if text.startswith("__files__:"):
        rest = text.split("__files__:", 1)[1]
        if "||" in rest:
            paths_str, user_text = rest.split("||", 1)
        else:
            paths_str, user_text = rest, ""
        file_paths = [p.strip() for p in paths_str.split("|") if p.strip()]
        if user_text.strip():
            text = user_text.strip()
        elif len(file_paths) == 1:
            text = f"Analyze this file: {file_paths[0]}"
        else:
            text = f"Analyze these {len(file_paths)} files: " + ", ".join(file_paths)
        image_path = file_paths[0] if file_paths else None
    elif text.startswith("__file__:"):
        rest = text.split("__file__:", 1)[1]
        if "||" in rest:
            filepath, user_text = rest.split("||", 1)
            text = user_text.strip() or f"Analyze this file: {filepath}"
        else:
            filepath = rest
            text = f"Analyze this file: {filepath}"
        image_path = filepath.strip()
        file_paths = [image_path]

    # If multiple files, append non-primary ones as text context to the user message
    if len(file_paths) > 1:
        from pathlib import Path
        extras: list[str] = []
        for extra_path in file_paths[1:]:
            p = Path(extra_path)
            if not p.exists():
                continue
            try:
                content = p.read_text(encoding="utf-8", errors="ignore")[:8000]
                extras.append(f"--- File: {p.name} ---\n{content}\n--- end ---")
            except Exception as e:
                logger.warning("Could not read extra file %s: %s", extra_path, e)
        if extras:
            text = text + "\n\n" + "\n\n".join(extras)

    # Claim a fresh request generation — any in-flight request becomes "stale"
    # and its chunks will be silently dropped. Also stop any current TTS.
    my_gen = _claim_new_request()
    try:
        stop_tts()
    except Exception:
        pass
    # If a previous stream was open in the UI, close its bubble before opening a new one
    _send_chunk_end()

    _send("thinking", "status")
    text = _inject_url_context(text)
    streamed = {"any": False, "speaking_announced": False}
    speaker = _StreamingSpeaker(is_active_fn=lambda: _is_request_current(my_gen))

    def _chunk_cb(delta: str) -> None:
        if not _is_request_current(my_gen):
            return  # cancelled by a newer request
        streamed["any"] = True
        _send_chunk(delta)
        speaker.feed(delta)
        if not streamed["speaking_announced"] and speaker.spoken_any:
            streamed["speaking_announced"] = True
            _send("speaking", "status")

    try:
        reply = route(text, image_path=image_path, on_chunk=_chunk_cb)
    except Exception as e:
        logger.error("Route error: %s", e)
        reply = f"Sorry, something went wrong: {e}"

    # If a newer request superseded us, exit silently — no chunk_end, no TTS, no idle
    if not _is_request_current(my_gen):
        logger.info("Request %d superseded, aborting output.", my_gen)
        return

    speaker.flush()

    if streamed["any"]:
        _send_chunk_end()
    else:
        _send(reply)

    set_last_reply(reply)

    if not streamed["speaking_announced"]:
        _send("speaking", "status")
        if not speaker.spoken_any:
            speak(reply)

    # Wait for speech to finish, then signal idle.
    # NOTE: voice interrupt is handled by _voice_loop's own watcher when in voice mode.
    # Polling the mic from here too caused PyAudio device conflicts — symptom was
    # "mic stops registering after a while" because both watchers fought for the device.
    # The Stop button + new-message-cancels-old (via generation counter) cover the typed path.
    def _wait_idle():
        while is_speaking():
            if not _is_request_current(my_gen):
                return
            time.sleep(0.2)
        if _is_request_current(my_gen):
            _send("idle", "status")

    threading.Thread(target=_wait_idle, daemon=True).start()


def _listen_direct() -> None:
    """Ctrl+J: bypass wake word and listen for one command immediately."""
    def _run():
        try:
            from voice import listen_and_transcribe
            _send("active", "status")
            try:
                from voice_cues import play_cue
                play_cue()
            except Exception:
                time.sleep(0.08)
            text = listen_and_transcribe(silence_duration=0.7, max_duration=30.0)
            if text:
                try:
                    from brain import set_voice_mode
                    set_voice_mode(True)
                except Exception:
                    pass
                try:
                    _handle_message(text)
                finally:
                    try:
                        from brain import set_voice_mode
                        set_voice_mode(False)
                    except Exception:
                        pass
            else:
                _send("idle", "status")
        except ImportError:
            _send("idle", "status")
    threading.Thread(target=_run, daemon=True).start()


def _transcribe_direct() -> None:
    """Mic button in chat: record, transcribe, send text back to input box (no AI call)."""
    def _run():
        try:
            from voice import listen_and_transcribe
            _send("active", "status")
            while is_speaking():
                time.sleep(0.05)
            text = listen_and_transcribe(silence_duration=0.9, max_duration=15.0)
            if text:
                safe = text.replace("\n", " ")
                print(f"__transcript__:{safe}", flush=True)
        except ImportError:
            pass
        finally:
            _send("idle", "status")
    threading.Thread(target=_run, daemon=True).start()


def _stdin_listener() -> None:
    """Read typed messages from Electron via stdin."""
    for line in sys.stdin:
        line = line.strip()
        if line:
            threading.Thread(target=_handle_message, args=(line,), daemon=True).start()


def _voice_loop() -> None:
    """Wake-word driven voice loop."""
    try:
        from wake_word import wait_for_wake_word, check_voice_activity
        from voice import listen_and_transcribe
    except ImportError as e:
        logger.warning("Voice modules not available: %s — voice loop disabled.", e)
        return

    logger.info("Voice loop started. Say 'Hey Jarvis' to activate.")

    _wake_disabled_announced = False
    while True:
        try:
            # Respect wake_word toggle from user settings
            try:
                import json
                _s = json.loads((config.MEMORY_DIR / "user_settings.json").read_text("utf-8"))
                if _s.get("wake_word") is False:
                    if not _wake_disabled_announced:
                        _send("idle", "status")
                        _wake_disabled_announced = True
                    time.sleep(2)
                    continue
            except Exception:
                pass
            _wake_disabled_announced = False

            _send("listening_wake", "status")
            wait_for_wake_word(config.ARIA_WAKE_WORD)

            # Brief audio acknowledgment so the user KNOWS ARIA is listening,
            # but using pre-cached audio so there's no synthesis delay (~500ms total).
            _send("active", "status")
            try:
                from voice_cues import play_cue
                play_cue()  # blocks ~400-600ms while ARIA says "Yes?" / "Mhm?" / etc.
            except Exception:
                time.sleep(0.08)

            active_until = time.time() + config.ACTIVE_DURATION

            while time.time() < active_until:
                _send("listening", "status")
                # Tighter silence threshold (0.9s) feels conversational, not laggy
                text = listen_and_transcribe(silence_duration=0.7, max_duration=30.0)

                if not text:
                    # Check for voice activity to reset timer
                    continue

                logger.info("Heard: %s", text)
                active_until = time.time() + config.ACTIVE_DURATION  # reset timer
                try:
                    from brain import set_voice_mode
                    set_voice_mode(True)
                except Exception:
                    pass
                try:
                    _handle_message(text)
                finally:
                    try:
                        from brain import set_voice_mode
                        set_voice_mode(False)
                    except Exception:
                        pass

                # Wait for reply to finish speaking before re-listening
                while is_speaking():
                    # Interruption check
                    if check_voice_activity(duration=0.2):
                        stop_tts()
                        break
                    time.sleep(0.1)

            logger.info("Active window expired, returning to wake word.")
        except Exception as e:
            logger.error("Voice loop error: %s — recovering in 2s", e)
            time.sleep(2)


def _index_past_conversations() -> None:
    """Background task: index all archived conversations into long-term memory."""
    try:
        import long_term_memory
        n = long_term_memory.index_all_archives()
        if n:
            logger.info("LTM: indexed %d archived conversation(s).", n)
    except Exception as e:
        logger.warning("LTM startup indexing failed: %s", e)


def main() -> None:
    logger.info("JARVIS starting up…")
    _send("JARVIS online. Say 'Hey Jarvis' or type a message.", "status")

    threading.Thread(target=_index_past_conversations, daemon=True).start()

    # Start morning briefing scheduler
    try:
        setup_morning_schedule()
    except Exception as e:
        logger.warning("Morning briefing schedule failed: %s", e)

    # Start reminders scheduler
    try:
        import reminders
        reminders.start_scheduler(_send_notification)
    except Exception as e:
        logger.warning("Reminders scheduler failed to start: %s", e)

    # Pre-render voice ack cues so the first "Hey Jarvis" plays instantly
    def _prerender_cues():
        try:
            import voice_cues
            voice_cues.ensure_cached()
        except Exception as e:
            logger.warning("Voice cue prerender failed: %s", e)
    threading.Thread(target=_prerender_cues, daemon=True).start()

    # Stdin listener for Electron messages (runs on main-ish thread)
    stdin_thread = threading.Thread(target=_stdin_listener, daemon=True)
    stdin_thread.start()

    # Voice loop in background
    voice_thread = threading.Thread(target=_voice_loop, daemon=True)
    voice_thread.start()

    # Keep alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("JARVIS shutting down.")


if __name__ == "__main__":
    main()
