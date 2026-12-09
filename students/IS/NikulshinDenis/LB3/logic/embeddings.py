from sentence_transformers import SentenceTransformer

from config import EMBEDDING_MODEL, CHUNK_SIZE, CHUNK_OVERLAP

model = SentenceTransformer(
    EMBEDDING_MODEL,
    device="cpu"
)


def split_text(text):
    tokens = model.tokenizer.encode(
        text,
        add_special_tokens=False
    )

    chunks = []
    step = CHUNK_SIZE - CHUNK_OVERLAP

    for start in range(0, len(tokens), step):
        fragment = tokens[start:start + CHUNK_SIZE]

        chunk = model.tokenizer.decode(
            fragment,
            skip_special_tokens=True
        )

        chunks.append(chunk)

        if start + CHUNK_SIZE >= len(tokens):
            break

    return chunks


def embed_passages(chunks):
    return model.encode(
        ["passage: " + chunk for chunk in chunks],
        normalize_embeddings=True
    )


def embed_query(query):
    return model.encode(
        "query: " + query,
        normalize_embeddings=True
    )