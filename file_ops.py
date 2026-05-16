"""Filesystem operations exposed as tools — read, write, list, search, move, delete.

Designed so ARIA can act on the user's local files without GUI automation.
Common path aliases ("my desktop", "downloads", "documents") are resolved
to the actual Windows folders, including OneDrive redirects.
"""

import fnmatch
import logging
import os
import shutil
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

_MAX_READ_CHARS = 40_000
_MAX_LIST_ENTRIES = 200


# ── Path resolution ──────────────────────────────────────────────────────────

def _resolve(path: str) -> Path:
    """Expand ~, env vars, and common aliases into an absolute Path."""
    if not path:
        raise ValueError("Empty path")

    raw = path.strip().strip('"').strip("'")
    low = raw.lower()

    home = Path.home()
    # OneDrive-aware desktop / docs (Windows default)
    onedrive = os.environ.get("OneDrive") or os.environ.get("OneDriveConsumer")
    od = Path(onedrive) if onedrive else None

    aliases = {
        "desktop": [od / "Desktop" if od else None, home / "Desktop"],
        "downloads": [home / "Downloads"],
        "documents": [od / "Documents" if od else None, home / "Documents"],
        "pictures": [od / "Pictures" if od else None, home / "Pictures"],
        "videos": [home / "Videos"],
        "music": [home / "Music"],
        "home": [home],
    }

    # Direct alias word (e.g. "desktop", "my desktop")
    cleaned = low.replace("my ", "").replace("the ", "").strip()
    if cleaned in aliases:
        for cand in aliases[cleaned]:
            if cand and cand.exists():
                return cand.resolve()
        # Fall back to first non-None candidate even if it doesn't exist yet
        for cand in aliases[cleaned]:
            if cand:
                return cand.resolve()

    # "desktop/foo/bar" → resolve desktop, append rest
    for alias, cands in aliases.items():
        prefix = alias + os.sep
        for prefix_form in (alias + "/", alias + "\\"):
            if low.startswith(prefix_form):
                rest = raw[len(prefix_form):]
                for cand in cands:
                    if cand and cand.exists():
                        return (cand / rest).resolve()

    expanded = os.path.expandvars(os.path.expanduser(raw))
    return Path(expanded).resolve()


def _fmt_size(n: int) -> str:
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} PB"


# ── Read / write ─────────────────────────────────────────────────────────────

def read_file(path: str, max_chars: int = _MAX_READ_CHARS) -> str:
    """Read text from a file. Handles plain text, PDF, Word, Excel, PowerPoint, CSV.

    Images and other binaries return a notice (use the attach-file path for images).
    """
    try:
        p = _resolve(path)
        if not p.exists():
            return f"File not found: {p}"
        if p.is_dir():
            return f"That's a directory, not a file: {p}"
        size = p.stat().st_size
        if size > 50 * 1024 * 1024:
            return f"File too large to read ({_fmt_size(size)}): {p}"

        # Use document_reader for PDF/Word/Excel/PPT/CSV (and plain text fallback)
        try:
            from document_reader import extract_text, is_image
            if is_image(p):
                return f"Image file ({_fmt_size(size)}): {p}\n[Use the attach-file path to send this to vision, not read_file.]"
            content = extract_text(p, max_chars=max_chars)
        except Exception:
            # Fallback to raw text read
            try:
                with p.open("r", encoding="utf-8", errors="strict") as f:
                    content = f.read(max_chars)
            except UnicodeDecodeError:
                return f"Binary file ({_fmt_size(size)}): {p} — cannot read as text."

        truncated = "" if len(content) < max_chars else f"\n\n[Truncated at {max_chars} chars]"
        return f"=== {p} ({_fmt_size(size)}) ===\n{content}{truncated}"
    except Exception as e:
        return f"Read error: {e}"


