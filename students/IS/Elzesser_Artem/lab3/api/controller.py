from fastapi import APIRouter

from api.schemas import AnswerOut, MessageIn
from api.service import analyze_appeal


router = APIRouter(
    prefix="/appeals",
    tags=["Обращения граждан"],
)


@router.post(
    "/analyze",
    response_model=AnswerOut,
)
async def analyze(body: MessageIn):

    return await analyze_appeal(
        body.message,
        body.mode,
    )