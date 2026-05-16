"""AI-powered command dispatcher — executes native tool calls."""

import logging

from memory_manager import get_memory_context

logger = logging.getLogger(__name__)


# ── Action Handler Registry ───────────────────────────────────────────────────

def _h_open_app(data):
    from system_control import open_app
    return open_app(data.get("app", ""))

def _h_search_google(data):
    from system_control import search_google
    return search_google(data.get("query", ""))

def _h_youtube(data):
    from system_control import open_youtube
    return open_youtube(data.get("query", ""))

def _h_weather(data):
    from system_control import get_weather
    return get_weather(data.get("city"))

def _h_screenshot(data):
    from system_control import take_screenshot
    return take_screenshot()

def _h_volume_up(data):
    from system_control import volume_up
    import undo_manager
    from system_control import restore_volume
    undo_manager.push("volume up", restore_volume, lambda: volume_up(data.get("amount", 10)))
    return volume_up(data.get("amount", 10))

def _h_volume_down(data):
    from system_control import volume_down
    import undo_manager
    from system_control import restore_volume
    undo_manager.push("volume down", restore_volume, lambda: volume_down(data.get("amount", 10)))
    return volume_down(data.get("amount", 10))

def _h_mute(data):
    from system_control import mute_volume
    return mute_volume()

def _h_whatsapp(data):
    from whatsapp_sender import send_whatsapp
    return send_whatsapp(data.get("contact", ""), data.get("message", ""))

def _h_list_contacts(data):
    from whatsapp_sender import list_contacts
    return list_contacts()

def _h_play_music(data):
    from spotify_control import play_music
    return play_music(data.get("query", ""))

def _h_pause_music(data):
    from spotify_control import pause_music
    return pause_music()

def _h_resume_music(data):
    from spotify_control import resume_music
    return resume_music()

def _h_next_track(data):
    from spotify_control import next_track
    return next_track()

def _h_previous_track(data):
    from spotify_control import previous_track
    return previous_track()

def _h_what_playing(data):
    from spotify_control import what_playing
    return what_playing()

def _h_spotify_volume(data):
    from spotify_control import set_volume
    return set_volume(data.get("level", 50))

def _h_shuffle_on(data):
    from spotify_control import shuffle_on
    return shuffle_on()

def _h_shuffle_off(data):
    from spotify_control import shuffle_off
    return shuffle_off()

def _h_list_spotify_devices(data):
    from spotify_control import list_devices
    return list_devices()

def _h_create_ppt(data):
    from file_generator import create_ppt
    return create_ppt(data.get("topic", ""), data.get("slides", 5))

def _h_create_word(data):
    from file_generator import create_word
    return create_word(data.get("topic", ""))

def _h_create_excel(data):
    from file_generator import create_excel
    return create_excel(data.get("topic", ""))

def _h_generate_image(data):
    from image_gen import generate_image
    return generate_image(data.get("prompt", ""), size=data.get("size", "1024x1024"))

def _h_read_screen(data):
    from screen_reader import read_screen
    return read_screen(data.get("region", "full"))

def _h_explain_error(data):
    from screen_reader import explain_error
    return explain_error(data.get("region", "full"))

def _h_summarize_screen(data):
    from screen_reader import summarize_screen
    return summarize_screen(data.get("region", "full"))

def _h_extract_text(data):
    from screen_reader import extract_text
    return extract_text(data.get("region", "full"))

def _h_describe_ui(data):
    from screen_reader import describe_ui
    return describe_ui(data.get("region", "full"))

def _h_browser_open(data):
    from browser_control import browser_open
    return browser_open(data.get("url", ""))

def _h_browser_open_tabs(data):
    from browser_control import browser_open_tabs
    return browser_open_tabs(data.get("urls", []))

def _h_browser_click(data):
    from browser_control import browser_click
    return browser_click(data.get("selector", ""))

def _h_browser_fill(data):
    from browser_control import browser_fill
    return browser_fill(data.get("selector", ""), data.get("text", ""))

def _h_browser_press(data):
    from browser_control import browser_press
    return browser_press(data.get("key", ""))

def _h_browser_title(data):
    from browser_control import browser_title
    return browser_title()

