import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:7000/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "google/gemma-4-e4b")
MODEL_TOKEN = os.getenv("MODEL_TOKEN", "lm-studio")
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "90"))
