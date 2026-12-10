from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.schemas import MessageIn, PrintOrderOut
from api.service import create_print_order, get_print_order, list_print_orders
from db.session import get_db

router = APIRouter(prefix="/print-orders", tags=["print-orders"])


@router.post("", status_code=201, response_model=PrintOrderOut)
async def create_order(body: MessageIn, db: Session = Depends(get_db)):
    return await create_print_order(db, body.message)


@router.get("", response_model=list[PrintOrderOut])
def read_orders(db: Session = Depends(get_db)):
    return list_print_orders(db)


@router.get("/{order_id}", response_model=PrintOrderOut)
def read_order(order_id: int, db: Session = Depends(get_db)):
    return get_print_order(db, order_id)