def _h_browser_text(data):
    from browser_control import browser_text
    return browser_text()

def _h_browser_screenshot(data):
    from browser_control import browser_screenshot
    return browser_screenshot()

def _h_browser_back(data):
    from browser_control import browser_back
    return browser_back()

def _h_browser_forward(data):
    from browser_control import browser_forward
    return browser_forward()

def _h_browser_close(data):
    from browser_control import browser_close
    return browser_close()

def _h_ask_notes(data):
    from notes_qa import ask_notes
    return ask_notes(data.get("question", ""))

def _h_index_notes(data):
    from notes_qa import index_notes
    return index_notes()

def _h_remember(data):
    from memory_manager import add_permanent_fact
    return add_permanent_fact(data.get("fact", ""))

def _h_forget(data):
    from memory_manager import forget_fact
    return forget_fact(data.get("fact", ""))

def _h_list_memory(data):
    from memory_manager import list_facts
    return list_facts()

def _h_set_preference(data):
    from memory_manager import set_preference
    return set_preference(data.get("key", ""), data.get("value", ""))

def _h_clear_history(data):
    from brain import clear_history
    clear_history()
    return "Conversation history cleared."

def _h_search_history(data):
    from history_manager import search_history
    return search_history(data.get("query", ""))

def _h_recent_history(data):
    from history_manager import recent_history
    return recent_history(data.get("n", 5))

def _h_undo(data):
    import undo_manager
    return undo_manager.undo()

def _h_redo(data):
    import undo_manager
    return undo_manager.redo()

def _h_action_history(data):
    import undo_manager
    return undo_manager.action_history()

def _h_cost_today(data):
    from cost_tracker import cost_today
    return cost_today()

def _h_cost_month(data):
    from cost_tracker import cost_month
    return cost_month()

def _h_cost_total(data):
    from cost_tracker import cost_total
    return cost_total()

def _h_cost_top(data):
    from cost_tracker import cost_top
    return cost_top()

def _h_morning_briefing(data):
    from morning_briefing import morning_briefing
    return morning_briefing()

def _h_stop_speaking(data):
    from tts import stop
    stop()
    return "Stopped speaking."

def _h_copy_last(data):
    from clipboard_manager import copy_last
    return copy_last()

def _h_read_clipboard(data):
    from clipboard_manager import read_clipboard
    return read_clipboard()

def _h_get_active_window(data):
    from system_control import get_active_window
    return get_active_window()

def _h_system_play_pause(data):
    from system_control import system_play_pause
    return system_play_pause()

def _h_system_next_track(data):
    from system_control import system_next_track
    return system_next_track()

def _h_system_prev_track(data):
    from system_control import system_prev_track
    return system_prev_track()


# ── File Operations ──────────────────────────────────────────────────────────

def _h_read_file(data):
    from file_ops import read_file
    return read_file(data.get("path", ""), int(data.get("max_chars", 40000)))

def _h_write_file(data):
    from file_ops import write_file
    return write_file(data.get("path", ""), data.get("content", ""), bool(data.get("overwrite", True)))

def _h_append_file(data):
    from file_ops import append_file
    return append_file(data.get("path", ""), data.get("content", ""))

def _h_list_directory(data):
    from file_ops import list_directory
    return list_directory(data.get("path", "home"), bool(data.get("show_hidden", False)))

def _h_search_files(data):
    from file_ops import search_files
    return search_files(data.get("directory", "home"), data.get("pattern", "*"), bool(data.get("recursive", True)))

def _h_grep_in_files(data):
    from file_ops import grep_in_files
    return grep_in_files(data.get("directory", "home"), data.get("query", ""), data.get("file_pattern", "*.txt"))

def _h_create_directory(data):
    from file_ops import create_directory
    return create_directory(data.get("path", ""))

def _h_delete_file(data):
    from file_ops import delete_file
    return delete_file(data.get("path", ""))

def _h_delete_directory(data):
    from file_ops import delete_directory
    return delete_directory(data.get("path", ""), bool(data.get("force", False)))

def _h_move_file(data):
    from file_ops import move_file
    return move_file(data.get("src", ""), data.get("dest", ""))

def _h_copy_file(data):
    from file_ops import copy_file
    return copy_file(data.get("src", ""), data.get("dest", ""))

