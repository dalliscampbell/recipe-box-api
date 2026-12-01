"""Auth business rules: who may register, and who may log in.

No Flask and no SQL here; persistence goes through app.models. Issuing the
JWT is left to the route (security.create_token), because it depends on
app config and is part of the HTTP session, not of the login rule.
"""

from .errors import ValidationError
from .models import (
    DuplicateUsernameError,
    orm_get_user_by_id,
    orm_get_user_by_username,
    orm_insert_user,
)
from .security import hash_password, verify_password
from .utils import get_field


class InvalidCredentialsError(Exception):
    """Username or password was incorrect."""


class UserNotFoundError(Exception):
    """Token refers to a user that no longer exists."""


def _require_credentials(username, password):
    for value in (username, password):
        if not isinstance(value, str) or not value.strip():
            raise ValidationError("username and password are required")


def register_user(session, *, username, password):
    """Create a new user with the "user" role and return the new row.

    Raises ValidationError for missing or blank input, and lets
    DuplicateUsernameError pass through if the username is taken.
    """
    _require_credentials(username, password)
    return orm_insert_user(
        session,
        username=username,
        password_hash=hash_password(password),
        role="user",  # clients never choose their own role
    )


def authenticate_user(session, *, username, password):
    """Return the user row if the credentials are correct.

    Raises ValidationError for missing or blank input, and
    InvalidCredentialsError for both an unknown username and a wrong
    password, so the two cases cannot be told apart.
    """
    _require_credentials(username, password)
    user = orm_get_user_by_username(session, username)
    if user is None or not verify_password(get_field(user, "password"), password):
        raise InvalidCredentialsError
    return user


def get_current_user(session, *, user_id):
    """Return the user row for `user_id`, as currently stored in the database.

    Raises UserNotFoundError if that user no longer exists (for example, a
    valid token for an account that has since been deleted).
    """
    user = orm_get_user_by_id(session, user_id)
    if user is None:
        raise UserNotFoundError
    return user