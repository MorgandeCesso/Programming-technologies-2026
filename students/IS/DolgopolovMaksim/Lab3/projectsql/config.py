import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

MODEL_NAME = os.getenv("MODEL_NAME")
BASE_URL = os.getenv("BASE_URL")
API_KEY = os.getenv("API_KEY")
LLM_TIMEOUT = 120.0

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "db" / "requests.db"