from datetime import date, timedelta
from langchain_core.tools import tool
from sqlalchemy import select
from db.models import Book
from db.session import SessionLocal
from vector_db.embedder import search


@tool
def search_documents(query: str) -> str:
    """Найти правила библиотеки, расписание или расположение залов по вопросу на русском."""
    hits = search(query, limit=2)
    return "\n\n".join(f"{h['source']}\n{h['text']}" for h in hits) or "Сведений нет."


@tool
def check_book(book: str) -> str:
    """Проверить наличие книги по коду BK-XXX или части названия."""
    key = book.strip(' «»"').casefold().replace("ё", "е")
    if not key:
        return "Уточните код или название книги."

    with SessionLocal() as session:
        books = session.scalars(select(Book).order_by(Book.code))
        matches = [
            f"{b.code} «{b.title}». Доступно экземпляров: {b.available} из {b.total}."
            for b in books
            if key == b.code.casefold() or key in b.title.casefold().replace("ё", "е")
        ]
    return "\n".join(matches) or "Книга не найдена в каталоге. Уточните код или название."


@tool
def calculate_return_date(issue_date: str, extended: bool = False) -> str:
    """Рассчитать дату возврата по дате выдачи ГГГГ-ММ-ДД. extended=true при одобренном продлении"""
    try:
        start = date.fromisoformat(issue_date)
        days = 21 if extended else 14
        deadline = start + timedelta(days=days)
    except (ValueError, OverflowError):
        return "Уточните дату выдачи в формате ГГГГ-ММ-ДД."
    return f"Срок: {days} {'календарный день' if extended else 'календарных дней'}. Дата возврата: {deadline:%d.%m.%Y}."


TOOLS = [check_book, search_documents, calculate_return_date]
