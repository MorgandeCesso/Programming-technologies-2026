from pathlib import Path

from app import config
from app.db import vector_store
from app.errors import IndexEmpty
from app.logic import chunking, embeddings


def index_documents(source: Path | None = None, tokenizer=None) -> dict:
    folder = source or config.SOURCE_DIR
    files = sorted(folder.glob("*.md"))
    chunks = [chunk for path in files for chunk in chunking.make_chunks(path, tokenizer=tokenizer)]
    if not chunks:
        raise IndexEmpty(f"В {folder} нет документов для индексации")
    vectors = embeddings.embed_texts([chunk.text for chunk in chunks])
    payloads = [{"source": chunk.source, "chunk": chunk.number, "text": chunk.text} for chunk in chunks]
    stored = vector_store.get_store().recreate(vectors, payloads)
    return {"documents": len(files), "chunks": stored}


def ensure_index() -> dict | None:
    if vector_store.get_store().exists():
        return None
    return index_documents()


def search(query: str, limit: int | None = None) -> list[dict]:
    vector = embeddings.embed_texts([query])[0]
    return vector_store.get_store().search(vector, limit or config.SEARCH_LIMIT)
