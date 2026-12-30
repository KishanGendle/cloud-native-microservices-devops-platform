
import os
import logging
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import Flask, jsonify, request
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)

# Configuration
JWT_SECRET = os.getenv("JWT_SECRET")

if not JWT_SECRET or len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET must be configured with at least 32 characters")

JWT_ALGORITHM = "HS256"
TOKEN_EXPIRY_MINUTES = int(os.getenv("TOKEN_EXPIRY_MINUTES", "30"))

# Temporary in-memory user storage.
# PostgreSQL integration will come later.
users = {}
next_user_id = 1


# --------------------------------------------------
# Health Check
# --------------------------------------------------

@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy",
        "service": "auth-service"
    }), 200


# --------------------------------------------------
# User Registration
# --------------------------------------------------

@app.route("/auth/register", methods=["POST"])
def register():

    global next_user_id

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON body"}), 400

    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    if not all([username, email, password]):
        return jsonify({
            "error": "Username, email and password are required"
        }), 400

    if not all(isinstance(v, str) for v in [username, email, password]):
        return jsonify({"error": "All fields must be strings"}), 400

    username = username.strip()
    email = email.strip().lower()

    if not username or len(username) > 50:
        return jsonify({"error": "Invalid username"}), 400

    if "@" not in email or len(email) > 254:
        return jsonify({"error": "Invalid email"}), 400

    if len(password) < 8:
        return jsonify({
            "error": "Password must contain at least 8 characters"
        }), 400

    if email in users:
        return jsonify({"error": "Email already registered"}), 409

    users[email] = {
        "id": next_user_id,
        "username": username,
        "email": email,
        "password": generate_password_hash(password)
    }

    next_user_id += 1

    logger.info("New user registered: %s", email)

    return jsonify({
        "message": "User registered successfully",
        "user": {
            "id": users[email]["id"],
            "username": username,
            "email": email
        }
    }), 201


# --------------------------------------------------
# User Login
# --------------------------------------------------

@app.route("/auth/login", methods=["POST"])
def login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON body"}), 400

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({"error": "Email and password are required"}), 400

    user = users.get(email.strip().lower())

    if not user or not check_password_hash(user["password"], password):
        return jsonify({
            "error": "Invalid email or password"
        }), 401

    payload = {
        "sub": str(user["id"]),
        "email": user["email"],
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(
            minutes=TOKEN_EXPIRY_MINUTES
        )
    }

    token = jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )

    logger.info("User logged in: %s", email)

    return jsonify({
        "message": "Login successful",
        "access_token": token,
        "token_type": "Bearer",
        "expires_in": TOKEN_EXPIRY_MINUTES * 60
    }), 200


# --------------------------------------------------
# JWT Authentication Decorator
# --------------------------------------------------

def token_required(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        auth_header = request.headers.get("Authorization", "")

        parts = auth_header.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({
                "error": "Valid Bearer token required"
            }), 401

        token = parts[1]

        try:
            payload = jwt.decode(
                token,
                JWT_SECRET,
                algorithms=[JWT_ALGORITHM]
            )

            request.user_id = payload["sub"]
            request.user_email = payload["email"]

        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expired"}), 401

        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401

        return func(*args, **kwargs)

    return wrapper


# --------------------------------------------------
# Protected Profile Endpoint
# --------------------------------------------------

@app.route("/auth/me", methods=["GET"])
@token_required
def get_profile():

    return jsonify({
        "message": "Authentication successful",
        "user": {
            "id": request.user_id,
            "email": request.user_email
        }
    }), 200


# --------------------------------------------------
# Application Entry Point
# --------------------------------------------------

if __name__ == "__main__":

    port = int(os.getenv("PORT", "5001"))

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )