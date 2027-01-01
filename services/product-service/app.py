
import os
import logging
from flask import Flask, jsonify, request

# --------------------------------------------------
# Application Configuration
# --------------------------------------------------

app = Flask(__name__)

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s %(message)s"
)

logger = logging.getLogger(__name__)

# --------------------------------------------------
# Temporary Product Storage
# Later we will replace this with PostgreSQL.
# --------------------------------------------------

products = {
    1: {
        "id": 1,
        "name": "MacBook Air",
        "description": "Apple laptop",
        "price": 85000,
        "stock": 10
    },
    2: {
        "id": 2,
        "name": "Wireless Mouse",
        "description": "Bluetooth wireless mouse",
        "price": 1200,
        "stock": 50
    },
    3: {
        "id": 3,
        "name": "Mechanical Keyboard",
        "description": "RGB mechanical keyboard",
        "price": 3500,
        "stock": 20
    }
}

next_product_id = 4


# --------------------------------------------------
# Health Check
# --------------------------------------------------

@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy",
        "service": "product-service"
    }), 200


# --------------------------------------------------
# Get All Products
# --------------------------------------------------

@app.route("/products", methods=["GET"])
def get_products():

    logger.info("Fetching all products")

    return jsonify({
        "count": len(products),
        "products": list(products.values())
    }), 200


# --------------------------------------------------
# Get Product By ID
# --------------------------------------------------

@app.route("/products/<int:product_id>", methods=["GET"])
def get_product(product_id):

    product = products.get(product_id)

    if product is None:
        return jsonify({
            "error": "Product not found"
        }), 404

    return jsonify(product), 200


# --------------------------------------------------
# Create New Product
# --------------------------------------------------

@app.route("/products", methods=["POST"])
def create_product():

    global next_product_id

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be a JSON object"
        }), 400

    required_fields = ["name", "description", "price", "stock"]

    for field in required_fields:
        if field not in data:
            return jsonify({
                "error": f"Missing required field: {field}"
            }), 400

    if not isinstance(data["name"], str) or not data["name"].strip():
        return jsonify({"error": "Name must be a non-empty string"}), 400

    if not isinstance(data["description"], str):
        return jsonify({"error": "Description must be a string"}), 400

    if type(data["price"]) not in (int, float) or data["price"] <= 0:
        return jsonify({"error": "Price must be a positive number"}), 400

    if type(data["stock"]) is not int or data["stock"] < 0:
        return jsonify({"error": "Stock must be a non-negative integer"}), 400

    product = {
        "id": next_product_id,
        "name": data["name"].strip(),
        "description": data["description"].strip(),
        "price": data["price"],
        "stock": data["stock"]
    }

    products[next_product_id] = product
    next_product_id += 1

    logger.info("Product created: %s", product["id"])

    return jsonify({
        "message": "Product created successfully",
        "product": product
    }), 201


# --------------------------------------------------
# Update Product
# --------------------------------------------------

@app.route("/products/<int:product_id>", methods=["PUT"])
def update_product(product_id):

    product = products.get(product_id)

    if product is None:
        return jsonify({"error": "Product not found"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400

    allowed_fields = {"name", "description", "price", "stock"}

    if not data or set(data) - allowed_fields:
        return jsonify({"error": "Invalid or empty product fields"}), 400

    updated = product.copy()

    for field, value in data.items():
        if field == "name":
            if not isinstance(value, str) or not value.strip():
                return jsonify({"error": "Name must be a non-empty string"}), 400
            updated[field] = value.strip()

        elif field == "description":
            if not isinstance(value, str):
                return jsonify({"error": "Description must be a string"}), 400
            updated[field] = value.strip()

        elif field == "price":
            if type(value) not in (int, float) or value <= 0:
                return jsonify({"error": "Price must be a positive number"}), 400
            updated[field] = value

        elif field == "stock":
            if type(value) is not int or value < 0:
                return jsonify({"error": "Stock must be a non-negative integer"}), 400
            updated[field] = value

    products[product_id] = updated

    logger.info("Product updated: %s", product_id)

    return jsonify({
        "message": "Product updated successfully",
        "product": updated
    }), 200


# --------------------------------------------------
# Delete Product
# --------------------------------------------------

@app.route("/products/<int:product_id>", methods=["DELETE"])
def delete_product(product_id):

    if product_id not in products:
        return jsonify({"error": "Product not found"}), 404

    del products[product_id]

    logger.info("Product deleted: %s", product_id)

    return jsonify({
        "message": "Product deleted successfully"
    }), 200


# --------------------------------------------------
# Prometheus Metrics Placeholder
# Real metrics will be added in monitoring phase.
# --------------------------------------------------

@app.route("/metrics", methods=["GET"])
def metrics():

    return (
        "# Product service metrics\n"
        "# TYPE product_service_products_total gauge\n"
        f"product_service_products_total {len(products)}\n",
        200,
        {"Content-Type": "text/plain; version=0.0.4; charset=utf-8"}
    )


# --------------------------------------------------
# Application Entry Point
# --------------------------------------------------

if __name__ == "__main__":

    port = int(os.getenv("PORT", "5003"))

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )