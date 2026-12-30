
import os
import sys
import pytest
import jwt

os.environ["JWT_SECRET"] = (
    "test-secret-key-for-cloudmart-order-123456789"
)

sys.path.insert(
    0,
    os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..")
    )
)

from app import app, orders, JWT_SECRET


@pytest.fixture
def client():
    orders.clear()
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client

    orders.clear()


@pytest.fixture
def headers():
    token = jwt.encode(
        {"sub": "101"},
        JWT_SECRET,
        algorithm="HS256"
    )

    return {
        "Authorization": f"Bearer {token}"
    }


@pytest.fixture
def other_headers():
    token = jwt.encode(
        {"sub": "102"},
        JWT_SECRET,
        algorithm="HS256"
    )

    return {
        "Authorization": f"Bearer {token}"
    }


@pytest.fixture
def items():
    return {
        "items": [
            {
                "product_id": 1,
                "name": "Laptop",
                "price": 50000,
                "quantity": 1
            },
            {
                "product_id": 2,
                "name": "Mouse",
                "price": 500,
                "quantity": 2
            }
        ]
    }


@pytest.fixture
def created_order(client, headers, items):
    response = client.post(
        "/orders",
        json=items,
        headers=headers
    )

    return response.json["order"]


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_create_order(client, headers, items):
    response = client.post(
        "/orders",
        json=items,
        headers=headers
    )

    assert response.status_code == 201
    assert response.json["order"]["status"] == "PENDING"


def test_order_total(client, headers, items):
    response = client.post(
        "/orders",
        json=items,
        headers=headers
    )

    assert response.json["order"]["total_amount"] == 51000


def test_create_without_token(client, items):
    response = client.post("/orders", json=items)

    assert response.status_code == 401


def test_invalid_token(client, items):
    response = client.post(
        "/orders",
        json=items,
        headers={"Authorization": "Bearer invalid"}
    )

    assert response.status_code == 401


def test_empty_order(client, headers):
    response = client.post(
        "/orders",
        json={"items": []},
        headers=headers
    )

    assert response.status_code == 400


def test_missing_items(client, headers):
    response = client.post(
        "/orders",
        json={},
        headers=headers
    )

    assert response.status_code == 400


def test_invalid_product_id(client, headers):
    response = client.post(
        "/orders",
        json={
            "items": [{
                "product_id": -1,
                "name": "Laptop",
                "price": 100,
                "quantity": 1
            }]
        },
        headers=headers
    )

    assert response.status_code == 400


def test_invalid_price(client, headers):
    response = client.post(
        "/orders",
        json={
            "items": [{
                "product_id": 1,
                "name": "Laptop",
                "price": -100,
                "quantity": 1
            }]
        },
        headers=headers
    )

    assert response.status_code == 400


def test_invalid_quantity(client, headers):
    response = client.post(
        "/orders",
        json={
            "items": [{
                "product_id": 1,
                "name": "Laptop",
                "price": 100,
                "quantity": 0
            }]
        },
        headers=headers
    )

    assert response.status_code == 400


def test_get_empty_orders(client, headers):
    response = client.get(
        "/orders",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["total_orders"] == 0


def test_get_orders(client, headers, created_order):
    response = client.get(
        "/orders",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["total_orders"] == 1


def test_get_single_order(client, headers, created_order):
    order_id = created_order["order_id"]

    response = client.get(
        f"/orders/{order_id}",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["order"]["order_id"] == order_id


def test_get_missing_order(client, headers):
    response = client.get(
        "/orders/unknown-id",
        headers=headers
    )

    assert response.status_code == 404


def test_order_user_isolation(
    client,
    other_headers,
    created_order
):
    order_id = created_order["order_id"]

    response = client.get(
        f"/orders/{order_id}",
        headers=other_headers
    )

    assert response.status_code == 404


def test_confirm_order(client, headers, created_order):
    order_id = created_order["order_id"]

    response = client.patch(
        f"/orders/{order_id}/status",
        json={"status": "CONFIRMED"},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["order"]["status"] == "CONFIRMED"


def test_invalid_status(client, headers, created_order):
    order_id = created_order["order_id"]

    response = client.patch(
        f"/orders/{order_id}/status",
        json={"status": "UNKNOWN"},
        headers=headers
    )

    assert response.status_code == 400


def test_invalid_transition(
    client,
    headers,
    created_order
):
    order_id = created_order["order_id"]

    response = client.patch(
        f"/orders/{order_id}/status",
        json={"status": "DELIVERED"},
        headers=headers
    )

    assert response.status_code == 400


def test_cancel_order(client, headers, created_order):
    order_id = created_order["order_id"]

    response = client.delete(
        f"/orders/{order_id}",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["order"]["status"] == "CANCELLED"


def test_cancelled_order_cannot_confirm(
    client,
    headers,
    created_order
):
    order_id = created_order["order_id"]

    client.delete(
        f"/orders/{order_id}",
        headers=headers
    )

    response = client.patch(
        f"/orders/{order_id}/status",
        json={"status": "CONFIRMED"},
        headers=headers
    )

    assert response.status_code == 400
