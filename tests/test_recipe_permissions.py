from types import SimpleNamespace

from app.recipe_service import can_delete_recipe, can_edit_recipe


def _recipe(owner_id=1):
    owner = SimpleNamespace(id=owner_id) if owner_id is not None else None
    return SimpleNamespace(owner=owner)


def test_owner_can_edit_and_delete():
    assert can_edit_recipe(_recipe(1), 1, "user")
    assert can_delete_recipe(_recipe(1), 1, "user")


def test_other_user_cannot_edit():
    assert not can_edit_recipe(_recipe(1), 2, "user")


def test_admin_can_edit_anyones_recipe():
    assert can_edit_recipe(_recipe(1), 2, "admin")


def test_missing_owner_denies_non_admin_but_not_admin():
    assert not can_edit_recipe(_recipe(None), 1, "user")
    assert can_edit_recipe(_recipe(None), 1, "admin")