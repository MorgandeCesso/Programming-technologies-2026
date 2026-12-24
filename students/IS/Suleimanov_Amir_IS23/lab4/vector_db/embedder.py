from functools import lru_cache

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

from config import ROOT


@lru_cache(maxsize=1)
def index_documents():
    files = sorted((ROOT / "docs").glob("*.md"))
    documents = [(file.name, file.read_text(encoding="utf-8").strip()) for file in files]
    vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
    vectors = vectorizer.fit_transform([text for _, text in documents])
    return documents, vectorizer, vectors


def search(query: str, limit: int = 2):
    documents, vectorizer, vectors = index_documents()
    scores = linear_kernel(vectorizer.transform([query]), vectors)[0]
    return [
        {"source": documents[i][0], "text": documents[i][1]}
        for i in scores.argsort()[::-1][:limit] if scores[i] > 0
    ]
