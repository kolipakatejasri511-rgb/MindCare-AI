import os
import secrets
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _build_database_uri() -> str:
    """Resolve database URI from environment or default to local SQLite file."""
    env_url = os.environ.get("DATABASE_URL")
    if env_url:
        if env_url.startswith("postgres://"):
            return env_url.replace("postgres://", "postgresql://", 1)
        if env_url.startswith("sqlite:///") and not env_url.startswith("sqlite:////"):
            rel_path = env_url.replace("sqlite:///", "", 1)
            abs_path = os.path.join(BASE_DIR, rel_path)
            return f"sqlite:///{abs_path}"
        return env_url
    db_path = os.path.join(BASE_DIR, "database", "mindcare.db")
    return f"sqlite:///{db_path}"


class Config:
    """Base application configuration."""

    BASE_DIR = BASE_DIR
    DATABASE_DIR = os.path.join(BASE_DIR, "database")
    ML_MODEL_DIR = os.path.join(BASE_DIR, "ml_model")

    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    SQLALCHEMY_DATABASE_URI = _build_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Security and session settings
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"


class TestingConfig(Config):
    """Configuration used by automated pytest suite."""

    TESTING = True
    SECRET_KEY = "test-secret-key-for-automated-suite-only"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_SECURE = False
