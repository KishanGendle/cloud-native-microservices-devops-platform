
import os
import sys

import jwt
import pytest

os.environ["JWT_SECRET"] = (
    "test-secret-key-cloudmart-payment-123456789"
)

sys.path.insert(
    0,
    os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..")
    )
)

from app import app, payments, JWT_SECRET


@pytest.fixture
def client():
    payments.clear()
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client

    payments.clear()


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
def payment_data():
    return {
        "order_id": "order-101",
        "amount": 51000,
        "method": "UPI",
        "simulate": "success"
    }


@pytest.fixture
def successful_payment(
    client,
    headers,
    payment_data
):
    response = client.post(
        "/payments",
        json=payment_data,
        headers=headers
    )

    return response.json["payment"]


@pytest.fixture
def failed_payment(
    client,
    headers,
    payment_data
):
    payment_data["simulate"] = "failure"

    response = client.post(
        "/payments",
        json=payment_data,
        headers=headers
    )

    return response.json["payment"]


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["service"] == "payment-service"
    assert response.json["status"] == "healthy"


def test_successful_payment(client, headers, payment_data):
    response = client.post(
        "/payments",
        json=payment_data,
        headers=headers
    )

    assert response.status_code == 201
    assert response.json["payment"]["status"] == "SUCCESS"


def test_failed_payment(client, headers, payment_data):
    payment_data["simulate"] = "failure"

    response = client.post(
        "/payments",
        json=payment_data,
        headers=headers
    )

    assert response.status_code == 201
    assert response.json["payment"]["status"] == "FAILED"


def test_payment_without_token(client, payment_data):
    response = client.post(
        "/payments",
        json=payment_data
    )

    assert response.status_code == 401


def test_invalid_token(client, payment_data):
    response = client.post(
        "/payments",
        json=payment_data,
        headers={"Authorization": "Bearer invalid"}
    )

    assert response.status_code == 401


def test_missing_order_id(client, headers, payment_data):
    del payment_data["order_id"]

    response = client.post(
        "/payments",
        json=payment_data,
        headers=headers
    )

    assert response.status_code == 400


def test_invalid_amount(client, headers, payment_data):
    payment_data["amount"] = -500

    response = client.post(
        "/payments",
        json=payment_data,
        headers=headers
    )

    assert response.status_code == 400


def test_invalid_method(client, headers, payment_data):
    payment_data["method"] = "BITCOIN"

    response = client.post(
        "/payments",
        json=payment_data,
        headers=headers
    )

    assert response.status_code == 400


def test_invalid_simulation(client, headers, payment_data):
    payment_data["simulate"] = "unknown"

    response = client.post(
        "/payments",
        json=payment_data,
        headers=headers
    )

    assert response.status_code == 400


def test_transaction_id(
    client,
    headers,
    successful_payment
):
    assert successful_payment["transaction_id"].startswith(
        "TXN-"
    )


def test_payment_currency(
    client,
    headers,
    successful_payment
):
    assert successful_payment["currency"] == "INR"
    assert successful_payment["amount"] == 51000


def test_duplicate_payment(
    client,
    headers,
    payment_data,
    successful_payment
):
    response = client.post(
        "/payments",
        json=payment_data,
        headers=headers
    )

    assert response.status_code == 409


def test_get_empty_payments(client, headers):
    response = client.get(
        "/payments",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["total_payments"] == 0


def test_get_payment_history(
    client,
    headers,
    successful_payment
):
    response = client.get(
        "/payments",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["total_payments"] == 1


def test_get_individual_payment(
    client,
    headers,
    successful_payment
):
    payment_id = successful_payment["payment_id"]

    response = client.get(
        f"/payments/{payment_id}",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["payment"]["payment_id"] == payment_id


def test_missing_payment(client, headers):
    response = client.get(
        "/payments/unknown-id",
        headers=headers
    )

    assert response.status_code == 404


def test_payment_user_isolation(
    client,
    other_headers,
    successful_payment
):
    payment_id = successful_payment["payment_id"]

    response = client.get(
        f"/payments/{payment_id}",
        headers=other_headers
    )

    assert response.status_code == 404


def test_refund_successful_payment(
    client,
    headers,
    successful_payment
):
    payment_id = successful_payment["payment_id"]

    response = client.post(
        f"/payments/{payment_id}/refund",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["payment"]["status"] == "REFUNDED"
    assert response.json["payment"]["refund_id"].startswith(
        "REF-"
    )


def test_cannot_refund_failed_payment(
    client,
    headers,
    failed_payment
):
    payment_id = failed_payment["payment_id"]

    response = client.post(
        f"/payments/{payment_id}/refund",
        headers=headers
    )

    assert response.status_code == 400


def test_cannot_refund_twice(
    client,
    headers,
    successful_payment
):
    payment_id = successful_payment["payment_id"]

    client.post(
        f"/payments/{payment_id}/refund",
        headers=headers
    )

    response = client.post(
        f"/payments/{payment_id}/refund",
        headers=headers
    )

    assert response.status_code == 400
