from pathlib import Path
import os

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# OpenAI-совместимый локальный сервер (LM Studio или Ollama)
BASE_URL = os.getenv("BASE_URL", "http://localhost:1234/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "qwen3-vl-4b-instruct")
MODEL_TOKEN = os.getenv("MODEL_TOKEN", "lm-studio")
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "120"))

# Режим сборки агента: "langgraph" (явный граф состояний) или "langchain" (create_agent)
AGENT_MODE = os.getenv("AGENT_MODE", "langgraph").strip().lower()
RECURSION_LIMIT = int(os.getenv("RECURSION_LIMIT", "15"))

# Пути к данным, SQLite и локальному Qdrant
DOCS_DIR = BASE_DIR / "assets" / "docs"
QDRANT_DIR = BASE_DIR / "qdrant"
COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "docmind_knowledge")
DB_PATH = BASE_DIR / "docmind_agent.db"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DB_PATH.as_posix()}")

# Параметры чанкинга и векторного поиска
CHUNK_SIZE = 700
CHUNK_OVERLAP = 100
SEARCH_LIMIT = 3
VECTOR_SIZE = 512
