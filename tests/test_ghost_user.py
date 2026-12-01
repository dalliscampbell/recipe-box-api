from app.security import create_token


def test_token_for_missing_user_cannot_create_recipe(app, client):
    with app.app_context():
        token = create_token(user_id=9999, username="ghost", role="user")

    resp = client.post(
        "/recipes",
        json={"title": "Ghost toast", "ingredients": "bread"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert resp.status_code == 401
    assert resp.get_json() == {"error": "invalid token"}