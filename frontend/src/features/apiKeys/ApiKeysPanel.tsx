import ContentCopyRoundedIcon from "@mui/icons-material/ContentCopyRounded";
import { LoadingButton } from "@mui/lab";
import { Alert, Button, Paper, Stack, TextField, Typography } from "@mui/material";
import { useState } from "react";

type Props = {
  onCreate: (payload: { name: string; scopes: string[] }) => Promise<{ raw_key: string; api_key: { id: string } }>;
  onRotate: (id: string) => Promise<{ raw_key: string }>;
  onDelete: (id: string) => Promise<void>;
};

export function ApiKeysPanel({ onCreate, onRotate, onDelete }: Props) {
  const [name, setName] = useState("Scheduler Admin Key");
  const [keyId, setKeyId] = useState("");
  const [latestRawKey, setLatestRawKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  return (
    <Paper sx={{ p: 2 }}>
      <Stack spacing={2}>
        <Typography variant="h6">API Key Management</Typography>
        {error ? <Alert severity="error">{error}</Alert> : null}
        {latestRawKey ? (
          <Alert severity="success" action={<Button startIcon={<ContentCopyRoundedIcon />} onClick={() => navigator.clipboard.writeText(latestRawKey)}>Copy</Button>}>
            {latestRawKey}
          </Alert>
        ) : null}
        <TextField label="Key Name" value={name} onChange={(e) => setName(e.target.value)} />
        <LoadingButton
          variant="contained"
          loading={loading}
          onClick={async () => {
            setLoading(true);
            setError(null);
            try {
              const result = await onCreate({
                name,
                scopes: ["admin", "calendar:read", "calendar:write", "booking:write"],
              });
              setLatestRawKey(result.raw_key);
              setKeyId(result.api_key.id);
            } catch (err) {
              setError((err as Error).message || "Failed to create key");
            } finally {
              setLoading(false);
            }
          }}
        >
          Create Admin API Key
        </LoadingButton>
        <TextField label="Target Key ID" value={keyId} onChange={(e) => setKeyId(e.target.value)} />
        <Stack direction={{ xs: "column", md: "row" }} spacing={1.5}>
          <LoadingButton
            variant="outlined"
            loading={loading}
            onClick={async () => {
              setLoading(true);
              setError(null);
              try {
                const result = await onRotate(keyId);
                setLatestRawKey(result.raw_key);
              } catch (err) {
                setError((err as Error).message || "Failed to rotate key");
              } finally {
                setLoading(false);
              }
            }}
          >
            Rotate Key
          </LoadingButton>
          <LoadingButton
            color="error"
            variant="outlined"
            loading={loading}
            onClick={async () => {
              setLoading(true);
              setError(null);
              try {
                await onDelete(keyId);
                setLatestRawKey(null);
              } catch (err) {
                setError((err as Error).message || "Failed to deactivate key");
              } finally {
                setLoading(false);
              }
            }}
          >
            Deactivate Key
          </LoadingButton>
        </Stack>
      </Stack>
    </Paper>
  );
}
