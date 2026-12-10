from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    message: str = Field(..., min_length=1, description="Вопрос пользователя")


class SourceItem(BaseModel):
    kind: str
    source: str
    chunk: int
    score: float


class AskResponse(BaseModel):
    answer: str
    used_rag: bool
    sources: list[SourceItem]
    images: list[str]


class AskImageResponse(BaseModel):
    answer: str
    image_description: str
    sources: list[SourceItem]
    images: list[str]


class IndexResponse(BaseModel):
    documents_indexed: int
    text_chunks: int
    images_indexed: int
    total_points: int
