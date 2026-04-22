# Calendar App (Bed-Management Helper)

Lightweight Google Calendar-style timeline service for bed-management integration.

## Stack

- Backend: Flask + MongoDB
- Frontend: React + TypeScript + FullCalendar
- Deployment: Docker Compose
- Time policy: Bangladesh time (`Asia/Dhaka`) for ingest/display, with UTC also returned in APIs

## Core V1 Capabilities

- Service-to-service slot ingest with API key (`X-API-Key`)
- Manual internal slot create/edit/cancel from UI
- Overlap protection per bed (`409 SLOT_CONFLICT`)
- Soft-cancel semantics with audit trail
- Month/Week/Day calendar views
- Filter + search (Bed/Nurse/Doctor/Protocol/Patient/Status + text)

## API Overview

- `POST /api/v1/calender/integration/slots` (API key required)
- `PATCH /api/v1/calender/integration/slots` (API key required)
- `POST /api/v1/calender/integration/slots/cancel` (API key required)
- `POST /api/v1/calender/manual/slots`
- `PATCH /api/v1/calender/manual/slots/{event_id}`
- `POST /api/v1/calender/manual/slots/{event_id}/cancel`
- `GET /api/v1/calender/slots?window_start=...&window_end=...`
- `GET /api/v1/calender/slots/{event_id}`
- `GET /api/v1/calender/contracts` (full backend request/response contract catalog)
- `GET /health/live`
- `GET /health/ready`

## Request/Response Structures

Use this endpoint to inspect backend request and response structures for all APIs:

```bash
curl http://localhost:5000/api/v1/calender/contracts
```

This contract catalog includes:
- Endpoint-wise request body/query structure
- Required vs optional fields
- Response shapes
- Error response shape and common error codes
- Time policy (BDT/UTC behavior)

## Required Input Fields (timed slots)

- `patient.name`
- `bed.label`
- `protocol.name`
- `start_time`
- `end_time` or `expected_end_time`

All-day slots:

- `is_all_day=true`
- `all_day_start_date`
- `all_day_end_date`

## Local Run (Docker Compose)

```bash
docker compose up --build
```

Endpoints:

- Frontend: `http://localhost:5173`
- Backend: `http://localhost:5000`

## Environment

Backend env sample: [`backend/.env.example`](backend/.env.example)

Frontend env sample: [`frontend/.env.example`](frontend/.env.example)

## Test Plan Coverage (Backend)

- Unit tests for datetime handling, identity matching, overlap policy
- Integration tests for ingest/update/cancel/manual/list/filter/conflict
- Contract tests for error shape and BDT+UTC response fields

Run (after installing backend dependencies):

```bash
cd backend
python3 -m pytest -q
```

## Sample Minimal Integration Payload

```json
{
  "source_event_id": "src-1",
  "patient": { "id": 2, "name": "Halima Begum" },
  "bed": { "id": 2, "label": "BED-02" },
  "nurse": { "id": 4, "name": "Nahar Fatema" },
  "doctor": { "id": 3, "name": "Dr. Karim" },
  "protocol": { "id": 7, "name": "Lung Protocol" },
  "start_time": "2026-04-20T10:00:00",
  "end_time": "2026-04-20T12:00:00",
  "cycle_number": 1,
  "day_number": 1,
  "status": "scheduled",
  "extra_data": { "assigned_by": "bed-management-service" }
}
```
