"""Windows autostart — register ARIA to launch at login via HKCU registry run key."""

import logging
import winreg
from pathlib import Path

logger = logging.getLogger(__name__)

_REG_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"
_REG_VALUE = "ARIA"


def _find_electron(base: Path) -> tuple[str, str]:
    """Return (exe_path, args) for the best available launcher."""
    built = base / "dist" / "ARIA.exe"
    if built.exists():
        return str(built), ""
    dev = base / "node_modules" / "electron" / "dist" / "electron.exe"
    if dev.exists():
        return str(dev), f'"{base}"'
    raise FileNotFoundError(
        "No ARIA executable found. Build the app first with 'npm run build:win'."
    )


def register_autostart(electron_path: str | None = None) -> str:
    """Register ARIA to start at Windows login (no admin required)."""
    base = Path(__file__).parent
    try:
        if electron_path:
            exe, args = electron_path, ""
        else:
            exe, args = _find_electron(base)

        launch_cmd = f'"{exe}" {args}'.strip()

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REG_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, _REG_VALUE, 0, winreg.REG_SZ, launch_cmd)

        return f"ARIA registered to start at login.\nCommand: {launch_cmd}"
    except FileNotFoundError as e:
        return str(e)
    except OSError as e:
        return f"Registry write failed: {e}"


def remove_autostart() -> str:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REG_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, _REG_VALUE)
        return "ARIA autostart removed."
    except FileNotFoundError:
        return "ARIA autostart entry not found."
    except OSError as e:
        return f"Registry delete failed: {e}"


if __name__ == "__main__":
    print(register_autostart())
