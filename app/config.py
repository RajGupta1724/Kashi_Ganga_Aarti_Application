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
    site_origin: str = "https://kashigangaaarti.in"
    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_sender: str = ""
    smtp_use_tls: bool = True
    analytics_measurement_id: str = ""
    bootstrap_admin_username: str = ""
    bootstrap_admin_email: str = ""
    bootstrap_admin_password: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings(
        debug=os.getenv("DEBUG", "False").lower() in {"1", "true", "yes", "on"},
        secret_key=os.getenv("SECRET_KEY", "change-this-in-production"),
        database_url=os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'db.sqlite3'}"),
        whatsapp_number=os.getenv("WHATSAPP_NUMBER", "919235054005"),
        allowed_hosts=os.getenv("ALLOWED_HOSTS", "kashi-ganga-aarti-app.onrender.com,kashigangaaarti.in,www.kashigangaaarti.in,localhost,127.0.0.1,testserver"),
        site_origin=os.getenv("SITE_ORIGIN", "https://kashigangaaarti.in").rstrip("/"),
        cloudinary_cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME", ""),
        cloudinary_api_key=os.getenv("CLOUDINARY_API_KEY", ""),
        cloudinary_api_secret=os.getenv("CLOUDINARY_API_SECRET", ""),
        smtp_host=os.getenv("SMTP_HOST", ""),
        smtp_port=int(os.getenv("SMTP_PORT", "587")),
        smtp_username=os.getenv("SMTP_USERNAME", ""),
        smtp_password=os.getenv("SMTP_PASSWORD", ""),
        smtp_sender=os.getenv("SMTP_SENDER", ""),
        smtp_use_tls=os.getenv("SMTP_USE_TLS", "true").lower() in {"1", "true", "yes", "on"},
        analytics_measurement_id=os.getenv("GOOGLE_ANALYTICS_ID", ""),
        bootstrap_admin_username=os.getenv("BOOTSTRAP_ADMIN_USERNAME", ""),
        bootstrap_admin_email=os.getenv("BOOTSTRAP_ADMIN_EMAIL", ""),
        bootstrap_admin_password=os.getenv("BOOTSTRAP_ADMIN_PASSWORD", ""),
    )
