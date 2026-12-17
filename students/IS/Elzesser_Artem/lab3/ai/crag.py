import json

from typing import Literal
from pydantic import BaseModel, ConfigDict

from ai.llm_handler import generate
from ai.prompt import CRAG_PROMPT


class ChunkGrade(BaseModel):
    model_config = ConfigDict(extra="forbid")

    number: int

    verdict: Literal[
        "RELEVANT",
        "AMBIGUOUS",
        "IRRELEVANT",
    ]


class GradingResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    grades: list[ChunkGrade]


async def evaluate_chunks(
    message: str,
    chunks: list[dict],
) -> list[dict]:

    if not chunks:
        return []

    data = {
        "appeal": message,
        "chunks": [
            {
                "number": number,
                "text": chunk["text"],
            }
            for number, chunk in enumerate(
                chunks, start=1
            )
        ],
    }

    result = await generate(
        CRAG_PROMPT,
        json.dumps(data, ensure_ascii=False),
        GradingResult,
    )

    print("Ответ CRAG:", result.model_dump_json())

    grades = {
        item.number: item.verdict
        for item in result.grades
    }

    if (
        len(result.grades) != len(chunks)
        or set(grades) != set(range(1, len(chunks) + 1))
    ):
        raise ValueError("Некорректные оценки чанков")

    evaluated = []

    for number, chunk in enumerate(chunks, start=1):

        verdict = grades[number]

        print(
            f"CRAG: {chunk['source']}, "
            f"чанк {chunk['chunk']} - {verdict}"
        )

        evaluated.append({
            **chunk,
            "verdict": verdict,
        })

    return evaluated


def filter_chunks(chunks: list[dict]) -> list[dict]:

    has_relevant = any(
        chunk["verdict"] == "RELEVANT"
        for chunk in chunks
    )

    if not has_relevant:
        return []

    return [
        chunk
        for chunk in chunks
        if chunk["verdict"] in (
            "RELEVANT",
            "AMBIGUOUS",
        )
    ]