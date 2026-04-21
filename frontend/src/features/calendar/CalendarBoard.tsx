import FullCalendar from "@fullcalendar/react";
import dayGridPlugin from "@fullcalendar/daygrid";
import interactionPlugin from "@fullcalendar/interaction";
import timeGridPlugin from "@fullcalendar/timegrid";
import { Paper } from "@mui/material";
import { DateTime } from "luxon";

import type { Booking } from "../../lib/types";

type Props = {
  bookings: Booking[];
  onRangeChange: (start: string, end: string) => void;
  onSlotSelected: (startAt: string, endAt: string, isAllDay: boolean) => void;
};

export function CalendarBoard({ bookings, onRangeChange, onSlotSelected }: Props) {
  return (
    <Paper sx={{ p: 2 }}>
      <FullCalendar
        plugins={[dayGridPlugin, timeGridPlugin, interactionPlugin]}
        initialView="timeGridWeek"
        height="auto"
        editable={false}
        selectable
        selectMirror
        headerToolbar={{ left: "prev,next today", center: "title", right: "dayGridMonth,timeGridWeek,timeGridDay" }}
        events={bookings.map((booking) => ({
          id: booking.id,
          title: booking.title,
          start: booking.start_at,
          end: booking.end_at,
          allDay: booking.is_all_day,
          color: booking.status === "canceled" ? "#9ca3af" : "#0f918f",
        }))}
        select={(arg) => {
          const start = DateTime.fromJSDate(arg.start).toISO();
          const end = DateTime.fromJSDate(arg.end).toISO();
          if (start && end) {
            onSlotSelected(start, end, arg.allDay);
          }
        }}
        datesSet={(arg) => {
          const start = DateTime.fromJSDate(arg.start).toUTC().toISO();
          const end = DateTime.fromJSDate(arg.end).toUTC().toISO();
          if (start && end) {
            onRangeChange(start, end);
          }
        }}
      />
    </Paper>
  );
}
