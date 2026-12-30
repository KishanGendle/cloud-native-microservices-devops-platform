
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
    raise RuntimeError("JWT_SECRET must be set and at least 32 characters long")

JWT_ALGORITHM = "HS256"

# Temporary in-memory storage.
# Later, we will replace this with PostgreSQL.
users = {}
next_user_id = 1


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

        except (jwt.InvalidTokenError, KeyError, ValueError):
            return jsonify({"error": "Invalid or expired token"}), 401

        return func(*args, **kwargs)

    return wrapper


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "service": "user-service",
        "status": "healthy"
    }), 200


@app.route("/users", methods=["POST"])
@token_required
def create_user_profile():
    global next_user_id

    data = request.get_json(silent=True) or {}

    full_name = data.get("full_name")
    phone = data.get("phone", "")

    if not isinstance(full_name, str) or not full_name.strip():
        return jsonify({"error": "Full name is required"}), 400

    if not isinstance(phone, str):
        return jsonify({"error": "Phone must be a string"}), 400

    user_id = request.user_id

    if user_id in users:
        return jsonify({"error": "Profile already exists"}), 409

    profile = {
        "user_id": user_id,
        "full_name": full_name.strip(),
        "phone": phone.strip()
    }

    users[user_id] = profile
    next_user_id = max(next_user_id, user_id + 1)

    logger.info("Profile created for user_id=%s", user_id)

    return jsonify({
        "message": "Profile created successfully",
        "user": profile
    }), 201


@app.route("/users/me", methods=["GET"])
@token_required
def get_user_profile():
    profile = users.get(request.user_id)

    if not profile:
        return jsonify({"error": "User profile not found"}), 404

    return jsonify({"user": profile}), 200


@app.route("/users/me", methods=["PUT"])
@token_required
def update_user_profile():
    profile = users.get(request.user_id)

    if not profile:
        return jsonify({"error": "User profile not found"}), 404

    data = request.get_json(silent=True) or {}

    if "full_name" in data:
        if not isinstance(data["full_name"], str) or not data["full_name"].strip():
            return jsonify({"error": "Full name cannot be empty"}), 400
        profile["full_name"] = data["full_name"].strip()

    if "phone" in data:
        if not isinstance(data["phone"], str):
            return jsonify({"error": "Phone must be a string"}), 400
        profile["phone"] = data["phone"].strip()

    logger.info("Profile updated for user_id=%s", request.user_id)

    return jsonify({
        "message": "Profile updated successfully",
        "user": profile
    }), 200


@app.route("/users/me", methods=["DELETE"])
@token_required
def delete_user_profile():
    profile = users.pop(request.user_id, None)

    if not profile:
        return jsonify({"error": "User profile not found"}), 404

    logger.info("Profile deleted for user_id=%s", request.user_id)

    return jsonify({"message": "Profile deleted successfully"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002, debug=False)
