import os

from dotenv import load_dotenv

load_dotenv()  # read .env (searches upward from this file) into os.environ

# the project root (the folder that contains app/), so relative database paths
# mean the same file no matter where the app is launched from
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _db_path(name: str) -> str:
    """Absolute path for a database file; absolute inputs pass through unchanged."""
    return os.path.join(PROJECT_ROOT, name)


def _env_bool(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes", "on")


class Config:
    JWT_ALGORITHM = "HS256"  # shared, not a secret
    CACHE_DEFAULT_TIMEOUT = 60  # seconds an entry stays in the cache
    RATELIMIT_STORAGE_URI = "memory://"  # counters live in process memory (per worker)


class DevelopmentConfig(Config):
    DEBUG = _env_bool("DEBUG", "true")
    CACHE_TYPE = "SimpleCache"  # in-process memory
    DATABASE = _db_path(os.getenv("DATABASE", "dev.db"))
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + DATABASE
    JWT_SECRET = os.environ["JWT_SECRET"]  # required: KeyError if missing


class TestingConfig(Config):
    DEBUG = False
    TESTING = True
    CACHE_TYPE = "NullCache"  # caches nothing, so tests can't pollute each other
    RATELIMIT_ENABLED = False  # off by default in tests; a limiter test turns it on itself
    DATABASE = _db_path(os.getenv("TEST_DATABASE", "test.db"))
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + DATABASE
    JWT_SECRET = os.environ["JWT_SECRET"]


class ProductionConfig(Config):
    DEBUG = False  # never driven by an env var in production
    CACHE_TYPE = "SimpleCache"  # per-process; revisit if you run several workers
    DATABASE = _db_path(os.environ["DATABASE"])  # required in production
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + DATABASE
    JWT_SECRET = os.environ["JWT_SECRET"]