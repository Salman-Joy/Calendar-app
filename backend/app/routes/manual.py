from flask import Blueprint, jsonify, request

from app.services.slot_service import (
    cancel_manual_slot,
    create_manual_slot,
    parse_payload_object,
    update_manual_slot,
)

manual_bp = Blueprint("manual", __name__)


@manual_bp.post("/slots")
def create_slot():
    payload = parse_payload_object(request)
    item = create_manual_slot(payload)
    return jsonify({"item": item}), 201


@manual_bp.patch("/slots/<event_id>")
def update_slot(event_id: str):
    payload = parse_payload_object(request)
    item = update_manual_slot(event_id, payload)
    return jsonify({"item": item}), 200


@manual_bp.post("/slots/<event_id>/cancel")
def cancel_slot(event_id: str):
    item = cancel_manual_slot(event_id)
    return jsonify({"item": item}), 200
