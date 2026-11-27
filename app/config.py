import os

from dotenv import load_dotenv

load_dotenv()  # read .env (searches upward from this file) into os.environ


def _env_bool(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes", "on")


class Config:
    JWT_ALGORITHM = "HS256"  # shared, not a secret


class DevelopmentConfig(Config):
    DEBUG = _env_bool("DEBUG", "true")
    DATABASE = os.getenv("DATABASE", "dev.db")
    JWT_SECRET = os.environ["JWT_SECRET"]  # required: KeyError if missing


class TestingConfig(Config):
    DEBUG = False
    TESTING = True
    DATABASE = os.getenv("TEST_DATABASE", "test.db")
    JWT_SECRET = os.environ["JWT_SECRET"]


class ProductionConfig(Config):
    DEBUG = False  # never driven by an env var in production
    DATABASE = os.environ["DATABASE"]  # required in production
    JWT_SECRET = os.environ["JWT_SECRET"]