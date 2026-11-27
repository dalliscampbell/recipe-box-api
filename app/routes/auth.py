from flask import Blueprint, jsonify, request

from ..db import get_db
from ..security import create_token, hash_password, verify_password

auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/register")
def register():
    data = request.get_json() or {}

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400

    conn = get_db()
    cursor = conn.cursor()

    # check for existing username
    cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
    existing = cursor.fetchone()
    if existing:
        return jsonify({"error": "username already taken"}), 409

    # hash the password before storing
    hashed_password = hash_password(password)

    cursor.execute(
        "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
        (username, hashed_password, "user"),
    )
    conn.commit()

    new_id = cursor.lastrowid
    return jsonify({"id": new_id, "username": username, "role": "user"}), 201


@auth_bp.post("/login")
def login():
    data = request.get_json() or {}

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id, username, password, role FROM users WHERE username = ?",
        (username,),
    )
    user = cursor.fetchone()

    if not user:
        return jsonify({"error": "invalid credentials"}), 401

    user_id = user["id"]
    stored_hash = user["password"]
    role = user["role"]

    # check hashed password
    if not verify_password(stored_hash, password):
        return jsonify({"error": "invalid credentials"}), 401

    token = create_token(user_id=user_id, username=username, role=role)

    return jsonify(
        {
            "id": user_id,
            "username": username,
            "role": role,
            "token": token,
        }
    ), 200