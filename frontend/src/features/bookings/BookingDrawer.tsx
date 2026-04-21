import { LoadingButton } from "@mui/lab";
import {
  Box,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControlLabel,
  MenuItem,
  Stack,
  Switch,
  TextField,
} from "@mui/material";
import { DateTime } from "luxon";
import { useMemo, useState } from "react";

type Props = {
  open: boolean;
  initialStartAt: string;
  initialEndAt: string;
  onClose: () => void;
  onSubmit: (payload: Record<string, unknown>) => Promise<void>;
  loading?: boolean;
};

export function BookingDrawer({ open, initialStartAt, initialEndAt, onClose, onSubmit, loading }: Props) {
  const [title, setTitle] = useState("Discovery Call");
  const [guestName, setGuestName] = useState("Guest");
  const [guestEmail, setGuestEmail] = useState("guest@example.com");
  const [timezone, setTimezone] = useState(Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC");
  const [isAllDay, setIsAllDay] = useState(false);
  const [recurrence, setRecurrence] = useState<"none" | "daily" | "weekly" | "monthly">("none");

  const startLabel = useMemo(() => DateTime.fromISO(initialStartAt).toFormat("DDD t"), [initialStartAt]);
  const endLabel = useMemo(() => DateTime.fromISO(initialEndAt).toFormat("DDD t"), [initialEndAt]);

  return (
    <Dialog open={open} onClose={onClose} fullWidth maxWidth="sm">
      <DialogTitle>Create Booking</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ mt: 0.5 }}>
          <TextField value={title} label="Title" onChange={(e) => setTitle(e.target.value)} />
          <Stack direction={{ xs: "column", md: "row" }} spacing={2}>
            <TextField value={guestName} label="Guest Name" fullWidth onChange={(e) => setGuestName(e.target.value)} />
            <TextField value={guestEmail} label="Guest Email" fullWidth onChange={(e) => setGuestEmail(e.target.value)} />
          </Stack>
          <TextField value={timezone} label="Timezone" onChange={(e) => setTimezone(e.target.value)} />
          <TextField select label="Recurrence" value={recurrence} onChange={(e) => setRecurrence(e.target.value as never)}>
            <MenuItem value="none">No recurrence</MenuItem>
            <MenuItem value="daily">Daily</MenuItem>
            <MenuItem value="weekly">Weekly</MenuItem>
            <MenuItem value="monthly">Monthly</MenuItem>
          </TextField>
          <FormControlLabel
            control={<Switch checked={isAllDay} onChange={(e) => setIsAllDay(e.target.checked)} />}
            label="All-day booking"
          />
          <Box sx={{ color: "text.secondary", fontSize: 14 }}>
            {startLabel} - {endLabel}
          </Box>
        </Stack>
      </DialogContent>
      <DialogActions>
        <LoadingButton onClick={onClose} color="inherit">
          Cancel
        </LoadingButton>
        <LoadingButton
          variant="contained"
          loading={loading}
          onClick={() =>
            onSubmit({
              title,
              start_at: initialStartAt,
              end_at: initialEndAt,
              timezone,
              is_all_day: isAllDay,
              guest: {
                name: guestName,
                email: guestEmail,
              },
              policy_version: "v1",
              recurrence:
                recurrence === "none"
                  ? null
                  : {
                      frequency: recurrence,
                      interval: 1,
                    },
              metadata: {},
            })
          }
        >
          Create
        </LoadingButton>
      </DialogActions>
    </Dialog>
  );
}
