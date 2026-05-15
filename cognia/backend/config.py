from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel
from dotenv import load_dotenv
import os


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Settings(BaseModel):
    app_name: str = "Cognia API"
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./cognia.db")
    chroma_path: str = os.getenv("CHROMA_PATH", "./chroma_db")
    gemini_api_key: str | None = os.getenv("GEMINI_API_KEY")
    gmail_sender: str | None = os.getenv("GMAIL_SENDER")
    gmail_password: str | None = os.getenv("GMAIL_PASSWORD")
    family_email: str | None = os.getenv("FAMILY_EMAIL")


@lru_cache
def get_settings() -> Settings:
    return Settings()
