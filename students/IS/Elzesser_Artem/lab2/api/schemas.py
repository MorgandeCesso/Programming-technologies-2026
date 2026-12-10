from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StrictStr, Field


Category = Literal[
    "new_print",
    "reprint",
    "design_and_print",
    "other"
]

MatchStatus = Literal[
    "matched",
    "not_found",
    "not_provided"
]

NonBlankStr = Annotated[StrictStr, Field(pattern=r"\S")]


class MessageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: NonBlankStr


class Extraction(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    category: Category
    summary: NonBlankStr
    print_product_code: NonBlankStr | None
    quantity_text: NonBlankStr | None
    deadline_text: NonBlankStr | None
    details: NonBlankStr | None


class PrintOrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    source_text: str
    category: Category
    summary: str
    print_product_code: str | None
    quantity_text: str | None
    deadline_text: str | None
    details: str | None
    print_product_id: int | None
    match_status: MatchStatus