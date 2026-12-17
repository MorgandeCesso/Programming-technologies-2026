import math
import sqlite3
from contextlib import contextmanager
from pathlib import Path

import sqlite_vec

from .documents import Chunk


class IndexUnavailable(Exception):
    pass


class Index:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=30)
        try:
            db.enable_load_extension(True)
            sqlite_vec.load(db)
            db.enable_load_extension(False)
            db.row_factory = sqlite3.Row
            with db:
                db.execute("BEGIN")
                yield db
        finally:
            db.close()

    def replace(self, chunks: list[Chunk], vectors: list[list[float]], model: str):
        if not chunks or len(chunks) != len(vectors):
            raise ValueError("Для каждого фрагмента нужен один вектор.")
        dimension = len(vectors[0])
        with self.connect() as db:
            db.execute("DROP TABLE IF EXISTS metadata")
            db.execute("CREATE TABLE metadata (model TEXT NOT NULL, dimension INTEGER NOT NULL)")
            db.execute("INSERT INTO metadata VALUES (?, ?)", (model, dimension))
            db.execute("DROP TABLE IF EXISTS chunks")
            db.execute(f"""CREATE VIRTUAL TABLE chunks USING vec0(
                embedding float[{dimension}] distance_metric=cosine,
                +source text, +number integer, +text text)""")
            for chunk, vector in zip(chunks, vectors, strict=True):
                if len(vector) != dimension or not any(vector) or not all(map(math.isfinite, vector)):
                    raise ValueError("Некорректный вектор документа.")
                db.execute("INSERT INTO chunks(embedding, source, number, text) VALUES (?, ?, ?, ?)",
                           (sqlite_vec.serialize_float32(vector), chunk.source, chunk.number, chunk.text))

    @staticmethod
    def check_model(db, model: str):
        ready = db.execute("SELECT 1 FROM sqlite_master WHERE name='metadata'").fetchone()
        if not ready:
            raise IndexUnavailable("Сначала постройте индекс через POST /index.")
        saved = db.execute("SELECT * FROM metadata").fetchone()
        if not saved or "dimension" not in saved.keys() or saved["model"] != model:
            raise IndexUnavailable("Модель эмбеддингов изменилась. Перестройте индекс.")
        return saved["dimension"]

    def require_model(self, model: str):
        with self.connect() as db:
            self.check_model(db, model)

    def search(self, vector: list[float], limit: int, model: str) -> list[dict]:
        with self.connect() as db:
            dimension = self.check_model(db, model)
            if len(vector) != dimension:
                raise IndexUnavailable("Изменилась размерность эмбеддингов. Перестройте индекс.")
            rows = db.execute("""SELECT source, number, text, distance FROM chunks
                                 WHERE embedding MATCH ? AND k = ? ORDER BY distance""",
                              (sqlite_vec.serialize_float32(vector), limit))
            return [dict(row) for row in rows]
