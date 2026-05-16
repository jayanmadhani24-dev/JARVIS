"""Clipboard utilities — copy last reply, read clipboard content."""

import logging

import pyperclip

logger = logging.getLogger(__name__)

_last_reply: str = ""


def set_last_reply(text: str) -> None:
    global _last_reply
    _last_reply = text


def copy_last() -> str:
    if not _last_reply:
        return "Nothing to copy yet."
    try:
        pyperclip.copy(_last_reply)
        return "Copied last reply to clipboard."
    except Exception as e:
        logger.error("Clipboard copy failed: %s", e)
        return f"Clipboard error: {e}"


def read_clipboard() -> str:
    try:
        content = pyperclip.paste()
        if not content:
            return "Clipboard is empty."
        return f"Clipboard content:\n{content[:2000]}"
    except Exception as e:
        logger.error("Clipboard read failed: %s", e)
        return f"Clipboard error: {e}"
