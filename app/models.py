import sqlite3

from .extensions import db

class User(db.Model):
    """ORM mapping of the existing users table (the schema itself lives in app/db.py)."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.Text, nullable=False, unique=True)
    password = db.Column(db.Text, nullable=False)  # holds the PBKDF2 hash
    role = db.Column(db.Text, nullable=False, server_default="user")



class Recipe(db.Model):
    """ORM mapping of the existing recipes table (the schema itself lives in app/db.py)."""

    __tablename__ = "recipes"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.Text, nullable=False, unique=True)
    ingredients = db.Column(db.Text, nullable=False)
    instructions = db.Column(db.Text, nullable=False, server_default="")
    is_public = db.Column(db.Integer, nullable=False, server_default="1")  # 1 = public, 0 = private
    owner_id = db.Column(db.Integer, nullable=False)  # no FOREIGN KEY in the schema, so none here

# Columns this module is willing to write. The route decides which of these a
# client may change; this is the last line of defense, because column names
# are interpolated into the SQL string.
RECIPE_COLUMNS = ("title", "ingredients", "instructions", "is_public")


class DuplicateTitleError(Exception):
    """A recipe with that title already exists."""


class DuplicateUsernameError(Exception):
    """A user with that username already exists."""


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


def insert_recipe(db, *, title, ingredients, instructions, is_public, owner_id):
    """Insert a recipe and return the new row.

    Raises DuplicateTitleError if the title is already taken.
    """
    try:
        cur = db.execute(
            "INSERT INTO recipes (title, ingredients, instructions, is_public, owner_id)"
            " VALUES (?, ?, ?, ?, ?)",
            (title, ingredients, instructions, 1 if is_public else 0, owner_id),
        )
        db.commit()
    except sqlite3.IntegrityError as exc:
        if "UNIQUE constraint failed: recipes.title" in str(exc):
            raise DuplicateTitleError from exc
        raise  # some other constraint (e.g. NOT NULL): a caller bug, not a duplicate
    return get_recipe_by_id(db, cur.lastrowid)


def get_user_by_username(db, username):
    """Return the user row (including the password hash), or None."""
    return db.execute(
        "SELECT id, username, password, role FROM users WHERE username = ?",
        (username,),
    ).fetchone()


def get_user_by_id(db, user_id):
    """Return the user row (including the password hash), or None."""
    return db.execute(
        "SELECT id, username, password, role FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()


def insert_user(db, *, username, password_hash, role):
    """Insert a user and return the new row.

    Raises DuplicateUsernameError if the username is already taken.
    """
    try:
        cur = db.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (username, password_hash, role),
        )
        db.commit()
    except sqlite3.IntegrityError as exc:
        if "UNIQUE constraint failed: users.username" in str(exc):
            raise DuplicateUsernameError from exc
        raise  # some other constraint (e.g. NOT NULL): a caller bug, not a duplicate
    return db.execute(
        "SELECT id, username, password, role FROM users WHERE id = ?",
        (cur.lastrowid,),
    ).fetchone()


# --- ORM reads (not wired into the routes yet) -------------------------------


def orm_list_recipes(session):
    """Return every Recipe, ordered by id (an empty list if there are none)."""
    return session.query(Recipe).order_by(Recipe.id).all()


def orm_get_recipe_by_id(session, recipe_id):
    """Return the Recipe with this id, or None if there is no such recipe."""
    return session.get(Recipe, recipe_id)