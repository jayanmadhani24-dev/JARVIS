"""Central configuration — single source of truth for all paths, keys, and constants."""

import logging
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

_cfg_logger = logging.getLogger(__name__)

# ── API Keys ────────────────────────────────────────────────────────────────
ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
ELEVENLABS_API_KEY: str = os.getenv("ELEVENLABS_API_KEY", "")
SPOTIFY_CLIENT_ID: str = os.getenv("SPOTIFY_CLIENT_ID", "")
SPOTIFY_CLIENT_SECRET: str = os.getenv("SPOTIFY_CLIENT_SECRET", "")

if not ANTHROPIC_API_KEY and not OPENAI_API_KEY:
    _cfg_logger.warning("Neither ANTHROPIC_API_KEY nor OPENAI_API_KEY is set — AI features will fail.")
elif not ANTHROPIC_API_KEY:
    _cfg_logger.warning("ANTHROPIC_API_KEY not set; Claude features will be unavailable.")
elif not OPENAI_API_KEY:
    _cfg_logger.warning("OPENAI_API_KEY not set; GPT features will be unavailable.")
SPOTIFY_REDIRECT_URI: str = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback")

# ── User Profile ─────────────────────────────────────────────────────────────
USER_NAME: str = os.getenv("USER_NAME", "User")
USER_COLLEGE: str = os.getenv("USER_COLLEGE", "College")
USER_YEAR: str = os.getenv("USER_YEAR", "1st")
USER_BRANCH: str = os.getenv("USER_BRANCH", "Engineering")
USER_GOALS: str = os.getenv("USER_GOALS", "")
USER_INTERESTS: str = os.getenv("USER_INTERESTS", "")
USER_CITY: str = os.getenv("USER_CITY", "Mumbai")

# ── ARIA Settings ─────────────────────────────────────────────────────────────
ARIA_NAME: str = "JARVIS"
ARIA_WAKE_WORD: str = "jarvis"
ACTIVE_DURATION: int = 180  # seconds before returning to wake-word mode

# ── Claude Settings ───────────────────────────────────────────────────────────
# Default daily model. Now a GPT model — Sonnet is reserved for complex tasks
# via the auto-escalation logic in brain.get_current_model().
CLAUDE_MODEL: str = "gpt-4o-mini"
MAX_TOKENS: int = 4096
HISTORY_LIMIT: int = 20  # messages kept in memory
TEMP_CHAT_EXPIRY_DAYS: int = 15

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR: Path = Path(__file__).parent
MEMORY_DIR: Path = BASE_DIR / "memory"
NOTES_PATH: Path = BASE_DIR / "notes"
GENERATED_FILES: Path = BASE_DIR / "generated_files"
LOGS_DIR: Path = BASE_DIR / "logs"

for _d in (MEMORY_DIR, MEMORY_DIR / "vector_db", NOTES_PATH, GENERATED_FILES, LOGS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ── WhatsApp Contacts ─────────────────────────────────────────────────────────
CONTACTS: dict[str, str] = {
    "mom": "+91XXXXXXXXXX",
    "dad": "+91XXXXXXXXXX",
    # add more contacts here
}

# ── App Paths ─────────────────────────────────────────────────────────────────
APP_PATHS: dict[str, str] = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "chrome": os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    "firefox": os.path.expandvars(r"%ProgramFiles%\Mozilla Firefox\firefox.exe"),
    "vscode": os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"),
    "spotify": os.path.expandvars(r"%APPDATA%\Spotify\Spotify.exe"),
    "explorer": "explorer.exe",
    "task manager": "taskmgr.exe",
    "paint": "mspaint.exe",
    "word": os.path.expandvars(r"%ProgramFiles%\Microsoft Office\root\Office16\WINWORD.EXE"),
    "excel": os.path.expandvars(r"%ProgramFiles%\Microsoft Office\root\Office16\EXCEL.EXE"),
    "powerpoint": os.path.expandvars(r"%ProgramFiles%\Microsoft Office\root\Office16\POWERPNT.EXE"),
}