def write_file(path: str, content: str, overwrite: bool = True) -> str:
    """Write content to a file, creating parent dirs as needed."""
    try:
        p = _resolve(path)
        if p.exists() and p.is_dir():
            return f"Cannot write — path is a directory: {p}"
        if p.exists() and not overwrite:
            return f"File exists and overwrite=False: {p}"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"Wrote {len(content)} chars to {p}"
    except Exception as e:
        return f"Write error: {e}"


def edit_file(path: str, old_string: str, new_string: str, replace_all: bool = False) -> str:
    """Surgical edit: replace `old_string` with `new_string` in a file.

    Preferred over write_file for modifying existing files — avoids burning
    tokens rewriting the whole file. By default the match must be unique;
    set replace_all=True to replace every occurrence.
    """
    try:
        p = _resolve(path)
        if not p.exists():
            return f"File not found: {p}"
        if p.is_dir():
            return f"That's a directory: {p}"
        if old_string is None or old_string == "":
            return "old_string cannot be empty (use write_file to create or rewrite)."
        try:
            content = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return f"Cannot edit binary file: {p}"

        count = content.count(old_string)
        if count == 0:
            return f"old_string not found in {p}. (Tip: include enough surrounding context to make it unique.)"
        if count > 1 and not replace_all:
            return (
                f"old_string matches {count} times in {p} — refusing to edit ambiguously. "
                "Either include more surrounding context to make it unique, or pass replace_all=true."
            )

        if replace_all:
            new_content = content.replace(old_string, new_string)
        else:
            new_content = content.replace(old_string, new_string, 1)

        p.write_text(new_content, encoding="utf-8")
        edits = count if replace_all else 1
        return f"Edited {p} ({edits} replacement{'s' if edits != 1 else ''})."
    except Exception as e:
        return f"Edit error: {e}"


def append_file(path: str, content: str) -> str:
    """Append content to a file (creates if missing)."""
    try:
        p = _resolve(path)
        if p.exists() and p.is_dir():
            return f"Cannot append — path is a directory: {p}"
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as f:
            f.write(content)
        return f"Appended {len(content)} chars to {p}"
    except Exception as e:
        return f"Append error: {e}"


# ── List / search ────────────────────────────────────────────────────────────

def list_directory(path: str = "home", show_hidden: bool = False) -> str:
    """List files and folders in a directory."""
    try:
        p = _resolve(path)
        if not p.exists():
            return f"Directory not found: {p}"
        if not p.is_dir():
            return f"Not a directory: {p}"
        entries = []
        for item in sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
            if not show_hidden and item.name.startswith("."):
                continue
            try:
                if item.is_dir():
                    entries.append(f"  📁 {item.name}/")
                else:
                    sz = _fmt_size(item.stat().st_size)
                    entries.append(f"  📄 {item.name} ({sz})")
            except Exception:
                entries.append(f"  ? {item.name}")
            if len(entries) >= _MAX_LIST_ENTRIES:
                entries.append(f"  ... (and more — showing first {_MAX_LIST_ENTRIES})")
                break
        if not entries:
            return f"Empty: {p}"
        return f"Contents of {p}:\n" + "\n".join(entries)
    except Exception as e:
        return f"List error: {e}"


def search_files(directory: str, pattern: str, recursive: bool = True) -> str:
    """Find files matching a glob pattern (e.g. *.pdf, report_*.docx)."""
    try:
        p = _resolve(directory)
        if not p.exists() or not p.is_dir():
            return f"Directory not found: {p}"
        matches: list[Path] = []
        iterator = p.rglob(pattern) if recursive else p.glob(pattern)
        for m in iterator:
            matches.append(m)
            if len(matches) >= 100:
                break
        if not matches:
            return f"No files matching '{pattern}' in {p}"
        lines = [f"Found {len(matches)} match(es) for '{pattern}' in {p}:"]
        for m in matches[:80]:
            tag = "📁" if m.is_dir() else "📄"
            lines.append(f"  {tag} {m}")
        if len(matches) > 80:
            lines.append(f"  ... and {len(matches) - 80} more")
        return "\n".join(lines)
    except Exception as e:
        return f"Search error: {e}"


