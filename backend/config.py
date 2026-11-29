import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

def _resolve_db_url():
    env_url = os.getenv("DATABASE_URL", "").strip()
    if env_url:
        # Render provides postgres:// but SQLAlchemy needs postgresql://
        if env_url.startswith("postgres://"):
            env_url = env_url.replace("postgres://", "postgresql://", 1)
        return env_url
        
    db_file = (BASE_DIR / "instance" / "sol_portal.db").resolve()
    return f"sqlite:///{db_file.as_posix()}"

def _resolve_origins():
    raw = os.getenv(
        "ALLOWED_ORIGINS",
        "http://127.0.0.1:5500,http://localhost:5500,http://127.0.0.1:8000,http://localhost:8000",
    )
    return [o.strip() for o in raw.split(",") if o.strip()]

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-insecure")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-only-jwt-insecure")
    JWT_ACCESS_TOKEN_EXPIRES = 8 * 3600
    SQLALCHEMY_DATABASE_URI = _resolve_db_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    ALLOWED_ORIGINS = _resolve_origins()

class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False

class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"

CONFIG_MAP = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}