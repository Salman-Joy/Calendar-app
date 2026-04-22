from flask import Blueprint, jsonify, request

from app.auth import require_api_key
from app.services.slot_service import (
    cancel_integration_slot,
    create_slots,
    parse_payload_list,
    parse_payload_object,
    update_integration_slot,
)

integration_bp = Blueprint("integration", __name__)


@integration_bp.post("/slots")
@require_api_key
def create_integration_slots():
    payloads = parse_payload_list(request)
    items = create_slots(payloads, origin="integration", source="integration_api")
    return jsonify({"count": len(items), "items": items}), 201


@integration_bp.patch("/slots")
@require_api_key
def patch_integration_slot():
    payload = parse_payload_object(request)
    item = update_integration_slot(payload)
    return jsonify({"item": item}), 200


@integration_bp.post("/slots/cancel")
@require_api_key
def cancel_slot():
    payload = parse_payload_object(request)
    item = cancel_integration_slot(payload)
    return jsonify({"item": item}), 200
