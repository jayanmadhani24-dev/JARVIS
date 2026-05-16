"""Full PC control via pyautogui — mouse, keyboard, typing, drag, scroll."""

import logging
import time

logger = logging.getLogger(__name__)


def _gui():
    try:
        import pyautogui
        pyautogui.FAILSAFE = True   # move mouse to top-left to abort any runaway action
        pyautogui.PAUSE = 0.05      # small delay between actions for stability
        return pyautogui
    except ImportError:
        raise RuntimeError("pyautogui not installed — run: pip install pyautogui")


# ── Typing ────────────────────────────────────────────────────────────────────

def type_text(text: str, interval: float = 0.03) -> str:
    """Type text into whatever window currently has focus."""
    _gui().write(text, interval=interval)
    return f"Typed: {text[:60]}{'...' if len(text) > 60 else ''}"


def type_hotkey(*keys: str) -> str:
    """Press a keyboard shortcut — e.g. hotkey('ctrl', 'c') for copy."""
    _gui().hotkey(*keys)
    return f"Pressed: {'+'.join(keys)}"


def press_key(key: str) -> str:
    """Press a single key by name — enter, escape, tab, space, f1-f12, etc."""
    _gui().press(key)
    return f"Pressed key: {key}"


def hold_and_type(modifier: str, text: str) -> str:
    """Hold a modifier key while typing — e.g. hold_and_type('shift', 'hello') types HELLO."""
    gui = _gui()
    with gui.hold(modifier):
        gui.write(text, interval=0.03)
    return f"Held {modifier} while typing: {text}"


# ── Mouse ─────────────────────────────────────────────────────────────────────

def click_at(x: int, y: int) -> str:
    """Left-click at screen coordinates."""
    _gui().click(x, y)
    return f"Clicked at ({x}, {y})"


def right_click_at(x: int, y: int) -> str:
    """Right-click at screen coordinates."""
    _gui().rightClick(x, y)
    return f"Right-clicked at ({x}, {y})"


def double_click_at(x: int, y: int) -> str:
    """Double-click at screen coordinates."""
    _gui().doubleClick(x, y)
    return f"Double-clicked at ({x}, {y})"


def move_mouse(x: int, y: int, duration: float = 0.3) -> str:
    """Smoothly move the mouse to screen coordinates without clicking."""
    _gui().moveTo(x, y, duration=duration)
    return f"Mouse moved to ({x}, {y})"


def drag_mouse(x1: int, y1: int, x2: int, y2: int, duration: float = 0.4) -> str:
    """Click and drag from (x1,y1) to (x2,y2)."""
    _gui().drag(x1, y1, x2, y2, duration=duration, button='left')
    return f"Dragged from ({x1},{y1}) to ({x2},{y2})"


def scroll_screen(direction: str, amount: int = 3) -> str:
    """Scroll the screen up or down."""
    clicks = amount if direction.lower() == "up" else -amount
    _gui().scroll(clicks)
    return f"Scrolled {direction} by {amount}"


def get_mouse_position() -> str:
    """Return the current mouse cursor position."""
    pos = _gui().position()
    return f"Mouse is at ({pos.x}, {pos.y})"


def get_screen_size() -> str:
    """Return the screen resolution."""
    size = _gui().size()
    return f"Screen size: {size.width} × {size.height}"


# ── Window management (via pygetwindow) ───────────────────────────────────────

def list_windows() -> str:
    """List all open window titles."""
    try:
        import pygetwindow as gw
        titles = [t for t in gw.getAllTitles() if t.strip()]
        return "\n".join(titles) if titles else "No windows found"
    except ImportError:
        return "pygetwindow not installed — run: pip install pygetwindow"


def focus_window(title: str) -> str:
    """Bring a window to the foreground by partial title match."""
    try:
        import pygetwindow as gw
        wins = gw.getWindowsWithTitle(title)
        if not wins:
            return f"No window found matching '{title}'"
        wins[0].activate()
        time.sleep(0.3)
        return f"Focused window: {wins[0].title}"
    except ImportError:
        return "pygetwindow not installed — run: pip install pygetwindow"
    except Exception as e:
        return f"Could not focus window: {e}"


def minimize_window(title: str) -> str:
    try:
        import pygetwindow as gw
        wins = gw.getWindowsWithTitle(title)
        if not wins:
            return f"No window found matching '{title}'"
        wins[0].minimize()
        return f"Minimized: {wins[0].title}"
    except ImportError:
        return "pygetwindow not installed — run: pip install pygetwindow"


def maximize_window(title: str) -> str:
    try:
        import pygetwindow as gw
        wins = gw.getWindowsWithTitle(title)
        if not wins:
            return f"No window found matching '{title}'"
        wins[0].maximize()
        return f"Maximized: {wins[0].title}"
    except ImportError:
        return "pygetwindow not installed — run: pip install pygetwindow"


# ── Clipboard ─────────────────────────────────────────────────────────────────

def copy_selection() -> str:
    """Copy selected text/content using Ctrl+C."""
    _gui().hotkey('ctrl', 'c')
    time.sleep(0.15)
    try:
        import pyperclip
        return pyperclip.paste() or "Copied (clipboard empty or non-text)"
    except ImportError:
        return "Copied to clipboard"


def paste_clipboard() -> str:
    """Paste clipboard content using Ctrl+V."""
    _gui().hotkey('ctrl', 'v')
    return "Pasted from clipboard"
