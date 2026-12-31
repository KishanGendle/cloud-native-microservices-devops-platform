
import os
import logging
from functools import wraps
from datetime import datetime, timezone
from uuid import uuid4

import jwt
import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

JWT_SECRET = os.getenv("JWT_SECRET")
ORDER_SERVICE_URL = os.getenv(
    "ORDER_SERVICE_URL",
    "http://localhost:5005"
).rstrip("/")

if not JWT_SECRET or len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters long")

JWT_ALGORITHM = "HS256"
PAYMENT_METHODS = {"UPI", "CARD", "NETBANKING", "WALLET"}

# Temporary in-memory payment storage
payments = {}


def current_time():
    return datetime.now(timezone.utc).isoformat()


def token_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")

        if not auth_header.startswith("Bearer "):
            return jsonify({
                "error": "Authorization token required"
            }), 401

        token = auth_header.split(" ", 1)[1]

        try:
            payload = jwt.decode(
                token,
                JWT_SECRET,
                algorithms=[JWT_ALGORITHM]
            )
            request.user_id = int(payload["sub"])

        except (
            jwt.InvalidTokenError,
            KeyError,
            ValueError,
            TypeError
        ):
            return jsonify({
                "error": "Invalid or expired token"
            }), 401

        return func(*args, **kwargs)

    return wrapper


def get_owned_payment(payment_id):
    payment = payments.get(payment_id)

    if (
        not payment
        or payment["user_id"] != request.user_id
    ):
        return None

    return payment


def notify_order_service(order_id, payment_status, token):
    """
    Notify Order Service about the payment result.
    Forward the customer's JWT so Order Service can
    verify ownership of the order.
    """
    url = (
        f"{ORDER_SERVICE_URL}/orders/"
        f"{order_id}/payment-result"
    )

    try:
        response = requests.post(
            url,
            json={"status": payment_status},
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            },
            timeout=5
        )

        try:
            response_data = response.json()
        except ValueError:
            response_data = {}

        if response.ok:
            return {
                "status": "SYNCED",
                "response": response_data
            }

        logger.error(
            "Order sync failed: order=%s status=%s response=%s",
            order_id,
            response.status_code,
            response.text[:500]
        )

        return {
            "status": "PENDING",
            "error": response_data.get(
                "error",
                "Order Service rejected payment update"
            )
        }

    except requests.RequestException as error:
        logger.exception(
            "Order Service communication failed for order=%s",
            order_id
        )

        return {
            "status": "PENDING",
            "error": str(error)
        }


# Health check
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "service": "payment-service",
        "status": "healthy"
    }), 200


# Create and simulate payment
@app.route("/payments", methods=["POST"])
@token_required
def create_payment():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON"}), 400

    order_id = data.get("order_id")
    amount = data.get("amount")
    method = data.get("method")
    simulate = data.get("simulate", "success")

    if not isinstance(order_id, str) or not order_id.strip():
        return jsonify({"error": "Order ID is required"}), 400

    if (
        type(amount) not in (int, float)
        or not 0 < amount <= 10000000
    ):
        return jsonify({"error": "Invalid payment amount"}), 400

    if (
        not isinstance(method, str)
        or method.upper() not in PAYMENT_METHODS
    ):
        return jsonify({"error": "Invalid payment method"}), 400

    if simulate not in ("success", "failure"):
        return jsonify({
            "error": "simulate must be success or failure"
        }), 400

    order_id = order_id.strip()

    # Prevent duplicate successful payment
    for existing in payments.values():
        if (
            existing["order_id"] == order_id
            and existing["user_id"] == request.user_id
            and existing["status"] == "SUCCESS"
        ):
            return jsonify({
                "error": "Order already paid",
                "payment_id": existing["payment_id"]
            }), 409

    payment_id = str(uuid4())
    transaction_id = "TXN-" + uuid4().hex[:16].upper()

    status = "SUCCESS" if simulate == "success" else "FAILED"

    payment = {
        "payment_id": payment_id,
        "transaction_id": transaction_id,
        "order_id": order_id,
        "user_id": request.user_id,
        "amount": round(amount, 2),
        "currency": "INR",
        "method": method.upper(),
        "status": status,
        "created_at": current_time()
    }

    if status == "FAILED":
        payment["failure_reason"] = "Simulated payment failure"

    # Store payment before notifying Order Service
    payments[payment_id] = payment

    logger.info(
        "Payment %s status=%s order=%s user=%s",
        payment_id,
        status,
        order_id,
        request.user_id
    )

    # Notify Order Service about success/failure
    token = request.headers.get("Authorization").split(" ", 1)[1]

    order_sync = notify_order_service(
        order_id,
        status,
        token
    )

    payment["order_sync_status"] = order_sync["status"]

    if order_sync["status"] != "SYNCED":
        payment["order_sync_error"] = order_sync.get("error")

    return jsonify({
        "message": (
            "Payment successful"
            if status == "SUCCESS"
            else "Payment failed"
        ),
        "payment": payment,
        "order_sync": order_sync
    }), 201


# Get all payments for current user
@app.route("/payments", methods=["GET"])
@token_required
def get_payments():
    user_payments = [
        payment
        for payment in payments.values()
        if payment["user_id"] == request.user_id
    ]

    return jsonify({
        "total_payments": len(user_payments),
        "payments": user_payments
    }), 200


# Get individual payment
@app.route("/payments/<payment_id>", methods=["GET"])
@token_required
def get_payment(payment_id):
    payment = get_owned_payment(payment_id)

    if not payment:
        return jsonify({"error": "Payment not found"}), 404

    return jsonify({"payment": payment}), 200


# Refund successful payment
@app.route("/payments/<payment_id>/refund", methods=["POST"])
@token_required
def refund_payment(payment_id):
    payment = get_owned_payment(payment_id)

    if not payment:
        return jsonify({"error": "Payment not found"}), 404

    if payment["status"] != "SUCCESS":
        return jsonify({
            "error": (
                f"Cannot refund payment with "
                f"status {payment['status']}"
            )
        }), 400

    refund_id = "REF-" + uuid4().hex[:16].upper()

    payment["status"] = "REFUNDED"
    payment["refund_id"] = refund_id
    payment["refunded_at"] = current_time()

    logger.info(
        "Payment refunded: payment=%s refund=%s",
        payment_id,
        refund_id
    )

    return jsonify({
        "message": "Refund successful",
        "payment": payment
    }), 200


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5006,
        debug=False
    )