def _h_file_info(data):
    from file_ops import file_info
    return file_info(data.get("path", ""))

def _h_file_exists(data):
    from file_ops import file_exists
    return file_exists(data.get("path", ""))

def _h_edit_file(data):
    from file_ops import edit_file
    return edit_file(
        data.get("path", ""),
        data.get("old_string", ""),
        data.get("new_string", ""),
        bool(data.get("replace_all", False)),
    )

def _h_run_command(data):
    from shell_runner import run_command
    return run_command(
        data.get("command", ""),
        cwd=data.get("cwd"),
        timeout=int(data.get("timeout", 120)),
    )


# ── Reminders & Research ─────────────────────────────────────────────────────

def _h_set_reminder(data):
    from reminders import add_reminder
    return add_reminder(data.get("text", ""), data.get("when", ""))

def _h_list_reminders(data):
    from reminders import list_reminders
    return list_reminders()

def _h_cancel_reminder(data):
    from reminders import cancel_reminder
    return cancel_reminder(data.get("id_or_keyword", ""))

def _h_web_research(data):
    from research import web_research
    return web_research(data.get("query", ""), int(data.get("depth", 3)))

def _h_fetch_url(data):
    from research import fetch_url
    return fetch_url(data.get("url", ""), int(data.get("max_chars", 8000)))

# ── PC Control ────────────────────────────────────────────────────────────────

def _h_type_text(data):
    from pc_control import type_text
    return type_text(data.get("text", ""), data.get("interval", 0.03))

def _h_press_key(data):
    from pc_control import press_key
    return press_key(data.get("key", ""))

def _h_hotkey(data):
    from pc_control import type_hotkey
    return type_hotkey(*data.get("keys", []))

def _h_click_at(data):
    from pc_control import click_at
    return click_at(int(data.get("x", 0)), int(data.get("y", 0)))

def _h_right_click_at(data):
    from pc_control import right_click_at
    return right_click_at(int(data.get("x", 0)), int(data.get("y", 0)))

def _h_double_click_at(data):
    from pc_control import double_click_at
    return double_click_at(int(data.get("x", 0)), int(data.get("y", 0)))

def _h_move_mouse(data):
    from pc_control import move_mouse
    return move_mouse(int(data.get("x", 0)), int(data.get("y", 0)))

def _h_scroll_screen(data):
    from pc_control import scroll_screen
    return scroll_screen(data.get("direction", "down"), int(data.get("amount", 3)))

def _h_drag_mouse(data):
    from pc_control import drag_mouse
    return drag_mouse(int(data.get("x1", 0)), int(data.get("y1", 0)),
                      int(data.get("x2", 0)), int(data.get("y2", 0)))

def _h_get_mouse_position(data):
    from pc_control import get_mouse_position
    return get_mouse_position()

def _h_get_screen_size(data):
    from pc_control import get_screen_size
    return get_screen_size()

def _h_list_windows(data):
    from pc_control import list_windows
    return list_windows()

def _h_focus_window(data):
    from pc_control import focus_window
    return focus_window(data.get("title", ""))

def _h_minimize_window(data):
    from pc_control import minimize_window
    return minimize_window(data.get("title", ""))

def _h_maximize_window(data):
    from pc_control import maximize_window
    return maximize_window(data.get("title", ""))

def _h_copy_selection(data):
    from pc_control import copy_selection
    return copy_selection()

def _h_paste_clipboard(data):
    from pc_control import paste_clipboard
    return paste_clipboard()


