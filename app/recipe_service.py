"""Recipe business rules: pure functions, no Flask, no database."""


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
        bool(recipe["is_public"])
        or (user_id is not None and recipe["owner_id"] == user_id)
        or user_role == "admin"
    )


def filter_visible_recipes(recipes, user_id, user_role):
    """Keep only the recipes this viewer may see, preserving order."""
    return [r for r in recipes if can_view_recipe(r, user_id, user_role)]