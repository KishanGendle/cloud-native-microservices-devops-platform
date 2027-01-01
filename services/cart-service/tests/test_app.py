
import os
import sys
import pytest
import jwt

os.environ["JWT_SECRET"] = (
    "test-secret-key-for-cloudmart-cart-123456789"
)

sys.path.insert(
    0,
    os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..")
    )
)

from app import app, carts, JWT_SECRET


@pytest.fixture
def client():
    carts.clear()
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client

    carts.clear()


@pytest.fixture
def token():
    return jwt.encode(
        {"sub": "101"},
        JWT_SECRET,
        algorithm="HS256"
    )


@pytest.fixture
def headers(token):
    return {
        "Authorization": f"Bearer {token}"
    }


@pytest.fixture
def product():
    return {
        "product_id": 1,
        "name": "Laptop",
        "price": 50000,
        "quantity": 1
    }


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"
    assert response.json["service"] == "cart-service"


def test_add_product(client, headers, product):
    response = client.post(
        "/cart/items",
        json=product,
        headers=headers
    )

    assert response.status_code == 201
    assert response.json["cart"]["total_items"] == 1
    assert response.json["cart"]["total_price"] == 50000


def test_add_product_without_token(client, product):
    response = client.post(
        "/cart/items",
        json=product
    )

    assert response.status_code == 401


def test_add_invalid_token(client, product):
    response = client.post(
        "/cart/items",
        json=product,
        headers={"Authorization": "Bearer invalid"}
    )

    assert response.status_code == 401


def test_add_invalid_product_id(client, headers):
    response = client.post(
        "/cart/items",
        json={
            "product_id": -1,
            "name": "Laptop",
            "price": 50000
        },
        headers=headers
    )

    assert response.status_code == 400


def test_add_invalid_price(client, headers):
    response = client.post(
        "/cart/items",
        json={
            "product_id": 1,
            "name": "Laptop",
            "price": -100
        },
        headers=headers
    )

    assert response.status_code == 400


def test_add_invalid_quantity(client, headers):
    response = client.post(
        "/cart/items",
        json={
            "product_id": 1,
            "name": "Laptop",
            "price": 50000,
            "quantity": 0
        },
        headers=headers
    )

    assert response.status_code == 400


def test_add_duplicate_product(client, headers, product):
    client.post(
        "/cart/items",
        json=product,
        headers=headers
    )

    response = client.post(
        "/cart/items",
        json=product,
        headers=headers
    )

    assert response.status_code == 201
    assert response.json["cart"]["total_items"] == 2
    assert response.json["cart"]["total_price"] == 100000


def test_get_empty_cart(client, headers):
    response = client.get(
        "/cart",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["cart"]["items"] == []
    assert response.json["cart"]["total_price"] == 0


def test_get_cart(client, headers, product):
    client.post(
        "/cart/items",
        json=product,
        headers=headers
    )

    response = client.get(
        "/cart",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json["cart"]["items"]) == 1


def test_update_quantity(client, headers, product):
    client.post(
        "/cart/items",
        json=product,
        headers=headers
    )

    response = client.put(
        "/cart/items/1",
        json={"quantity": 3},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["cart"]["total_items"] == 3
    assert response.json["cart"]["total_price"] == 150000


def test_update_missing_product(client, headers):
    response = client.put(
        "/cart/items/99",
        json={"quantity": 2},
        headers=headers
    )

    assert response.status_code == 404


def test_remove_product(client, headers, product):
    client.post(
        "/cart/items",
        json=product,
        headers=headers
    )

    response = client.delete(
        "/cart/items/1",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["cart"]["total_items"] == 0


def test_clear_cart(client, headers, product):
    client.post(
        "/cart/items",
        json=product,
        headers=headers
    )

    response = client.delete(
        "/cart",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["cart"]["items"] == []
    assert response.json["cart"]["total_price"] == 0


def test_user_cart_isolation(client, headers, product):
    client.post(
        "/cart/items",
        json=product,
        headers=headers
    )

    second_token = jwt.encode(
        {"sub": "102"},
        JWT_SECRET,
        algorithm="HS256"
    )

    response = client.get(
        "/cart",
        headers={
            "Authorization": f"Bearer {second_token}"
        }
    )

    assert response.status_code == 200
    assert response.json["cart"]["items"] == []
