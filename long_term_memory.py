"""Long-term semantic memory — indexes every archived conversation so ARIA never forgets."""

import json
import logging
from datetime import datetime
from pathlib import Path

import config

logger = logging.getLogger(__name__)

_client = None
_col = None


def _get_col():
    global _client, _col
    if _col is None:
        import chromadb
        _client = chromadb.PersistentClient(path=str(config.MEMORY_DIR / "vector_db"))
        _col = _client.get_or_create_collection("long_term_memory")
    return _col


def index_conversation(messages: list[dict], conv_id: str) -> None:
    """Index one archived conversation. Skips if already indexed."""
    if not messages:
        return
    try:
        col = _get_col()
        # Skip if already indexed (check first ID)
        first_id = f"{conv_id}_0"
        if col.get(ids=[first_id])["ids"]:
            return

        docs, ids, metas = [], [], []
        for i, msg in enumerate(messages):
            role = msg.get("role", "")
            content = (msg.get("content") or "").strip()
            if not content or role not in ("user", "assistant"):
                continue
            ts = msg.get("ts", "")
            docs.append(f"{role.upper()}: {content[:1000]}")
            ids.append(f"{conv_id}_{i}")
            metas.append({"conv_id": conv_id, "role": role, "ts": ts})

        if not docs:
            return

        for start in range(0, len(docs), 500):
            col.add(
                documents=docs[start:start + 500],
                ids=ids[start:start + 500],
                metadatas=metas[start:start + 500],
            )
        logger.debug("LTM indexed '%s' (%d entries)", conv_id, len(docs))
    except Exception as e:
        logger.warning("LTM index failed for '%s': %s", conv_id, e)


def index_all_archives() -> int:
    """Index every archived conv file that hasn't been indexed yet. Runs at startup."""
    archive_dir = config.MEMORY_DIR / "conversations"
    if not archive_dir.exists():
        return 0
    count = 0
    for f in archive_dir.glob("conv_*.json"):
        try:
            msgs = json.loads(f.read_text(encoding="utf-8"))
            index_conversation(msgs, f.stem)
            count += 1
        except Exception as e:
            logger.warning("Could not read archive %s: %s", f.name, e)
    return count


def search(query: str, n: int = 4) -> list[dict]:
    """Semantic search over all past conversations. Returns relevant snippets."""
    try:
        col = _get_col()
        total = col.count()
        if total == 0:
            return []
        results = col.query(query_texts=[query], n_results=min(n, total))
        if not results["documents"] or not results["documents"][0]:
            return []
        items = []
        for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
            items.append({"text": doc, "ts": meta.get("ts", ""), "role": meta.get("role", "")})
        return items
    except Exception as e:
        logger.debug("LTM search error: %s", e)
        return []


def get_relevant_context(query: str, n: int = 4) -> str:
    """Return formatted past-conversation context relevant to the current query."""
    results = search(query, n)
    if not results:
        return ""
    lines = ["Relevant things from past conversations:"]
    for r in results:
        ts_str = ""
        if r.get("ts"):
            try:
                ts_str = datetime.fromisoformat(r["ts"]).strftime("%b %d") + " — "
            except Exception:
                pass
        lines.append(f"  {ts_str}{r['text'][:220]}")
    return "\n".join(lines)
