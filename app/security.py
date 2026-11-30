from functools import wraps

import jwt
from flask import current_app, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash


def create_token(user_id, username, role):
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        # you can add exp later if you want token expiry
    }
    token = jwt.encode(
        payload,
        current_app.config["JWT_SECRET"],
        algorithm=current_app.config["JWT_ALGORITHM"],
    )
    if isinstance(token, bytes):
        token = token.decode("utf-8")
    return token


def hash_password(password: str) -> str:
    return generate_password_hash(password, method="pbkdf2:sha256")


def verify_password(stored_hash: str, candidate: str) -> bool:
    return check_password_hash(stored_hash, candidate)


def _decode_bearer_token():
    """Read and verify the Bearer token on the current request.

    Returns (payload, None) when valid, or (None, error_response) when the
    header is missing/malformed, the token has expired, or it is invalid.
    """
    auth_header = request.headers.get("Authorization")

    if not auth_header or not auth_header.startswith("Bearer "):
        return None, (
            jsonify({"error": "missing or invalid authorization header"}),
            401,
        )

    token = auth_header[len("Bearer "):].strip()

    try:
        payload = jwt.decode(
            token,
            current_app.config["JWT_SECRET"],
            algorithms=[current_app.config["JWT_ALGORITHM"]],
        )
    except jwt.ExpiredSignatureError:
        print("JWT DECODE ERROR: token expired")
        return None, (
            jsonify({"error": "token expired, please log in again"}),
            401,
        )
    except jwt.InvalidTokenError as e:
        print("JWT DECODE ERROR:", repr(e))
        return None, (jsonify({"error": "invalid token"}), 401)

    return payload, None


def token_required(view_func):
    """Require a valid token; sets request.user_id and request.user_role."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        payload, error = _decode_bearer_token()
        if error:
            return error

        # stash identity on request so routes can use it
        request.user_id = int(payload.get("sub"))
        request.user_role = payload.get("role")

        return view_func(*args, **kwargs)

    return wrapped


def optional_token(view_func):
    """Allow anonymous callers, but reject a token that is present and bad.

    No Authorization header -> request.user_id and request.user_role are None.
    Header present -> it must be valid, exactly as with token_required.
    """

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "Authorization" not in request.headers:
            request.user_id = None
            request.user_role = None
            return view_func(*args, **kwargs)

        payload, error = _decode_bearer_token()
        if error:
            return error

        request.user_id = int(payload.get("sub"))
        request.user_role = payload.get("role")

        return view_func(*args, **kwargs)

    return wrapped