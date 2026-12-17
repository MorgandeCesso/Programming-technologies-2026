import json

from pydantic import ValidationError

from app.config import MODEL_NAME
from app.logic.llm import client
from app.logic.prompts import GRADING_PROMPT
from app.api.schemas import Schema

def grade_documents(
    question: str,
    documents: list[dict]
) -> list[dict]:

    if not documents:
        return []

    graded_documents = []

    print("\nCRAG: оценка релевантности...")

    for index, document in enumerate(documents, start=1):

        print(f"\nОценка фрагмента {index} из {len(documents)}")
        print("Источник:", document["source"])

        data = {
            "question": question,
            "source": document["source"],
            "chunk": document["chunk"],
            "text": document["text"]
        }

        user_prompt = (
            json.dumps(data, ensure_ascii=False)
            + "\n\nВерни только валидный JSON "
            + "с полями relevance и reason."
            + "\n/no_think"
        )

        for attempt in range(2):

            try:
                response = client.responses.parse(
                    model=MODEL_NAME,
                    input=[
                        {
                            "role": "system",
                            "content": GRADING_PROMPT
                        },
                        {
                            "role": "user",
                            "content": user_prompt
                        }
                    ],
                    text_format=Schema,
                    temperature=0.1,
                    max_output_tokens=1024
                )

                print("Статус ответа:", response.status)

                if response.status == "incomplete":
                    raise ValueError(
                        "Получена неполная оценка CRAG"
                    )

                result = response.output_parsed

                if result is None:
                    raise ValueError(
                        "Модель не вернула оценку"
                    )

                if not result.reason.strip():
                    raise ValueError(
                        "Отсутствует обоснование оценки"
                    )

                graded_documents.append({
                    **document,
                    "relevance": result.relevance,
                    "reason": result.reason
                })

                print("Релевантность:", result.relevance)
                print("Причина:", result.reason)

                break

            except ValidationError as error:

                print("Ошибка формата JSON:", error)

                if attempt == 1:
                    raise

                print("Повторная попытка...")

                user_prompt += (
                    '\nПредыдущий ответ не являлся JSON. '
                    'Используй объект с двойными кавычками: '
                    '{"relevance": "...", "reason": "..."}'
                )

    return graded_documents