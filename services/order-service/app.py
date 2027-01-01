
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
logger = logging.getLogger("order-service")

JWT_SECRET = os.getenv("JWT_SECRET")
INVENTORY_SERVICE_URL = os.getenv(
    "INVENTORY_SERVICE_URL",
    "http://localhost:5007"
).rstrip("/")

if not JWT_SECRET or len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters")

JWT_ALGORITHM = "HS256"
INVENTORY_TIMEOUT = 5

orders = {}

TRANSITIONS = {
    "PENDING": ["CONFIRMED", "CANCELLED"],
    "CONFIRMED": ["PROCESSING", "CANCELLED"],
    "PROCESSING": ["SHIPPED"],
    "SHIPPED": ["DELIVERED"],
    "DELIVERED": [],
    "CANCELLED": []
}


def current_time():
    return datetime.now(timezone.utc).isoformat()


def token_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")

        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Authorization token required"}), 401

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
            return jsonify({"error": "Invalid or expired token"}), 401

        return func(*args, **kwargs)

    return wrapper


def get_owned_order(order_id):
    order = orders.get(order_id)

    if not order or order["user_id"] != request.user_id:
        return None

    return order


def inventory_request(action, payload, token):
    """Call Inventory Service using the customer's JWT."""
    url = f"{INVENTORY_SERVICE_URL}/inventory/{action}"

    try:
        response = requests.post(
            url,
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
            timeout=INVENTORY_TIMEOUT
        )

        try:
            response_data = response.json()
        except ValueError:
            response_data = {"error": "Invalid Inventory Service response"}

        return response.status_code, response_data

    except requests.RequestException:
        logger.exception("Inventory Service request failed: %s", action)
        return 503, {"error": "Inventory Service unavailable"}


def release_reservations(reservation_ids, token):
    """Attempt to release every reservation; report failures."""
    failed_ids = []

    for reservation_id in reversed(reservation_ids):
        status, data = inventory_request(
            "release",
            {"reservation_id": reservation_id},
            token
        )

        if status != 200:
            failed_ids.append(reservation_id)
            logger.error(
                "Failed to release reservation %s: %s",
                reservation_id,
                data
            )

    return failed_ids


def confirm_reservations(reservation_ids, token):
    failed_ids = []

    for reservation_id in reservation_ids:
        status, data = inventory_request(
            "confirm",
            {"reservation_id": reservation_id},
            token
        )

        if status != 200:
            failed_ids.append(reservation_id)
            logger.error(
                "Failed to confirm reservation %s: %s",
                reservation_id,
                data
            )

    return failed_ids


@app.get("/health")
def health():
    return jsonify({
        "service": "order-service",
        "status": "healthy"
    }), 200


@app.post("/orders")
@token_required
def create_order():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON"}), 400

    items = data.get("items")

    if not isinstance(items, list) or not items:
        return jsonify({"error": "Order items are required"}), 400

    validated_items = []
    total_amount = 0

    for item in items:
        if not isinstance(item, dict):
            return jsonify({"error": "Invalid order item"}), 400

        product_id = item.get("product_id")
        name = item.get("name")
        price = item.get("price")
        quantity = item.get("quantity")

        if type(product_id) is not int or product_id <= 0:
            return jsonify({"error": "Invalid product_id"}), 400

        if not isinstance(name, str) or not name.strip():
            return jsonify({"error": "Product name is required"}), 400

        if (
            type(price) not in (int, float)
            or not 0 < price <= 10000000
        ):
            return jsonify({"error": "Invalid price"}), 400

        if type(quantity) is not int or not 1 <= quantity <= 100:
            return jsonify({"error": "Invalid quantity"}), 400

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
    token = request.headers["Authorization"].split(" ", 1)[1]
    reservation_ids = []

    # Reserve stock for every item before creating the order.
    for item in validated_items:
        status, result = inventory_request(
            "reserve",
            {
                "product_id": item["product_id"],
                "quantity": item["quantity"],
                "order_id": order_id
            },
            token
        )

        if status != 201:
            failed_ids = release_reservations(
                reservation_ids,
                token
            )

            if failed_ids:
                logger.critical(
                    "Reservation rollback incomplete for order %s: %s",
                    order_id,
                    failed_ids
                )

                return jsonify({
                    "error": "Inventory reservation failed and rollback was incomplete",
                    "reservation_ids_requiring_reconciliation": failed_ids
                }), 502

            return jsonify({
                "error": "Unable to reserve inventory",
                "inventory_error": result
            }), status if status in (400, 404, 409, 503) else 502

        reservation_ids.append(result["reservation_id"])

    order = {
        "order_id": order_id,
        "user_id": request.user_id,
        "items": validated_items,
        "total_amount": round(total_amount, 2),
        "reservation_ids": reservation_ids,
        "payment_status": "PENDING",
        "status": "PENDING",
        "created_at": current_time()
    }

    orders[order_id] = order

    logger.info(
        "Order created with reserved inventory: order_id=%s",
        order_id
    )

    return jsonify({
        "message": "Order created and inventory reserved successfully",
        "order": order
    }), 201


