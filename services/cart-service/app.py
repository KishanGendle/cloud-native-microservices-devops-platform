import os
import logging
from functools import wraps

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

# Temporary cart storage
# Format: {user_id: {product_id: product_details}}
carts = {}


# JWT authentication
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

        except (jwt.InvalidTokenError, KeyError, ValueError):
            return jsonify({
                "error": "Invalid or expired token"
            }), 401

        return func(*args, **kwargs)

    return wrapper


# Calculate cart total
def calculate_total(cart):
    return round(
        sum(
            item["price"] * item["quantity"]
            for item in cart.values()
        ),
        2
    )


# Format cart response
def cart_response(user_id):
    cart = carts.get(user_id, {})

    return {
        "user_id": user_id,
        "items": list(cart.values()),
        "total_items": sum(
            item["quantity"] for item in cart.values()
        ),
        "total_price": calculate_total(cart)
    }


# Health check
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "service": "cart-service",
        "status": "healthy"
    }), 200


# Add product to cart
@app.route("/cart/items", methods=["POST"])
@token_required
def add_item():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON"}), 400

    product_id = data.get("product_id")
    name = data.get("name")
    price = data.get("price")
    quantity = data.get("quantity", 1)

    # Validate product ID
    if type(product_id) is not int or product_id <= 0:
        return jsonify({
            "error": "Invalid product_id"
        }), 400

    # Validate name
    if not isinstance(name, str) or not name.strip():
        return jsonify({
            "error": "Product name is required"
        }), 400

    # Validate price
    if (
        type(price) not in (int, float)
        or not 0 < price <= 10000000
    ):
        return jsonify({
            "error": "Invalid price"
        }), 400

    # Validate quantity
    if type(quantity) is not int or not 1 <= quantity <= 100:
        return jsonify({
            "error": "Quantity must be between 1 and 100"
        }), 400

    user_id = request.user_id
    cart = carts.setdefault(user_id, {})

    if product_id in cart:
        new_quantity = (
            cart[product_id]["quantity"] + quantity
        )

        if new_quantity > 100:
            return jsonify({
                "error": "Maximum quantity is 100"
            }), 400

        cart[product_id]["quantity"] = new_quantity

    else:
        cart[product_id] = {
            "product_id": product_id,
            "name": name.strip(),
            "price": price,
            "quantity": quantity
        }

    logger.info(
        "Product %s added to cart of user %s",
        product_id,
        user_id
    )

    return jsonify({
        "message": "Product added to cart",
        "cart": cart_response(user_id)
    }), 201


# Get cart
@app.route("/cart", methods=["GET"])
@token_required
def get_cart():
    return jsonify({
        "cart": cart_response(request.user_id)
    }), 200


# Update product quantity
@app.route("/cart/items/<int:product_id>", methods=["PUT"])
@token_required
def update_item(product_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON"}), 400

    quantity = data.get("quantity")

    if type(quantity) is not int or not 1 <= quantity <= 100:
        return jsonify({
            "error": "Quantity must be between 1 and 100"
        }), 400

    cart = carts.get(request.user_id, {})

    if product_id not in cart:
        return jsonify({
            "error": "Product not found in cart"
        }), 404

    cart[product_id]["quantity"] = quantity

    logger.info(
        "Product %s quantity updated to %s",
        product_id,
        quantity
    )

    return jsonify({
        "message": "Quantity updated successfully",
        "cart": cart_response(request.user_id)
    }), 200


# Remove product from cart
@app.route("/cart/items/<int:product_id>", methods=["DELETE"])
@token_required
def remove_item(product_id):
    cart = carts.get(request.user_id, {})

    if product_id not in cart:
        return jsonify({
            "error": "Product not found in cart"
        }), 404

    del cart[product_id]

    logger.info(
        "Product %s removed from cart",
        product_id
    )

    return jsonify({
        "message": "Product removed successfully",
        "cart": cart_response(request.user_id)
    }), 200


# Clear complete cart
@app.route("/cart", methods=["DELETE"])
@token_required
def clear_cart():
    carts.pop(request.user_id, None)

    logger.info(
        "Cart cleared for user %s",
        request.user_id
    )

    return jsonify({
        "message": "Cart cleared successfully",
        "cart": cart_response(request.user_id)
    }), 200


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5004,
        debug=False
    )