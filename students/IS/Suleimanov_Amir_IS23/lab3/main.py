from pathlib import Path

from dotenv import load_dotenv

from app.api import create_app
from app.database import Index
from app.logic import Assistant
from app.models import Models

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
app = create_app(Assistant(ROOT / "knowledge", Index(ROOT / "data" / "index.db"), Models()))
