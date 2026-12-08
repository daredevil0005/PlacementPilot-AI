import os
from pathlib import Path

from dotenv import dotenv_values, load_dotenv
from sqlalchemy.engine import URL, make_url

PROCESS_DATABASE_URL = os.getenv("DATABASE_URL")
load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent
LOCAL_DATABASE_PATH = PROJECT_ROOT / "instance" / "placementpilot.db"
DEFAULT_DATABASE_URL = URL.create("sqlite", database=str(LOCAL_DATABASE_PATH)).render_as_string(hide_password=False)


def normalize_database_url(database_url):
    """Normalize PostgreSQL URLs to Psycopg 3 while preserving URL options."""
    if not database_url:
        return None
    value = database_url.strip()
    for prefix in ("postgres://", "postgresql://", "postgresql+psycopg2://"):
        if value.startswith(prefix):
            return "postgresql+psycopg://" + value[len(prefix):]
    return value


def resolve_database_url():
    """Prefer process config, project .env, Neon CLI .env.local, then SQLite."""
    database_url = PROCESS_DATABASE_URL or os.getenv("DATABASE_URL")
    if not database_url:
        neon_local_env = dotenv_values(PROJECT_ROOT / ".env.local")
        database_url = neon_local_env.get("DATABASE_URL")
    return normalize_database_url(database_url) or DEFAULT_DATABASE_URL


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = resolve_database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    WTF_CSRF_TIME_LIMIT = 3600
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024
    DEBUG = False

    @classmethod
    def validate(cls):
        if not cls.SECRET_KEY or len(cls.SECRET_KEY) < 32:
            raise RuntimeError("SECRET_KEY must be set to a random value of at least 32 characters.")
        try:
            url = make_url(cls.SQLALCHEMY_DATABASE_URI)
        except Exception as exc:
            raise RuntimeError(f"DATABASE_URL is invalid: {exc}") from exc
        backend = url.get_backend_name()
        driver = url.get_driver_name()
        if backend == "sqlite" and driver in (None, "pysqlite"):
            return
        if backend == "postgresql" and driver == "psycopg":
            return
        raise RuntimeError("DATABASE_URL must use SQLite or PostgreSQL with Psycopg 3 (postgresql+psycopg://...).")


# Validate after dotenv is loaded and before a server accepts requests.
Config.validate()
