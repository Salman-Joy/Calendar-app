from flask import Blueprint, jsonify

health_bp = Blueprint("health", __name__)


@health_bp.get("/health/live")
def live():
    return jsonify({"status": "ok"}), 200


@health_bp.get("/health/ready")
def ready():
    return jsonify({"status": "ok"}), 200
