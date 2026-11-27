import sqlite3

from flask import Blueprint, jsonify, request

from ..db import get_db
from ..models import (
    DuplicateTitleError,
    delete_recipe_by_id,
    get_recipe_by_id,
    update_recipe_fields,
)
from ..models import list_recipes as list_all_recipes
from ..recipe_service import (
    can_delete_recipe,
    can_edit_recipe,
    filter_visible_recipes,
)
from ..security import token_required

# fields a client is allowed to change via PATCH
EDITABLE_FIELDS = ("title", "ingredients", "instructions", "is_public")

recipes_bp = Blueprint("recipes", __name__)


def recipe_to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": row["ingredients"],
        "instructions": row["instructions"],
        "is_public": bool(row["is_public"]),
    }


@recipes_bp.get("")
def list_recipes():
    rows = list_all_recipes(get_db())
    # viewer is anonymous for now; optional-token auth comes next
    visible = filter_visible_recipes(rows, user_id=None, user_role=None)
    return jsonify([recipe_to_dict(r) for r in visible])


@recipes_bp.get("/<int:recipe_id>")
def get_recipe(recipe_id):
    row = get_recipe_by_id(get_db(), recipe_id)
    if row is None:
        return jsonify({"error": "recipe not found"}), 404
    return jsonify(recipe_to_dict(row))


@recipes_bp.post("")
@token_required
def create_recipe():
    user_id = request.user_id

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
                user_id,  # stamp authenticated user as owner
            ),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "a recipe with that title already exists"}), 409

    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?", (cur.lastrowid,)
    ).fetchone()
    return jsonify(recipe_to_dict(row)), 201


@recipes_bp.patch("/<int:recipe_id>")
@token_required
def update_recipe(recipe_id):
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "a JSON body is required"}), 400

    db = get_db()

    recipe = get_recipe_by_id(db, recipe_id)
    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404

    # ownership / admin check
    if not can_edit_recipe(recipe, request.user_id, request.user_role):
        return jsonify(
            {"error": "you do not have permission to modify this recipe"}
        ), 403

    changes = {k: data[k] for k in EDITABLE_FIELDS if k in data}
    if not changes:
        return jsonify({"error": "nothing to update"}), 400

    try:
        row = update_recipe_fields(db, recipe_id, changes)
    except DuplicateTitleError:
        return jsonify({"error": "a recipe with that title already exists"}), 409

    if row is None:
        return jsonify({"error": "recipe not found"}), 404

    return jsonify(recipe_to_dict(row))


@recipes_bp.delete("/<int:recipe_id>")
@token_required
def delete_recipe(recipe_id):
    db = get_db()

    recipe = get_recipe_by_id(db, recipe_id)
    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404

    # ownership / admin check
    if not can_delete_recipe(recipe, request.user_id, request.user_role):
        return jsonify(
            {"error": "you do not have permission to delete this recipe"}
        ), 403

    if not delete_recipe_by_id(db, recipe_id):
        return jsonify({"error": "recipe not found"}), 404

    return "", 204