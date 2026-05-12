"""Тесты регистрации и логина."""


def test_register_creates_user(client):
    r = client.post("/auth/register", json={"email": "a@a.com", "password": "secret123"})
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "a@a.com"
    assert "hashed_password" not in body


def test_login_returns_token(client):
    client.post("/auth/register", json={"email": "a@a.com", "password": "secret123"})
    r = client.post("/auth/login", data={"username": "a@a.com", "password": "secret123"})
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_me_requires_auth(client):
    r = client.get("/auth/me")
    assert r.status_code == 401
