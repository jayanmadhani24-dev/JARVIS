"""Morning briefing — weather, calendar summary, and motivational message. Runs at 8 AM."""

import logging
import threading
from datetime import datetime

import schedule

import config
from brain import ask_aria
from system_control import get_weather
from tts import speak

logger = logging.getLogger(__name__)

_scheduled = False


def get_morning_briefing() -> str:
    """Build and return the morning briefing text."""
    now = datetime.now()
    date_str = now.strftime("%A, %B %d, %Y")
    time_str = now.strftime("%I:%M %p")

    weather = get_weather(config.USER_CITY)

    prompt = (
        f"Give me a brief, upbeat morning briefing for {config.USER_NAME} on {date_str} at {time_str}. "
        f"Weather: {weather}. "
        "Include: greeting, weather summary, a motivational thought for the day, and one productivity tip. "
        "Keep it under 100 words and conversational."
    )
    briefing = ask_aria(prompt)
    return briefing


def morning_briefing() -> str:
    """Deliver the morning briefing (text + TTS)."""
    text = get_morning_briefing()
    speak(text)
    return text


def _run_scheduled() -> None:
    logger.info("Running scheduled morning briefing…")
    morning_briefing()


def setup_morning_schedule() -> None:
    """Schedule daily 8 AM briefing. Call once on startup."""
    global _scheduled
    if _scheduled:
        return
    schedule.every().day.at("08:00").do(_run_scheduled)
    _scheduled = True

    def _loop():
        import time
        while True:
            schedule.run_pending()
            time.sleep(30)

    thread = threading.Thread(target=_loop, daemon=True)
    thread.start()
    logger.info("Morning briefing scheduled for 08:00 daily.")
