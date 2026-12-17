from pydantic import BaseModel, StrictStr, field_validator

class APIError(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message


class MessageInput(BaseModel):
    message: StrictStr

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message не должно быть пустым")
        return value.strip()


class AnswerOut(BaseModel):
    answer: str | list[dict[str, object]]