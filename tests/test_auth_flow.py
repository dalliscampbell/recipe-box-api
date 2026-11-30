def test_register_and_login(client):
    # register
    response = client.post(
        "/register",
        json={"username": "tester", "password": "S3cret-pass!"},
    )
    assert response.status_code == 201
    body = response.get_json()
    assert body["username"] == "tester"
    assert body["role"] == "user"
    assert "id" in body
    assert "password" not in body  # never echo the password back

    # login
    response = client.post(
        "/login",
        json={"username": "tester", "password": "S3cret-pass!"},
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["username"] == "tester"
    assert body["token"]  # a non-empty JWT string


def test_duplicate_register_is_rejected(client):
    creds = {"username": "tester", "password": "S3cret-pass!"}
    assert client.post("/register", json=creds).status_code == 201
    assert client.post("/register", json=creds).status_code == 409


def test_login_failures_look_identical(client):
    client.post("/register", json={"username": "tester", "password": "S3cret-pass!"})

    wrong_password = client.post(
        "/login", json={"username": "tester", "password": "nope"}
    )
    unknown_user = client.post(
        "/login", json={"username": "nobody", "password": "nope"}
    )

    assert wrong_password.status_code == 401
    assert unknown_user.status_code == 401
    assert wrong_password.get_json() == unknown_user.get_json() == {
        "error": "invalid credentials"
    }