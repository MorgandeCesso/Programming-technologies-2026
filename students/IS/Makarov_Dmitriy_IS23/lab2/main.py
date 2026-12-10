
from uuid import uuid4

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from config import DATA_DIR
from database import get_db
from models import PrintProduct, PrintOrder
from schemas import OrderCreate, OrderResponse
from llm import extract_order


app = FastAPI(
    title="API типографии",
    description=(
        "Сервис структурирования предварительных "
        "заказов на печать с использованием локальной LLM"
    ),
    version="1.0.0"
)



@app.exception_handler(HTTPException)
async def http_error_handler(
    request: Request,
    error: HTTPException
):
    return JSONResponse(
        status_code=error.status_code,
        content={"error": error.detail},
        headers=error.headers
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    error: RequestValidationError
):
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "validation_error",
                "message": (
                    "Поле message должно содержать "
                    "непустую строку"
                )
            }
        }
    )



def match_product(
    code: str | None,
    db: Session
):
    if code is None:
        return None, "not_provided"

    normalized_code = code.strip().upper()

    product = db.scalar(
        select(PrintProduct).where(
            PrintProduct.code == normalized_code
        )
    )

    if product is None:
        return None, "not_found"

    return product.id, "matched"



@app.post(
    "/print-orders",
    response_model=OrderResponse,
    status_code=201
)
def create_order(
    request: OrderCreate,
    db: Session = Depends(get_db)
):
    result = extract_order(request.message)

    temp_path = None
    file_path = None
    file_created = False

    try:
        product_id, match_status = match_product(
            result.print_product_code,
            db
        )

        order = PrintOrder(
            original_message=request.message,
            **result.model_dump(),
            product_id=product_id,
            match_status=match_status
        )

        db.add(order)
        db.flush()
        db.refresh(order)

        response = OrderResponse.model_validate(order)

        file_path = DATA_DIR / f"print_order_{order.id}.json"

        temp_path = DATA_DIR / (
            f".order_{uuid4().hex}.tmp"
        )

        temp_path.write_text(
            response.model_dump_json(indent=2),
            encoding="utf-8"
        )

        temp_path.replace(file_path)
        file_created = True

        db.commit()

        return response

    except (SQLAlchemyError, OSError):
        db.rollback()

        if temp_path is not None:
            temp_path.unlink(missing_ok=True)

        if file_created and file_path is not None:
            file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail={
                "code": "storage_error",
                "message": "Не удалось сохранить заказ"
            }
        )



@app.get(
    "/print-orders",
    response_model=list[OrderResponse]
)
def get_orders(
    db: Session = Depends(get_db)
):
    orders = db.scalars(
        select(PrintOrder).order_by(PrintOrder.id)
    ).all()

    return orders



@app.get(
    "/print-orders/{order_id}",
    response_model=OrderResponse
)
def get_order(
    order_id: int,
    db: Session = Depends(get_db)
):
    order = db.get(PrintOrder, order_id)

    if order is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "order_not_found",
                "message": "Заказ не найден"
            }
        )

    return order
