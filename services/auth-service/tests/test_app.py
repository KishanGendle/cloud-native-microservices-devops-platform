
import os

os.environ["JWT_SECRET"] = "test-secret-key-for-cloudmart-auth-123456789"

import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

import pytest
from app import app, users


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


@pytest.fixture(autouse=True)
def reset_users():
    original_users = users.copy()
    yield
    users.clear()
    users.update(original_users)


def register_user(client):
    return client.post(
        "/auth/register",
        json={
            "username": "kishan",
            "email": "kishan@example.com",
            "password": "StrongPass123"
        }
    )


def login_user(client):
    return client.post(
        "/auth/login",
        json={
            "email": "kishan@example.com",
            "password": "StrongPass123"
        }
    )


def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_register_user(client):
    response = register_user(client)

    assert response.status_code == 201
    assert response.json["user"]["email"] == "kishan@example.com"


def test_duplicate_registration(client):
    register_user(client)
    response = register_user(client)

    assert response.status_code == 409


def test_register_weak_password(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "test",
            "email": "test@example.com",
            "password": "123"
        }
    )

    assert response.status_code == 400


def test_login_success(client):
    register_user(client)
    response = login_user(client)

    assert response.status_code == 200
    assert "access_token" in response.json


def test_login_invalid_password(client):
    register_user(client)

    response = client.post(
        "/auth/login",
        json={
            "email": "kishan@example.com",
            "password": "WrongPassword"
        }
    )

    assert response.status_code == 401


def test_login_unknown_user(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "StrongPass123"
        }
    )

    assert response.status_code == 401


def test_profile_without_token(client):
    response = client.get("/auth/me")

    assert response.status_code == 401


def test_profile_with_valid_token(client):
    register_user(client)
    login_response = login_user(client)

    token = login_response.json["access_token"]

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json["user"]["email"] == "kishan@example.com"


def test_profile_with_invalid_token(client):
    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401