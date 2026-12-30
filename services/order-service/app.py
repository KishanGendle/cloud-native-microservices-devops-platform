
import os
import logging
from functools import wraps
from datetime import datetime, timezone
from uuid import uuid4

import jwt
from flask import Flask, jsonify, request

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

JWT_SECRET = os.getenv("JWT_SECRET")

if not JWT_SECRET or len(JWT_SECRET) < 32:
    raise RuntimeError(
        "JWT_SECRET must be at least 32 characters long"
    )

JWT_ALGORITHM = "HS256"

# Temporary in-memory order storage
orders = {}

# Allowed order status transitions
TRANSITIONS = {
    "PENDING": ["CONFIRMED", "CANCELLED"],
    "CONFIRMED": ["PROCESSING", "CANCELLED"],
    "PROCESSING": ["SHIPPED"],
    "SHIPPED": ["DELIVERED"],
    "DELIVERED": [],
    "CANCELLED": []
}


def token_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get(
            "Authorization", ""
        )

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


def get_owned_order(order_id):
    order = orders.get(order_id)

    if not order or order["user_id"] != request.user_id:
        return None

    return order


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "service": "order-service",
        "status": "healthy"
    }), 200


@app.route("/orders", methods=["POST"])
@token_required
def create_order():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON"}), 400

    items = data.get("items")

    if not isinstance(items, list) or not items:
        return jsonify({
            "error": "Order items are required"
        }), 400

    validated_items = []
    total_amount = 0

    for item in items:

        if not isinstance(item, dict):
            return jsonify({
                "error": "Invalid order item"
            }), 400

        product_id = item.get("product_id")
        name = item.get("name")
        price = item.get("price")
        quantity = item.get("quantity")

        if type(product_id) is not int or product_id <= 0:
            return jsonify({
                "error": "Invalid product_id"
            }), 400

        if not isinstance(name, str) or not name.strip():
            return jsonify({
                "error": "Product name is required"
            }), 400

        if (
            type(price) not in (int, float)
            or not 0 < price <= 10000000
        ):
            return jsonify({
                "error": "Invalid price"
            }), 400

        if (
            type(quantity) is not int
            or not 1 <= quantity <= 100
        ):
            return jsonify({
                "error": "Invalid quantity"
            }), 400

        subtotal = round(price * quantity, 2)

        validated_items.append({
            "product_id": product_id,
            "name": name.strip(),
            "price": price,
            "quantity": quantity,
            "subtotal": subtotal
        })

        total_amount += subtotal

    order_id = str(uuid4())

    order = {
        "order_id": order_id,
        "user_id": request.user_id,
        "items": validated_items,
        "total_amount": round(total_amount, 2),
        "status": "PENDING",
        "created_at": datetime.now(
            timezone.utc
        ).isoformat()
    }

    orders[order_id] = order

    logger.info(
        "Order created: order_id=%s user_id=%s",
        order_id,
        request.user_id
    )

    return jsonify({
        "message": "Order created successfully",
        "order": order
    }), 201


@app.route("/orders", methods=["GET"])
@token_required
def get_orders():
    user_orders = [
        order
        for order in orders.values()
        if order["user_id"] == request.user_id
    ]

    return jsonify({
        "total_orders": len(user_orders),
        "orders": user_orders
    }), 200


@app.route("/orders/<order_id>", methods=["GET"])
@token_required
def get_order(order_id):
    order = get_owned_order(order_id)

    if not order:
        return jsonify({
            "error": "Order not found"
        }), 404

    return jsonify({"order": order}), 200


@app.route(
    "/orders/<order_id>/status",
    methods=["PATCH"]
)
@token_required
def update_order_status(order_id):
    order = get_owned_order(order_id)

    if not order:
        return jsonify({
            "error": "Order not found"
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON"}), 400

    new_status = data.get("status")

    if not isinstance(new_status, str):
        return jsonify({
            "error": "Status is required"
        }), 400

    new_status = new_status.upper()

    if new_status not in TRANSITIONS:
        return jsonify({
            "error": "Invalid order status"
        }), 400

    current_status = order["status"]

    if new_status not in TRANSITIONS[current_status]:
        return jsonify({
            "error": (
                f"Cannot change status from "
                f"{current_status} to {new_status}"
            )
        }), 400

    order["status"] = new_status
    order["updated_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    logger.info(
        "Order %s status changed from %s to %s",
        order_id,
        current_status,
        new_status
    )

    return jsonify({
        "message": "Order status updated",
        "order": order
    }), 200


@app.route("/orders/<order_id>", methods=["DELETE"])
@token_required
def cancel_order(order_id):
    order = get_owned_order(order_id)

    if not order:
        return jsonify({
            "error": "Order not found"
        }), 404

    if "CANCELLED" not in TRANSITIONS[order["status"]]:
        return jsonify({
            "error": (
                f"Cannot cancel order in "
                f"{order['status']} status"
            )
        }), 400

    order["status"] = "CANCELLED"
    order["updated_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    logger.info("Order cancelled: %s", order_id)

    return jsonify({
        "message": "Order cancelled successfully",
        "order": order
    }), 200


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5005,
        debug=False
    )
