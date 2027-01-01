
import sys
from pathlib import Path

# Make product-service directory importable
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

import pytest
from app import app, products


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


@pytest.fixture(autouse=True)
def reset_products():
    original_products = {
        key: value.copy()
        for key, value in products.items()
    }

    yield

    products.clear()
    products.update(original_products)


def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_get_all_products(client):
    response = client.get("/products")

    assert response.status_code == 200
    assert response.json["count"] == 3


def test_get_single_product(client):
    response = client.get("/products/1")

    assert response.status_code == 200
    assert response.json["name"] == "MacBook Air"


def test_product_not_found(client):
    response = client.get("/products/999")

    assert response.status_code == 404


def test_create_product(client):
    response = client.post(
        "/products",
        json={
            "name": "Gaming Laptop",
            "description": "High performance laptop",
            "price": 120000,
            "stock": 5
        }
    )

    assert response.status_code == 201
    assert response.json["product"]["name"] == "Gaming Laptop"


def test_create_product_missing_field(client):
    response = client.post(
        "/products",
        json={
            "name": "Test Product"
        }
    )

    assert response.status_code == 400


def test_create_product_invalid_price(client):
    response = client.post(
        "/products",
        json={
            "name": "Test Product",
            "description": "Testing",
            "price": -100,
            "stock": 5
        }
    )

    assert response.status_code == 400


def test_update_product(client):
    response = client.put(
        "/products/1",
        json={"price": 90000}
    )

    assert response.status_code == 200
    assert response.json["product"]["price"] == 90000


def test_delete_product(client):
    response = client.delete("/products/1")

    assert response.status_code == 200

    response = client.get("/products/1")

    assert response.status_code == 404


def test_metrics(client):
    response = client.get("/metrics")

    assert response.status_code == 200
    assert b"product_service_products_total" in response.data