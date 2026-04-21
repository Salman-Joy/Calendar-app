import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { LoadingButton } from "@mui/lab";
import { Alert, Box, Chip, MenuItem, Paper, Stack, TextField, Typography } from "@mui/material";
import { DateTime } from "luxon";
import { useEffect, useMemo, useState } from "react";

import { api } from "../lib/api";
import type { AvailabilitySlot, Booking } from "../lib/types";
import { SlotFinder } from "../features/availability/SlotFinder";
import { BookingDrawer } from "../features/bookings/BookingDrawer";
import { CalendarBoard } from "../features/calendar/CalendarBoard";

export function DashboardPage() {
  const queryClient = useQueryClient();
  const [selectedCalendarId, setSelectedCalendarId] = useState("");
  const [rangeFrom, setRangeFrom] = useState(DateTime.now().startOf("week").toUTC().toISO() ?? "");
  const [rangeTo, setRangeTo] = useState(DateTime.now().endOf("week").toUTC().toISO() ?? "");
  const [selectedSlot, setSelectedSlot] = useState<{ startAt: string; endAt: string; isAllDay: boolean } | null>(null);
  const [availabilitySlots, setAvailabilitySlots] = useState<AvailabilitySlot[]>([]);

  const calendarsQuery = useQuery({
    queryKey: ["calendars"],
    queryFn: api.listCalendars,
  });

  const bookingsQuery = useQuery({
    queryKey: ["bookings", selectedCalendarId, rangeFrom, rangeTo],
    queryFn: () => api.listBookings(selectedCalendarId, rangeFrom, rangeTo),
    enabled: Boolean(selectedCalendarId),
  });

  const createCalendarMutation = useMutation({
    mutationFn: () =>
      api.createCalendar({
        name: "Primary Booking Calendar",
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC",
      }),
    onSuccess: (calendar) => {
      setSelectedCalendarId(calendar.id);
      queryClient.invalidateQueries({ queryKey: ["calendars"] });
    },
  });

  const createBookingMutation = useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      return api.createBooking({ ...payload, calendar_id: selectedCalendarId });
    },
    onMutate: async (payload) => {
      const key = ["bookings", selectedCalendarId, rangeFrom, rangeTo] as const;
      await queryClient.cancelQueries({ queryKey: key });
      const previous = queryClient.getQueryData<{ items: Booking[] }>(key);
      const optimisticBooking: Booking = {
        id: `optimistic-${crypto.randomUUID()}`,
        calendar_id: selectedCalendarId,
        series_id: null,
        occurrence_start_at: null,
        title: String(payload.title ?? "Pending"),
        timezone: String(payload.timezone ?? "UTC"),
        is_all_day: Boolean(payload.is_all_day),
        start_at: String(payload.start_at),
        end_at: String(payload.end_at),
        status: "confirmed",
        guest_name: String((payload.guest as { name?: string } | undefined)?.name ?? "Guest"),
        guest_email: String((payload.guest as { email?: string } | undefined)?.email ?? "guest@example.com"),
        policy_version: "v1",
        metadata_json: {},
        version: 1,
      };
      queryClient.setQueryData<{ items: Booking[] }>(key, {
        items: [...(previous?.items ?? []), optimisticBooking],
      });
      return { previous, key };
    },
    onError: (error: Error & { status?: number }, _variables, context) => {
      if (context?.previous && context?.key) {
        queryClient.setQueryData(context.key, context.previous);
      }
      if (error.status === 409) {
        window.alert("Conflict: selected slot is no longer available.");
      }
    },
    onSuccess: () => {
      setSelectedSlot(null);
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["bookings", selectedCalendarId] });
    },
  });

  const availabilityMutation = useMutation({
    mutationFn: async ({ from, to, durationMins, timezone }: { from: string; to: string; durationMins: number; timezone: string }) => {
      return api.searchAvailability(selectedCalendarId, from, to, durationMins, timezone);
    },
    onSuccess: (data) => setAvailabilitySlots(data.slots),
  });

  const calendarItems = calendarsQuery.data ?? [];

  useEffect(() => {
    if (!selectedCalendarId && calendarItems.length > 0) {
      setSelectedCalendarId(calendarItems[0].id);
    }
  }, [calendarItems, selectedCalendarId]);

  useEffect(() => {
    setAvailabilitySlots([]);
  }, [selectedCalendarId]);

  const selectedCalendar = useMemo(
    () => calendarItems.find((calendar) => calendar.id === selectedCalendarId) ?? null,
    [calendarItems, selectedCalendarId],
  );

  return (
    <Stack spacing={2}>
      <Paper sx={{ p: 2 }}>
        <Stack spacing={1.5}>
          <Typography variant="h4">Calendar Booking</Typography>
          <Typography color="text.secondary">
            Find available slots in a date range, then book directly on the timeline.
          </Typography>
        </Stack>
      </Paper>

      <SlotFinder
        onSearch={(from, to, durationMins, timezone) =>
          availabilityMutation.mutateAsync({ from, to, durationMins, timezone }).then(() => undefined)
        }
        slots={availabilitySlots}
        loading={availabilityMutation.isPending}
        disabled={!selectedCalendarId}
      />

      <Paper sx={{ p: 2 }}>
        <Stack spacing={2}>
          <Stack direction={{ xs: "column", md: "row" }} spacing={1.5}>
            <TextField
              select
              fullWidth
              label="Calendar"
              value={selectedCalendarId}
              onChange={(e) => setSelectedCalendarId(e.target.value)}
            >
              {calendarItems.map((calendar) => (
                <MenuItem key={calendar.id} value={calendar.id}>
                  {calendar.name}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              label="Timezone"
              value={selectedCalendar?.timezone ?? "UTC"}
              fullWidth
              disabled
            />
            <TextField
              label="Visible Range"
              value={`${DateTime.fromISO(rangeFrom).toFormat("DDD")} - ${DateTime.fromISO(rangeTo).toFormat("DDD")}`}
              fullWidth
              disabled
            />
          </Stack>

          {calendarsQuery.error ? <Alert severity="error">{(calendarsQuery.error as Error).message}</Alert> : null}
          {calendarItems.length === 0 ? (
            <LoadingButton
              variant="outlined"
              loading={createCalendarMutation.isPending}
              onClick={() => createCalendarMutation.mutate()}
            >
              Create First Calendar
            </LoadingButton>
          ) : null}

          <CalendarBoard
            bookings={bookingsQuery.data?.items ?? []}
            onRangeChange={(from, to) => {
              setRangeFrom(from);
              setRangeTo(to);
            }}
            onSlotSelected={(startAt, endAt, isAllDay) => setSelectedSlot({ startAt, endAt, isAllDay })}
          />

          <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
            {availabilitySlots.slice(0, 8).map((slot) => (
              <Chip
                key={`${slot.start_at}-${slot.end_at}`}
                label={DateTime.fromISO(slot.start_at).toFormat("ccc dd LLL, t")}
                onClick={() =>
                  setSelectedSlot({
                    startAt: slot.start_at,
                    endAt: slot.end_at,
                    isAllDay: false,
                  })
                }
                variant="outlined"
              />
            ))}
          </Stack>
        </Stack>
      </Paper>

      {selectedSlot ? (
        <BookingDrawer
          open={Boolean(selectedSlot)}
          initialStartAt={selectedSlot.startAt}
          initialEndAt={selectedSlot.endAt}
          loading={createBookingMutation.isPending}
          onClose={() => setSelectedSlot(null)}
          onSubmit={(payload) => createBookingMutation.mutateAsync(payload).then(() => undefined)}
        />
      ) : null}

      <Box sx={{ color: "text.secondary", fontSize: 12 }}>
        Active timeline range: {rangeFrom} → {rangeTo}
      </Box>
    </Stack>
  );
}
