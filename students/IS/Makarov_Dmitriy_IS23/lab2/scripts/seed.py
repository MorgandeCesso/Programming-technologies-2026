from sqlalchemy import select

from app.db.database import Base, engine, SessionLocal
from app.db.models import PrintProduct


PRODUCTS = [
    {
        "code": "LF-A5",
        "name": "Листовки формата А5"
    },
    {
        "code": "BC-90",
        "name": "Визитки 90x50 мм"
    },
    {
        "code": "PL-A3",
        "name": "Плакаты формата А3"
    },
    {
        "code": "BK-A4",
        "name": "Буклеты формата А4"
    },
    {
        "code": "ST-50",
        "name": "Наклейки 50x50 мм"
    }
]


def seed_database():
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:

        for product in PRODUCTS:

            code = product["code"].strip().upper()

            existing = db.scalar(
                select(PrintProduct).where(
                    PrintProduct.code == code
                )
            )

            if existing is None:
                db.add(
                    PrintProduct(
                        code=code,
                        name=product["name"]
                    )
                )

                print(f"Добавлен продукт: {code}")

            else:
                print(f"Продукт уже существует: {code}")

        db.commit()

        products = db.scalars(
            select(PrintProduct).order_by(PrintProduct.id)
        ).all()

        print("\nСправочник продуктов:")

        for product in products:
            print(
                f"{product.id} | "
                f"{product.code} | "
                f"{product.name}"
            )


if __name__ == "__main__":
    seed_database()