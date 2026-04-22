from flask import Blueprint, jsonify

from app.contracts import get_contracts

contracts_bp = Blueprint("contracts", __name__)


@contracts_bp.get("/contracts")
def contracts():
    return jsonify(get_contracts()), 200
