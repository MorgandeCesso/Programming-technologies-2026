import csv
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Chunk:
    source: str
    number: int
    text: str


def windows(text: str, size: int = 80, overlap: int = 12):
    words = text.split()
    for start in range(0, len(words), size - overlap):
        yield " ".join(words[start:start + size])
        if start + size >= len(words):
            break


def sections(path: Path):
    if path.suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                yield "", " | ".join(f"{key}: {value}" for key, value in row.items())
        return

    heading = ""
    body = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if re.match(r"^#{1,6}\s+", line):
            if body:
                yield heading, " ".join(body)
            heading = line.lstrip("# ").strip()
            body = []
        elif line.strip():
            body.append(line.strip())
    if body:
        yield heading, " ".join(body)


def read_chunks(folder: Path) -> list[Chunk]:
    chunks = []
    for path in sorted(folder.iterdir()):
        if not path.is_file() or path.suffix not in {".md", ".csv"}:
            continue
        number = 0
        for heading, body in sections(path):
            for piece in windows(body):
                number += 1
                text = f"{heading}\n{piece}" if heading else piece
                chunks.append(Chunk(path.name, number, text))
    return chunks
