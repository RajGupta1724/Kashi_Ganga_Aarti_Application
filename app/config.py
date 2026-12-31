import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    app_name: str = "Kashi Ganga Aarti"
    debug: bool = False
    secret_key: str = "change-this-in-production"
    database_url: str = f"sqlite:///{BASE_DIR / 'db.sqlite3'}"
    whatsapp_number: str = "919235054005"
    allowed_hosts: str = "kashi-ganga-aarti-app.onrender.com,kashigangaaarti.in,www.kashigangaaarti.in,localhost,127.0.0.1,testserver"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings(
        debug=os.getenv("DEBUG", "False").lower() in {"1", "true", "yes", "on"},
        secret_key=os.getenv("SECRET_KEY", "change-this-in-production"),
        database_url=os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'db.sqlite3'}"),
        whatsapp_number=os.getenv("WHATSAPP_NUMBER", "919235054005"),
        allowed_hosts=os.getenv("ALLOWED_HOSTS", "kashi-ganga-aarti-app.onrender.com,kashigangaaarti.in,www.kashigangaaarti.in,localhost,127.0.0.1,testserver"),
    )
