from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .extensions import db


class User(db.Model):
    """ORM mapping of the users table. The schema is managed by Flask-Migrate (see migrations/)."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.Text, nullable=False, unique=True)
    password = db.Column(db.Text, nullable=False)  # holds the PBKDF2 hash
    role = db.Column(db.Text, nullable=False, server_default="user")

    recipes = db.relationship("Recipe", back_populates="owner")


class Recipe(db.Model):
    """ORM mapping of the recipes table. The schema is managed by Flask-Migrate (see migrations/)."""

    __tablename__ = "recipes"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.Text, nullable=False, unique=True)
    ingredients = db.Column(db.Text, nullable=False)
    instructions = db.Column(db.Text, nullable=False, server_default="")
    description = db.Column(db.Text, nullable=False, server_default="")  # short summary
    is_public = db.Column(db.Integer, nullable=False, server_default="1")  # 1 = public, 0 = private
    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
    )

    owner = db.relationship("User", back_populates="recipes")


# Columns this module is willing to write. The route decides which of these a
# client may change; this is the last line of defense against writing others.
RECIPE_COLUMNS = ("title", "ingredients", "instructions", "is_public")


class DuplicateTitleError(Exception):
    """A recipe with that title already exists."""


class DuplicateUsernameError(Exception):
    """A user with that username already exists."""


def orm_get_user_by_username(session, username):
    """Return the User (including the password hash), or None."""
    return session.scalars(select(User).where(User.username == username)).first()


def orm_get_user_by_id(session, user_id):
    """Return the User (including the password hash), or None."""
    return session.get(User, user_id)


def orm_insert_user(session, *, username, password_hash, role):
    """Insert a user and return the new User.

    Raises DuplicateUsernameError if the username is already taken.
    """
    user = User(username=username, password=password_hash, role=role)
    session.add(user)  # staged: no INSERT has run yet
    try:
        session.commit()  # the INSERT happens here; user.id is filled in afterwards
    except IntegrityError as exc:
        session.rollback()  # the failed session must be reset before it is reused
        if "UNIQUE constraint failed: users.username" in str(exc.orig):
            raise DuplicateUsernameError from exc
        raise  # some other constraint (e.g. NOT NULL): a caller bug, not a duplicate
    return user


# --- recipes -----------------------------------------------------------------


def orm_list_recipes(session):
    """Return every Recipe, ordered by id (an empty list if there are none)."""
    return session.query(Recipe).order_by(Recipe.id).all()


def orm_get_recipe_by_id(session, recipe_id):
    """Return the Recipe with this id, or None if there is no such recipe."""
    return session.get(Recipe, recipe_id)


def orm_update_recipe_fields(session, recipe_id, changes):
    """ORM twin of update_recipe_fields: apply `changes` (column -> value).

    Returns the updated Recipe, or None if the recipe does not exist.
    Raises DuplicateTitleError if the new title is already taken, and
    ValueError if `changes` is empty or names an unknown column.
    """
    if not changes:
        raise ValueError("changes must not be empty")
    unknown = set(changes) - set(RECIPE_COLUMNS)
    if unknown:
        raise ValueError(f"unknown recipe columns: {sorted(unknown)}")

    recipe = session.get(Recipe, recipe_id)
    if recipe is None:
        return None

    for column in RECIPE_COLUMNS:
        if column in changes:
            value = changes[column]
            if column == "is_public":
                value = 1 if value else 0  # storage encoding
            setattr(recipe, column, value)

    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if "UNIQUE constraint failed: recipes.title" in str(exc.orig):
            raise DuplicateTitleError from exc
        raise
    return recipe


def orm_delete_recipe_by_id(session, recipe_id):
    """Delete one recipe. Returns True if it was deleted, False if there was none."""
    recipe = session.get(Recipe, recipe_id)
    if recipe is None:
        return False
    try:
        session.delete(recipe)  # staged: nothing is permanent yet
        session.commit()  # now it is
    except Exception:
        session.rollback()  # undo the staged delete, then let the error surface
        raise
    return True


def orm_insert_recipe(session, *, title, ingredients, instructions, is_public, owner_id):
    """Insert a recipe and return the new Recipe.

    Raises DuplicateTitleError if the title is already taken.
    """
    recipe = Recipe(
        title=title,
        ingredients=ingredients,
        instructions=instructions,
        is_public=1 if is_public else 0,
        owner_id=owner_id,
    )
    session.add(recipe)  # staged: no INSERT has run yet
    try:
        session.commit()  # the INSERT happens here; recipe.id is filled in afterwards
    except IntegrityError as exc:
        session.rollback()  # the failed session must be reset before it is reused
        if "UNIQUE constraint failed: recipes.title" in str(exc.orig):
            raise DuplicateTitleError from exc
        raise  # some other constraint (e.g. NOT NULL): a caller bug, not a duplicate
    return recipe