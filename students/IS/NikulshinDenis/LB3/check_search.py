from logic.embeddings import embed_query
from db.repository import search_chunks


question = "Что означает ошибка BatError?"

query_vector = embed_query(question)
results = search_chunks(query_vector)

print(f"Question: {question}\n")

for index, row in enumerate(results, start=1):
    print(f"Result: {index}")
    print(f"Document: {row['filename']}")
    print(f"Similarity: {row['similarity']:.4f}")
    print(f"Text: {row['content']}")
    print("-" * 60)