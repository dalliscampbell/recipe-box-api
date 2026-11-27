import sqlite3

# Columns this module is willing to write. The route decides which of these a
# client may change; this is the last line of defense, because column names
# are interpolated into the SQL string.
RECIPE_COLUMNS = ("title", "ingredients", "instructions", "is_public")


class DuplicateTitleError(Exception):
    """A recipe with that title already exists."""


def get_recipe_by_id(db, recipe_id):
    """Return the recipe row, or None if there is no such recipe."""
    return db.execute(
        "SELECT * FROM recipes WHERE id = ?",
        (recipe_id,),
    ).fetchone()


def update_recipe_fields(db, recipe_id, changes):
    """Apply `changes` (column -> value) to one recipe.

    Returns the updated row, or None if the recipe does not exist.
    Raises DuplicateTitleError if the new title is already taken, and
    ValueError if `changes` is empty or names an unknown column.
    """
    if not changes:
        raise ValueError("changes must not be empty")
    unknown = set(changes) - set(RECIPE_COLUMNS)
    if unknown:
        raise ValueError(f"unknown recipe columns: {sorted(unknown)}")

    fields, values = [], []
    for column in RECIPE_COLUMNS:
        if column in changes:
            value = changes[column]
            if column == "is_public":
                value = 1 if value else 0  # storage encoding
            fields.append(f"{column} = ?")
            values.append(value)
    values.append(recipe_id)

    try:
        cur = db.execute(
            f"UPDATE recipes SET {', '.join(fields)} WHERE id = ?",
            values,
        )
        db.commit()
    except sqlite3.IntegrityError as exc:
        raise DuplicateTitleError from exc

    if cur.rowcount == 0:
        return None
    return get_recipe_by_id(db, recipe_id)


def delete_recipe_by_id(db, recipe_id):
    """Delete one recipe. Returns True if a row was deleted, False if none matched."""
    cur = db.execute(
        "DELETE FROM recipes WHERE id = ?",
        (recipe_id,),
    )
    db.commit()
    return cur.rowcount > 0


def list_recipes(db):
    """Return every recipe row, ordered by id (an empty list if there are none)."""
    return db.execute("SELECT * FROM recipes ORDER BY id").fetchall()