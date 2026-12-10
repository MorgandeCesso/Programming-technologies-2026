from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph


@dataclass
class TextBlock:
    text: str


@dataclass
class ParsedDocument:
    source: Path
    blocks: list[TextBlock]


def _parse_docx(path: Path) -> ParsedDocument:
    doc = Document(path)
    blocks: list[TextBlock] = []

    for child in doc.element.body.iterchildren():
        if child.tag.endswith("}p"):
            para = Paragraph(child, doc)
            text = para.text.strip()
            if text:
                blocks.append(TextBlock(text=text))
        elif child.tag.endswith("}tbl"):
            table = Table(child, doc)
            rows_text = []
            for row in table.rows:
                cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                if any(cells):
                    rows_text.append(" | ".join(cells))
            if rows_text:
                blocks.append(TextBlock(text="\n".join(rows_text)))

    return ParsedDocument(source=path, blocks=blocks)


def _parse_plain_text(path: Path) -> ParsedDocument:
    raw = path.read_text(encoding="utf-8")
    blocks = [
        TextBlock(text=part.strip())
        for part in raw.split("\n\n")
        if part.strip()
    ]
    return ParsedDocument(source=path, blocks=blocks)


def parse_document(path: Path) -> ParsedDocument:
    suffix = path.suffix.lower()
    if suffix == ".docx":
        return _parse_docx(path)
    if suffix in {".md", ".txt"}:
        return _parse_plain_text(path)
    raise ValueError(f"Неподдерживаемый формат файла: {path.name}")
