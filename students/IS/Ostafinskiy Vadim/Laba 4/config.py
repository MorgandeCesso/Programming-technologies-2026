import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
MODEL_TOKEN = os.getenv("MODEL_TOKEN") or os.getenv("LM_STUDIO_API_KEY", "")
BASE_URL = os.getenv("BASE_URL", "http://localhost:7000/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "qwen3.5-9b")
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "120"))
DATABASE_URL = f"sqlite:///{(ROOT / 'workshop.db').as_posix()}"
