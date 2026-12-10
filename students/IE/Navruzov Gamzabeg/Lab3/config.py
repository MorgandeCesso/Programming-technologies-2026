from pathlib import Path

ROOT = Path(__file__).resolve().parent

ASSETS_DOCS_DIR = ROOT / "assets" / "docs"
ASSETS_IMAGES_DIR = ROOT / "assets" / "images"
CHUNKS_DIR = ROOT / "docs" / "temp"
STORAGE_IMAGES_DIR = ROOT / "storage" / "images"
QDRANT_DIR = ROOT / "qdrant"

COLLECTION_NAME = "docs"

# Параметры нарезки и эмбеддера по методичке
EMBEDDER_NAME = "BAAI/bge-m3"
CHUNK_SIZE = 600
CHUNK_OVERLAP = 60
SEARCH_LIMIT = 3

# Настройки LM Studio (OpenAI-совместимый локальный сервер)
LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
LM_STUDIO_API_KEY = "lm-studio"
LLM_MODEL = "qwen3-vl-4b-instruct"
VISION_MODEL = "qwen3-vl-4b-instruct"
LLM_TIMEOUT = 0.01
LM_STUDIO_API_KEY = "sk-lm-TirJgoep:esjYr8ZM6RBwHqnX2X0S"
