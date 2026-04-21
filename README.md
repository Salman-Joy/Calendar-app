# Calendar Booking Platform

Google Calendar-like booking platform with:

- **Backend:** FastAPI + SQLAlchemy + Alembic + PostgreSQL
- **Frontend:** React + Vite + TypeScript + Material UI + FullCalendar
- **Core behavior:** strict no-overlap booking, date-range availability search, weekly availability rules, exception windows, recurrence editing, API-key access, idempotent booking API.

## Architecture

### Backend modules

- `app/api`: HTTP routes and request dependencies
- `app/domain`: SQLAlchemy models and enums
- `app/repositories`: DB access abstraction
- `app/services`: booking/availability/business logic
- `app/policies`: booking policy constraints
- `app/observability`: Prometheus metrics + tracing hooks

### Frontend modules

- `src/features/calendar`: day/week/month timeline
- `src/features/bookings`: booking create/update UI
- `src/features/availability`: range search + rule/exception editor
- `src/features/apiKeys`: API key lifecycle panel
- `src/features/series`: recurrence patch controls

## API Surface (v1)

- `POST /v1/api-keys`
- `POST /v1/api-keys/{id}/rotate`
- `DELETE /v1/api-keys/{id}`
- `POST /v1/calendars`
- `GET /v1/calendars`
- `PATCH /v1/calendars/{id}`
- `PUT /v1/availability/calendars/{id}/rules`
- `PUT /v1/availability/calendars/{id}/exceptions`
- `GET /v1/availability/search`
- `POST /v1/bookings` (`Idempotency-Key` required)
- `GET /v1/bookings`
- `PATCH /v1/bookings/{id}` (optimistic versioning)
- `POST /v1/bookings/{id}/cancel`
- `PATCH /v1/series/{id}` (`scope=single|future|all`)

## Local Run

### With Docker Compose

```bash
docker compose up --build
```

- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`
- OpenAPI: `http://localhost:8000/v1/openapi.json`

### Backend only

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e .[dev]
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend only

```bash
cd frontend
npm install
npm run dev
```

## Migrations

Initial migration lives in `backend/migrations/versions/20260420_0001_init.py` and includes:

- Postgres `btree_gist` extension enablement
- `tstzrange` booking window column
- GIST exclusion constraint to enforce no overlap for confirmed bookings

## Reliability / Ops Assets

- Health probes: `/health/live`, `/health/ready`
- Metrics: `/metrics`
- Backup/restore runbook: `docs/backup_restore_runbook.md`
- SLO baseline: `docs/slo_dashboard.md`
