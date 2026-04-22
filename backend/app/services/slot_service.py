from __future__ import annotations

from copy import deepcopy
from datetime import UTC, date, datetime
from typing import Any

from bson import ObjectId
from flask import Request
from pymongo.errors import DuplicateKeyError

from app.db import get_db
from app.errors import ApiError
from app.time_utils import BDT, all_day_bounds, dt_to_iso, now_pair, parse_date_value, parse_datetime, to_utc_bdt

INACTIVE_STATUSES = {"cancelled", "canceled", "deleted"}


def _utc_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    else:
        dt = dt.astimezone(UTC)
    return dt.isoformat()


def _bdt_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(BDT).isoformat()


def _coerce_optional_int(value: Any, field_name: str) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ApiError(400, "VALIDATION_ERROR", f"{field_name} must be an integer")
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ApiError(400, "VALIDATION_ERROR", f"{field_name} must be an integer") from exc


def _coerce_optional_string(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        stripped = value.strip()
        return stripped if stripped else None
    return str(value)


def _pick_label(entity: dict[str, Any], fallback_keys: list[str], payload: dict[str, Any]) -> str | None:
    direct_candidates = [
        entity.get("label"),
        entity.get("name"),
        entity.get("full_name"),
        entity.get("bed_number"),
        entity.get("username"),
    ]

    first_name = _coerce_optional_string(entity.get("first_name"))
    last_name = _coerce_optional_string(entity.get("last_name"))
    if first_name or last_name:
        direct_candidates.append(" ".join(part for part in [first_name, last_name] if part))

    for key in fallback_keys:
        direct_candidates.append(payload.get(key))

    for candidate in direct_candidates:
        normalized = _coerce_optional_string(candidate)
        if normalized:
            return normalized

    return None


def _extract_entity(payload: dict[str, Any], key: str, required_label: bool = False) -> dict[str, Any]:
    fallback_map = {
        "patient": ["patient_name"],
        "bed": ["bed_label", "bed_number"],
        "nurse": ["nurse_name", "nurse_full_name"],
        "doctor": ["doctor_name", "doctor_full_name"],
        "protocol": ["protocol_name"],
    }

    raw = payload.get(key)
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ApiError(400, "VALIDATION_ERROR", f"{key} must be an object")

    entity_id = raw.get("id", payload.get(f"{key}_id"))
    label = _pick_label(raw, fallback_map.get(key, []), payload)

    if required_label and not label:
        raise ApiError(400, "VALIDATION_ERROR", f"{key}.label or {key}.name is required")

    return {
        "id": entity_id,
        "label": label,
    }


def _derive_bed_key(bed: dict[str, Any]) -> str:
    if bed.get("id") is not None:
        return f"id:{bed['id']}"
    return f"label:{(bed.get('label') or '').strip().lower()}"


def _deep_merge(base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _build_time_fields(payload: dict[str, Any]) -> dict[str, Any]:
    is_all_day = bool(payload.get("is_all_day", False))

    if is_all_day:
        start_date = parse_date_value(payload.get("all_day_start_date"), "all_day_start_date")
        end_date = parse_date_value(payload.get("all_day_end_date"), "all_day_end_date")
        start_bdt, end_bdt = all_day_bounds(start_date, end_date)
        start_utc, start_bdt = to_utc_bdt(start_bdt)
        end_utc, end_bdt = to_utc_bdt(end_bdt)

        return {
            "is_all_day": True,
            "all_day_start_date": start_date.isoformat(),
            "all_day_end_date": end_date.isoformat(),
            "start_at_utc": start_utc,
            "start_at_bdt": start_bdt,
            "end_at_utc": end_utc,
            "end_at_bdt": end_bdt,
            "expected_end_at_utc": end_utc,
            "expected_end_at_bdt": end_bdt,
            "effective_end_at_utc": end_utc,
            "effective_end_at_bdt": end_bdt,
        }

    start_raw = payload.get("start_time")
    if start_raw is None:
        raise ApiError(400, "VALIDATION_ERROR", "start_time is required for non all-day slots")

    start_dt = parse_datetime(start_raw, "start_time")
    end_raw = payload.get("end_time")
    expected_end_raw = payload.get("expected_end_time")

    end_dt = parse_datetime(end_raw, "end_time") if end_raw is not None else None
    expected_end_dt = (
        parse_datetime(expected_end_raw, "expected_end_time") if expected_end_raw is not None else None
    )

    if end_dt is None and expected_end_dt is None:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "Either end_time or expected_end_time is required for non all-day slots",
        )

    effective_end_dt = end_dt or expected_end_dt
    if effective_end_dt <= start_dt:
        raise ApiError(400, "VALIDATION_ERROR", "Slot end must be after start")

    start_utc, start_bdt = to_utc_bdt(start_dt)
    end_utc, end_bdt = to_utc_bdt(end_dt) if end_dt is not None else (None, None)
    expected_end_utc, expected_end_bdt = (
        to_utc_bdt(expected_end_dt) if expected_end_dt is not None else (None, None)
    )
    effective_end_utc, effective_end_bdt = to_utc_bdt(effective_end_dt)

    return {
        "is_all_day": False,
        "all_day_start_date": None,
        "all_day_end_date": None,
        "start_at_utc": start_utc,
        "start_at_bdt": start_bdt,
        "end_at_utc": end_utc,
        "end_at_bdt": end_bdt,
        "expected_end_at_utc": expected_end_utc,
        "expected_end_at_bdt": expected_end_bdt,
        "effective_end_at_utc": effective_end_utc,
        "effective_end_at_bdt": effective_end_bdt,
    }


def _status_is_active(status: str | None, is_cancelled: bool) -> bool:
    if is_cancelled:
        return False
    normalized = (status or "").strip().lower()
    return normalized not in INACTIVE_STATUSES


def _to_payload_like(slot: dict[str, Any]) -> dict[str, Any]:
    base = {
        "source_event_id": slot.get("source_event_id"),
        "patient": {
            "id": slot.get("patient", {}).get("id"),
            "label": slot.get("patient", {}).get("label"),
            "name": slot.get("patient", {}).get("label"),
        },
        "bed": {
            "id": slot.get("bed", {}).get("id"),
            "label": slot.get("bed", {}).get("label"),
        },
        "nurse": {
            "id": slot.get("nurse", {}).get("id"),
            "label": slot.get("nurse", {}).get("label"),
            "name": slot.get("nurse", {}).get("label"),
        },
        "doctor": {
            "id": slot.get("doctor", {}).get("id"),
            "label": slot.get("doctor", {}).get("label"),
            "name": slot.get("doctor", {}).get("label"),
        },
        "protocol": {
            "id": slot.get("protocol", {}).get("id"),
            "label": slot.get("protocol", {}).get("label"),
            "name": slot.get("protocol", {}).get("label"),
        },
        "cycle_number": slot.get("cycle_number"),
        "day_number": slot.get("day_number"),
        "status": slot.get("status"),
        "notes": slot.get("notes"),
        "extra_data": slot.get("extra_data"),
        "raw_source_payload": slot.get("raw_source_payload"),
        "is_all_day": slot.get("is_all_day", False),
        "all_day_start_date": slot.get("all_day_start_date"),
        "all_day_end_date": slot.get("all_day_end_date"),
        "start_time": dt_to_iso(slot.get("start_at_bdt")),
        "end_time": dt_to_iso(slot.get("end_at_bdt")),
        "expected_end_time": dt_to_iso(slot.get("expected_end_at_bdt")),
    }
    return base


def _normalize_slot_payload(
    incoming_payload: dict[str, Any],
    origin: str,
    existing_slot: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not isinstance(incoming_payload, dict):
        raise ApiError(400, "VALIDATION_ERROR", "payload must be an object")

    if existing_slot is not None:
        payload = _deep_merge(_to_payload_like(existing_slot), incoming_payload)
    else:
        payload = deepcopy(incoming_payload)

    patient = _extract_entity(payload, "patient", required_label=True)
    bed = _extract_entity(payload, "bed", required_label=True)
    protocol = _extract_entity(payload, "protocol", required_label=True)
    nurse = _extract_entity(payload, "nurse", required_label=False)
    doctor = _extract_entity(payload, "doctor", required_label=False)

    bed_key = _derive_bed_key(bed)
    if bed_key.endswith("label:"):
        raise ApiError(400, "VALIDATION_ERROR", "bed.label is required")

    cycle_number = _coerce_optional_int(payload.get("cycle_number"), "cycle_number")
    day_number = _coerce_optional_int(payload.get("day_number"), "day_number")

    status = _coerce_optional_string(payload.get("status")) or "scheduled"
    notes = _coerce_optional_string(payload.get("notes"))

    extra_data = payload.get("extra_data")
    if extra_data is not None and not isinstance(extra_data, dict):
        raise ApiError(400, "VALIDATION_ERROR", "extra_data must be an object when provided")

    time_fields = _build_time_fields(payload)

    source_event_id = _coerce_optional_string(payload.get("source_event_id"))

    now_utc, now_bdt = now_pair()
    event_id = existing_slot.get("event_id") if existing_slot else str(ObjectId())

    is_cancelled = bool(existing_slot.get("is_cancelled", False)) if existing_slot else False
    is_active = _status_is_active(status, is_cancelled)

    normalized = {
        "event_id": event_id,
        "origin": existing_slot.get("origin") if existing_slot else origin,
        "patient": patient,
        "bed": {
            **bed,
            "key": bed_key,
        },
        "nurse": nurse,
        "doctor": doctor,
        "protocol": protocol,
        "cycle_number": cycle_number,
        "day_number": day_number,
        "status": status,
        "notes": notes,
        "extra_data": extra_data,
        "raw_source_payload": payload.get("raw_source_payload"),
        "is_cancelled": is_cancelled,
        "is_active": is_active,
        "updated_at_utc": now_utc,
        "updated_at_bdt": now_bdt,
        **time_fields,
    }

    if is_cancelled:
        normalized["cancelled_at_utc"] = existing_slot.get("cancelled_at_utc") if existing_slot else now_utc
        normalized["cancelled_at_bdt"] = existing_slot.get("cancelled_at_bdt") if existing_slot else now_bdt
    else:
        normalized["cancelled_at_utc"] = None
        normalized["cancelled_at_bdt"] = None

    if existing_slot:
        normalized["_id"] = existing_slot["_id"]
        normalized["created_at_utc"] = existing_slot.get("created_at_utc")
        normalized["created_at_bdt"] = existing_slot.get("created_at_bdt")
    else:
        normalized["created_at_utc"] = now_utc
        normalized["created_at_bdt"] = now_bdt

    if source_event_id is not None:
        normalized["source_event_id"] = source_event_id
    else:
        normalized.pop("source_event_id", None)

    return normalized


def _find_conflict(slot_doc: dict[str, Any], exclude_event_id: str | None = None) -> dict[str, Any] | None:
    if not slot_doc.get("is_active", True):
        return None

    db = get_db()
    query: dict[str, Any] = {
        "bed.key": slot_doc["bed"]["key"],
        "is_active": True,
        "start_at_utc": {"$lt": slot_doc["effective_end_at_utc"]},
        "effective_end_at_utc": {"$gt": slot_doc["start_at_utc"]},
    }

    if exclude_event_id:
        query["event_id"] = {"$ne": exclude_event_id}

    return db.slots.find_one(query)


def _ensure_no_conflict(slot_doc: dict[str, Any], exclude_event_id: str | None = None) -> None:
    conflict = _find_conflict(slot_doc, exclude_event_id=exclude_event_id)
    if conflict is None:
        return

    raise ApiError(
        409,
        "SLOT_CONFLICT",
        "Slot overlaps an active slot for the same bed",
        details={"conflicting_event_id": conflict.get("event_id")},
    )


def _write_audit(
    event_id: str,
    action: str,
    source: str,
    before: dict[str, Any] | None,
    after: dict[str, Any] | None,
) -> None:
    db = get_db()
    now_utc, now_bdt = now_pair()

    db.slot_audits.insert_one(
        {
            "event_id": event_id,
            "action": action,
            "source": source,
            "before": before,
            "after": after,
            "created_at_utc": now_utc,
            "created_at_bdt": now_bdt,
        }
    )


def _serialize_slot(slot: dict[str, Any], include_raw: bool = False) -> dict[str, Any]:
    start_utc = slot.get("start_at_utc") or slot.get("start_at_bdt")
    end_utc = slot.get("end_at_utc") or slot.get("end_at_bdt")
    expected_end_utc = slot.get("expected_end_at_utc") or slot.get("expected_end_at_bdt")
    effective_end_utc = slot.get("effective_end_at_utc") or slot.get("effective_end_at_bdt")
    created_utc = slot.get("created_at_utc") or slot.get("created_at_bdt")
    updated_utc = slot.get("updated_at_utc") or slot.get("updated_at_bdt")
    cancelled_utc = slot.get("cancelled_at_utc") or slot.get("cancelled_at_bdt")

    payload = {
        "event_id": slot.get("event_id"),
        "origin": slot.get("origin"),
        "source_event_id": slot.get("source_event_id"),
        "status": slot.get("status"),
        "is_active": slot.get("is_active", True),
        "is_cancelled": slot.get("is_cancelled", False),
        "is_all_day": slot.get("is_all_day", False),
        "patient": slot.get("patient"),
        "bed": slot.get("bed"),
        "nurse": slot.get("nurse"),
        "doctor": slot.get("doctor"),
        "protocol": slot.get("protocol"),
        "cycle_number": slot.get("cycle_number"),
        "day_number": slot.get("day_number"),
        "notes": slot.get("notes"),
        "extra_data": slot.get("extra_data"),
        "time": {
            "start_time_utc": _utc_iso(start_utc),
            "start_time_bdt": _bdt_iso(start_utc),
            "end_time_utc": _utc_iso(end_utc),
            "end_time_bdt": _bdt_iso(end_utc),
            "expected_end_time_utc": _utc_iso(expected_end_utc),
            "expected_end_time_bdt": _bdt_iso(expected_end_utc),
            "effective_end_time_utc": _utc_iso(effective_end_utc),
            "effective_end_time_bdt": _bdt_iso(effective_end_utc),
            "all_day_start_date": slot.get("all_day_start_date"),
            "all_day_end_date": slot.get("all_day_end_date"),
        },
        "created_at_utc": _utc_iso(created_utc),
        "created_at_bdt": _bdt_iso(created_utc),
        "updated_at_utc": _utc_iso(updated_utc),
        "updated_at_bdt": _bdt_iso(updated_utc),
        "cancelled_at_utc": _utc_iso(cancelled_utc),
        "cancelled_at_bdt": _bdt_iso(cancelled_utc),
    }

    if include_raw:
        payload["raw_source_payload"] = slot.get("raw_source_payload")

    return payload


def _require_object_id(event_id: str) -> str:
    if not event_id or not isinstance(event_id, str):
        raise ApiError(400, "VALIDATION_ERROR", "event_id is required")
    return event_id


def _find_slot_or_404(event_id: str) -> dict[str, Any]:
    db = get_db()
    slot = db.slots.find_one({"event_id": event_id})
    if slot is None:
        raise ApiError(404, "NOT_FOUND", "Slot not found")
    return slot


def _find_integration_slot_by_identity(identity_payload: dict[str, Any]) -> dict[str, Any]:
    db = get_db()

    source_event_id = _coerce_optional_string(identity_payload.get("source_event_id"))
    if source_event_id:
        slot = db.slots.find_one({"origin": "integration", "source_event_id": source_event_id})
        if slot is None:
            raise ApiError(404, "NOT_FOUND", "Integration slot not found by source_event_id")
        return slot

    patient_id = identity_payload.get("patient_id")
    bed_id = identity_payload.get("bed_id")
    protocol_id = identity_payload.get("protocol_id")
    patient_obj = identity_payload.get("patient")
    bed_obj = identity_payload.get("bed")
    protocol_obj = identity_payload.get("protocol")

    if patient_id is None and isinstance(patient_obj, dict):
        patient_id = patient_obj.get("id")
    if bed_id is None and isinstance(bed_obj, dict):
        bed_id = bed_obj.get("id")
    if protocol_id is None and isinstance(protocol_obj, dict):
        protocol_id = protocol_obj.get("id")
    cycle_number = _coerce_optional_int(identity_payload.get("cycle_number"), "cycle_number")
    day_number = _coerce_optional_int(identity_payload.get("day_number"), "day_number")
    start_time = identity_payload.get("start_time")

    missing = []
    if patient_id is None:
        missing.append("patient_id")
    if bed_id is None:
        missing.append("bed_id")
    if protocol_id is None:
        missing.append("protocol_id")
    if cycle_number is None:
        missing.append("cycle_number")
    if day_number is None:
        missing.append("day_number")
    if start_time is None:
        missing.append("start_time")

    if missing:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "source_event_id is missing and composite identity fields are incomplete",
            details={"required_fields": missing},
        )

    start_dt = parse_datetime(start_time, "start_time")
    start_utc, _ = to_utc_bdt(start_dt)

    query = {
        "origin": "integration",
        "patient.id": patient_id,
        "bed.id": bed_id,
        "protocol.id": protocol_id,
        "cycle_number": cycle_number,
        "day_number": day_number,
        "start_at_utc": start_utc,
    }

    slot = db.slots.find_one(query)
    if slot is None:
        raise ApiError(404, "NOT_FOUND", "Integration slot not found by composite identity")

    return slot


def create_slots(payloads: list[dict[str, Any]], origin: str, source: str) -> list[dict[str, Any]]:
    db = get_db()
    results: list[dict[str, Any]] = []

    for payload in payloads:
        slot_doc = _normalize_slot_payload(payload, origin=origin)
        _ensure_no_conflict(slot_doc)

        try:
            db.slots.insert_one(slot_doc)
        except DuplicateKeyError as exc:
            raise ApiError(
                409,
                "DUPLICATE_SOURCE_EVENT_ID",
                "source_event_id already exists",
            ) from exc
        _write_audit(slot_doc["event_id"], "create", source, before=None, after=slot_doc)
        results.append(_serialize_slot(slot_doc))

    return results


def update_integration_slot(payload: dict[str, Any]) -> dict[str, Any]:
    db = get_db()
    current_slot = _find_integration_slot_by_identity(payload)
    updated_doc = _normalize_slot_payload(payload, origin="integration", existing_slot=current_slot)

    _ensure_no_conflict(updated_doc, exclude_event_id=current_slot["event_id"])

    try:
        db.slots.replace_one({"_id": current_slot["_id"]}, updated_doc)
    except DuplicateKeyError as exc:
        raise ApiError(
            409,
            "DUPLICATE_SOURCE_EVENT_ID",
            "source_event_id already exists",
        ) from exc
    _write_audit(current_slot["event_id"], "update", "integration_api", before=current_slot, after=updated_doc)

    return _serialize_slot(updated_doc)


def cancel_integration_slot(payload: dict[str, Any]) -> dict[str, Any]:
    db = get_db()
    current_slot = _find_integration_slot_by_identity(payload)

    if current_slot.get("is_cancelled"):
        return _serialize_slot(current_slot)

    now_utc, now_bdt = now_pair()
    updated = deepcopy(current_slot)
    updated["is_cancelled"] = True
    updated["is_active"] = False
    updated["status"] = "cancelled"
    updated["cancelled_at_utc"] = now_utc
    updated["cancelled_at_bdt"] = now_bdt
    updated["updated_at_utc"] = now_utc
    updated["updated_at_bdt"] = now_bdt

    db.slots.replace_one({"_id": current_slot["_id"]}, updated)
    _write_audit(current_slot["event_id"], "cancel", "integration_api", before=current_slot, after=updated)

    return _serialize_slot(updated)


def create_manual_slot(payload: dict[str, Any]) -> dict[str, Any]:
    created = create_slots([payload], origin="manual", source="manual_ui")
    return created[0]


def update_manual_slot(event_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    db = get_db()
    _require_object_id(event_id)
    current_slot = _find_slot_or_404(event_id)

    if current_slot.get("origin") != "manual":
        raise ApiError(403, "FORBIDDEN", "Only manual-origin slots can be updated through manual endpoints")

    updated_doc = _normalize_slot_payload(payload, origin="manual", existing_slot=current_slot)
    _ensure_no_conflict(updated_doc, exclude_event_id=current_slot["event_id"])

    db.slots.replace_one({"_id": current_slot["_id"]}, updated_doc)
    _write_audit(current_slot["event_id"], "update", "manual_ui", before=current_slot, after=updated_doc)

    return _serialize_slot(updated_doc)


def cancel_manual_slot(event_id: str) -> dict[str, Any]:
    db = get_db()
    _require_object_id(event_id)
    current_slot = _find_slot_or_404(event_id)

    if current_slot.get("origin") != "manual":
        raise ApiError(403, "FORBIDDEN", "Only manual-origin slots can be cancelled through manual endpoints")

    if current_slot.get("is_cancelled"):
        return _serialize_slot(current_slot)

    now_utc, now_bdt = now_pair()
    updated = deepcopy(current_slot)
    updated["is_cancelled"] = True
    updated["is_active"] = False
    updated["status"] = "cancelled"
    updated["cancelled_at_utc"] = now_utc
    updated["cancelled_at_bdt"] = now_bdt
    updated["updated_at_utc"] = now_utc
    updated["updated_at_bdt"] = now_bdt

    db.slots.replace_one({"_id": current_slot["_id"]}, updated)
    _write_audit(current_slot["event_id"], "cancel", "manual_ui", before=current_slot, after=updated)

    return _serialize_slot(updated)


def list_slots(request_args: Any) -> list[dict[str, Any]]:
    db = get_db()
    window_start = request_args.get("window_start")
    window_end = request_args.get("window_end")

    if not window_start or not window_end:
        raise ApiError(400, "VALIDATION_ERROR", "window_start and window_end are required")

    window_start_dt = parse_datetime(window_start, "window_start")
    window_end_dt = parse_datetime(window_end, "window_end")
    window_start_utc, _ = to_utc_bdt(window_start_dt)
    window_end_utc, _ = to_utc_bdt(window_end_dt)

    if window_end_utc <= window_start_utc:
        raise ApiError(400, "VALIDATION_ERROR", "window_end must be after window_start")

    query: dict[str, Any] = {
        "start_at_utc": {"$lt": window_end_utc},
        "effective_end_at_utc": {"$gt": window_start_utc},
    }

    filter_map = {
        "bed": "bed.label",
        "nurse": "nurse.label",
        "doctor": "doctor.label",
        "protocol": "protocol.label",
        "patient": "patient.label",
    }

    for arg_name, field_name in filter_map.items():
        raw_value = _coerce_optional_string(request_args.get(arg_name))
        if raw_value:
            query[field_name] = {"$regex": raw_value, "$options": "i"}

    status_filter = _coerce_optional_string(request_args.get("status"))
    if status_filter:
        statuses = [item.strip() for item in status_filter.split(",") if item.strip()]
        query["status"] = {"$in": statuses}

    text_query = _coerce_optional_string(request_args.get("q"))
    if text_query:
        query["$text"] = {"$search": text_query}

    slots = list(db.slots.find(query).sort("start_at_utc", 1))
    return [_serialize_slot(slot) for slot in slots]


def get_slot_detail(event_id: str) -> dict[str, Any]:
    _require_object_id(event_id)
    slot = _find_slot_or_404(event_id)
    return _serialize_slot(slot, include_raw=True)


def parse_payload_list(request: Request) -> list[dict[str, Any]]:
    payload = request.get_json(silent=True)
    if payload is None:
        raise ApiError(400, "VALIDATION_ERROR", "JSON body is required")

    if isinstance(payload, list):
        if not payload:
            raise ApiError(400, "VALIDATION_ERROR", "Payload list cannot be empty")
        return payload

    if isinstance(payload, dict):
        return [payload]

    raise ApiError(400, "VALIDATION_ERROR", "Payload must be an object or array of objects")


def parse_payload_object(request: Request) -> dict[str, Any]:
    payload = request.get_json(silent=True)
    if payload is None or not isinstance(payload, dict):
        raise ApiError(400, "VALIDATION_ERROR", "JSON object body is required")
    return payload
