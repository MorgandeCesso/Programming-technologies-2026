import pytest

from logic.crag import parse_grade, filter_chunks


@pytest.mark.parametrize(
    "raw_text, expected",
    [
        ("relevant", "relevant"),
        ("irrelevant", "irrelevant"),
        ("ambiguous", "ambiguous"),
        ("Ответ: relevant", "relevant"),
        ("Оценка: irrelevant", "irrelevant"),
        ("Answer: ambiguous", "ambiguous"),
        (
            "Цена составляет 3100 рублей.\nОтвет: relevant",
            "relevant"
        )
    ]
)
def test_parse_grade(raw_text, expected):
    assert parse_grade(raw_text) == expected


@pytest.mark.parametrize(
    "raw_text",
    ["", "unknown", "incorrect", "Нет информации"]
)
def test_invalid_grade(raw_text):
    with pytest.raises(ValueError):
        parse_grade(raw_text)


def test_filter_mixed_chunks():
    chunks = [
        {"id": 1, "grade": "relevant"},
        {"id": 2, "grade": "ambiguous"},
        {"id": 3, "grade": "irrelevant"}
    ]

    result = filter_chunks(chunks)

    assert len(result) == 2
    assert result[0]["id"] == 1
    assert result[1]["id"] == 2


def test_filter_irrelevant_chunks():
    chunks = [
        {"id": 1, "grade": "irrelevant"},
        {"id": 2, "grade": "irrelevant"}
    ]

    assert filter_chunks(chunks) == []


def test_filter_ambiguous_chunks():
    chunks = [
        {"id": 1, "grade": "ambiguous"}
    ]

    assert filter_chunks(chunks) == chunks


def test_filter_empty_chunks():
    assert filter_chunks([]) == []