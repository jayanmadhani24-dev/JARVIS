"""PDF Q&A using PyMuPDF + ChromaDB semantic search."""

import logging
from pathlib import Path

import config

logger = logging.getLogger(__name__)

_chroma_client = None
_collection = None
_CHUNK_SIZE = 800
_CHUNK_OVERLAP = 100


def _get_collection():
    global _chroma_client, _collection
    if _collection is None:
        import chromadb
        _chroma_client = chromadb.PersistentClient(path=str(config.MEMORY_DIR / "vector_db"))
        _collection = _chroma_client.get_or_create_collection("notes")
    return _collection


def _chunk_text(text: str) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + _CHUNK_SIZE
        chunks.append(text[start:end])
        start += _CHUNK_SIZE - _CHUNK_OVERLAP
    return [c for c in chunks if c.strip()]


def index_notes() -> str:
    """Index all PDFs in the notes/ directory into ChromaDB."""
    import fitz  # PyMuPDF

    pdf_files = list(config.NOTES_PATH.glob("*.pdf"))
    if not pdf_files:
        return f"No PDF files found in {config.NOTES_PATH}."

    col = _get_collection()
    # Get already-indexed doc IDs
    existing = set()
    try:
        all_ids = col.get()["ids"]
        existing = {id_.rsplit("_", 2)[0] for id_ in all_ids}
    except Exception:
        pass

    indexed = 0
    for pdf_path in pdf_files:
        stem = pdf_path.stem
        if stem in existing:
            logger.debug("Skipping already-indexed: %s", stem)
            continue
        try:
            doc = fitz.open(str(pdf_path))
            full_text = "\n".join(page.get_text() for page in doc)
            doc.close()
            chunks = _chunk_text(full_text)
            ids = [f"{stem}_{i}" for i in range(len(chunks))]
            metas = [{"source": pdf_path.name, "chunk": i} for i in range(len(chunks))]
            # ChromaDB batch limit is 5461
            batch = 500
            for start in range(0, len(chunks), batch):
                col.add(
                    documents=chunks[start:start+batch],
                    ids=ids[start:start+batch],
                    metadatas=metas[start:start+batch],
                )
            indexed += 1
            logger.info("Indexed %s (%d chunks)", pdf_path.name, len(chunks))
        except Exception as e:
            logger.error("Failed to index %s: %s", pdf_path.name, e)

    return f"Indexed {indexed} new PDF(s). Total in collection: {col.count()} chunks."


def ask_notes(question: str) -> str:
    """Answer a question using indexed PDF notes."""
    try:
        col = _get_collection()
        if col.count() == 0:
            return "No notes indexed yet. Say 'index notes' first."

        results = col.query(query_texts=[question], n_results=min(5, col.count()))
        docs = results["documents"][0]
        metas = results["metadatas"][0]

        if not docs:
            return "No relevant content found in your notes."

        context = "\n\n---\n\n".join(docs)
        sources = list({m["source"] for m in metas})

        import anthropic
        from brain import get_current_model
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
                    "content": (
                        f"Based on the following notes, answer this question: {question}\n\n"
                        f"Notes:\n{context}"
                    ),
                }
            ],
        )
        from cost_tracker import log_claude_usage
        log_claude_usage(model, resp.usage.input_tokens, resp.usage.output_tokens)
        answer = resp.content[0].text
        return f"{answer}\n\nSources: {', '.join(sources)}"
    except Exception as e:
        return f"Notes Q&A error: {e}"
