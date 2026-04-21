import SaveRoundedIcon from "@mui/icons-material/SaveRounded";
import { LoadingButton } from "@mui/lab";
import { Alert, Paper, Stack, TextField, Typography } from "@mui/material";
import { useState } from "react";

type Props = {
  onSaveRules: (payload: unknown) => Promise<void>;
  onSaveExceptions: (payload: unknown) => Promise<void>;
  saving?: boolean;
};

const defaultRules = {
  rules: [
    {
      weekday: 1,
      start_local_time: "09:00:00",
      end_local_time: "17:00:00",
      timezone: "UTC",
      effective_start: "2026-01-01",
    },
  ],
};

const defaultExceptions = {
  exceptions: [
    {
      start_at: "2026-12-25T00:00:00Z",
      end_at: "2026-12-26T00:00:00Z",
      timezone: "UTC",
      exception_type: "blackout",
      reason: "Holiday",
    },
  ],
};

export function AvailabilityPolicyEditor({ onSaveRules, onSaveExceptions, saving }: Props) {
  const [rulesRaw, setRulesRaw] = useState(JSON.stringify(defaultRules, null, 2));
  const [exceptionsRaw, setExceptionsRaw] = useState(JSON.stringify(defaultExceptions, null, 2));
  const [error, setError] = useState<string | null>(null);

  return (
    <Paper sx={{ p: 2 }}>
      <Stack spacing={2}>
        <Typography variant="h6">Availability Rules & Exceptions</Typography>
        {error ? <Alert severity="error">{error}</Alert> : null}
        <TextField
          value={rulesRaw}
          onChange={(e) => setRulesRaw(e.target.value)}
          multiline
          minRows={8}
          maxRows={12}
          label="Rules JSON"
        />
        <LoadingButton
          variant="contained"
          startIcon={<SaveRoundedIcon />}
          loading={saving}
          onClick={async () => {
            try {
              setError(null);
              await onSaveRules(JSON.parse(rulesRaw));
            } catch (err) {
              setError((err as Error).message || "Failed to save rules");
            }
          }}
        >
          Save Rules
        </LoadingButton>

        <TextField
          value={exceptionsRaw}
          onChange={(e) => setExceptionsRaw(e.target.value)}
          multiline
          minRows={8}
          maxRows={12}
          label="Exceptions JSON"
        />
        <LoadingButton
          variant="outlined"
          startIcon={<SaveRoundedIcon />}
          loading={saving}
          onClick={async () => {
            try {
              setError(null);
              await onSaveExceptions(JSON.parse(exceptionsRaw));
            } catch (err) {
              setError((err as Error).message || "Failed to save exceptions");
            }
          }}
        >
          Save Exceptions
        </LoadingButton>
      </Stack>
    </Paper>
  );
}
