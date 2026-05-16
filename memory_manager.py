"""Persistent facts, preferences, and temp chat storage with semantic search."""

import hashlib
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

import config

logger = logging.getLogger(__name__)

PERMANENT_FILE = config.MEMORY_DIR / "permanent.json"
TEMP_FILE = config.MEMORY_DIR / "temp_chats.json"

_chroma_client = None
_collection = None


def _get_chroma():
    global _chroma_client, _collection
    if _chroma_client is None:
        import chromadb
        _chroma_client = chromadb.PersistentClient(path=str(config.MEMORY_DIR / "vector_db"))
        _collection = _chroma_client.get_or_create_collection("facts")
    return _collection


def _load_json(path: Path, default):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            logger.warning("Could not load %s: %s", path, e)
    return default


def _save_json(path: Path, data) -> None:
    tmp = path.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)
    except Exception as e:
        logger.warning("Could not save %s: %s", path, e)


# ── Permanent Facts ───────────────────────────────────────────────────────────

def add_permanent_fact(fact: str) -> str:
    facts = _load_json(PERMANENT_FILE, [])
    fact = fact.strip()
    if fact in facts:
        return f"Already remembered: {fact}"
    facts.append(fact)
    _save_json(PERMANENT_FILE, facts)
    try:
        col = _get_chroma()
        fact_id = "fact_" + hashlib.sha1(fact.encode()).hexdigest()[:16]
        col.add(documents=[fact], ids=[fact_id])
    except Exception as e:
        logger.debug("ChromaDB add failed: %s", e)
    return f"Got it, I'll remember: {fact}"


def forget_fact(keyword: str) -> str:
    facts = _load_json(PERMANENT_FILE, [])
    before = len(facts)
    facts = [f for f in facts if keyword.lower() not in f.lower()]
    _save_json(PERMANENT_FILE, facts)
    removed = before - len(facts)
    return f"Forgot {removed} fact(s) containing '{keyword}'." if removed else f"No facts matched '{keyword}'."


def list_facts() -> str:
    facts = _load_json(PERMANENT_FILE, [])
    if not facts:
        return "No permanent facts stored yet."
    return "What I remember:\n" + "\n".join(f"• {f}" for f in facts)


def search_facts(query: str, n: int = 3) -> list[str]:
    """Semantic search over stored facts."""
    try:
        col = _get_chroma()
        results = col.query(query_texts=[query], n_results=min(n, col.count()))
        return results["documents"][0] if results["documents"] else []
    except Exception:
        facts = _load_json(PERMANENT_FILE, [])
        return [f for f in facts if query.lower() in f.lower()][:n]


# ── Preferences ───────────────────────────────────────────────────────────────

def set_preference(key: str, value: str) -> str:
    data = _load_json(PERMANENT_FILE.parent / "preferences.json", {})
    data[key] = value
    _save_json(PERMANENT_FILE.parent / "preferences.json", data)
    return f"Preference set: {key} = {value}"


def get_preferences() -> dict:
    return _load_json(PERMANENT_FILE.parent / "preferences.json", {})


# ── Temp Chats (auto-expire after 15 days) ────────────────────────────────────

def save_temp_chat(role: str, content: str) -> None:
    chats = _load_json(TEMP_FILE, [])
    _purge_old(chats)
    chats.append({
        "ts": datetime.now().isoformat(),
        "role": role,
        "content": content,
    })
    _save_json(TEMP_FILE, chats)


def _purge_old(chats: list) -> None:
    cutoff = (datetime.now() - timedelta(days=config.TEMP_CHAT_EXPIRY_DAYS)).isoformat()
    chats[:] = [c for c in chats if c.get("ts", "") >= cutoff]


def get_memory_context() -> str:
    """Build the memory block injected into the system prompt."""
    facts = _load_json(PERMANENT_FILE, [])
    prefs = get_preferences()
    lines = []
    if facts:
        lines.append("Facts I remember about you:")
        lines.extend(f"  - {f}" for f in facts)
    if prefs:
        lines.append("Your preferences:")
        lines.extend(f"  - {k}: {v}" for k, v in prefs.items())
    return "\n".join(lines)
