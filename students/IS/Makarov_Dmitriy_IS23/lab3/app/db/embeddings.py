from sentence_transformers import SentenceTransformer
from transformers import AutoTokenizer

from app.config import EMBEDDING_MODEL, TOKENIZER_NAME

_model = None
_tokenizer = None


def get_model():
    global _model

    if _model is None:
        print("Загрузка модели эмбеддингов...")

        _model = SentenceTransformer(
            EMBEDDING_MODEL,
            device="cpu"
        )

    return _model


def get_tokenizer():
    global _tokenizer

    if _tokenizer is None:
        _tokenizer = AutoTokenizer.from_pretrained(
            TOKENIZER_NAME,
            use_fast=True
        )

    return _tokenizer


def embed_texts(texts: list[str]) -> list[list[float]]:

    if not texts:
        return []

    vectors = get_model().encode(
        texts,
        batch_size=4,
        normalize_embeddings=True,
        show_progress_bar=False,
        convert_to_numpy=True
    )

    return [
        vector.tolist()
        for vector in vectors
    ]


if __name__ == "__main__":

    texts = [
        "Печать рекламных листовок",
        "Изготовление визиток",
        "Курьерская доставка заказа"
    ]

    vectors = embed_texts(texts)

    print("Количество векторов:", len(vectors))
    print("Размерность вектора:", len(vectors[0]))
    print("Первые 10 значений:")
    print(vectors[0][:10])