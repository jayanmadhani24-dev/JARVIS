"""Browser automation via Playwright Chromium — lazy startup, single shared page."""

import logging

logger = logging.getLogger(__name__)

_playwright = None
_browser = None
_page = None


def _get_page():
    global _playwright, _browser, _page
    if _page is None:
        from playwright.sync_api import sync_playwright
        logger.info("Starting Playwright browser…")
        _playwright = sync_playwright().start()
        _browser = _playwright.chromium.launch(headless=False)
        context = _browser.new_context()
        _page = context.new_page()
        logger.info("Browser ready.")
    return _page


def _reset() -> None:
    """Reset browser state so the next call gets a fresh page."""
    global _playwright, _browser, _page
    try:
        if _browser:
            _browser.close()
        if _playwright:
            _playwright.stop()
    except Exception:
        pass
    _playwright = _browser = _page = None


def browser_open(url: str) -> str:
    try:
        page = _get_page()
        page.goto(url)
        return f"Opened {url}"
    except Exception as e:
        _reset()
        return f"Browser error: {e}"


def browser_open_tabs(urls: list[str]) -> str:
    try:
        page = _get_page()
        page.goto(urls[0])
        context = page.context
        for url in urls[1:]:
            new_page = context.new_page()
            new_page.goto(url)
        return f"Opened {len(urls)} tab(s)."
    except Exception as e:
        _reset()
        return f"Browser error: {e}"


def browser_click(selector: str) -> str:
    try:
        _get_page().click(selector)
        return f"Clicked '{selector}'."
    except Exception as e:
        _reset()
        return f"Browser error: {e}"


def browser_fill(selector: str, text: str) -> str:
    try:
        _get_page().fill(selector, text)
        return f"Filled '{selector}' with text."
    except Exception as e:
        _reset()
        return f"Browser error: {e}"


def browser_press(key: str) -> str:
    try:
        _get_page().keyboard.press(key)
        return f"Pressed '{key}'."
    except Exception as e:
        _reset()
        return f"Browser error: {e}"


def browser_title() -> str:
    try:
        return f"Page title: {_get_page().title()}"
    except Exception as e:
        _reset()
        return f"Browser error: {e}"


def browser_text() -> str:
    try:
        text = _get_page().inner_text("body")[:3000]
        return f"Page text:\n{text}"
    except Exception as e:
        _reset()
        return f"Browser error: {e}"


def browser_screenshot() -> str:
    from datetime import datetime
    import config
    try:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = config.LOGS_DIR / f"browser_{ts}.png"
        _get_page().screenshot(path=str(path))
        return f"Browser screenshot saved to {path}"
    except Exception as e:
        _reset()
        return f"Browser error: {e}"


def browser_back() -> str:
    try:
        _get_page().go_back()
        return "Navigated back."
    except Exception as e:
        _reset()
        return f"Browser error: {e}"


def browser_forward() -> str:
    try:
        _get_page().go_forward()
        return "Navigated forward."
    except Exception as e:
        _reset()
        return f"Browser error: {e}"


def browser_close() -> str:
    global _playwright, _browser, _page
    try:
        if _browser:
            _browser.close()
        if _playwright:
            _playwright.stop()
        _playwright = _browser = _page = None
        return "Browser closed."
    except Exception as e:
        return f"Browser error: {e}"
