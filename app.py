"""Recipe Box API — BE104 course skeleton.

A working Flask + SQLite CRUD API for recipes. It stores data perfectly —
and it trusts everyone. There is no authentication and no authorization yet.
That is the point: you will add both, lesson by lesson, in Units 2 and 3.
"""

import sqlite3
import os

from flask import Flask, g, jsonify, request
from werkzeug.security import generate_password_hash, check_password_hash

from dotenv import load_dotenv
load_dotenv()  # take environment variables from .env.

import jwt
from datetime import datetime, timedelta, timezone

JWT_SECRET = os.environ["JWT_SECRET"]

DATABASE = "recipes.db"

app = Flask(__name__)

def hash_password(password: str) -> str:
    return generate_password_hash(password, method="pbkdf2:sha256")

def verify_password(stored_hash: str, candidate: str) -> bool:
    return check_password_hash(stored_hash, candidate)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def recipe_to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": row["ingredients"],
        "instructions": row["instructions"],
        "is_public": bool(row["is_public"]),
    }


@app.get("/")
def hello():
    return jsonify({"message": "Recipe Box API", "recipes": "/recipes"})


@app.get("/recipes")
def list_recipes():
    rows = get_db().execute("SELECT * FROM recipes ORDER BY id").fetchall()
    return jsonify([recipe_to_dict(r) for r in rows])


@app.get("/recipes/<int:recipe_id>")
def get_recipe(recipe_id):
    row = get_db().execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()
    if row is None:
        return jsonify({"error": "recipe not found"}), 404
    return jsonify(recipe_to_dict(row))


@app.post("/recipes")
def create_recipe():
    auth_header = request.headers.get("Authorization")

    if not auth_header or not auth_header.startswith("Bearer "):
        return jsonify({"error": "missing or invalid authorization header"}), 401

    token = auth_header[len("Bearer "):].strip()

    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        print("JWT DECODE ERROR (create): token expired")
        return jsonify({"error": "token expired, please log in again"}), 401
    except jwt.InvalidTokenError as e:
        print("JWT DECODE ERROR (create):", repr(e))
        return jsonify({"error": "invalid token"}), 401

    user_id = payload.get("sub")

    data = request.get_json(silent=True)
    if not data or not data.get("title") or not data.get("ingredients"):
        return jsonify({"error": "title and ingredients are required"}), 400

    db = get_db()
    try:
        cur = db.execute(
    "INSERT INTO recipes (title, ingredients, instructions, is_public, owner_id)"
    " VALUES (?, ?, ?, ?, ?)",
    (
        data["title"],
        data["ingredients"],
        data.get("instructions", ""),
        1 if data.get("is_public", True) else 0,
        user_id,  # 👈 stamp authenticated user as owner
    ),
)
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "a recipe with that title already exists"}), 409

    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?", (cur.lastrowid,)
    ).fetchone()
    return jsonify(recipe_to_dict(row)), 201

@app.patch("/recipes/<int:recipe_id>")
def update_recipe(recipe_id):
    auth_header = request.headers.get("Authorization")

    if not auth_header or not auth_header.startswith("Bearer "):
        return jsonify({"error": "missing or invalid authorization header"}), 401

    token = auth_header[len("Bearer "):].strip()

    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        print("JWT DECODE ERROR (edit): token expired")
        return jsonify({"error": "token expired, please log in again"}), 401
    except jwt.InvalidTokenError as e:
        print("JWT DECODE ERROR (edit):", repr(e))
        return jsonify({"error": "invalid token"}), 401

    # cast sub -> int so it matches owner_id type
    user_id = int(payload.get("sub"))
    user_role = payload.get("role")

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "a JSON body is required"}), 400

    db = get_db()

    # ownership / admin check
    recipe = db.execute(
        "SELECT * FROM recipes WHERE id = ?",
        (recipe_id,),
    ).fetchone()

    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404

    if recipe["owner_id"] != user_id and user_role != "admin":
        return jsonify(
            {"error": "you do not have permission to modify this recipe"}
        ), 403

    # build dynamic update
    fields, values = [], []
    for column in ("title", "ingredients", "instructions"):
        if column in data:
            fields.append(f"{column} = ?")
            values.append(data[column])
    if "is_public" in data:
        fields.append("is_public = ?")
        values.append(1 if data["is_public"] else 0)
    if not fields:
        return jsonify({"error": "nothing to update"}), 400

    values.append(recipe_id)

    try:
        cur = db.execute(
            f"UPDATE recipes SET {', '.join(fields)} WHERE id = ?",
            values,
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "a recipe with that title already exists"}), 409

    if cur.rowcount == 0:
        return jsonify({"error": "recipe not found"}), 404

    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?",
        (recipe_id,),
    ).fetchone()
    return jsonify(recipe_to_dict(row))