def grep_in_files(directory: str, query: str, file_pattern: str = "*.txt") -> str:
    """Search for text inside files matching `file_pattern` within `directory`."""
    try:
        p = _resolve(directory)
        if not p.exists() or not p.is_dir():
            return f"Directory not found: {p}"
        if not query:
            return "Empty query."
        query_low = query.lower()
        hits: list[str] = []
        files_scanned = 0
        for f in p.rglob(file_pattern):
            if not f.is_file():
                continue
            files_scanned += 1
            if files_scanned > 500:
                hits.append("  ... (scan capped at 500 files)")
                break
            try:
                with f.open("r", encoding="utf-8", errors="ignore") as fh:
                    for i, line in enumerate(fh, 1):
                        if query_low in line.lower():
                            hits.append(f"  {f}:{i}: {line.strip()[:180]}")
                            if len(hits) >= 60:
                                break
            except Exception:
                continue
            if len(hits) >= 60:
                hits.append("  ... (more matches; showing first 60)")
                break
        if not hits:
            return f"No matches for '{query}' in {file_pattern} files under {p}"
        return f"Matches for '{query}' in {p}:\n" + "\n".join(hits)
    except Exception as e:
        return f"Grep error: {e}"


# ── Mutate filesystem ────────────────────────────────────────────────────────

def create_directory(path: str) -> str:
    try:
        p = _resolve(path)
        p.mkdir(parents=True, exist_ok=True)
        return f"Created directory: {p}"
    except Exception as e:
        return f"Mkdir error: {e}"


def delete_file(path: str) -> str:
    try:
        p = _resolve(path)
        if not p.exists():
            return f"Not found: {p}"
        if p.is_dir():
            if any(p.iterdir()):
                return f"Directory not empty (use delete_directory): {p}"
            p.rmdir()
            return f"Deleted empty directory: {p}"
        p.unlink()
        return f"Deleted file: {p}"
    except Exception as e:
        return f"Delete error: {e}"


def delete_directory(path: str, force: bool = False) -> str:
    """Delete a directory and its contents. force=True must be passed explicitly."""
    try:
        p = _resolve(path)
        if not p.exists():
            return f"Not found: {p}"
        if not p.is_dir():
            return f"Not a directory: {p}"
        if not force:
            return f"Refusing to recursively delete '{p}' without force=True."
        shutil.rmtree(p)
        return f"Deleted directory: {p}"
    except Exception as e:
        return f"Delete-dir error: {e}"


def move_file(src: str, dest: str) -> str:
    try:
        s = _resolve(src)
        d = _resolve(dest)
        if not s.exists():
            return f"Source not found: {s}"
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(s), str(d))
        return f"Moved {s} → {d}"
    except Exception as e:
        return f"Move error: {e}"


def copy_file(src: str, dest: str) -> str:
    try:
        s = _resolve(src)
        d = _resolve(dest)
        if not s.exists():
            return f"Source not found: {s}"
        d.parent.mkdir(parents=True, exist_ok=True)
        if s.is_dir():
            shutil.copytree(str(s), str(d))
        else:
            shutil.copy2(str(s), str(d))
        return f"Copied {s} → {d}"
    except Exception as e:
        return f"Copy error: {e}"


# ── Inspect ──────────────────────────────────────────────────────────────────

def file_info(path: str) -> str:
    try:
        p = _resolve(path)
        if not p.exists():
            return f"Not found: {p}"
        st = p.stat()
        kind = "directory" if p.is_dir() else "file"
        modified = datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")
        return (
            f"Path: {p}\n"
            f"Type: {kind}\n"
            f"Size: {_fmt_size(st.st_size)}\n"
            f"Modified: {modified}"
        )
    except Exception as e:
        return f"Info error: {e}"


def file_exists(path: str) -> str:
    try:
        p = _resolve(path)
        return f"yes — {p}" if p.exists() else f"no — {p}"
    except Exception as e:
        return f"Check error: {e}"
