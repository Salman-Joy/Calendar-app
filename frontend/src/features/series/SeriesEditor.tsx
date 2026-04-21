import TuneRoundedIcon from "@mui/icons-material/TuneRounded";
import { LoadingButton } from "@mui/lab";
import { Paper, Stack, TextField, Typography } from "@mui/material";
import { useState } from "react";

type Props = {
  onPatch: (seriesId: string, payload: unknown) => Promise<void>;
};

export function SeriesEditor({ onPatch }: Props) {
  const [seriesId, setSeriesId] = useState("");
  const [occurrenceStartAt, setOccurrenceStartAt] = useState("");
  const [title, setTitle] = useState("Updated Recurring Title");
  const [loading, setLoading] = useState(false);

  return (
    <Paper sx={{ p: 2 }}>
      <Stack spacing={2}>
        <Typography variant="h6">Advanced Recurrence Editor</Typography>
        <TextField label="Series ID" value={seriesId} onChange={(e) => setSeriesId(e.target.value)} />
        <TextField
          label="Occurrence Start (ISO)"
          value={occurrenceStartAt}
          onChange={(e) => setOccurrenceStartAt(e.target.value)}
          placeholder="2026-10-20T09:00:00Z"
        />
        <TextField label="Title" value={title} onChange={(e) => setTitle(e.target.value)} />
        <LoadingButton
          loading={loading}
          variant="outlined"
          startIcon={<TuneRoundedIcon />}
          onClick={async () => {
            setLoading(true);
            try {
              await onPatch(seriesId, {
                scope: "future",
                occurrence_start_at: occurrenceStartAt || null,
                action: "update_title",
                title,
              });
            } finally {
              setLoading(false);
            }
          }}
        >
          Update Future Occurrences
        </LoadingButton>
      </Stack>
    </Paper>
  );
}
