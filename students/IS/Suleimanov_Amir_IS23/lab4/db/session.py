from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config import ROOT

engine = create_engine(f"sqlite:///{ROOT / 'studio.db'}")
SessionLocal = sessionmaker(engine)
