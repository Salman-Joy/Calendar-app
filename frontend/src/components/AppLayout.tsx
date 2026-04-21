import CalendarMonthRoundedIcon from "@mui/icons-material/CalendarMonthRounded";
import { AppBar, Box, Container, Stack, Toolbar, Typography } from "@mui/material";
import type { PropsWithChildren } from "react";

export function AppLayout({ children }: PropsWithChildren) {
  return (
    <Box sx={{ minHeight: "100vh", pb: 5 }}>
      <AppBar position="sticky" color="transparent" elevation={0} sx={{ backdropFilter: "blur(6px)" }}>
        <Toolbar>
          <Stack direction="row" spacing={1.5} alignItems="center">
            <CalendarMonthRoundedIcon color="primary" />
            <Typography variant="h6" color="text.primary">
              Booking Timeline Studio
            </Typography>
          </Stack>
        </Toolbar>
      </AppBar>
      <Container maxWidth="xl" sx={{ mt: 3 }}>{children}</Container>
    </Box>
  );
}
