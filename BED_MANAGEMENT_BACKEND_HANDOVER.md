# Bed Management Backend Handover

This document is for the bed-management backend team to integrate with the Calendar Helper Service.

## 1. Purpose

The bed-management backend should call Calendar Helper integration endpoints whenever it:
- creates a protocol/session slot
- updates/reschedules a slot
- cancels a slot

Calendar Helper is a timeline/helper service (not a booking engine).

## 2. Base URL and Auth

### Base path (v1)
- `/api/v1/calender`

### Integration endpoints (API key required)
- `POST /api/v1/calender/integration/slots`
- `PATCH /api/v1/calender/integration/slots`
- `POST /api/v1/calender/integration/slots/cancel`

### Required header
- `X-API-Key: <CALENDAR_API_KEY>`

### Content type
- `Content-Type: application/json`

## 3. Network Usage (same docker-compose stack)

From bed-management backend container, call calendar backend by service DNS:

```text
http://calendar-backend:5000/api/v1/calender
```

Recommended backend env vars:

```env
CALENDAR_BASE_URL=http://calendar-backend:5000/api/v1/calender
CALENDAR_API_KEY=replace_with_shared_secret
```

## 4. Time Policy (Important)

- Always send times in Bangladesh time with explicit offset: `+06:00`
- Example: `2026-04-22T16:00:00+06:00`
- Backend accepts naive datetime too, but naive is interpreted as `Asia/Dhaka`
- Best practice: always send explicit offset to avoid ambiguity

## 5. Identity Rule (Very Important)

### Preferred identity (recommended)
Use a stable `source_event_id` for each upstream slot.

### Fallback identity (only if source_event_id is missing)
All fields must be present:
- `patient_id`
- `bed_id`
- `protocol_id`
- `cycle_number`
- `day_number`
- `start_time`

If fallback fields are incomplete, API returns `400 VALIDATION_ERROR`.

## 6. Slot Create (Integration)

## Endpoint
`POST /api/v1/calender/integration/slots`

Supports:
- single object payload
- array payload (bulk create)

### Minimum required fields for timed slot
- `patient.name` (or `patient.label`)
- `bed.label`
- `protocol.name` (or `protocol.label`)
- `start_time`
- one of: `end_time` or `expected_end_time`

### Single create example (cURL)

```bash
curl -X POST "$CALENDAR_BASE_URL/integration/slots" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $CALENDAR_API_KEY" \
  -d '{
    "source_event_id": "bm-2026-04-22-bed03-1600",
    "patient": { "id": 101, "name": "Dilruba Begum" },
    "bed": { "id": 3, "label": "Bed-03" },
    "nurse": { "id": 17, "name": "Mehbuba" },
    "doctor": { "id": 9, "name": "Dr. Shahed Mehbub" },
    "protocol": { "id": 42, "name": "Hernia Removal Process" },
    "cycle_number": 3,
    "day_number": 2,
    "status": "scheduled",
    "start_time": "2026-04-22T16:00:00+06:00",
    "end_time": "2026-04-22T18:00:00+06:00",
    "raw_source_payload": { "source": "bed-management", "version": "v1" }
  }'
```

### Bulk create example (cURL)

```bash
curl -X POST "$CALENDAR_BASE_URL/integration/slots" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $CALENDAR_API_KEY" \
  -d '[
    {
      "source_event_id": "bm-2026-04-23-bed03-1600",
      "patient": { "id": 101, "name": "Dilruba Begum" },
      "bed": { "id": 3, "label": "Bed-03" },
      "protocol": { "id": 42, "name": "Hernia Removal Process" },
      "cycle_number": 3,
      "day_number": 3,
      "start_time": "2026-04-23T16:00:00+06:00",
      "end_time": "2026-04-23T18:00:00+06:00"
    },
    {
      "source_event_id": "bm-2026-04-24-bed03-1600",
      "patient": { "id": 101, "name": "Dilruba Begum" },
      "bed": { "id": 3, "label": "Bed-03" },
      "protocol": { "id": 42, "name": "Hernia Removal Process" },
      "cycle_number": 3,
      "day_number": 4,
      "start_time": "2026-04-24T16:00:00+06:00",
      "end_time": "2026-04-24T18:00:00+06:00"
    }
  ]'
```

