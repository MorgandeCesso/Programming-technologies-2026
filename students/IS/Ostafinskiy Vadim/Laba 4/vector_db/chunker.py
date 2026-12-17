from dataclasses import dataclass
from pathlib import Path
from transformers import AutoTokenizer
from vector_db.parser import parse_docx

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
TOKENIZER_NAME = "BAAI/bge-m3"
CHUNK_SIZE = 200
CHUNK_OVERLAP = 20

_tokenizer = None

@dataclass(frozen=True)
class Chunk:
    source: str
    number: int
    text: str

def _get_tokenizer():
    global _tokenizer
    if _tokenizer is None:
        _tokenizer = AutoTokenizer.from_pretrained(TOKENIZER_NAME)
    return _tokenizer

def load_chunks(docs_dir: Path = DOCS_DIR) -> list[Chunk]:
    chunks = []

    for path in sorted(docs_dir.glob("*.docx")):
        document = parse_docx(path)
        text = "\n\n".join(block.text for block in document.blocks)
        pieces = _split_text(text)
        for number, piece in enumerate(pieces, start=1):
            chunks.append(Chunk(path.name, number, piece))
    return chunks

def _split_text(
    text: str,
    size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[str]:
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("Некорректные параметры разбиения")
    tokenizer = _get_tokenizer()
    encoded = tokenizer(
        text,
        add_special_tokens=False,
        return_offsets_mapping=True,
        truncation=False,
    )
    offsets = encoded["offset_mapping"]
    total = len(offsets)
    pieces = []
    start = 0
    step = size - overlap
    while start < total:
        end = min(start + size, total)
        char_start = offsets[start][0]
        char_end = offsets[end - 1][1]
        pieces.append(text[char_start:char_end])
        if end == total:
            break
        start += step
    return pieces
