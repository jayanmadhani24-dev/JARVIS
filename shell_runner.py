"""Shell command execution — the missing piece for coding-agent mode.

JARVIS uses this to run npm, pip, python, git, node, dotnet, etc. and capture
output so it can react to errors, install deps, run tests, and iterate.
"""

import logging
import os
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)

# Soft hard-cap on output size to keep tool results manageable
_MAX_OUTPUT_CHARS = 12_000


def _resolve_cwd(cwd: str | None) -> str:
    """Resolve cwd via the same alias logic as file_ops."""
    if not cwd:
        return os.getcwd()
    try:
        from file_ops import _resolve
        return str(_resolve(cwd))
    except Exception:
        return str(Path(os.path.expandvars(os.path.expanduser(cwd))).resolve())


def run_command(command: str, cwd: str | None = None, timeout: int = 120) -> str:
    """Run a shell command and return combined stdout/stderr + exit code.

    Use this for anything that needs to actually execute: npm install, python
    scripts, pip installs, git, dotnet, node, mkdir, curl, etc.

    cwd accepts aliases (desktop, downloads, project paths). Defaults to JARVIS's cwd.
    timeout is in seconds (default 120, max 600).
    """
    if not command or not command.strip():
        return "Empty command."

    timeout = max(5, min(int(timeout or 120), 600))
    workdir = _resolve_cwd(cwd)
    if not Path(workdir).exists():
        return f"cwd not found: {workdir}"

    logger.info("Running shell command in %s: %s", workdir, command[:120])

    try:
        # shell=True so npm/pip/git/python resolve via PATH on Windows
        proc = subprocess.run(
            command,
            shell=True,
            cwd=workdir,
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
        )
    except subprocess.TimeoutExpired:
        return f"Command timed out after {timeout}s.\nCommand: {command}\ncwd: {workdir}"
    except Exception as e:
        return f"Command failed to launch: {e}"

    stdout = (proc.stdout or "").rstrip()
    stderr = (proc.stderr or "").rstrip()
    rc = proc.returncode

    combined_parts = []
    if stdout:
        combined_parts.append(stdout)
    if stderr:
        combined_parts.append(f"[stderr]\n{stderr}")
    combined = "\n\n".join(combined_parts) or "(no output)"

    # Truncate to keep tool results readable
    if len(combined) > _MAX_OUTPUT_CHARS:
        head = combined[: _MAX_OUTPUT_CHARS // 2]
        tail = combined[-_MAX_OUTPUT_CHARS // 2 :]
        combined = f"{head}\n\n[... output truncated ({len(combined)} chars total) ...]\n\n{tail}"

    status = "✓" if rc == 0 else f"✗ exit {rc}"
    return f"[{status}] {command}\ncwd: {workdir}\n\n{combined}"
