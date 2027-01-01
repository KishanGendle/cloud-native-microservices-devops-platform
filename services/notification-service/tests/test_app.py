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

from app import app, notifications


@pytest.fixture(autouse=True)
def clear_data():

    notifications.clear()

    yield

    notifications.clear()


@pytest.fixture
def client():

    app.config["TESTING"] = True

    return app.test_client()


@pytest.fixture
def headers():

    token = jwt.encode(
        {"sub": "101"},
        os.environ["JWT_SECRET"],
        algorithm="HS256"
    )

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def other_headers():

    token = jwt.encode(
        {"sub": "102"},
        os.environ["JWT_SECRET"],
        algorithm="HS256"
    )

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def email_data():

    return {
        "channel": "EMAIL",
        "event": "ORDER_CONFIRMED",
        "recipient": "customer@example.com",
        "order_id": "order-101"
    }


@pytest.fixture
def sent_notification(client, headers, email_data):

    response = client.post(
        "/notifications",
        json=email_data,
        headers=headers
    )

    return response.json


@pytest.fixture
def failed_notification(client, headers, email_data):

    email_data["simulate"] = "failure"

    response = client.post(
        "/notifications",
        json=email_data,
        headers=headers
    )

    return response.json


# 1. Health check
def test_health(client):

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


# 2. Send email
def test_send_email(client, headers, email_data):

    response = client.post(
        "/notifications",
        json=email_data,
        headers=headers
    )

    assert response.status_code == 201
    assert response.json["status"] == "SENT"


# 3. Send SMS
def test_send_sms(client, headers, email_data):

    email_data["channel"] = "SMS"
    email_data["recipient"] = "+919876543210"

    response = client.post(
        "/notifications",
        json=email_data,
        headers=headers
    )

    assert response.status_code == 201
    assert response.json["channel"] == "SMS"


# 4. Welcome notification
def test_welcome(client, headers, email_data):

    email_data["event"] = "WELCOME"
    email_data.pop("order_id")

    response = client.post(
        "/notifications",
        json=email_data,
        headers=headers
    )

    assert response.status_code == 201
    assert response.json["order_id"] is None


# 5. Order shipped
def test_order_shipped(client, headers, email_data):

    email_data["event"] = "ORDER_SHIPPED"

    response = client.post(
        "/notifications",
        json=email_data,
        headers=headers
    )

    assert "shipped" in response.json["message"]


# 6. Order cancelled
def test_order_cancelled(client, headers, email_data):

    email_data["event"] = "ORDER_CANCELLED"

    response = client.post(
        "/notifications",
        json=email_data,
        headers=headers
    )

    assert "cancelled" in response.json["message"]


# 7. Payment success
def test_payment_success(client, headers, email_data):

    email_data["event"] = "PAYMENT_SUCCESS"

    response = client.post(
        "/notifications",
        json=email_data,
        headers=headers
    )

    assert "successful" in response.json["message"]


# 8. Payment failure
def test_payment_failed(client, headers, email_data):

    email_data["event"] = "PAYMENT_FAILED"

    response = client.post(
        "/notifications",
        json=email_data,
        headers=headers
    )

    assert response.status_code == 201
    assert "failed" in response.json["message"]


# 9. Invalid channel
def test_invalid_channel(client, headers, email_data):

    email_data["channel"] = "PUSH"

    response = client.post(
        "/notifications",
        json=email_data,
        headers=headers
    )

    assert response.status_code == 400


# 10. Invalid event
def test_invalid_event(client, headers, email_data):

    email_data["event"] = "UNKNOWN"

    response = client.post(
        "/notifications",
        json=email_data,
        headers=headers
    )

    assert response.status_code == 400


# 11. Invalid email
def test_invalid_email(client, headers, email_data):

    email_data["recipient"] = "wrong-email"

    response = client.post(
        "/notifications",
        json=email_data,
        headers=headers
    )

    assert response.status_code == 400


# 12. Invalid phone
def test_invalid_phone(client, headers, email_data):

    email_data["channel"] = "SMS"
    email_data["recipient"] = "123"

    response = client.post(
        "/notifications",
        json=email_data,
        headers=headers
    )

    assert response.status_code == 400


# 13. Missing order ID
def test_missing_order_id(client, headers, email_data):

    email_data.pop("order_id")

    response = client.post(
        "/notifications",
        json=email_data,
        headers=headers
    )

    assert response.status_code == 400


# 14. Invalid simulation
def test_invalid_simulation(client, headers, email_data):

    email_data["simulate"] = "unknown"

    response = client.post(
        "/notifications",
        json=email_data,
        headers=headers
    )

    assert response.status_code == 400


# 15. Simulated delivery failure
def test_delivery_failure(failed_notification):

    assert failed_notification["status"] == "FAILED"
    assert failed_notification["attempts"] == 1


# 16. Empty history
def test_empty_history(client, headers):

    response = client.get(
        "/notifications",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json == []


# 17. Notification history
def test_notification_history(
    client, headers, sent_notification
):

    response = client.get(
        "/notifications",
        headers=headers
    )

    assert len(response.json) == 1


# 18. Individual notification
def test_get_notification(
    client, headers, sent_notification
):

    notification_id = sent_notification["notification_id"]

    response = client.get(
        f"/notifications/{notification_id}",
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["notification_id"] == notification_id


# 19. Missing notification
def test_missing_notification(client, headers):

    response = client.get(
        "/notifications/invalid-id",
        headers=headers
    )

    assert response.status_code == 404


# 20. User isolation
def test_user_isolation(
    client, other_headers, sent_notification
):

    notification_id = sent_notification["notification_id"]

    response = client.get(
        f"/notifications/{notification_id}",
        headers=other_headers
    )

    assert response.status_code == 404


# 21. Retry successful
def test_retry_success(
    client, headers, failed_notification
):

    notification_id = failed_notification["notification_id"]

    response = client.post(
        f"/notifications/{notification_id}/retry",
        json={"simulate": "success"},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["status"] == "SENT"
    assert response.json["attempts"] == 2


# 22. Retry failure
def test_retry_failure(
    client, headers, failed_notification
):

    notification_id = failed_notification["notification_id"]

    response = client.post(
        f"/notifications/{notification_id}/retry",
        json={"simulate": "failure"},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json["status"] == "FAILED"
    assert response.json["attempts"] == 2


# 23. Cannot retry sent notification
def test_retry_sent(
    client, headers, sent_notification
):

    notification_id = sent_notification["notification_id"]

    response = client.post(
        f"/notifications/{notification_id}/retry",
        json={},
        headers=headers
    )

    assert response.status_code == 409


# 24. Invalid retry simulation
def test_invalid_retry(
    client, headers, failed_notification
):

    notification_id = failed_notification["notification_id"]

    response = client.post(
        f"/notifications/{notification_id}/retry",
        json={"simulate": "invalid"},
        headers=headers
    )

    assert response.status_code == 400


# 25. Authentication required
def test_without_token(client):

    response = client.get("/notifications")

    assert response.status_code == 401