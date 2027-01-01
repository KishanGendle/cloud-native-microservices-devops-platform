import os
import uuid
import logging

import requests
import jwt

from flask import Flask, request, jsonify, Response, g

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api-gateway")

JWT_SECRET = os.getenv("JWT_SECRET")

if not JWT_SECRET or len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters")

JWT_ALGORITHM = "HS256"

REQUEST_TIMEOUT = 5

# Service URLs can be overridden using environment variables.
SERVICES = {
    "auth": os.getenv("AUTH_SERVICE_URL", "http://localhost:5001"),
    "users": os.getenv("USER_SERVICE_URL", "http://localhost:5002"),
    "products": os.getenv("PRODUCT_SERVICE_URL", "http://localhost:5003"),
    "cart": os.getenv("CART_SERVICE_URL", "http://localhost:5004"),
    "orders": os.getenv("ORDER_SERVICE_URL", "http://localhost:5005"),
    "payments": os.getenv("PAYMENT_SERVICE_URL", "http://localhost:5006"),
    "inventory": os.getenv("INVENTORY_SERVICE_URL", "http://localhost:5007"),
    "notifications": os.getenv(
        "NOTIFICATION_SERVICE_URL",
        "http://localhost:5008"
    )
}

# Routes that do not require JWT authentication.
PUBLIC_ROUTES = {
    # Auth public routes
    ("GET", "/api/auth/health"),
    ("POST", "/api/auth/auth/register"),
    ("POST", "/api/auth/auth/login"),

    # Service health routes
    ("GET", "/api/users/health"),
    ("GET", "/api/products/health"),
    ("GET", "/api/cart/health"),
    ("GET", "/api/orders/health"),
    ("GET", "/api/payments/health"),
    ("GET", "/api/inventory/health"),
    ("GET", "/api/notifications/health")
}


@app.before_request
def add_request_context():

    incoming_id = request.headers.get("X-Request-ID", "")

    if (
        incoming_id
        and len(incoming_id) <= 128
        and incoming_id.isascii()
        and all(char.isalnum() or char in "-_." for char in incoming_id)
    ):
        g.request_id = incoming_id
    else:
        g.request_id = str(uuid.uuid4())


@app.after_request
def add_response_headers(response):

    response.headers["X-Request-ID"] = g.get(
        "request_id",
        str(uuid.uuid4())
    )

    return response


def authenticate_request():

    auth_header = request.headers.get("Authorization", "")

    if not auth_header.startswith("Bearer "):
        return False

    token = auth_header.split(" ", 1)[1]

    try:
        jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM]
        )

        return True

    except jwt.InvalidTokenError:
        return False


def forward_request(service_name, service_path):

    base_url = SERVICES[service_name]

    target_url = f"{base_url.rstrip('/')}/{service_path.lstrip('/')}"

    headers = {
        key: value
        for key, value in request.headers.items()
        if key.lower() not in {
            "host",
            "content-length",
            "connection",
            "transfer-encoding"
        }
    }

    headers["X-Request-ID"] = g.request_id

    try:

        upstream = requests.request(
            method=request.method,
            url=target_url,
            params=request.args,
            data=request.get_data(),
            headers=headers,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False
        )

        excluded_headers = {
            "content-encoding",
            "content-length",
            "transfer-encoding",
            "connection"
        }

        response_headers = [
            (key, value)
            for key, value in upstream.headers.items()
            if key.lower() not in excluded_headers
        ]

        logger.info(
            "request_id=%s method=%s path=%s service=%s status=%s",
            g.request_id,
            request.method,
            request.path,
            service_name,
            upstream.status_code
        )

        return Response(
            upstream.content,
            status=upstream.status_code,
            headers=response_headers
        )

    except requests.Timeout:

        logger.warning(
            "request_id=%s service=%s timeout",
            g.request_id,
            service_name
        )

        return jsonify({
            "error": "Upstream service timeout",
            "request_id": g.request_id
        }), 504

    except requests.RequestException:

        logger.exception(
            "request_id=%s service=%s unavailable",
            g.request_id,
            service_name
        )

        return jsonify({
            "error": "Upstream service unavailable",
            "request_id": g.request_id
        }), 503


@app.get("/health")
def health():

    return jsonify({
        "service": "api-gateway",
        "status": "healthy"
    }), 200


@app.route(
    "/api/<service>/<path:service_path>",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    provide_automatic_options=False
)
def gateway(service, service_path):

    if service not in SERVICES:
        return jsonify({"error": "Unknown service"}), 404

    if (
        request.method,
        request.path
    ) not in PUBLIC_ROUTES:

        if not authenticate_request():
            return jsonify({"error": "Invalid or missing token"}), 401

    return forward_request(service, service_path)


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )