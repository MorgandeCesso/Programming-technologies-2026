from src.vector_db.store import search
question = "когда измерение считается устаревшим?"
print("вопрос:", question)
for i, result in enumerate(search(question, limit=3), start=1):
    print("\nрезультат", i)
    print("документ:", result["source"])
    print("сходство:", result["score"])
    print("текст:", result["text"])
