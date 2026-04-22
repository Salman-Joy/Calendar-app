from flask import Blueprint, jsonify, request

from app.services.slot_service import get_slot_detail, list_slots

slots_bp = Blueprint("slots", __name__)


@slots_bp.get("/slots")
def get_slots():
    items = list_slots(request.args)
    return jsonify({"count": len(items), "items": items}), 200


@slots_bp.get("/slots/<event_id>")
def get_slot(event_id: str):
    item = get_slot_detail(event_id)
    return jsonify({"item": item}), 200
