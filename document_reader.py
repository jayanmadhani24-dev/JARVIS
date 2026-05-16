"""Extract readable text from PDF / Word / Excel / PowerPoint / image / plain-text files.

Used by brain.py (when the user attaches a file) and file_ops.read_file
(when JARVIS opens one itself).
"""

import logging
import mimetypes
from pathlib import Path

logger = logging.getLogger(__name__)


def _read_pdf(path: Path, max_chars: int) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        return "[PDF reader not installed — run: pip install pypdf]"
    try:
        reader = PdfReader(str(path))
        pages = []
        running = 0
        for i, page in enumerate(reader.pages, 1):
            try:
                t = page.extract_text() or ""
            except Exception:
                t = ""
            if t.strip():
                pages.append(f"--- Page {i} ---\n{t.strip()}")
                running += len(t)
                if running > max_chars:
                    pages.append(f"\n[truncated at page {i} — {len(reader.pages)} total]")
                    break
        if not pages:
            return f"[PDF has no extractable text — likely scanned/image-only. {len(reader.pages)} pages.]"
        return "\n\n".join(pages)[:max_chars]
    except Exception as e:
        return f"[PDF read error: {e}]"


def _read_docx(path: Path, max_chars: int) -> str:
    try:
        from docx import Document
    except ImportError:
        return "[python-docx not installed]"
    try:
        doc = Document(str(path))
        parts = []
        for para in doc.paragraphs:
            if para.text.strip():
                parts.append(para.text)
        # Tables
        for ti, table in enumerate(doc.tables, 1):
            parts.append(f"\n[Table {ti}]")
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells]
                parts.append(" | ".join(cells))
        text = "\n".join(parts).strip()
        return text[:max_chars] if text else "[Document is empty]"
    except Exception as e:
        return f"[Word read error: {e}]"


def _read_xlsx(path: Path, max_chars: int) -> str:
    try:
        from openpyxl import load_workbook
    except ImportError:
        return "[openpyxl not installed]"
    try:
        wb = load_workbook(str(path), data_only=True, read_only=True)
        parts = []
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            parts.append(f"\n=== Sheet: {sheet_name} ===")
            row_count = 0
            for row in ws.iter_rows(values_only=True):
                cells = [str(c) if c is not None else "" for c in row]
                if any(c.strip() for c in cells):
                    parts.append(" | ".join(cells))
                    row_count += 1
                    if row_count >= 200:
                        parts.append(f"[... more rows in {sheet_name} ...]")
                        break
        wb.close()
        text = "\n".join(parts).strip()
        return text[:max_chars] if text else "[Spreadsheet has no readable data]"
    except Exception as e:
        return f"[Excel read error: {e}]"


def _read_pptx(path: Path, max_chars: int) -> str:
    try:
        from pptx import Presentation
    except ImportError:
        return "[python-pptx not installed]"
    try:
        prs = Presentation(str(path))
        parts = []
        for i, slide in enumerate(prs.slides, 1):
            slide_lines = [f"\n--- Slide {i} ---"]
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        t = "".join(run.text for run in para.runs).strip()
                        if t:
                            slide_lines.append(t)
                elif shape.shape_type == 19 and hasattr(shape, "table"):  # TABLE
                    for row in shape.table.rows:
                        cells = [cell.text.strip() for cell in row.cells]
                        slide_lines.append(" | ".join(cells))
            if len(slide_lines) > 1:
                parts.append("\n".join(slide_lines))
        text = "\n".join(parts).strip()
        return text[:max_chars] if text else "[Presentation has no extractable text]"
    except Exception as e:
        return f"[PowerPoint read error: {e}]"


def _read_csv(path: Path, max_chars: int) -> str:
    try:
        import csv
        rows = []
        with path.open("r", encoding="utf-8", errors="ignore", newline="") as f:
            reader = csv.reader(f)
            for i, row in enumerate(reader):
                rows.append(" | ".join(row))
                if i > 500:
                    rows.append("[... more rows truncated ...]")
                    break
        text = "\n".join(rows)
        return text[:max_chars] if text else "[Empty CSV]"
    except Exception as e:
        return f"[CSV read error: {e}]"


# ── Public API ──────────────────────────────────────────────────────────────

DOC_EXTENSIONS = {".pdf", ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".ppt", ".csv"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}


def is_document(path: str | Path) -> bool:
    return Path(path).suffix.lower() in DOC_EXTENSIONS


def is_image(path: str | Path) -> bool:
    p = Path(path)
    if p.suffix.lower() in IMAGE_EXTENSIONS:
        return True
    mime, _ = mimetypes.guess_type(str(p))
    return bool(mime and mime.startswith("image"))


def extract_text(path: str | Path, max_chars: int = 40000) -> str:
    """Extract readable text from a document file. Returns the text or an error message."""
    p = Path(path)
    if not p.exists():
        return f"[File not found: {p}]"
    if not p.is_file():
        return f"[Not a file: {p}]"

    ext = p.suffix.lower()
    if ext == ".pdf":     return _read_pdf(p, max_chars)
    if ext in (".docx", ".doc"):   return _read_docx(p, max_chars)
    if ext in (".xlsx", ".xls"):   return _read_xlsx(p, max_chars)
    if ext in (".pptx", ".ppt"):   return _read_pptx(p, max_chars)
    if ext == ".csv":     return _read_csv(p, max_chars)

    # Plain text fallback
    try:
        with p.open("r", encoding="utf-8", errors="strict") as f:
            return f.read(max_chars)
    except UnicodeDecodeError:
        return f"[Binary file — cannot extract text: {p.name}]"
    except Exception as e:
        return f"[Read error: {e}]"
