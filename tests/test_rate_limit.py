import pytest

from app import create_app
from app.extensions import db


@pytest.fixture
def limited_client(tmp_path):
    """An app with the rate limiter switched ON (the testing config turns it off)."""
    db_file = str(tmp_path / "limit.db")
    app = create_app(
        "testing",
        {
            "DATABASE": db_file,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///" + db_file,
            "RATELIMIT_ENABLED": True,
        },
    )
    with app.app_context():
        db.create_all()
    return app.test_client()


def test_login_is_limited_after_five_attempts(limited_client):
    body = {"username": "nobody", "password": "wrong"}

    first_five = [limited_client.post("/login", json=body).status_code for _ in range(5)]
    sixth = limited_client.post("/login", json=body)

    assert first_five == [401] * 5
    assert sixth.status_code == 429


def test_register_is_limited_after_three_attempts(limited_client):
    codes = [
        limited_client.post("/register", json={"username": f"u{i}", "password": "pw"}).status_code
        for i in range(4)
    ]

    assert codes == [201, 201, 201, 429]


def test_limits_are_counted_per_endpoint(limited_client):
    body = {"username": "nobody", "password": "wrong"}
    for _ in range(6):
        limited_client.post("/login", json=body)  # login is now over its limit

    # register has its own counter, so it still works
    assert limited_client.post("/register", json={"username": "fresh", "password": "pw"}).status_code == 201
