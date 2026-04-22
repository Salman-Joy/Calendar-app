from __future__ import annotations

from flask import Flask, current_app
from pymongo import ASCENDING, MongoClient, TEXT

try:
    import mongomock
except Exception:  # pragma: no cover
    mongomock = None


def _create_indexes(db) -> None:
    slots = db.slots
    slot_audits = db.slot_audits

    slots.create_index([("event_id", ASCENDING)], unique=True)
    slots.create_index([("start_at_utc", ASCENDING), ("effective_end_at_utc", ASCENDING)])
    slots.create_index(
        [
            ("bed.key", ASCENDING),
            ("is_active", ASCENDING),
            ("start_at_utc", ASCENDING),
            ("effective_end_at_utc", ASCENDING),
        ]
    )
    slots.create_index(
        [
            ("patient.id", ASCENDING),
            ("bed.id", ASCENDING),
            ("protocol.id", ASCENDING),
            ("cycle_number", ASCENDING),
            ("day_number", ASCENDING),
            ("start_at_utc", ASCENDING),
        ]
    )
    slots.create_index([("source_event_id", ASCENDING)], unique=True, sparse=True)
    try:
        slots.create_index(
            [
                ("patient.label", TEXT),
                ("protocol.label", TEXT),
                ("bed.label", TEXT),
                ("nurse.label", TEXT),
                ("doctor.label", TEXT),
            ]
        )
    except Exception:
        # Text index support differs across test doubles (e.g. mongomock).
        pass

    slot_audits.create_index([("event_id", ASCENDING), ("created_at_utc", ASCENDING)])


def init_db(app: Flask) -> None:
    settings = app.config["SETTINGS"]

    if settings.use_mongomock:
        if mongomock is None:
            raise RuntimeError("USE_MONGOMOCK is enabled but mongomock is not installed.")
        client = mongomock.MongoClient(tz_aware=True)
    else:
        client = MongoClient(settings.mongo_uri, tz_aware=True)

    db = client[settings.mongo_db_name]
    app.extensions["mongo_client"] = client
    app.extensions["mongo_db"] = db

    _create_indexes(db)


def get_db():
    return current_app.extensions["mongo_db"]
