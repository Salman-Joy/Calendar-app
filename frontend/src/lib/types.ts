export type Calendar = {
  id: string;
  name: string;
  description: string | null;
  timezone: string;
  is_active: boolean;
};

export type Booking = {
  id: string;
  calendar_id: string;
  series_id: string | null;
  occurrence_start_at: string | null;
  title: string;
  timezone: string;
  is_all_day: boolean;
  start_at: string;
  end_at: string;
  status: string;
  guest_name: string;
  guest_email: string;
  policy_version: string;
  metadata_json: Record<string, unknown>;
  version: number;
};

export type AvailabilitySlot = {
  start_at: string;
  end_at: string;
  timezone: string;
};

export type ApiErrorPayload = {
  error: {
    code: string;
    message: string;
    details: Record<string, unknown>;
  };
};
