"""Reminders — natural-language scheduling, persistent storage, background firing.

Reminders survive restarts. When their time arrives, a registered notify_fn is
called (aria_server hooks this to native Windows notifications via Electron).
"""

import json
import logging
import re
import threading
import time as _time
import uuid
from datetime import datetime, time as dt_time, timedelta
from pathlib import Path

import config

logger = logging.getLogger(__name__)

REMINDERS_FILE = config.MEMORY_DIR / "reminders.json"

_lock = threading.Lock()
_reminders: list[dict] = []
_notify_fn = None
_scheduler_thread: threading.Thread | None = None

DAY_NAMES = {
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
    "friday": 4, "saturday": 5, "sunday": 6,
}


# ── Storage ──────────────────────────────────────────────────────────────────

def _now() -> datetime:
    return datetime.now().replace(microsecond=0)


def _load() -> None:
    global _reminders
    if REMINDERS_FILE.exists():
        try:
            _reminders = json.loads(REMINDERS_FILE.read_text(encoding="utf-8"))
            return
        except Exception as e:
            logger.warning("Could not load reminders: %s", e)
    _reminders = []


def _save() -> None:
    tmp = REMINDERS_FILE.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(_reminders, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(REMINDERS_FILE)
    except Exception as e:
        logger.warning("Could not save reminders: %s", e)


# ── Time parsing ─────────────────────────────────────────────────────────────

def parse_when(when: str) -> datetime | None:
    """Parse natural-language time expressions into a datetime, or return None.

    Supported forms:
      • 'in 20 minutes' / 'in 2 hours' / 'in 3 days'
      • 'today at 5pm' / 'tonight at 8' / 'tomorrow at 9am' / 'tomorrow morning'
      • 'monday at 3pm' / 'friday 9am'
      • Bare time: '9:30am' / '20:00' (today, or next day if past)
      • ISO 8601: '2026-05-15T14:30'
    """
    if not when:
        return None
    s = when.strip().lower()
    now = _now()

    # ISO 8601 first
    try:
        return datetime.fromisoformat(when)
    except Exception:
        pass

    # "in N <unit>"
    m = re.match(r"in\s+(\d+)\s*(seconds?|secs?|minutes?|mins?|hours?|hrs?|days?|weeks?)", s)
    if m:
        n = int(m.group(1))
        unit = m.group(2)
        if unit.startswith("sec"):
            return now + timedelta(seconds=n)
        if unit.startswith("min"):
            return now + timedelta(minutes=n)
        if unit.startswith("hour") or unit.startswith("hr"):
            return now + timedelta(hours=n)
        if unit.startswith("day"):
            return now + timedelta(days=n)
        if unit.startswith("week"):
            return now + timedelta(weeks=n)

    # Determine target date
    target_date = None
    if "tomorrow" in s:
        target_date = now.date() + timedelta(days=1)
    elif "today" in s or "tonight" in s:
        target_date = now.date()
    else:
        for name, idx in DAY_NAMES.items():
            if name in s:
                days_ahead = (idx - now.weekday()) % 7
                if days_ahead == 0:
                    days_ahead = 7
                target_date = now.date() + timedelta(days=days_ahead)
                break

    # Vague time-of-day phrases
    vague_time_map = {
        "morning": dt_time(9, 0),
        "noon": dt_time(12, 0),
        "afternoon": dt_time(15, 0),
        "evening": dt_time(18, 0),
        "night": dt_time(21, 0),
        "midnight": dt_time(0, 0),
    }
    for key, t in vague_time_map.items():
        if key in s:
            if target_date is None:
                target_date = now.date() if datetime.combine(now.date(), t) > now else now.date() + timedelta(days=1)
            return datetime.combine(target_date, t)

    # Explicit time: "at 5pm" / "9:30am" / "14:00"
    tm = re.search(r"(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", s)
    if tm:
        h = int(tm.group(1))
        mins = int(tm.group(2) or 0)
        ampm = tm.group(3)
        if ampm == "pm" and h < 12:
            h += 12
        elif ampm == "am" and h == 12:
            h = 0
        # "tonight" with bare hour <12 → PM
        if "tonight" in s and not ampm and h < 12:
            h += 12
        if not 0 <= h <= 23 or not 0 <= mins <= 59:
            return None

        if target_date is None:
            target_date = now.date()
            candidate = datetime.combine(target_date, dt_time(h, mins))
            if candidate <= now:
                candidate += timedelta(days=1)
            return candidate
        return datetime.combine(target_date, dt_time(h, mins))

    return None


# ── Public tool API ──────────────────────────────────────────────────────────

def add_reminder(text: str, when: str) -> str:
    if not text or not text.strip():
        return "Reminder needs text."
    dt = parse_when(when)
    if dt is None:
        return f"Couldn't parse '{when}'. Try 'in 20 minutes', 'tomorrow at 9am', or 'tonight at 8pm'."
    if dt <= _now():
        return f"That time has already passed ({dt.strftime('%Y-%m-%d %H:%M')})."

    rid = uuid.uuid4().hex[:8]
    item = {
        "id": rid,
        "text": text.strip(),
        "fire_at": dt.isoformat(),
        "created": _now().isoformat(),
    }
    with _lock:
        _reminders.append(item)
        _save()

    delta = dt - _now()
    if delta.total_seconds() < 3600:
        when_str = f"in {max(1, int(delta.total_seconds() / 60))} minutes"
    elif delta.days < 1:
        when_str = f"at {dt.strftime('%I:%M %p').lstrip('0').lower()}"
    elif delta.days == 1:
        when_str = f"tomorrow at {dt.strftime('%I:%M %p').lstrip('0').lower()}"
    else:
        when_str = f"on {dt.strftime('%A %b %d at %I:%M %p').replace(' 0', ' ').strip()}"

    return f"Reminder set {when_str}: \"{text.strip()}\""


def list_reminders() -> str:
    with _lock:
        if not _reminders:
            return "No pending reminders."
        items = sorted(_reminders, key=lambda x: x["fire_at"])
        lines = [f"You have {len(items)} reminder(s):"]
        for r in items:
            try:
                dt = datetime.fromisoformat(r["fire_at"])
                when_str = dt.strftime("%a %b %d at %I:%M %p").replace(" 0", " ").strip()
            except Exception:
                when_str = r["fire_at"]
            lines.append(f"  • [{r['id']}] {when_str}: {r['text']}")
        return "\n".join(lines)


def cancel_reminder(id_or_keyword: str) -> str:
    if not id_or_keyword:
        return "Need an id or keyword to cancel."
    target = id_or_keyword.strip().lower()
    with _lock:
        kept, cancelled = [], []
        for r in _reminders:
            if r["id"] == target or target in r["text"].lower():
                cancelled.append(r["text"])
            else:
                kept.append(r)
        _reminders[:] = kept
        _save()
    if not cancelled:
        return f"No reminders matched '{id_or_keyword}'."
    return f"Cancelled {len(cancelled)} reminder(s): {', '.join(cancelled[:3])}"


# ── Background scheduler ─────────────────────────────────────────────────────

def _scheduler_loop() -> None:
    while True:
        try:
            now = _now()
            to_fire: list[dict] = []
            with _lock:
                remaining: list[dict] = []
                for r in _reminders:
                    try:
                        if datetime.fromisoformat(r["fire_at"]) <= now:
                            to_fire.append(r)
                        else:
                            remaining.append(r)
                    except Exception:
                        pass  # skip malformed entries
                if to_fire:
                    _reminders[:] = remaining
                    _save()

            for r in to_fire:
                logger.info("Firing reminder: %s", r["text"][:80])
                if _notify_fn:
                    try:
                        _notify_fn("Reminder", r["text"], speak_aloud=True)
                    except Exception as e:
                        logger.warning("Notify call failed: %s", e)
        except Exception as e:
            logger.warning("Scheduler tick error: %s", e)
        _time.sleep(15)


def start_scheduler(notify_fn) -> None:
    """Initialise scheduler. notify_fn(title:str, body:str, speak:bool=False)."""
    global _notify_fn, _scheduler_thread
    _notify_fn = notify_fn
    _load()
    if _scheduler_thread is None or not _scheduler_thread.is_alive():
        _scheduler_thread = threading.Thread(target=_scheduler_loop, daemon=True, name="reminder-scheduler")
        _scheduler_thread.start()
        logger.info("Reminder scheduler started (%d pending).", len(_reminders))
