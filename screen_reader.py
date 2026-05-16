"""Screen reading via Claude Vision — captures full/window/region and describes it."""

import base64
import logging
from datetime import datetime
from pathlib import Path

import config

logger = logging.getLogger(__name__)


def _capture_screen(region: str = "full") -> str:
    """Capture screen region and return base64-encoded PNG."""
    import pyautogui
    from PIL import Image

    if region == "select":
        img = _select_region()
    elif region == "window":
        img = _capture_active_window()
    else:
        img = pyautogui.screenshot()

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = config.LOGS_DIR / f"screen_{ts}.png"
    img.save(str(path))

    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def _capture_active_window():
    """Capture the currently active window."""
    import pyautogui
    import pygetwindow as gw
    from PIL import Image

    active = gw.getActiveWindow()
    if active:
        left, top, right, bottom = active.left, active.top, active.right, active.bottom
        return pyautogui.screenshot(region=(left, top, right - left, bottom - top))
    return pyautogui.screenshot()


def _select_region():
    """Let user drag-select a region using a tkinter overlay."""
    import tkinter as tk
    import pyautogui
    from PIL import ImageGrab

    coords = {}

    def _on_press(e):
        coords["x1"], coords["y1"] = e.x_root, e.y_root

    def _on_release(e):
        coords["x2"], coords["y2"] = e.x_root, e.y_root
        root.destroy()

    root = tk.Tk()
    root.attributes("-fullscreen", True)
    root.attributes("-alpha", 0.3)
    root.configure(bg="black")
    root.bind("<ButtonPress-1>", _on_press)
    root.bind("<ButtonRelease-1>", _on_release)
    root.mainloop()

    if all(k in coords for k in ("x1", "y1", "x2", "y2")):
        x1, y1 = min(coords["x1"], coords["x2"]), min(coords["y1"], coords["y2"])
        x2, y2 = max(coords["x1"], coords["x2"]), max(coords["y1"], coords["y2"])
        return ImageGrab.grab(bbox=(x1, y1, x2, y2))
    import pyautogui
    return pyautogui.screenshot()


def _ask_claude_vision(image_b64: str, prompt: str) -> str:
    import anthropic
    from brain import get_current_model
    from cost_tracker import log_claude_usage
    model = get_current_model()
    if model.startswith("gpt") or model.startswith("o1"):
        model = config.CLAUDE_MODEL
    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY, timeout=30.0)
    resp = client.messages.create(
        model=model,
        max_tokens=1024,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/png",
                            "data": image_b64,
                        },
                    },
                    {"type": "text", "text": prompt},
                ],
            }
        ],
    )
    log_claude_usage(model, resp.usage.input_tokens, resp.usage.output_tokens)
    return resp.content[0].text


def read_screen(region: str = "full") -> str:
    try:
        img = _capture_screen(region)
        return _ask_claude_vision(img, "Please read and describe everything you see on this screen.")
    except Exception as e:
        return f"Screen read error: {e}"


def explain_error(region: str = "full") -> str:
    try:
        img = _capture_screen(region)
        return _ask_claude_vision(img, "I see an error on screen. Please explain what the error is and how to fix it.")
    except Exception as e:
        return f"Screen error analysis failed: {e}"


def summarize_screen(region: str = "full") -> str:
    try:
        img = _capture_screen(region)
        return _ask_claude_vision(img, "Give me a brief summary of what's on this screen.")
    except Exception as e:
        return f"Screen summary error: {e}"


def extract_text(region: str = "full") -> str:
    try:
        img = _capture_screen(region)
        return _ask_claude_vision(img, "Extract all the text you can read from this screen, preserving formatting.")
    except Exception as e:
        return f"Text extraction error: {e}"


def describe_ui(region: str = "full") -> str:
    try:
        img = _capture_screen(region)
        return _ask_claude_vision(img, "Describe the UI elements, layout, and interface shown on this screen.")
    except Exception as e:
        return f"UI description error: {e}"
