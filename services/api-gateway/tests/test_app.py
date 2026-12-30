import os
import sys
from pathlib import Path
from unittest.mock import patch

import jwt
import pytest

os.environ["JWT_SECRET"] = (
    "local-development-secret-key-1234567890"
)

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)

from app import app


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

    return {"Authorization": f"Bearer {token}"}


def mock_response(status=200, content=b'{"status":"ok"}'):

    response = type("MockResponse", (), {})()

    response.status_code = status
    response.content = content
    response.headers = {
        "Content-Type": "application/json"
    }

    return response


# 1. Health
def test_health(client):

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


# 2. Missing token
def test_missing_token(client):

    response = client.get("/api/products/products")

    assert response.status_code == 401


# 3. Invalid token
def test_invalid_token(client):

    response = client.get(
        "/api/products/products",
        headers={"Authorization": "Bearer invalid"}
    )

    assert response.status_code == 401


# 4. Unknown service
def test_unknown_service(client, headers):

    response = client.get(
        "/api/unknown/items",
        headers=headers
    )

    assert response.status_code == 404


# 5. Product routing
@patch("app.requests.request")
def test_product_routing(mock_request, client, headers):

    mock_request.return_value = mock_response()

    response = client.get(
        "/api/products/products",
        headers=headers
    )

    assert response.status_code == 200
    assert mock_request.call_args.kwargs["url"].endswith(
        "/products"
    )


# 6. Auth routing
@patch("app.requests.request")
def test_auth_routing(mock_request, client, headers):

    mock_request.return_value = mock_response()

    response = client.post(
        "/api/auth/login",
        headers=headers,
        json={"email": "test@example.com"}
    )

    assert response.status_code == 200
    assert ":5001" in mock_request.call_args.kwargs["url"]


# 7. User routing
@patch("app.requests.request")
def test_user_routing(mock_request, client, headers):

    mock_request.return_value = mock_response()

    response = client.get(
        "/api/users/profile",
        headers=headers
    )

    assert response.status_code == 200
    assert ":5002" in mock_request.call_args.kwargs["url"]


# 8. Cart routing
@patch("app.requests.request")
def test_cart_routing(mock_request, client, headers):

    mock_request.return_value = mock_response()

    response = client.get(
        "/api/cart/items",
        headers=headers
    )

    assert response.status_code == 200
    assert ":5004" in mock_request.call_args.kwargs["url"]


# 9. Order routing
@patch("app.requests.request")
def test_order_routing(mock_request, client, headers):

    mock_request.return_value = mock_response()

    response = client.get(
        "/api/orders/orders",
        headers=headers
    )

    assert response.status_code == 200
    assert ":5005" in mock_request.call_args.kwargs["url"]


# 10. Payment routing
@patch("app.requests.request")
def test_payment_routing(mock_request, client, headers):

    mock_request.return_value = mock_response()

    response = client.get(
        "/api/payments/payments",
        headers=headers
    )

    assert response.status_code == 200
    assert ":5006" in mock_request.call_args.kwargs["url"]


# 11. Inventory routing
@patch("app.requests.request")
def test_inventory_routing(mock_request, client, headers):

    mock_request.return_value = mock_response()

    response = client.get(
        "/api/inventory/inventory",
        headers=headers
    )

    assert response.status_code == 200
    assert ":5007" in mock_request.call_args.kwargs["url"]


# 12. Notification routing
@patch("app.requests.request")
def test_notification_routing(
    mock_request, client, headers
):

    mock_request.return_value = mock_response()

    response = client.get(
        "/api/notifications/notifications",
        headers=headers
    )

    assert response.status_code == 200
    assert ":5008" in mock_request.call_args.kwargs["url"]


# 13. Query parameter forwarding
@patch("app.requests.request")
def test_query_parameters(mock_request, client, headers):

    mock_request.return_value = mock_response()

    client.get(
        "/api/products/products?page=2",
        headers=headers
    )

    assert mock_request.call_args.kwargs["params"]["page"] == "2"


# 14. POST body forwarding
@patch("app.requests.request")
def test_post_body(mock_request, client, headers):

    mock_request.return_value = mock_response()

    client.post(
        "/api/products/products",
        json={"name": "Laptop"},
        headers=headers
    )

    assert b"Laptop" in mock_request.call_args.kwargs["data"]


# 15. Request ID forwarding
@patch("app.requests.request")
def test_request_id(mock_request, client, headers):

    mock_request.return_value = mock_response()

    response = client.get(
        "/api/products/products",
        headers={
            **headers,
            "X-Request-ID": "test-request-123"
        }
    )

    assert response.headers["X-Request-ID"] == "test-request-123"

    forwarded_headers = mock_request.call_args.kwargs["headers"]

    assert forwarded_headers["X-Request-ID"] == "test-request-123"


# 16. Generated request ID
def test_generated_request_id(client):

    response = client.get("/health")

    assert response.headers.get("X-Request-ID")


# 17. Invalid request ID replaced
def test_invalid_request_id(client):

    response = client.get(
        "/health",
        headers={"X-Request-ID": "bad id"}
    )

    assert response.headers["X-Request-ID"] != "bad id"


# 18. Upstream 404 forwarding
@patch("app.requests.request")
def test_upstream_404(mock_request, client, headers):

    mock_request.return_value = mock_response(404)

    response = client.get(
        "/api/products/missing",
        headers=headers
    )

    assert response.status_code == 404


# 19. Upstream timeout
@patch("app.requests.request")
def test_timeout(mock_request, client, headers):

    mock_request.side_effect = requests_timeout()

    response = client.get(
        "/api/products/products",
        headers=headers
    )

    assert response.status_code == 504


# 20. Upstream unavailable
@patch("app.requests.request")
def test_unavailable(mock_request, client, headers):

    mock_request.side_effect = connection_error()

    response = client.get(
        "/api/products/products",
        headers=headers
    )

    assert response.status_code == 503


# 21. Timeout configuration
@patch("app.requests.request")
def test_timeout_value(mock_request, client, headers):

    mock_request.return_value = mock_response()

    client.get(
        "/api/products/products",
        headers=headers
    )

    assert mock_request.call_args.kwargs["timeout"] == 5


# 22. JWT forwarded
@patch("app.requests.request")
def test_jwt_forwarded(mock_request, client, headers):

    mock_request.return_value = mock_response()

    client.get(
        "/api/products/products",
        headers=headers
    )

    forwarded_headers = mock_request.call_args.kwargs["headers"]

    assert forwarded_headers["Authorization"].startswith("Bearer ")


# 23. Unsupported method
def test_method_not_allowed(client, headers):

    response = client.open(
        "/api/products/products",
        method="OPTIONS",
        headers=headers
    )

    assert response.status_code == 405


# 24. Malformed JWT
def test_malformed_jwt(client):

    response = client.get(
        "/api/products/products",
        headers={"Authorization": "Bearer abc.def.ghi"}
    )

    assert response.status_code == 401


# 25. Request ID generated on routed request
@patch("app.requests.request")
def test_request_id_generated_on_route(
    mock_request, client, headers
):

    mock_request.return_value = mock_response()

    response = client.get(
        "/api/products/products",
        headers=headers
    )

    assert response.headers.get("X-Request-ID")


def requests_timeout():

    import requests

    return requests.Timeout()


def connection_error():

    import requests

    return requests.ConnectionError()