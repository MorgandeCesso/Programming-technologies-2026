from dataclasses import dataclass
from pathlib import Path

from app import config

_tokenizer = None


@dataclass
class Chunk:
    source: str
    number: int
    text: str


def get_tokenizer():
    global _tokenizer
    if _tokenizer is None:
        from transformers import AutoTokenizer

        _tokenizer = AutoTokenizer.from_pretrained(config.TOKENIZER_NAME)
    return _tokenizer


def split_text(text: str, size: int, overlap: int, tokenizer=None) -> list[str]:
    if overlap >= size:
        raise ValueError("overlap должен быть меньше size")
    tokenizer = tokenizer or get_tokenizer()
    encoded = tokenizer(
        text,
        add_special_tokens=False,
        return_offsets_mapping=True,
        truncation=False,
    )
    offsets = encoded["offset_mapping"]

    pieces = []
    step = size - overlap
    start = 0
    total = len(offsets)
    while start < total:
        end = min(start + size, total)
        pieces.append(text[offsets[start][0] : offsets[end - 1][1]])
        if end == total:
            break
        start += step
    return pieces


def make_chunks(
    source: Path,
    size: int = config.CHUNK_SIZE,
    overlap: int = config.CHUNK_OVERLAP,
    tokenizer=None,
) -> list[Chunk]:
    text = source.read_text(encoding="utf-8").strip()
    if not text:
        return []
    return [
        Chunk(source=source.stem, number=number, text=piece)
        for number, piece in enumerate(split_text(text, size, overlap, tokenizer), start=1)
    ]
