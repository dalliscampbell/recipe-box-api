"""Recipe business rules. No Flask, no SQL: persistence goes through app.models."""

from .errors import ValidationError
from .models import insert_recipe


def get_field(obj, name):
    """Read a field from either an ORM object (attribute) or a row/dict (key)."""
    return getattr(obj, name) if hasattr(obj, name) else obj[name]


def can_edit_recipe(recipe, user_id, user_role):
    """A recipe may be edited by its owner or by an admin."""
    return recipe["owner_id"] == user_id or user_role == "admin"


def can_delete_recipe(recipe, user_id, user_role):
    """Same rule as editing today; kept separate so it can diverge later."""
    return can_edit_recipe(recipe, user_id, user_role)


def can_view_recipe(recipe, user_id, user_role):
    """Public recipes are visible to everyone; private ones to their owner and admins.

    user_id and user_role are None for an anonymous viewer.
    """
    return (
        bool(get_field(recipe, "is_public"))
        or (user_id is not None and get_field(recipe, "owner_id") == user_id)
        or user_role == "admin"
    )


def filter_visible_recipes(recipes, user_id, user_role):
    """Keep only the recipes this viewer may see, preserving order."""
    return [r for r in recipes if can_view_recipe(r, user_id, user_role)]


def create_recipe(db, *, title, ingredients, owner_id, instructions="", is_public=True):
    """Validate input, apply defaults and store a new recipe owned by `owner_id`.

    Returns the new recipe row. Raises ValidationError if title or ingredients
    is missing or blank, and lets models.DuplicateTitleError pass through.
    """
    for value in (title, ingredients):
        if not isinstance(value, str) or not value.strip():
            raise ValidationError("title and ingredients are required")

    if instructions is None:
        instructions = ""

    return insert_recipe(
        db,
        title=title,
        ingredients=ingredients,
        instructions=instructions,
        is_public=is_public,
        owner_id=owner_id,
    )