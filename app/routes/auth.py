from flask import Blueprint, jsonify, request

from ..auth_service import (
    InvalidCredentialsError,
    UserNotFoundError,
    authenticate_user,
    get_current_user,
    register_user,
)
from ..errors import ValidationError
from ..extensions import db, limiter
from ..models import DuplicateUsernameError
from ..security import create_token, token_required
from ..utils import get_field

auth_bp = Blueprint("auth", __name__)


def _json_body():
    """The request's JSON object, or {} if there is no usable one."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


@auth_bp.post("/register")
@limiter.limit("3 per minute; 20 per hour")  # per client IP
def register():
    data = _json_body()

    try:
        user = register_user(
            db.session,
            username=data.get("username"),
            password=data.get("password"),
        )
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except DuplicateUsernameError:
        return jsonify({"error": "username already exists"}), 409

    return jsonify(
        {"id": get_field(user, "id"), "username": get_field(user, "username"), "role": get_field(user, "role")}
    ), 201


@auth_bp.post("/login")
@limiter.limit("5 per minute; 30 per hour")  # per client IP
def login():
    data = _json_body()

    try:
        user = authenticate_user(
            db.session,
            username=data.get("username"),
            password=data.get("password"),
        )
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except InvalidCredentialsError:
        return jsonify({"error": "invalid credentials"}), 401

    token = create_token(
        user_id=get_field(user, "id"), username=get_field(user, "username"), role=get_field(user, "role")
    )
    return jsonify(
        {
            "id": get_field(user, "id"),
            "username": get_field(user, "username"),
            "role": get_field(user, "role"),
            "token": token,
        }
    ), 200


@auth_bp.get("/me")
@token_required
def me():
    try:
        user = get_current_user(db.session, user_id=request.user_id)
    except UserNotFoundError:
        # valid token, but the account is gone
        return jsonify({"error": "invalid token"}), 401

    return jsonify(
        {"id": get_field(user, "id"), "username": get_field(user, "username"), "role": get_field(user, "role")}
    ), 200