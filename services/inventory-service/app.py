import os
import logging
from uuid import uuid4
from datetime import datetime, timezone
from functools import wraps

import jwt
from flask import Flask, jsonify, request

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("inventory-service")

JWT_SECRET = os.getenv("JWT_SECRET")

if not JWT_SECRET or len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters")

JWT_ALGORITHM = "HS256"

inventory = {}
reservations = {}


def current_time():
    return datetime.now(timezone.utc).isoformat()


def valid_integer(value, minimum=0):
    return type(value) is int and value >= minimum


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


@app.get("/health")
def health():

    return jsonify({
        "service": "inventory-service",
        "status": "healthy"
    }), 200


# Add product stock
@app.post("/inventory")
@token_required
def add_inventory():

    data = request.get_json(silent=True) or {}

    product_id = data.get("product_id")
    quantity = data.get("quantity")

    if not valid_integer(product_id, 1):
        return jsonify({"error": "Invalid product ID"}), 400

    if not valid_integer(quantity):
        return jsonify({"error": "Invalid quantity"}), 400

    if product_id in inventory:
        return jsonify({"error": "Product already exists"}), 409

    inventory[product_id] = {
        "product_id": product_id,
        "total_stock": quantity,
        "available_stock": quantity,
        "reserved_stock": 0,
        "sold_stock": 0,
        "updated_at": current_time()
    }

    logger.info("Inventory created for product %s", product_id)

    return jsonify(inventory[product_id]), 201


# Get all inventory
@app.get("/inventory")
@token_required
def get_inventory():

    return jsonify(list(inventory.values())), 200


# Get individual product stock
@app.get("/inventory/<int:product_id>")
@token_required
def get_product_inventory(product_id):

    product = inventory.get(product_id)

    if not product:
        return jsonify({"error": "Product not found"}), 404

    return jsonify(product), 200


# Add or remove available stock
@app.put("/inventory/<int:product_id>")
@token_required
def update_inventory(product_id):

    product = inventory.get(product_id)

    if not product:
        return jsonify({"error": "Product not found"}), 404

    data = request.get_json(silent=True) or {}

    quantity = data.get("quantity")

    if type(quantity) is not int or quantity == 0:
        return jsonify({
            "error": "Quantity must be a non-zero integer"
        }), 400

    if product["available_stock"] + quantity < 0:
        return jsonify({"error": "Insufficient stock"}), 409

    product["total_stock"] += quantity
    product["available_stock"] += quantity
    product["updated_at"] = current_time()

    logger.info(
        "Stock updated: product=%s quantity=%s",
        product_id,
        quantity
    )

    return jsonify(product), 200


# Reserve stock before payment
@app.post("/inventory/reserve")
@token_required
def reserve_inventory():

    data = request.get_json(silent=True) or {}

    product_id = data.get("product_id")
    quantity = data.get("quantity")
    order_id = data.get("order_id")

    if not valid_integer(product_id, 1):
        return jsonify({"error": "Invalid product ID"}), 400

    if not valid_integer(quantity, 1):
        return jsonify({"error": "Invalid quantity"}), 400

    if not isinstance(order_id, str) or not order_id.strip():
        return jsonify({"error": "Invalid order ID"}), 400

    product = inventory.get(product_id)

    if not product:
        return jsonify({"error": "Product not found"}), 404

    for existing in reservations.values():

        if (
            existing["order_id"] == order_id
            and existing["product_id"] == product_id
            and existing["status"] in ("RESERVED", "CONFIRMED")
        ):
            return jsonify({
                "error": "Reservation already exists"
            }), 409

    if product["available_stock"] < quantity:

        return jsonify({
            "error": "Insufficient stock",
            "available_stock": product["available_stock"]
        }), 409

    reservation_id = str(uuid4())

    product["available_stock"] -= quantity
    product["reserved_stock"] += quantity
    product["updated_at"] = current_time()

    reservation = {
        "reservation_id": reservation_id,
        "order_id": order_id,
        "product_id": product_id,
        "quantity": quantity,
        "status": "RESERVED",
        "created_at": current_time()
    }

    reservations[reservation_id] = reservation

    logger.info(
        "Stock reserved: order=%s product=%s quantity=%s",
        order_id,
        product_id,
        quantity
    )

    return jsonify(reservation), 201


# Confirm stock after successful payment
@app.post("/inventory/confirm")
@token_required
def confirm_inventory():

    data = request.get_json(silent=True) or {}

    reservation_id = data.get("reservation_id")

    if not isinstance(reservation_id, str):
        return jsonify({"error": "Invalid reservation ID"}), 400

    reservation = reservations.get(reservation_id)

    if not reservation:
        return jsonify({"error": "Reservation not found"}), 404

    if reservation["status"] != "RESERVED":
        return jsonify({
            "error": "Reservation is not active"
        }), 409

    product = inventory[reservation["product_id"]]

    quantity = reservation["quantity"]

    product["reserved_stock"] -= quantity
    product["sold_stock"] += quantity
    product["updated_at"] = current_time()

    reservation["status"] = "CONFIRMED"
    reservation["confirmed_at"] = current_time()

    logger.info("Reservation confirmed: %s", reservation_id)

    return jsonify(reservation), 200


# Release stock after payment failure
@app.post("/inventory/release")
@token_required
def release_inventory():

    data = request.get_json(silent=True) or {}

    reservation_id = data.get("reservation_id")

    if not isinstance(reservation_id, str):
        return jsonify({"error": "Invalid reservation ID"}), 400

    reservation = reservations.get(reservation_id)

    if not reservation:
        return jsonify({"error": "Reservation not found"}), 404

    if reservation["status"] != "RESERVED":
        return jsonify({
            "error": "Reservation is not active"
        }), 409

    product = inventory[reservation["product_id"]]

    quantity = reservation["quantity"]

    product["reserved_stock"] -= quantity
    product["available_stock"] += quantity
    product["updated_at"] = current_time()

    reservation["status"] = "RELEASED"
    reservation["released_at"] = current_time()

    logger.info("Reservation released: %s", reservation_id)

    return jsonify(reservation), 200


# Reservation history
@app.get("/inventory/reservations")
@token_required
def get_reservations():

    return jsonify(list(reservations.values())), 200


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5007,
        debug=False
    )