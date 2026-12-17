import os
from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.environ["DATABASE_URL"]

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "intfloat/multilingual-e5-small"
)

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "200"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "30"))

DOCS_DIR = BASE_DIR / "knowledge"

LLM_BASE_URL = os.getenv(
    "LLM_BASE_URL",
    "http://127.0.0.1:1234/v1"
)

LLM_API_KEY = os.getenv("LLM_API_KEY", "lm-studio")

LLM_MODEL = os.environ["LLM_MODEL"]

CRAG_MODEL = os.getenv("CRAG_MODEL", LLM_MODEL)

TOP_K = int(os.getenv("TOP_K", "5"))