### Success response (create)
- HTTP `201`
- Shape:

```json
{
  "count": 1,
  "items": [
    {
      "event_id": "69e84fca10a2d73219ccfe9b",
      "origin": "integration",
      "source_event_id": "bm-2026-04-22-bed03-1600",
      "status": "scheduled",
      "is_active": true,
      "is_cancelled": false,
      "time": {
        "start_time_bdt": "2026-04-22T16:00:00+06:00",
        "effective_end_time_bdt": "2026-04-22T18:00:00+06:00"
      }
    }
  ]
}
```

## 7. Slot Cancellation (Integration)

## Endpoint
`POST /api/v1/calender/integration/slots/cancel`

### Preferred cancel payload

```json
{
  "source_event_id": "bm-2026-04-22-bed03-1600"
}
```

### Fallback cancel payload (only if source_event_id unavailable)

```json
{
  "patient_id": 101,
  "bed_id": 3,
  "protocol_id": 42,
  "cycle_number": 3,
  "day_number": 2,
  "start_time": "2026-04-22T16:00:00+06:00"
}
```

### Cancel example (cURL)

```bash
curl -X POST "$CALENDAR_BASE_URL/integration/slots/cancel" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $CALENDAR_API_KEY" \
  -d '{
    "source_event_id": "bm-2026-04-22-bed03-1600"
  }'
```

### Success response (cancel)
- HTTP `200`
- Returns updated `item` with:
  - `is_cancelled: true`
  - `is_active: false`
  - `status: "cancelled"`

Note: cancelling an already-cancelled slot is safe; current cancelled item is returned.

## 8. Optional: Slot Update/Reschedule (Integration)

## Endpoint
`PATCH /api/v1/calender/integration/slots`

Use this when session time/status/details change.

Example:

```bash
curl -X PATCH "$CALENDAR_BASE_URL/integration/slots" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $CALENDAR_API_KEY" \
  -d '{
    "source_event_id": "bm-2026-04-22-bed03-1600",
    "start_time": "2026-04-22T16:30:00+06:00",
    "end_time": "2026-04-22T18:30:00+06:00",
    "status": "rescheduled"
  }'
```

## 9. Error Handling Contract

All errors are structured:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable message",
    "details": {}
  }
}
```

Common integration errors:

- `401 UNAUTHORIZED`
  - missing/wrong `X-API-Key`
- `400 VALIDATION_ERROR`
  - missing required payload fields, invalid datetime, incomplete composite identity
- `404 NOT_FOUND`
  - update/cancel target slot not found
- `409 SLOT_CONFLICT`
  - overlaps with active slot on same bed
- `409 DUPLICATE_SOURCE_EVENT_ID`
  - `source_event_id` already exists

## 10. Backend Implementation Template (Python / FastAPI service)

```python
import httpx
from typing import Any, Dict

CALENDAR_BASE_URL = "http://calendar-backend:5000/api/v1/calender"
CALENDAR_API_KEY = "replace_me"


class CalendarClient:
    def __init__(self) -> None:
        self._headers = {
            "Content-Type": "application/json",
            "X-API-Key": CALENDAR_API_KEY,
        }

    async def create_slot(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.post(
                f"{CALENDAR_BASE_URL}/integration/slots",
                headers=self._headers,
                json=payload,
            )
            res.raise_for_status()
            return res.json()

    async def cancel_slot(self, source_event_id: str) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            res = await client.post(
                f"{CALENDAR_BASE_URL}/integration/slots/cancel",
                headers=self._headers,
                json={"source_event_id": source_event_id},
            )
            res.raise_for_status()
            return res.json()
```

## 11. Integration Checklist

- [ ] `CALENDAR_BASE_URL` and `CALENDAR_API_KEY` configured in bed backend env
- [ ] every upstream slot gets stable `source_event_id`
- [ ] datetimes sent with `+06:00`
- [ ] create call on session creation
- [ ] patch call on session update/reschedule
- [ ] cancel call on session cancellation
- [ ] non-2xx responses logged with `error.code` and `error.message`

## 12. Quick Verification

Contracts endpoint:

```bash
curl "$CALENDAR_BASE_URL/contracts"
```

Health:

```bash
curl http://calendar-backend:5000/health/live
curl http://calendar-backend:5000/health/ready
```

