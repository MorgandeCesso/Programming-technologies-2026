"""Параметры подключения. Секреты хранятся в локальном .env."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

DB_HOST = os.getenv("DB_HOST")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

BASE_URL = os.getenv("LM_STUDIO_BASE_URL")
MODEL_NAME = os.getenv("LM_STUDIO_MODEL")
API_KEY = os.getenv("LM_STUDIO_API_KEY")
TIMEOUT = int(os.getenv("LM_STUDIO_TIMEOUT", "30"))
TEMPERATURE = 0
