from __future__ import annotations

from functools import wraps

from flask import current_app, request

from app.errors import ApiError


def require_api_key(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        expected = current_app.config["SETTINGS"].calendar_api_key
        provided = request.headers.get("X-API-Key")

        if not provided or provided != expected:
            raise ApiError(401, "UNAUTHORIZED", "Invalid or missing API key")

        return fn(*args, **kwargs)

    return wrapper
