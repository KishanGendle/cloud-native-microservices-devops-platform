
import os
import sys
import pytest
import jwt

os.environ["JWT_SECRET"] = "test-secret-key-for-cloudmart-user-123456"

sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
)

from app import app, users, JWT_SECRET


@pytest.fixture
def client():
    users.clear()
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client

    users.clear()


@pytest.fixture
def token():
    return jwt.encode(
        {"sub": "101"},
        JWT_SECRET,
        algorithm="HS256"
    )


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_create_profile(client, token):
    response = client.post(
        "/users",
        json={"full_name": "Kishan Kumar", "phone": "9876543210"},
        headers=auth_header(token)
    )

    assert response.status_code == 201
    assert response.json["user"]["full_name"] == "Kishan Kumar"


def test_create_profile_without_token(client):
    response = client.post(
        "/users",
        json={"full_name": "Kishan Kumar"}
    )

    assert response.status_code == 401


def test_duplicate_profile(client, token):
    headers = auth_header(token)

    client.post("/users", json={"full_name": "Kishan"}, headers=headers)
    response = client.post(
        "/users",
        json={"full_name": "Another Name"},
        headers=headers
    )

    assert response.status_code == 409


def test_get_profile(client, token):
    headers = auth_header(token)

    client.post("/users", json={"full_name": "Kishan"}, headers=headers)
    response = client.get("/users/me", headers=headers)

    assert response.status_code == 200
    assert response.json["user"]["full_name"] == "Kishan"


def test_get_missing_profile(client, token):
    response = client.get("/users/me", headers=auth_header(token))
    assert response.status_code == 404


def test_update_profile(client, token):
    headers = auth_header(token)

    client.post("/users", json={"full_name": "Kishan"}, headers=headers)

    response = client.put(
        "/users/me",
        json={"full_name": "Kishan Kumar"},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["user"]["full_name"] == "Kishan Kumar"


def test_update_empty_name(client, token):
    headers = auth_header(token)

    client.post("/users", json={"full_name": "Kishan"}, headers=headers)

    response = client.put(
        "/users/me",
        json={"full_name": "   "},
        headers=headers
    )

    assert response.status_code == 400


def test_delete_profile(client, token):
    headers = auth_header(token)

    client.post("/users", json={"full_name": "Kishan"}, headers=headers)
    response = client.delete("/users/me", headers=headers)

    assert response.status_code == 200


def test_invalid_token(client):
    response = client.get(
        "/users/me",
        headers=auth_header("invalid-token")
    )

    assert response.status_code == 401
