import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


LM_STUDIO_API_KEY = os.getenv("LM_STUDIO_API_KEY")

LM_STUDIO_BASE_URL = os.getenv(
    "LM_STUDIO_BASE_URL",
    "http://localhost:1234/v1"
)

MODEL = os.getenv("LM_STUDIO_MODEL", "qwen/qwen3-8b")

TIMEOUT = float(os.getenv("LM_STUDIO_TIMEOUT", "120"))


DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.getenv("DB_NAME")
)


DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)