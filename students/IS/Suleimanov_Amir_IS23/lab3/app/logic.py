from pathlib import Path

from .database import Index, IndexUnavailable
from .documents import read_chunks
from .models import Models

NO_ANSWER = "В документах нет достаточных сведений для ответа на этот вопрос."


class Assistant:
    def __init__(self, folder: Path, index: Index, models: Models):
        self.folder = folder
        self.index = index
        self.models = models

    def rebuild(self):
        chunks = read_chunks(self.folder)
        if not chunks:
            raise IndexUnavailable("В базе знаний нет фрагментов для индексации.")
        vectors = self.models.embed([c.text for c in chunks])
        self.index.replace(chunks, vectors, self.models.embedding_model)
        return {"documents": len({c.source for c in chunks}), "chunks": len(chunks)}

    def search(self, question, limit):
        model = self.models.embedding_model
        self.index.require_model(model)
        vector, = self.models.embed([question], query=True)
        return self.index.search(vector, limit, model)

    def ask(self, question, limit, mode):
        sources = self.search(question, limit)
        grades = []
        if mode == "crag":
            verdicts = self.models.grade(question, sources)
            graded = [dict(src, grade=v) for src, v in zip(sources, verdicts, strict=True)]
            grades = [{k: s[k] for k in ("source", "number", "grade")} for s in graded]
            sources = [s for s in graded if s["grade"] != "irrelevant"] if "relevant" in verdicts else []

        answer = self.models.answer(question, sources) if sources else NO_ANSWER
        return {"mode": mode, "answer": answer, "sources": sources, "grades": grades}
