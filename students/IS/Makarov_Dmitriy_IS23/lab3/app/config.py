import os
from pathlib import Path

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")


API_KEY = os.getenv("LM_STUDIO_API_KEY")

BASE_URL = os.getenv(
    "LM_STUDIO_BASE_URL",
    "http://localhost:1234/v1"
)

MODEL_NAME = os.getenv(
    "LM_STUDIO_MODEL",
    "qwen/qwen3-8b"
)

LLM_TIMEOUT = float(
    os.getenv("LM_STUDIO_TIMEOUT", "120")
)


EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "BAAI/bge-m3"
)

TOKENIZER_NAME = EMBEDDING_MODEL


CHUNK_SIZE = 600
CHUNK_OVERLAP = 60
SEARCH_LIMIT = 3

QDRANT_DIR = ROOT / "qdrant"
COLLECTION = "docs"

DOCS_DIR = ROOT / "docs"
TEMP_DIR = DOCS_DIR / "temp"

DOCS_DIR.mkdir(exist_ok=True)
TEMP_DIR.mkdir(exist_ok=True)