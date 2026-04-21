import SearchRoundedIcon from "@mui/icons-material/SearchRounded";
import { LoadingButton } from "@mui/lab";
import { Paper, Stack, TextField, Typography } from "@mui/material";
import { DateTime } from "luxon";
import { useState } from "react";

import type { AvailabilitySlot } from "../../lib/types";

type Props = {
  onSearch: (from: string, to: string, durationMins: number, timezone: string) => Promise<void>;
  slots: AvailabilitySlot[];
  loading?: boolean;
  disabled?: boolean;
};

export function SlotFinder({ onSearch, slots, loading, disabled }: Props) {
  const now = DateTime.now();
  const [from, setFrom] = useState(now.startOf("day").toISO() ?? "");
  const [to, setTo] = useState(now.plus({ days: 7 }).endOf("day").toISO() ?? "");
  const [durationMins, setDurationMins] = useState(30);
  const [timezone, setTimezone] = useState(Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC");

  return (
    <Paper sx={{ p: 2 }}>
      <Stack spacing={2}>
        <Typography variant="h6">Date Range Slot Finder</Typography>
        <Stack direction={{ xs: "column", md: "row" }} spacing={2}>
          <TextField
            label="From"
            type="datetime-local"
            value={DateTime.fromISO(from).toFormat("yyyy-MM-dd'T'HH:mm")}
            onChange={(e) => setFrom(DateTime.fromFormat(e.target.value, "yyyy-MM-dd'T'HH:mm").toISO() ?? from)}
            fullWidth
          />
          <TextField
            label="To"
            type="datetime-local"
            value={DateTime.fromISO(to).toFormat("yyyy-MM-dd'T'HH:mm")}
            onChange={(e) => setTo(DateTime.fromFormat(e.target.value, "yyyy-MM-dd'T'HH:mm").toISO() ?? to)}
            fullWidth
          />
          <TextField
            label="Duration (mins)"
            type="number"
            value={durationMins}
            onChange={(e) => setDurationMins(Number(e.target.value || 30))}
            sx={{ maxWidth: 170 }}
          />
          <TextField label="Timezone" value={timezone} onChange={(e) => setTimezone(e.target.value)} sx={{ maxWidth: 220 }} />
        </Stack>
        <LoadingButton
          variant="outlined"
          loading={loading}
          disabled={disabled}
          startIcon={<SearchRoundedIcon />}
          onClick={() => onSearch(from, to, durationMins, timezone)}
        >
          Search Availability
        </LoadingButton>
        {disabled ? (
          <Typography variant="body2" color="text.secondary">
            Select a calendar to search for available slots.
          </Typography>
        ) : null}
        <Typography variant="body2" color="text.secondary">
          Slots Found: {slots.length}
        </Typography>
      </Stack>
    </Paper>
  );
}
