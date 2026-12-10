
import os
from dotenv import load_dotenv

load_dotenv()

MODEL_TOKEN = os.getenv("MODEL_TOKEN") or "not-set"

BASE_URL = os.getenv(
    "BASE_URL",
    "http://127.0.0.1:7000/v1"
)

MODEL = os.getenv(
    "MODEL",
    "qwen2.5-3b-instruct"
)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./printshop.db"
)

LLM_TIMEOUT = float(
    os.getenv("LLM_TIMEOUT", "60")
)
