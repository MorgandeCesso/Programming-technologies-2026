from sentence_transformers import SentenceTransformer

from config import EMBEDDING_MODEL, CHUNK_SIZE, CHUNK_OVERLAP


model = SentenceTransformer(
    EMBEDDING_MODEL,
    device="cpu"
)

tokenizer = model.tokenizer


def count_tokens(text):
    return len(
        tokenizer.encode(
            text,
            add_special_tokens=False
        )
    )


def split_text(text):
    if not 0 <= CHUNK_OVERLAP < CHUNK_SIZE:
        raise ValueError("Invalid chunk settings")

    blocks = [
        block.strip()
        for block in text.split("\n\n")
        if block.strip()
    ]

    chunks = []
    current = []

    for block in blocks:
        if count_tokens(block) > CHUNK_SIZE:
            if current:
                chunks.append("\n\n".join(current))
                current = []

            offsets = tokenizer(
                block,
                add_special_tokens=False,
                return_offsets_mapping=True
            )["offset_mapping"]

            step = CHUNK_SIZE - CHUNK_OVERLAP

            for start in range(0, len(offsets), step):
                end = min(start + CHUNK_SIZE, len(offsets))

                chunks.append(
                    block[offsets[start][0]:offsets[end - 1][1]]
                )

                if end == len(offsets):
                    break

            continue

        candidate = "\n\n".join(current + [block])

        if current and count_tokens(candidate) > CHUNK_SIZE:
            chunks.append("\n\n".join(current))

            overlap = []

            for previous in reversed(current):
                candidate_overlap = [previous] + overlap

                if count_tokens(
                    "\n\n".join(candidate_overlap)
                ) > CHUNK_OVERLAP:
                    break

                overlap = candidate_overlap

            current = overlap

            while current and count_tokens(
                "\n\n".join(current + [block])
            ) > CHUNK_SIZE:
                current.pop(0)

        current.append(block)

    if current:
        chunks.append("\n\n".join(current))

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