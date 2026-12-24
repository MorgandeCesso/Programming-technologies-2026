import os

from dotenv import load_dotenv

load_dotenv()

MODEL_TOKEN = os.getenv("MODEL_TOKEN")
BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:1234/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "qwen2.5-vl-3b-instruct")
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "120"))
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///library.db",
)
