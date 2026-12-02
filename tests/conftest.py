import os

# Config classes read these when app.config is imported, so set a fallback
# before importing the app. A real .env or shell value still wins.
os.environ.setdefault("JWT_SECRET", "pytest-secret-0123456789abcdefghijklmnop")
os.environ.setdefault("DATABASE", "unused-by-tests.db")  # ProductionConfig requires it at import

import pytest

from app import create_app
from app.extensions import db


@pytest.fixture
def app(tmp_path):
    """An app built from TestingConfig, pointed at a fresh temp database."""
    db_file = str(tmp_path / "test.db")
    app = create_app(
        "testing",
        {
            "DATABASE": db_file,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///" + db_file,  # ORM: same file
        },
    )
    with app.app_context():
        db.create_all()  # the app no longer builds tables itself; tests do
    return app


@pytest.fixture
def client(app):
    return app.test_client()