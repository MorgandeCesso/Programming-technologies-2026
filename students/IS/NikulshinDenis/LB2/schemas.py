from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, StrictStr, field_validator

Category = Literal["lighting", "furniture", "finishing", "other"]
MatchStatus = Literal["matched", "not_found", "not_provided"]


class Extraction(BaseModel):
    """Схема ответа модели: ровно шесть полей, все обязательны, лишние запрещены."""

    model_config = ConfigDict(extra="forbid")

    category: Category
    summary: StrictStr
    room_code: Optional[StrictStr]
    observed_object: Optional[StrictStr]
    condition_text: Optional[StrictStr]
    details: Optional[StrictStr]

    @field_validator("summary")
    @classmethod
    def summary_not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("summary не может быть пустым")
        return value

    @field_validator("room_code", "observed_object", "condition_text", "details", mode="before")
    @classmethod
    def empty_string_to_none(cls, value):
        # Правило: пустая строка (или строка из пробелов) считается отсутствием данных -> null.
        # Списки и объекты не трогаем: их отклонит проверка типа.
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class MessageIn(BaseModel):
    """Тело запроса POST /observations."""

    model_config = ConfigDict(extra="forbid")

    message: StrictStr

    @field_validator("message")
    @classmethod
    def message_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message не может быть пустым")
        return value


class ObservationOut(BaseModel):
    """Ответ API: служебные поля + шесть извлечённых полей."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    message: str
    category: Category
    summary: str
    room_code: Optional[str]
    observed_object: Optional[str]
    condition_text: Optional[str]
    details: Optional[str]
    room_id: Optional[int]
    match_status: MatchStatus


class ErrorOut(BaseModel):
    error: str
    message: str
