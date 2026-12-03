from flask import Blueprint, jsonify, request

from ..auth_service import UserNotFoundError, get_current_user
from ..errors import ValidationError
from ..extensions import cache, db
from ..models import (
    DuplicateTitleError,
    orm_delete_recipe_by_id,
    orm_get_recipe_by_id,
    orm_list_recipes,
    orm_update_recipe_fields,
)
from ..recipe_service import (
    can_delete_recipe,
    can_edit_recipe,
    can_view_recipe,
    filter_visible_recipes,
)
from ..recipe_service import create_recipe as create_new_recipe
from ..security import optional_token, token_required
from ..utils import get_field

# the one cache entry: the public list as an anonymous visitor sees it
ANON_LIST_CACHE_KEY = "recipes:anonymous-list"


def _invalidate_anonymous_list():
    """Drop the cached public list. Call it only after a write has been committed."""
    cache.delete(ANON_LIST_CACHE_KEY)


# fields a client is allowed to change via PATCH
EDITABLE_FIELDS = ("title", "ingredients", "instructions", "is_public")

recipes_bp = Blueprint("recipes", __name__)


def recipe_to_dict(row):
    return {
        "id": get_field(row, "id"),
        "title": get_field(row, "title"),
        "ingredients": get_field(row, "ingredients"),
        "instructions": get_field(row, "instructions"),
        "description": get_field(row, "description"),
        "is_public": bool(get_field(row, "is_public")),
    }


@recipes_bp.get("")
@optional_token
def list_recipes():
    anonymous = request.user_id is None

    if anonymous:
        cached = cache.get(ANON_LIST_CACHE_KEY)
        if cached is not None:  # an empty list is a valid cached answer
            return jsonify(cached)

    rows = orm_list_recipes(db.session)
    visible = filter_visible_recipes(rows, request.user_id, request.user_role)
    payload = [recipe_to_dict(r) for r in visible]

    if anonymous:
        cache.set(ANON_LIST_CACHE_KEY, payload)  # plain dicts, not ORM objects
    return jsonify(payload)


@recipes_bp.get("/<int:recipe_id>")
@optional_token
def get_recipe(recipe_id):
    row = orm_get_recipe_by_id(db.session, recipe_id)
    # a private recipe the viewer can't see looks exactly like a missing one
    if row is None or not can_view_recipe(row, request.user_id, request.user_role):
        return jsonify({"error": "recipe not found"}), 404
    return jsonify(recipe_to_dict(row))


@recipes_bp.post("")
@token_required
def create_recipe():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}

    try:
        get_current_user(db.session, user_id=request.user_id)
    except UserNotFoundError:
        # valid token, but the account is gone
        return jsonify({"error": "invalid token"}), 401

    try:
        row = create_new_recipe(
            db.session,
            title=data.get("title"),
            ingredients=data.get("ingredients"),
            instructions=data.get("instructions", ""),
            is_public=data.get("is_public", True),
            owner_id=request.user_id,
        )
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except DuplicateTitleError:
        return jsonify({"error": "a recipe with that title already exists"}), 409

    _invalidate_anonymous_list()  # the new recipe may be public
    return jsonify(recipe_to_dict(row)), 201


@recipes_bp.patch("/<int:recipe_id>")
@token_required
def update_recipe(recipe_id):
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "a JSON body is required"}), 400

    recipe = orm_get_recipe_by_id(db.session, recipe_id)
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
        row = orm_update_recipe_fields(db.session, recipe_id, changes)
    except DuplicateTitleError:
        return jsonify({"error": "a recipe with that title already exists"}), 409

    if row is None:
        return jsonify({"error": "recipe not found"}), 404

    _invalidate_anonymous_list()  # title, content or is_public may have changed
    return jsonify(recipe_to_dict(row))


@recipes_bp.delete("/<int:recipe_id>")
@token_required
def delete_recipe(recipe_id):
    recipe = orm_get_recipe_by_id(db.session, recipe_id)
    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404

    # ownership / admin check
    if not can_delete_recipe(recipe, request.user_id, request.user_role):
        return jsonify(
            {"error": "you do not have permission to delete this recipe"}
        ), 403

    if not orm_delete_recipe_by_id(db.session, recipe_id):
        return jsonify({"error": "recipe not found"}), 404

    _invalidate_anonymous_list()  # the recipe is gone from the list
    return "", 204