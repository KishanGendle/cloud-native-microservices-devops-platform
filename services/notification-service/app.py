import os
import re
import logging
from uuid import uuid4
from datetime import datetime, timezone
from functools import wraps

import jwt
from flask import Flask, jsonify, request

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("notification-service")

JWT_SECRET = os.getenv("JWT_SECRET")

if not JWT_SECRET or len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters")

JWT_ALGORITHM = "HS256"

CHANNELS = {"EMAIL", "SMS"}

EVENTS = {
    "WELCOME",
    "ORDER_CONFIRMED",
    "ORDER_SHIPPED",
    "ORDER_CANCELLED",
    "PAYMENT_SUCCESS",
    "PAYMENT_FAILED"
}

notifications = {}


def current_time():
    return datetime.now(timezone.utc).isoformat()


def token_required(func):

    @wraps(func)
    def decorated(*args, **kwargs):

        auth_header = request.headers.get("Authorization", "")

        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Token is required"}), 401

        token = auth_header.split(" ", 1)[1]

        try:
            payload = jwt.decode(
                token,
                JWT_SECRET,
                algorithms=[JWT_ALGORITHM]
            )

            request.user_id = int(payload["sub"])

        except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):
            return jsonify({"error": "Invalid token"}), 401

        return func(*args, **kwargs)

    return decorated


def valid_recipient(channel, recipient):

    if not isinstance(recipient, str):
        return False

    if channel == "EMAIL":
        return bool(
            re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", recipient)
        )

    if channel == "SMS":
        return bool(
            re.fullmatch(r"\+[1-9][0-9]{7,14}", recipient)
        )

    return False


def create_message(event, order_id=None):

    messages = {
        "WELCOME": "Welcome to CloudMart!",
        "ORDER_CONFIRMED": f"Your order {order_id} is confirmed.",
        "ORDER_SHIPPED": f"Your order {order_id} has been shipped.",
        "ORDER_CANCELLED": f"Your order {order_id} has been cancelled.",
        "PAYMENT_SUCCESS": f"Payment for order {order_id} was successful.",
        "PAYMENT_FAILED": f"Payment for order {order_id} failed."
    }

    return messages[event]


def get_owned_notification(notification_id):

    notification = notifications.get(notification_id)

    if (
        notification
        and notification["user_id"] == request.user_id
    ):
        return notification

    return None


@app.get("/health")
def health():

    return jsonify({
        "service": "notification-service",
        "status": "healthy"
    }), 200


@app.post("/notifications")
@token_required
def send_notification():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 400

    channel = data.get("channel")
    event = data.get("event")
    recipient = data.get("recipient")
    order_id = data.get("order_id")
    simulate = data.get("simulate", "success")

    if not isinstance(channel, str) or channel not in CHANNELS:
        return jsonify({"error": "Invalid channel"}), 400

    if not isinstance(event, str) or event not in EVENTS:
        return jsonify({"error": "Invalid event"}), 400

    if not valid_recipient(channel, recipient):
        return jsonify({"error": "Invalid recipient"}), 400

    if event != "WELCOME":

        if not isinstance(order_id, str) or not order_id.strip():
            return jsonify({"error": "Order ID is required"}), 400

        order_id = order_id.strip()

    else:
        order_id = None

    if not isinstance(simulate, str) or simulate not in (
        "success", "failure"
    ):
        return jsonify({"error": "Invalid simulation"}), 400

    notification_id = str(uuid4())

    message = create_message(event, order_id)

    status = "SENT" if simulate == "success" else "FAILED"

    notification = {
        "notification_id": notification_id,
        "user_id": request.user_id,
        "channel": channel,
        "event": event,
        "recipient": recipient,
        "order_id": order_id,
        "message": message,
        "status": status,
        "attempts": 1,
        "created_at": current_time()
    }

    if status == "SENT":
        notification["sent_at"] = current_time()

    else:
        notification["failure_reason"] = (
            "Simulated delivery failure"
        )

    notifications[notification_id] = notification

    # Do not log customer contact details or tokens.
    logger.info(
        "Notification processed: id=%s event=%s status=%s",
        notification_id,
        event,
        status
    )

    return jsonify(notification), 201


@app.get("/notifications")
@token_required
def get_notifications():

    user_notifications = [
        notification
        for notification in notifications.values()
        if notification["user_id"] == request.user_id
    ]

    return jsonify(user_notifications), 200


@app.get("/notifications/<notification_id>")
@token_required
def get_notification(notification_id):

    notification = get_owned_notification(notification_id)

    if not notification:
        return jsonify({"error": "Notification not found"}), 404

    return jsonify(notification), 200


@app.post("/notifications/<notification_id>/retry")
@token_required
def retry_notification(notification_id):

    notification = get_owned_notification(notification_id)

    if not notification:
        return jsonify({"error": "Notification not found"}), 404

    if notification["status"] != "FAILED":
        return jsonify({
            "error": "Only failed notifications can be retried"
        }), 409

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 400

    simulate = data.get("simulate", "success")

    if not isinstance(simulate, str) or simulate not in (
        "success", "failure"
    ):
        return jsonify({"error": "Invalid simulation"}), 400

    notification["attempts"] += 1
    notification["last_attempt_at"] = current_time()

    if simulate == "success":

        notification["status"] = "SENT"
        notification["sent_at"] = current_time()
        notification.pop("failure_reason", None)

    else:

        notification["failure_reason"] = (
            "Simulated delivery failure"
        )

    logger.info(
        "Notification retried: id=%s status=%s attempts=%s",
        notification_id,
        notification["status"],
        notification["attempts"]
    )

    return jsonify(notification), 200


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5008,
        debug=False
    )