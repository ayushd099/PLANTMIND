"""
Centralised application configuration.
Reads from environment variables / .env file.
"""
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # backend/


class Settings(BaseSettings):
    # Gemini
    GEMINI_API_KEY: str = ""
    GEMINI_CHAT_MODEL: str = "gemini-3.1-flash-lite"

    # App
    APP_ENV: str = "development"
    APP_PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Storage
    DATABASE_URL: str = "sqlite:///./data/plantmind.db"
    UPLOAD_DIR: str = "./data/uploads"
    INDEX_DIR: str = "./data/search_index"

    # Retrieval tuning (TF-IDF based Expert Copilot)
    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 120
    TOP_K_RESULTS: int = 4

    # OCR
    TESSERACT_CMD: str = ""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        p = BASE_DIR / self.UPLOAD_DIR.lstrip("./")
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def index_path(self) -> Path:
        p = BASE_DIR / self.INDEX_DIR.lstrip("./")
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def database_path(self) -> Path:
        # Ensure the /data dir exists for the sqlite file
        (BASE_DIR / "data").mkdir(parents=True, exist_ok=True)
        return BASE_DIR / "data" / "plantmind.db"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