@app.get("/orders")
@token_required
def get_orders():
    user_orders = [
        order for order in orders.values()
        if order["user_id"] == request.user_id
    ]

    return jsonify({
        "total_orders": len(user_orders),
        "orders": user_orders
    }), 200


@app.get("/orders/<order_id>")
@token_required
def get_order(order_id):
    order = get_owned_order(order_id)

    if not order:
        return jsonify({"error": "Order not found"}), 404

    return jsonify({"order": order}), 200


@app.post("/orders/<order_id>/payment-result")
@token_required
def payment_result(order_id):
    """Internal workflow endpoint called by Payment Service."""
    order = get_owned_order(order_id)

    if not order:
        return jsonify({"error": "Order not found"}), 404

    data = request.get_json(silent=True) or {}
    payment_status = data.get("status")

    if payment_status not in ("SUCCESS", "FAILED"):
        return jsonify({"error": "Status must be SUCCESS or FAILED"}), 400

    if order["payment_status"] != "PENDING":
        if order["payment_status"] == payment_status:
            return jsonify({
                "message": "Payment result already processed",
                "order": order
            }), 200

        return jsonify({"error": "Payment result already finalized"}), 409

    token = request.headers["Authorization"].split(" ", 1)[1]
    reservation_ids = order["reservation_ids"]

    if payment_status == "SUCCESS":
        failed_ids = confirm_reservations(reservation_ids, token)

        if failed_ids:
            order["inventory_status"] = "CONFIRMATION_FAILED"
            logger.critical(
                "Payment succeeded but inventory confirmation failed: %s",
                order_id
            )

            return jsonify({
                "error": "Payment succeeded but inventory confirmation requires reconciliation",
                "failed_reservation_ids": failed_ids
            }), 502

        order["payment_status"] = "SUCCESS"
        order["status"] = "CONFIRMED"

    else:
        failed_ids = release_reservations(reservation_ids, token)

        if failed_ids:
            order["inventory_status"] = "RELEASE_FAILED"

            return jsonify({
                "error": "Payment failed but inventory release requires reconciliation",
                "failed_reservation_ids": failed_ids
            }), 502

        order["payment_status"] = "FAILED"
        order["status"] = "CANCELLED"

    order["updated_at"] = current_time()

    return jsonify({
        "message": "Payment result processed",
        "order": order
    }), 200


@app.route("/orders/<order_id>/status", methods=["PATCH"])
@token_required
def update_order_status(order_id):
    order = get_owned_order(order_id)

    if not order:
        return jsonify({"error": "Order not found"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON"}), 400

    new_status = data.get("status")

    if not isinstance(new_status, str):
        return jsonify({"error": "Status is required"}), 400

    new_status = new_status.upper()
    current_status = order["status"]

    if new_status not in TRANSITIONS:
        return jsonify({"error": "Invalid order status"}), 400

    if new_status not in TRANSITIONS[current_status]:
        return jsonify({
            "error": f"Cannot change status from {current_status} to {new_status}"
        }), 400

    # Do not allow cancelling an order with an active reservation
    # through this generic status endpoint.
    if new_status == "CANCELLED":
        return jsonify({
            "error": "Use the order cancellation endpoint"
        }), 400

    order["status"] = new_status
    order["updated_at"] = current_time()

    return jsonify({
        "message": "Order status updated",
        "order": order
    }), 200


@app.delete("/orders/<order_id>")
@token_required
def cancel_order(order_id):
    order = get_owned_order(order_id)

    if not order:
        return jsonify({"error": "Order not found"}), 404

    if "CANCELLED" not in TRANSITIONS[order["status"]]:
        return jsonify({
            "error": f"Cannot cancel order in {order['status']} status"
        }), 400

    if order["payment_status"] == "SUCCESS":
        return jsonify({
            "error": "A paid order cannot be cancelled through this endpoint"
        }), 409

    if order["payment_status"] == "PENDING":
        token = request.headers["Authorization"].split(" ", 1)[1]

        failed_ids = release_reservations(
            order.get("reservation_ids", []),
            token
        )

        if failed_ids:
            return jsonify({
                "error": "Unable to release all inventory reservations",
                "failed_reservation_ids": failed_ids
            }), 502

    order["status"] = "CANCELLED"
    order["payment_status"] = (
        "FAILED" if order["payment_status"] == "PENDING"
        else order["payment_status"]
    )
    order["updated_at"] = current_time()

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