ACTION_HANDLERS: dict = {
    # System
    "open_app": _h_open_app,
    "search_google": _h_search_google,
    "youtube": _h_youtube,
    "weather": _h_weather,
    "screenshot": _h_screenshot,
    "volume_up": _h_volume_up,
    "volume_down": _h_volume_down,
    "mute": _h_mute,
    # Communication
    "whatsapp": _h_whatsapp,
    "list_contacts": _h_list_contacts,
    # Spotify
    "play_music": _h_play_music,
    "pause_music": _h_pause_music,
    "resume_music": _h_resume_music,
    "next_track": _h_next_track,
    "previous_track": _h_previous_track,
    "what_playing": _h_what_playing,
    "spotify_volume": _h_spotify_volume,
    "shuffle_on": _h_shuffle_on,
    "shuffle_off": _h_shuffle_off,
    "list_spotify_devices": _h_list_spotify_devices,
    # File generation
    "create_ppt": _h_create_ppt,
    "create_word": _h_create_word,
    "create_excel": _h_create_excel,
    # Image
    "generate_image": _h_generate_image,
    # Screen
    "read_screen": _h_read_screen,
    "explain_error": _h_explain_error,
    "summarize_screen": _h_summarize_screen,
    "extract_text": _h_extract_text,
    "describe_ui": _h_describe_ui,
    # Browser
    "browser_open": _h_browser_open,
    "browser_open_tabs": _h_browser_open_tabs,
    "browser_click": _h_browser_click,
    "browser_fill": _h_browser_fill,
    "browser_press": _h_browser_press,
    "browser_title": _h_browser_title,
    "browser_text": _h_browser_text,
    "browser_screenshot": _h_browser_screenshot,
    "browser_back": _h_browser_back,
    "browser_forward": _h_browser_forward,
    "browser_close": _h_browser_close,
    # Notes
    "ask_notes": _h_ask_notes,
    "index_notes": _h_index_notes,
    # Memory
    "remember": _h_remember,
    "forget": _h_forget,
    "list_memory": _h_list_memory,
    "set_preference": _h_set_preference,
    # History
    "clear_history": _h_clear_history,
    "search_history": _h_search_history,
    "recent_history": _h_recent_history,
    # Undo
    "undo": _h_undo,
    "redo": _h_redo,
    "action_history": _h_action_history,
    # Costs
    "cost_today": _h_cost_today,
    "cost_month": _h_cost_month,
    "cost_total": _h_cost_total,
    "cost_top": _h_cost_top,
    # Other
    "morning_briefing": _h_morning_briefing,
    "stop_speaking": _h_stop_speaking,
    "copy_last": _h_copy_last,
    "read_clipboard": _h_read_clipboard,
    "get_active_window": _h_get_active_window,
    "system_play_pause": _h_system_play_pause,
    "system_next_track": _h_system_next_track,
    "system_prev_track": _h_system_prev_track,
    # File operations
    "read_file":        _h_read_file,
    "write_file":       _h_write_file,
    "append_file":      _h_append_file,
    "list_directory":   _h_list_directory,
    "search_files":     _h_search_files,
    "grep_in_files":    _h_grep_in_files,
    "create_directory": _h_create_directory,
    "delete_file":      _h_delete_file,
    "delete_directory": _h_delete_directory,
    "move_file":        _h_move_file,
    "copy_file":        _h_copy_file,
    "file_info":        _h_file_info,
    "file_exists":      _h_file_exists,
    "edit_file":        _h_edit_file,
    "run_command":      _h_run_command,
    # Reminders & research
    "set_reminder":     _h_set_reminder,
    "list_reminders":   _h_list_reminders,
    "cancel_reminder":  _h_cancel_reminder,
    "web_research":     _h_web_research,
    "fetch_url":        _h_fetch_url,
    # PC Control
    "type_text": _h_type_text,
    "press_key": _h_press_key,
    "hotkey": _h_hotkey,
    "click_at": _h_click_at,
    "right_click_at": _h_right_click_at,
    "double_click_at": _h_double_click_at,
    "move_mouse": _h_move_mouse,
    "scroll_screen": _h_scroll_screen,
    "drag_mouse": _h_drag_mouse,
    "get_mouse_position": _h_get_mouse_position,
    "get_screen_size": _h_get_screen_size,
    "list_windows": _h_list_windows,
    "focus_window": _h_focus_window,
    "minimize_window": _h_minimize_window,
    "maximize_window": _h_maximize_window,
    "copy_selection": _h_copy_selection,
    "paste_clipboard": _h_paste_clipboard,
}


def route(user_message: str, image_path: str = None, on_chunk=None) -> str:
    """Route user message through the agentic loop — Claude chains tool calls until done."""
    from brain import run_agent
    memory_ctx = get_memory_context()
    return run_agent(user_message, memory_ctx, image_path=image_path, on_chunk=on_chunk)
