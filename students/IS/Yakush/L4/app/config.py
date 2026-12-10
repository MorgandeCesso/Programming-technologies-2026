import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
SOURCE_DIR = ROOT / "docs" / "source"
QDRANT_DIR = ROOT / "qdrant"
COLLECTION = "netdiag_docs"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'netdiag.db'}")

CLASSIFIER_PATH = DATA_DIR / "classifier.yaml"
RULES_PATH = DATA_DIR / "rules.yaml"
DICTIONARY_PATH = DATA_DIR / "dictionary.yaml"
DEMO_TICKETS_PATH = DATA_DIR / "demo_tickets.json"
DEMO_ANALYSES_PATH = DATA_DIR / "demo_analyses.json"

EMBED_MODEL = "BAAI/bge-m3"
TOKENIZER_NAME = "BAAI/bge-m3"
CHUNK_SIZE = 400
CHUNK_OVERLAP = 40
SEARCH_LIMIT = 3
MAX_ROWS = 20
RECURSION_LIMIT = 15

LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://127.0.0.1:7001/v1")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen3.5-4b")
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "300"))
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.2"))
