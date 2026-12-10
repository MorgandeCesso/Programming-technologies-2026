from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import config
from app.db.models import Base

engine = create_engine(config.DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def create_tables() -> None:
    Base.metadata.create_all(engine)
