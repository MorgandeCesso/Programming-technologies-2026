from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn


def normalize_text(text):
    return " ".join(text.split())


def parse_document(path: Path) -> str:
    document = Document(path)
    blocks = []

    for element in document.element.body.iterchildren():

        if element.tag == qn("w:p"):
            paragraph = Paragraph(element, document)
            text = normalize_text(paragraph.text)

            if text:
                blocks.append(text)

        elif element.tag == qn("w:tbl"):
            table = Table(element, document)

            if not table.rows:
                continue

            headers = [
                normalize_text(cell.text)
                for cell in table.rows[0].cells
            ]

            for row in table.rows[1:]:
                cells = [
                    normalize_text(cell.text)
                    for cell in row.cells
                ]

                if any(cells):
                    text = " | ".join(
                        f"{header}: {value}"
                        for header, value in zip(headers, cells)
                    )

                    blocks.append(text)

    return "\n\n".join(blocks)