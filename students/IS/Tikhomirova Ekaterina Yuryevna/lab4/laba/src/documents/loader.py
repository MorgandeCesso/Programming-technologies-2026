from docx import Document
from src.config import SOURCE_DIR

def load_documents() -> list[dict]:
    documents = []
    for path in sorted(SOURCE_DIR.glob("*.docx")):
        document = Document(path)
        paragraphs = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
        text = "\n".join(paragraphs)
        if text:
            documents.append({"source": path.name, "text": text})
    if not documents:
        raise ValueError("документы не найдены")
    return documents
