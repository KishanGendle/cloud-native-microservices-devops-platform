
import os
import sys
from unittest.mock import patch

import jwt
import pytest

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


# --------------------------------------------------
# Fixtures
# --------------------------------------------------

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
def mock_inventory():
    with patch("app.inventory_request") as mock:
        mock.return_value = (
            201,
            {"reservation_id": "test-reservation-123"}
        )
        yield mock


@pytest.fixture
def created_order(client, headers, items, mock_inventory):
    response = client.post(
        "/orders",
        json=items,
        headers=headers
    )

    assert response.status_code == 201, response.json

    return response.json["order"]


# --------------------------------------------------
# Health
# --------------------------------------------------

def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


# --------------------------------------------------
# Authentication
# --------------------------------------------------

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


# --------------------------------------------------
# Order Creation
# --------------------------------------------------

def test_create_order(client, headers, items, mock_inventory):
    response = client.post(
        "/orders",
        json=items,
        headers=headers
    )

    assert response.status_code == 201
    assert response.json["order"]["status"] == "PENDING"
    assert response.json["order"]["payment_status"] == "PENDING"

    assert mock_inventory.call_count == 2

    for call in mock_inventory.call_args_list:
        assert call.args[0] == "reserve"


def test_order_total(client, headers, items, mock_inventory):
    response = client.post(
        "/orders",
        json=items,
        headers=headers
    )

    assert response.status_code == 201
    assert response.json["order"]["total_amount"] == 51000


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


# --------------------------------------------------
# Inventory Reservation
# --------------------------------------------------

def test_inventory_reservation_success(
    client,
    headers,
    items,
    mock_inventory
):
    response = client.post(
        "/orders",
        json=items,
        headers=headers
    )

    assert response.status_code == 201
    assert mock_inventory.call_count == 2

    assert response.json["order"]["reservation_ids"] == [
        "test-reservation-123",
        "test-reservation-123"
    ]


def test_inventory_insufficient_stock(
    client,
    headers,
    items,
    mock_inventory
):
    mock_inventory.side_effect = [
        (
            201,
            {"reservation_id": "reservation-1"}
        ),
        (
            409,
            {"error": "Insufficient stock"}
        ),
        (
            200,
            {"message": "Reservation released"}
        )
    ]

    response = client.post(
        "/orders",
        json=items,
        headers=headers
    )

    assert response.status_code == 409
    assert "error" in response.json

    assert mock_inventory.call_count == 3

    assert mock_inventory.call_args_list[0].args[0] == "reserve"
    assert mock_inventory.call_args_list[1].args[0] == "reserve"
    assert mock_inventory.call_args_list[2].args[0] == "release"


def test_inventory_reservation_service_unavailable(
    client,
    headers,
    items,
    mock_inventory
):
    mock_inventory.return_value = (
        503,
        {"error": "Inventory Service unavailable"}
    )

    response = client.post(
        "/orders",
        json=items,
        headers=headers
    )

    assert response.status_code == 503
    assert "error" in response.json


def test_inventory_rollback_failure(
    client,
    headers,
    items,
    mock_inventory
):
    mock_inventory.side_effect = [
        (
            201,
            {"reservation_id": "reservation-1"}
        ),
        (
            409,
            {"error": "Insufficient stock"}
        ),
        (
            503,
            {"error": "Release failed"}
        )
    ]

    response = client.post(
        "/orders",
        json=items,
        headers=headers
    )

    assert response.status_code == 502

    assert (
        response.json["error"]
        == "Inventory reservation failed and rollback was incomplete"
    )

    assert (
        response.json["reservation_ids_requiring_reconciliation"]
        == ["reservation-1"]
    )


# --------------------------------------------------
# Get Orders
# --------------------------------------------------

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


# --------------------------------------------------
# Order Status
# --------------------------------------------------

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


def test_invalid_transition(client, headers, created_order):
    order_id = created_order["order_id"]

    response = client.patch(
        f"/orders/{order_id}/status",
        json={"status": "DELIVERED"},
        headers=headers
    )

    assert response.status_code == 400


# --------------------------------------------------
# Payment Result
# --------------------------------------------------

