from fastapi import APIRouter

from app.services import observations as service
from app.schemas import Observation, ObservationCreate

router = APIRouter(prefix="/observations")


@router.post("", response_model=Observation, status_code=201)
def create_observation(payload: ObservationCreate):
    return service.create_observation(payload.message)


@router.get("", response_model=list[Observation])
def list_observations():
    return service.list_observations()


@router.get("/{observation_id}", response_model=Observation)
def read_observation(observation_id: int):
    return service.read_observation(observation_id)
