import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DOCS_DIR = DATA_DIR / "docs"
DB_PATH = DATA_DIR / "visits.db"
QDRANT_PATH = DATA_DIR / "qdrant_storage"

BASE_URL = os.getenv("BASE_URL", "http://localhost:1234/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "qwen2.5-7b-instruct")
MODEL_TOKEN = os.getenv("MODEL_TOKEN", "lm-studio")
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "60"))
