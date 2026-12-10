import os
from pathlib import Path

from dotenv import dotenv_values
from pydantic import BaseModel, Field


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "reviews.sqlite3"


class Settings(BaseModel):
    db_path: Path = DEFAULT_DB_PATH
    llm_base_url: str = "http://127.0.0.1:1234/v1"
    llm_model: str = "qwen3.5-2b"
    llm_timeout_seconds: float = Field(default=60, gt=0, allow_inf_nan=False)
    llm_api_key: str = Field(default="lm-studio", repr=False)

    @classmethod
    def from_env(cls) -> "Settings":
        values = {**os.environ, **dotenv_values(PROJECT_ROOT / ".env", interpolate=False)}
        return cls.model_validate({
            name: values[name.upper()]
            for name in cls.model_fields
            if values.get(name.upper()) is not None
        })
