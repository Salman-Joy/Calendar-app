from __future__ import annotations

from copy import deepcopy


CONTRACTS = {
    "version": "v1",
    "time_policy": {
        "ingest": "Accepts ISO datetimes with timezone offset or naive datetime values.",
        "naive_interpretation": "Naive datetimes are interpreted as Asia/Dhaka.",
        "storage": "Backend stores normalized UTC and BDT fields.",
        "response": "Read APIs return both UTC and BDT timestamps.",
    },
    "error_shape": {
        "description": "All structured API errors return this format.",
        "response": {
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Human-readable error message",
                "details": {"field": "optional, context-specific"},
            }
        },
    },
    "common_types": {
        "entity_ref": {
            "type": "object",
            "description": "Entity id+label shape used by patient/bed/nurse/doctor/protocol.",
            "fields": {
                "id": {"type": "integer|string|null", "required": False},
                "name": {"type": "string|null", "required": False},
                "label": {"type": "string|null", "required": False},
            },
        },
        "slot_response_item": {
            "type": "object",
            "fields": {
                "event_id": {"type": "string", "required": True},
                "origin": {"type": "integration|manual", "required": True},
                "source_event_id": {"type": "string|null", "required": False},
                "status": {"type": "string", "required": True},
                "is_active": {"type": "boolean", "required": True},
                "is_cancelled": {"type": "boolean", "required": True},
                "is_all_day": {"type": "boolean", "required": True},
                "patient": {"$ref": "#/common_types/entity_ref", "required": True},
                "bed": {"$ref": "#/common_types/entity_ref", "required": True},
                "nurse": {"$ref": "#/common_types/entity_ref", "required": True},
                "doctor": {"$ref": "#/common_types/entity_ref", "required": True},
                "protocol": {"$ref": "#/common_types/entity_ref", "required": True},
                "cycle_number": {"type": "integer|null", "required": False},
                "day_number": {"type": "integer|null", "required": False},
                "notes": {"type": "string|null", "required": False},
                "extra_data": {"type": "object|null", "required": False},
                "time": {
                    "type": "object",
                    "required": True,
                    "fields": {
                        "start_time_utc": {"type": "string|null"},
                        "start_time_bdt": {"type": "string|null"},
                        "end_time_utc": {"type": "string|null"},
                        "end_time_bdt": {"type": "string|null"},
                        "expected_end_time_utc": {"type": "string|null"},
                        "expected_end_time_bdt": {"type": "string|null"},
                        "effective_end_time_utc": {"type": "string|null"},
                        "effective_end_time_bdt": {"type": "string|null"},
                        "all_day_start_date": {"type": "string|null"},
                        "all_day_end_date": {"type": "string|null"},
                    },
                },
                "created_at_utc": {"type": "string", "required": True},
                "created_at_bdt": {"type": "string", "required": True},
                "updated_at_utc": {"type": "string", "required": True},
                "updated_at_bdt": {"type": "string", "required": True},
                "cancelled_at_utc": {"type": "string|null", "required": False},
                "cancelled_at_bdt": {"type": "string|null", "required": False},
            },
        },
    },
    "endpoints": {
        "POST /api/v1/calender/integration/slots": {
            "auth": "X-API-Key header required",
            "description": "Create one or many integration-origin slots.",
            "request": {
                "type": "object|array<object>",
                "slot_fields": {
                    "source_event_id": {"type": "string", "required": False},
                    "patient": {"$ref": "#/common_types/entity_ref", "required": True},
                    "bed": {"$ref": "#/common_types/entity_ref", "required": True},
                    "nurse": {"$ref": "#/common_types/entity_ref", "required": False},
                    "doctor": {"$ref": "#/common_types/entity_ref", "required": False},
                    "protocol": {"$ref": "#/common_types/entity_ref", "required": True},
                    "cycle_number": {"type": "integer", "required": False},
                    "day_number": {"type": "integer", "required": False},
                    "status": {"type": "string", "required": False},
                    "notes": {"type": "string", "required": False},
                    "extra_data": {"type": "object", "required": False},
                    "raw_source_payload": {"type": "object", "required": False},
                    "is_all_day": {"type": "boolean", "required": False},
                    "all_day_start_date": {"type": "YYYY-MM-DD", "required_if": "is_all_day=true"},
                    "all_day_end_date": {"type": "YYYY-MM-DD", "required_if": "is_all_day=true"},
                    "start_time": {"type": "ISO datetime", "required_if": "is_all_day=false"},
                    "end_time": {"type": "ISO datetime|null", "required": False},
                    "expected_end_time": {"type": "ISO datetime|null", "required": False},
                },
                "rules": [
                    "Timed slots require start_time and either end_time or expected_end_time.",
                    "All-day slots require is_all_day=true plus all_day_start_date and all_day_end_date.",
                    "Required labels: patient.name|patient.label, bed.label, protocol.name|protocol.label.",
                ],
            },
            "response": {
                "201": {
                    "count": 1,
                    "items": [{"$ref": "#/common_types/slot_response_item"}],
                }
            },
            "errors": ["401 UNAUTHORIZED", "409 SLOT_CONFLICT", "409 DUPLICATE_SOURCE_EVENT_ID", "400 VALIDATION_ERROR"],
        },
        "PATCH /api/v1/calender/integration/slots": {
            "auth": "X-API-Key header required",
            "description": "Update an integration-origin slot.",
            "request": {
                "identity_priority": [
                    "source_event_id",
                    "patient_id + bed_id + protocol_id + cycle_number + day_number + start_time",
                ],
                "payload": "Same slot fields as create request; partial updates are supported.",
            },
            "response": {"200": {"item": {"$ref": "#/common_types/slot_response_item"}}},
            "errors": ["401 UNAUTHORIZED", "404 NOT_FOUND", "409 SLOT_CONFLICT", "409 DUPLICATE_SOURCE_EVENT_ID", "400 VALIDATION_ERROR"],
        },
        "POST /api/v1/calender/integration/slots/cancel": {
            "auth": "X-API-Key header required",
            "description": "Soft-cancel an integration-origin slot.",
            "request": {
                "identity_priority": [
                    "source_event_id",
                    "patient_id + bed_id + protocol_id + cycle_number + day_number + start_time",
                ]
            },
            "response": {"200": {"item": {"$ref": "#/common_types/slot_response_item"}}},
            "errors": ["401 UNAUTHORIZED", "404 NOT_FOUND", "400 VALIDATION_ERROR"],
        },
        "POST /api/v1/calender/manual/slots": {
            "auth": "No auth in v1 (internal-only deployment expected)",
            "description": "Create a manual-origin slot.",
            "request": {"type": "object", "payload": "Same slot fields as integration create"},
            "response": {"201": {"item": {"$ref": "#/common_types/slot_response_item"}}},
            "errors": ["409 SLOT_CONFLICT", "400 VALIDATION_ERROR"],
        },
        "PATCH /api/v1/calender/manual/slots/{event_id}": {
            "auth": "No auth in v1 (internal-only deployment expected)",
            "description": "Update a manual-origin slot by internal event_id.",
            "request": {"type": "object", "payload": "Partial or full slot fields"},
            "response": {"200": {"item": {"$ref": "#/common_types/slot_response_item"}}},
            "errors": ["403 FORBIDDEN", "404 NOT_FOUND", "409 SLOT_CONFLICT", "400 VALIDATION_ERROR"],
        },
        "POST /api/v1/calender/manual/slots/{event_id}/cancel": {
            "auth": "No auth in v1 (internal-only deployment expected)",
            "description": "Soft-cancel a manual-origin slot by event_id.",
            "request": {"type": "none"},
            "response": {"200": {"item": {"$ref": "#/common_types/slot_response_item"}}},
            "errors": ["403 FORBIDDEN", "404 NOT_FOUND"],
        },
        "GET /api/v1/calender/slots": {
            "auth": "none",
            "description": "List slots by time window and optional filters.",
            "query": {
                "window_start": {"type": "ISO datetime", "required": True},
                "window_end": {"type": "ISO datetime", "required": True},
                "bed": {"type": "string", "required": False},
                "nurse": {"type": "string", "required": False},
                "doctor": {"type": "string", "required": False},
                "protocol": {"type": "string", "required": False},
                "patient": {"type": "string", "required": False},
                "status": {"type": "string|csv", "required": False},
                "q": {"type": "string", "required": False},
            },
            "response": {"200": {"count": 1, "items": [{"$ref": "#/common_types/slot_response_item"}]}},
            "errors": ["400 VALIDATION_ERROR"],
        },
        "GET /api/v1/calender/slots/{event_id}": {
            "auth": "none",
            "description": "Get one slot detail.",
            "response": {"200": {"item": {"$ref": "#/common_types/slot_response_item", "includes": "raw_source_payload"}}},
            "errors": ["404 NOT_FOUND", "400 VALIDATION_ERROR"],
        },
        "GET /health/live": {
            "auth": "none",
            "response": {"200": {"status": "ok"}},
        },
        "GET /health/ready": {
            "auth": "none",
            "response": {"200": {"status": "ok"}},
        },
        "GET /api/v1/calender/contracts": {
            "auth": "none",
            "description": "Returns this contract catalog.",
        },
    },
}


def get_contracts() -> dict:
    return deepcopy(CONTRACTS)
