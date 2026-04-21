# Backup & Restore Runbook

## Backup (PostgreSQL)

```bash
pg_dump --format=custom --no-owner --no-privileges \
  --dbname="postgresql://calendar:calendar@<host>:5432/calendar" \
  --file="calendar_$(date +%Y%m%d_%H%M%S).dump"
```

## Restore

```bash
createdb -h <host> -U calendar calendar_restored
pg_restore --clean --if-exists --no-owner --no-privileges \
  --dbname="postgresql://calendar:calendar@<host>:5432/calendar_restored" \
  calendar_YYYYMMDD_HHMMSS.dump
```

## Validation Checklist

1. Run migrations against restored DB.
2. Check `bookings` row count and sample overlap query.
3. Verify API readiness endpoint and create/read booking flow.
4. Validate GIST exclusion constraint on `bookings_no_overlap`.