@app.delete("/recipes/<int:recipe_id>")
def delete_recipe(recipe_id):
    auth_header = request.headers.get("Authorization")

    if not auth_header or not auth_header.startswith("Bearer "):
        return jsonify({"error": "missing or invalid authorization header"}), 401

    token = auth_header[len("Bearer "):].strip()

    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        print("JWT DECODE ERROR (delete): token expired")
        return jsonify({"error": "token expired, please log in again"}), 401
    except jwt.InvalidTokenError as e:
        print("JWT DECODE ERROR (delete):", repr(e))
        return jsonify({"error": "invalid token"}), 401

    user_id = int(payload.get("sub"))
    user_role = payload.get("role")

    db = get_db()

    # ownership / admin check
    recipe = db.execute(
        "SELECT * FROM recipes WHERE id = ?",
        (recipe_id,),
    ).fetchone()

    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404

    if recipe["owner_id"] != user_id and user_role != "admin":
        return jsonify(
            {"error": "you do not have permission to delete this recipe"}
        ), 403

    # Actual delete
    cur = db.execute(
        "DELETE FROM recipes WHERE id = ?",
        (recipe_id,),
    )
    db.commit()

    if cur.rowcount == 0:
        return jsonify({"error": "recipe not found"}), 404

    return "", 204

@app.delete("/recipes/<int:recipe_id>")
def delete_recipe(recipe_id):
    auth_header = request.headers.get("Authorization")

    if not auth_header or not auth_header.startswith("Bearer "):
        return jsonify({"error": "missing or invalid authorization header"}), 401

    token = auth_header[len("Bearer "):].strip()

    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        print("JWT DECODE ERROR (delete): token expired")
        return jsonify({"error": "token expired, please log in again"}), 401
    except jwt.InvalidTokenError as e:
        print("JWT DECODE ERROR (delete):", repr(e))
        return jsonify({"error": "invalid token"}), 401

    user_id = int(payload.get("sub"))

    db = get_db()

    # 🔒 Ownership check
    recipe = db.execute(
        "SELECT * FROM recipes WHERE id = ?",
        (recipe_id,),
    ).fetchone()

    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404

    if recipe["owner_id"] != user_id:
        return jsonify(
            {"error": "you do not have permission to delete this recipe"}
        ), 403

    # Actual delete
    cur = db.execute(
        "DELETE FROM recipes WHERE id = ?",
        (recipe_id,),
    )
    db.commit()

    if cur.rowcount == 0:
        return jsonify({"error": "recipe not found"}), 404

    return "", 204


@app.post("/register")
def register():
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "JSON body is required"}), 400

    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    if not username or not email or not password:
        return jsonify({"error": "username, email, and password are required"}), 400

    db = get_db()

    try:
        cur = db.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, hash_password(password)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "username or email already exists"}), 409

    return jsonify(
        {
            "id": cur.lastrowid,
            "username": username,
            "email": email,
        }
    ), 201


@app.post("/login")
def login():
    data = request.get_json() or {}

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400

    db = get_db()
    user = db.execute(
        "SELECT id, username, password, role FROM users WHERE username = ?",
        (username,),
    ).fetchone()

    auth_error = jsonify({"error": "invalid credentials"}), 401

    if user is None:
        return auth_error

    # TEMP: plain-text password check for local dev
    if user["password"] != password:
        return auth_error

    payload = {
        "sub": str(user["id"]),
        "username": user["username"],
        "role": user["role"],
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }

    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    print("LOGIN TOKEN:", token)

    return jsonify({
        "id": user["id"],
        "username": user["username"],
        "role": user["role"],
        "token": token,
    }), 200

if __name__ == "__main__":
    app.run(debug=True)
