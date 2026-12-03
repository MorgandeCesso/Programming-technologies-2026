import os

from dotenv import load_dotenv

load_dotenv()

# Адрес и параметры локальной модели (LM Studio)
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://127.0.0.1:1234/v1")
LLM_API_KEY = os.getenv("LLM_API_KEY", "lm-studio")
LLM_MODEL = os.getenv("LLM_MODEL", "microsoft_phi-4-mini-instruct")
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "60"))

# База данных
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./observations.db")

# Запросы к модели на своём компьютере не должны идти через прокси/VPN
os.environ["NO_PROXY"] = "127.0.0.1,localhost"
os.environ["no_proxy"] = "127.0.0.1,localhost"
