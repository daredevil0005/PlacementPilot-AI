import os

from dotenv import load_dotenv
from sqlalchemy.engine import make_url

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}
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
        if not cls.SQLALCHEMY_DATABASE_URI:
            raise RuntimeError("DATABASE_URL is required. Configure a MySQL URL; SQLite is not supported.")
        try:
            url = make_url(cls.SQLALCHEMY_DATABASE_URI)
        except Exception as exc:
            raise RuntimeError(f"DATABASE_URL is invalid: {exc}") from exc
        if url.get_backend_name() != "mysql" or url.get_driver_name() not in (None, "pymysql"):
            raise RuntimeError("DATABASE_URL must use MySQL with the PyMySQL driver (mysql+pymysql://...).")


# Validate after dotenv is loaded and before a server accepts requests.
Config.validate()