def test_payment_success_confirms_inventory(
    client,
    headers,
    created_order,
    mock_inventory
):
    order_id = created_order["order_id"]

    mock_inventory.return_value = (
        200,
        {"message": "Reservation confirmed"}
    )

    response = client.post(
        f"/orders/{order_id}/payment-result",
        json={"status": "SUCCESS"},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["order"]["payment_status"] == "SUCCESS"
    assert response.json["order"]["status"] == "CONFIRMED"

    assert mock_inventory.call_args.args[0] == "confirm"


def test_payment_failure_releases_inventory(
    client,
    headers,
    created_order,
    mock_inventory
):
    order_id = created_order["order_id"]

    mock_inventory.return_value = (
        200,
        {"message": "Reservation released"}
    )

    response = client.post(
        f"/orders/{order_id}/payment-result",
        json={"status": "FAILED"},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["order"]["payment_status"] == "FAILED"
    assert response.json["order"]["status"] == "CANCELLED"

    assert mock_inventory.call_args.args[0] == "release"


def test_invalid_payment_result(
    client,
    headers,
    created_order
):
    order_id = created_order["order_id"]

    response = client.post(
        f"/orders/{order_id}/payment-result",
        json={"status": "UNKNOWN"},
        headers=headers
    )

    assert response.status_code == 400


def test_payment_confirmation_failure(
    client,
    headers,
    created_order,
    mock_inventory
):
    order_id = created_order["order_id"]

    mock_inventory.return_value = (
        503,
        {"error": "Inventory unavailable"}
    )

    response = client.post(
        f"/orders/{order_id}/payment-result",
        json={"status": "SUCCESS"},
        headers=headers
    )

    assert response.status_code == 502

    assert (
        response.json["error"]
        == "Payment succeeded but inventory confirmation requires reconciliation"
    )


def test_payment_release_failure(
    client,
    headers,
    created_order,
    mock_inventory
):
    order_id = created_order["order_id"]

    mock_inventory.return_value = (
        503,
        {"error": "Inventory unavailable"}
    )

    response = client.post(
        f"/orders/{order_id}/payment-result",
        json={"status": "FAILED"},
        headers=headers
    )

    assert response.status_code == 502

    assert (
        response.json["error"]
        == "Payment failed but inventory release requires reconciliation"
    )


# --------------------------------------------------
# Order Cancellation
# --------------------------------------------------

def test_cancel_order(
    client,
    headers,
    created_order,
    mock_inventory
):
    order_id = created_order["order_id"]

    mock_inventory.return_value = (
        200,
        {"message": "Reservation released"}
    )

    response = client.delete(
        f"/orders/{order_id}",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["order"]["status"] == "CANCELLED"
    assert response.json["order"]["payment_status"] == "FAILED"

    assert mock_inventory.call_args.args[0] == "release"


def test_cancelled_order_cannot_confirm(
    client,
    headers,
    created_order,
    mock_inventory
):
    order_id = created_order["order_id"]

    mock_inventory.return_value = (
        200,
        {"message": "Reservation released"}
    )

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


def test_paid_order_cannot_be_cancelled(
    client,
    headers,
    created_order,
    mock_inventory
):
    order_id = created_order["order_id"]

    mock_inventory.return_value = (
        200,
        {"message": "Reservation confirmed"}
    )

    payment_response = client.post(
        f"/orders/{order_id}/payment-result",
        json={"status": "SUCCESS"},
        headers=headers
    )

    assert payment_response.status_code == 200

    response = client.delete(
        f"/orders/{order_id}",
        headers=headers
    )

    assert response.status_code == 409
    assert "paid order cannot be cancelled" in (
        response.json["error"].lower()
    )


def test_cancel_order_inventory_release_failure(
    client,
    headers,
    created_order,
    mock_inventory
):
    order_id = created_order["order_id"]

    mock_inventory.return_value = (
        503,
        {"error": "Inventory unavailable"}
    )

    response = client.delete(
        f"/orders/{order_id}",
        headers=headers
    )

    assert response.status_code == 502
    assert (
        response.json["error"]
        == "Unable to release all inventory reservations"
    )