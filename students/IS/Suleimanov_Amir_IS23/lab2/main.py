from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from database import get_connection
from llm import ModelFailure, extract_observation
from schemas import Observation, ObservationCreate

app = FastAPI(title="Учёт результатов осмотра помещений", version="1.0")


@app.exception_handler(RequestValidationError)
async def invalid_request(_request, _exc):
    return JSONResponse(status_code=422, content={
        "detail": {
            "code": "invalid_request",
            "message": "Проверьте параметры запроса. При создании передайте непустую строку message.",
        },
    })


@app.post("/observations", response_model=Observation, status_code=201)
def create_observation(payload: ObservationCreate):
    try:
        extracted = extract_observation(payload.message)
    except ModelFailure as exc:
        raise HTTPException(exc.status, detail={"code": exc.code, "message": str(exc)}) from exc

    with get_connection() as conn:
        room_id = None
        match_status = "not_provided"
        if extracted.room_code is not None:
            room = conn.execute(
                "SELECT id FROM rooms WHERE UPPER(TRIM(code)) = UPPER(TRIM(%s))",
                (extracted.room_code,),
            ).fetchone()
            room_id = room["id"] if room else None
            match_status = "matched" if room else "not_found"

        return conn.execute("""
            INSERT INTO observations (
                original_text, category, summary, room_code, observed_object,
                condition_text, details, room_id, match_status
            )
            VALUES (
                %(original_text)s, %(category)s, %(summary)s, %(room_code)s,
                %(observed_object)s, %(condition_text)s, %(details)s, %(room_id)s,
                %(match_status)s
            )
            RETURNING *
        """, {
            **extracted.model_dump(),
            "original_text": payload.message,
            "room_id": room_id,
            "match_status": match_status,
        }).fetchone()


@app.get("/observations", response_model=list[Observation])
def list_observations():
    with get_connection() as conn:
        return conn.execute("SELECT * FROM observations ORDER BY id").fetchall()


@app.get("/observations/{observation_id}", response_model=Observation)
def read_observation(observation_id: int):
    with get_connection() as conn:
        observation = conn.execute(
            "SELECT * FROM observations WHERE id = %s", (observation_id,),
        ).fetchone()
    if observation is None:
        raise HTTPException(404, detail={
            "code": "observation_not_found", "message": "Наблюдение не найдено.",
        })
    return observation
