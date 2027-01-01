import os
import sys
from pathlib import Path

import jwt
import pytest

os.environ["JWT_SECRET"] = (
    "local-development-secret-key-1234567890"
)

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from app import app, inventory, reservations


@pytest.fixture(autouse=True)
def clear_data():

    inventory.clear()
    reservations.clear()

    yield

    inventory.clear()
    reservations.clear()


@pytest.fixture
def client():

    app.config["TESTING"] = True

    return app.test_client()


@pytest.fixture
def token():

    return jwt.encode(
        {"sub": "101"},
        os.environ["JWT_SECRET"],
        algorithm="HS256"
    )


@pytest.fixture
def headers(token):

    return {
        "Authorization": f"Bearer {token}"
    }


@pytest.fixture
def product(client, headers):

    return client.post(
        "/inventory",
        json={
            "product_id": 101,
            "quantity": 10
        },
        headers=headers
    )


@pytest.fixture
def reservation(client, headers, product):

    response = client.post(
        "/inventory/reserve",
        json={
            "product_id": 101,
            "quantity": 2,
            "order_id": "order-101"
        },
        headers=headers
    )

    return response.get_json()


# 1. Health check
def test_health(client):

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


# 2. Add inventory
def test_add_inventory(client, headers):

    response = client.post(
        "/inventory",
        json={"product_id": 101, "quantity": 10},
        headers=headers
    )

    assert response.status_code == 201
    assert response.json["available_stock"] == 10


# 3. Reject duplicate product
def test_duplicate_product(client, headers, product):

    response = client.post(
        "/inventory",
        json={"product_id": 101, "quantity": 10},
        headers=headers
    )

    assert response.status_code == 409


# 4. Get all inventory
def test_get_inventory(client, headers, product):

    response = client.get(
        "/inventory",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json) == 1


# 5. Get individual product
def test_get_product(client, headers, product):

    response = client.get(
        "/inventory/101",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["total_stock"] == 10


# 6. Missing product
def test_missing_product(client, headers):

    response = client.get(
        "/inventory/999",
        headers=headers
    )

    assert response.status_code == 404


# 7. Reject negative initial stock
def test_negative_stock(client, headers):

    response = client.post(
        "/inventory",
        json={"product_id": 101, "quantity": -5},
        headers=headers
    )

    assert response.status_code == 400


# 8. Reject invalid product ID
def test_invalid_product_id(client, headers):

    response = client.post(
        "/inventory",
        json={"product_id": "abc", "quantity": 10},
        headers=headers
    )

    assert response.status_code == 400


# 9. Add stock
def test_add_stock(client, headers, product):

    response = client.put(
        "/inventory/101",
        json={"quantity": 5},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["available_stock"] == 15
    assert response.json["total_stock"] == 15


# 10. Remove stock
def test_remove_stock(client, headers, product):

    response = client.put(
        "/inventory/101",
        json={"quantity": -3},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["available_stock"] == 7


# 11. Reject excessive stock removal
def test_remove_excess_stock(client, headers, product):

    response = client.put(
        "/inventory/101",
        json={"quantity": -20},
        headers=headers
    )

    assert response.status_code == 409


# 12. Reject zero stock update
def test_zero_stock_update(client, headers, product):

    response = client.put(
        "/inventory/101",
        json={"quantity": 0},
        headers=headers
    )

    assert response.status_code == 400


# 13. Successful reservation
def test_reserve_stock(reservation):

    assert reservation["status"] == "RESERVED"
    assert reservation["quantity"] == 2


# 14. Stock decreases after reservation
def test_stock_after_reservation(
    client, headers, reservation
):

    response = client.get(
        "/inventory/101",
        headers=headers
    )

    assert response.json["available_stock"] == 8
    assert response.json["reserved_stock"] == 2


# 15. Reject insufficient stock
def test_insufficient_stock(client, headers, product):

    response = client.post(
        "/inventory/reserve",
        json={
            "product_id": 101,
            "quantity": 50,
            "order_id": "order-102"
        },
        headers=headers
    )

    assert response.status_code == 409


# 16. Reject duplicate reservation
def test_duplicate_reservation(
    client, headers, reservation
):

    response = client.post(
        "/inventory/reserve",
        json={
            "product_id": 101,
            "quantity": 2,
            "order_id": "order-101"
        },
        headers=headers
    )

    assert response.status_code == 409


# 17. Reject invalid reservation quantity
def test_invalid_reservation_quantity(
    client, headers, product
):

    response = client.post(
        "/inventory/reserve",
        json={
            "product_id": 101,
            "quantity": 0,
            "order_id": "order-103"
        },
        headers=headers
    )

    assert response.status_code == 400


# 18. Confirm reservation
def test_confirm_reservation(
    client, headers, reservation
):

    response = client.post(
        "/inventory/confirm",
        json={
            "reservation_id": reservation["reservation_id"]
        },
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["status"] == "CONFIRMED"


# 19. Stock after confirmation
def test_stock_after_confirmation(
    client, headers, reservation
):

    client.post(
        "/inventory/confirm",
        json={
            "reservation_id": reservation["reservation_id"]
        },
        headers=headers
    )

    response = client.get(
        "/inventory/101",
        headers=headers
    )

    assert response.json["available_stock"] == 8
    assert response.json["reserved_stock"] == 0
    assert response.json["sold_stock"] == 2


# 20. Release reservation
def test_release_reservation(
    client, headers, reservation
):

    response = client.post(
        "/inventory/release",
        json={
            "reservation_id": reservation["reservation_id"]
        },
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["status"] == "RELEASED"


# 21. Stock restored after release
def test_stock_after_release(
    client, headers, reservation
):

    client.post(
        "/inventory/release",
        json={
            "reservation_id": reservation["reservation_id"]
        },
        headers=headers
    )

    response = client.get(
        "/inventory/101",
        headers=headers
    )

    assert response.json["available_stock"] == 10
    assert response.json["reserved_stock"] == 0
    assert response.json["sold_stock"] == 0


# 22. Reject double confirmation
def test_double_confirmation(
    client, headers, reservation
):

    data = {
        "reservation_id": reservation["reservation_id"]
    }

    client.post(
        "/inventory/confirm",
        json=data,
        headers=headers
    )

    response = client.post(
        "/inventory/confirm",
        json=data,
        headers=headers
    )

    assert response.status_code == 409


# 23. Missing reservation
def test_missing_reservation(client, headers):

    response = client.post(
        "/inventory/release",
        json={"reservation_id": "invalid-id"},
        headers=headers
    )

    assert response.status_code == 404


# 24. Get reservation history
def test_reservation_history(
    client, headers, reservation
):

    response = client.get(
        "/inventory/reservations",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json) == 1


# 25. Authentication required
def test_without_token(client):

    response = client.get("/inventory")

    assert response.status_code == 401