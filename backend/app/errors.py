from __future__ import annotations

from typing import Any

from flask import Flask, jsonify


class ApiError(Exception):
    def __init__(self, status_code: int, code: str, message: str, details: Any | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details


def _to_response(status_code: int, code: str, message: str, details: Any | None = None):
    payload = {
        "error": {
            "code": code,
            "message": message,
        }
    }
    if details is not None:
        payload["error"]["details"] = details
    return jsonify(payload), status_code


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def handle_api_error(err: ApiError):
        return _to_response(err.status_code, err.code, err.message, err.details)

    @app.errorhandler(404)
    def handle_not_found(_):
        return _to_response(404, "NOT_FOUND", "Resource not found")

    @app.errorhandler(405)
    def handle_method_not_allowed(_):
        return _to_response(405, "METHOD_NOT_ALLOWED", "Method not allowed")

    @app.errorhandler(Exception)
    def handle_unexpected(err: Exception):
        if app.config["SETTINGS"].testing:
            raise err
        return _to_response(500, "INTERNAL_SERVER_ERROR", "Unexpected server error")
