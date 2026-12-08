from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
CHUNK_SIZE = 900


@dataclass(frozen=True)
class Chunk:
    source: str
    number: int
    text: str


def load_chunks(docs_dir: Path = DOCS_DIR) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(docs_dir.glob("*.txt")):
        pieces = _split_text(path.read_text(encoding="utf-8"))
        for number, piece in enumerate(pieces, start=1):
            chunks.append(Chunk(source=path.name, number=number, text=piece))
    return chunks


def _split_text(text: str, size: int = CHUNK_SIZE) -> list[str]:
    paragraphs = [part.strip() for part in text.split("\n\n") if part.strip()]
    if not paragraphs:
        return []

    pieces: list[str] = []
    current = ""
    for paragraph in paragraphs:
        candidate = f"{current}\n\n{paragraph}" if current else paragraph
        if len(candidate) <= size:
            current = candidate
            continue
        if current:
            pieces.append(current)
        current = paragraph
    if current:
        pieces.append(current)
    return pieces
