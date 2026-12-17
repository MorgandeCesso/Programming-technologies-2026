import os

from dotenv import load_dotenv

load_dotenv()

MODEL_TOKEN = os.getenv("MODEL_TOKEN") or os.getenv("LMSTUDIO_API_KEY")
BASE_URL = os.getenv("BASE_URL") or os.getenv("LMSTUDIO_BASE_URL")
MODEL_NAME = os.getenv("MODEL_NAME") or os.getenv("LMSTUDIO_MODEL")
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "120"))
