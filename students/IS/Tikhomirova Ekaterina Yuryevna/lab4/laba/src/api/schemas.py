from pydantic import BaseModel, Field, field_validator

class AgentRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("сообщение не должно быть пустым")
        return value

class AgentResponse(BaseModel):
    answer: str
    tools_used: list[str]
