"""Conversation history search and retrieval utilities."""

import json
import logging
from pathlib import Path

import config
from brain import get_history

logger = logging.getLogger(__name__)

HISTORY_FILE = config.MEMORY_DIR / "conversation_history.json"


def _load_all() -> list[dict]:
    if HISTORY_FILE.exists():
        try:
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except Exception as e:
            logger.warning("Could not load history: %s", e)
    return get_history()


def search_history(query: str) -> str:
    """Search conversation history for a keyword."""
    history = _load_all()
    matches = [
        m for m in history
        if query.lower() in m.get("content", "").lower()
    ]
    if not matches:
        return f"No history found matching '{query}'."
    lines = [f"Found {len(matches)} match(es) for '{query}':"]
    for m in matches[-10:]:
        role = m.get("role", "?").capitalize()
        snippet = m["content"][:120].replace("\n", " ")
        lines.append(f"  [{role}] {snippet}…")
    return "\n".join(lines)


def recent_history(n: int = 5) -> str:
    """Return last n conversation turns."""
    history = _load_all()
    recent = history[-n * 2:]
    if not recent:
        return "No conversation history yet."
    lines = []
    for m in recent:
        role = m.get("role", "?").capitalize()
        content = m.get("content", "")[:200].replace("\n", " ")
        lines.append(f"[{role}] {content}")
    return "\n".join(lines)
