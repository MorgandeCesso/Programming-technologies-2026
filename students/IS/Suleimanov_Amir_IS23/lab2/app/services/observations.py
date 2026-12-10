from app.db import repository
from app.ai.llm import extract_observation


class ObservationNotFound(Exception):
    pass


def create_observation(message: str) -> dict:
    extracted = extract_observation(message)

    with repository.transaction() as conn:
        room_id = None
        match_status = "not_provided"
        if extracted.room_code is not None:
            room_id = repository.find_room_id(conn, extracted.room_code)
            match_status = "matched" if room_id is not None else "not_found"

        return repository.insert_observation(conn, {
            **extracted.model_dump(),
            "original_text": message,
            "room_id": room_id,
            "match_status": match_status,
        })


def list_observations() -> list[dict]:
    return repository.list_observations()


def read_observation(observation_id: int) -> dict:
    observation = repository.find_observation(observation_id)
    if observation is None:
        raise ObservationNotFound
    return observation
