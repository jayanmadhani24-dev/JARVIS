"""Undo/redo stack for reversible actions (app launches, volume changes, etc.)."""

import logging
from collections import deque
from dataclasses import dataclass, field
from typing import Callable

logger = logging.getLogger(__name__)

_MAX_STACK = 50


@dataclass
class Action:
    description: str
    undo_fn: Callable
    redo_fn: Callable
    data: dict = field(default_factory=dict)


_undo_stack: deque[Action] = deque(maxlen=_MAX_STACK)
_redo_stack: deque[Action] = deque(maxlen=_MAX_STACK)


def push(description: str, undo_fn: Callable, redo_fn: Callable, data: dict = None) -> None:
    """Register a reversible action."""
    _undo_stack.append(Action(description, undo_fn, redo_fn, data or {}))
    _redo_stack.clear()


def undo() -> str:
    if not _undo_stack:
        return "Nothing to undo."
    action = _undo_stack.pop()
    try:
        action.undo_fn()
        _redo_stack.append(action)
        return f"Undone: {action.description}"
    except Exception as e:
        logger.error("Undo failed: %s", e)
        return f"Undo failed: {e}"


def redo() -> str:
    if not _redo_stack:
        return "Nothing to redo."
    action = _redo_stack.pop()
    try:
        action.redo_fn()
        _undo_stack.append(action)
        return f"Redone: {action.description}"
    except Exception as e:
        logger.error("Redo failed: %s", e)
        return f"Redo failed: {e}"


def action_history() -> str:
    if not _undo_stack:
        return "No actions recorded yet."
    lines = ["Recent actions (most recent first):"]
    for i, a in enumerate(reversed(list(_undo_stack)), 1):
        lines.append(f"  {i}. {a.description}")
    return "\n".join(lines)
