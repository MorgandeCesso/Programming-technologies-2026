from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from transformers import AutoTokenizer

from config import CHUNK_OVERLAP, CHUNK_SIZE, CHUNKS_DIR, EMBEDDER_NAME
from logic.parser import ParsedDocument


@dataclass
class Chunk:
    source: Path
    number: int
    text: str


@lru_cache(maxsize=1)
def _get_tokenizer():
    return AutoTokenizer.from_pretrained(EMBEDDER_NAME, use_fast=True)


def _split_text(text: str, size: int, overlap: int) -> list[str]:
    if not text.strip():
        return []

    tokenizer = _get_tokenizer()
    encoded = tokenizer(
        text,
        add_special_tokens=False,
        return_offsets_mapping=True,
        truncation=False,
    )
    offsets = encoded["offset_mapping"]
    if not offsets:
        return []

    step = size - overlap
    start = 0
    total = len(offsets)
    pieces: list[str] = []

    while start < total:
        end = min(start + size, total)
        char_start = offsets[start][0]
        char_end = offsets[end - 1][1]
        piece = text[char_start:char_end].strip()
        if piece:
            pieces.append(piece)
        if end == total:
            break
        start += step

    return pieces


def make_chunks(
    document: ParsedDocument,
    size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[Chunk]:
    text = "\n\n".join(block.text for block in document.blocks)
    return [
        Chunk(source=document.source, number=num, text=piece)
        for num, piece in enumerate(_split_text(text, size, overlap), start=1)
    ]


def save_chunks_to_temp(chunks: list[Chunk], temp_dir: Path = CHUNKS_DIR) -> None:
    temp_dir.mkdir(parents=True, exist_ok=True)
    for old_file in temp_dir.glob("*.txt"):
        old_file.unlink()

    for chunk in chunks:
        filename = f"{chunk.source.stem}_{chunk.number}.txt"
        (temp_dir / filename).write_text(chunk.text, encoding="utf-8")
