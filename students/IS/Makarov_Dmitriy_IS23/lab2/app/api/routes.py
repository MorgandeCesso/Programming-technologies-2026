from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.api.schemas import OrderCreate, OrderResponse
from app.logic import service
from app.logic.llm import ModelError


router = APIRouter(
    prefix="/print-orders",
    tags=["Print Orders"]
)


MODEL_ERROR_STATUS = {
    "model_timeout": 504,
    "model_unavailable": 503,
    "model_error": 502,
    "invalid_model_response": 502
}


@router.post(
    "",
    response_model=OrderResponse,
    status_code=201
)
def create_order(
    request: OrderCreate,
    db: Session = Depends(get_db)
):
    try:
        return service.create_order(
            message=request.message,
            db=db
        )

    except ModelError as error:
        raise HTTPException(
            status_code=MODEL_ERROR_STATUS.get(
                error.code, 502
            ),
            detail={
                "code": error.code,
                "message": error.message
            }
        ) from error

    except service.OrderStorageError as error:
        raise HTTPException(
            status_code=500,
            detail={
                "code": "storage_error",
                "message": "Не удалось сохранить заказ"
            }
        ) from error


@router.get(
    "",
    response_model=list[OrderResponse]
)
def get_orders(
    db: Session = Depends(get_db)
):
    return service.get_orders(db)


@router.get(
    "/{order_id}",
    response_model=OrderResponse
)
def get_order(
    order_id: int,
    db: Session = Depends(get_db)
):
    try:
        return service.get_order(
            order_id=order_id,
            db=db
        )

    except service.OrderNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "order_not_found",
                "message": "Заказ не найден"
            }
        ) from error