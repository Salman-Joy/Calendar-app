export interface EntityRef {
  id?: number | string | null;
  label?: string | null;
  key?: string | null;
}

export interface SlotTime {
  start_time_utc: string;
  start_time_bdt: string;
  end_time_utc: string | null;
  end_time_bdt: string | null;
  expected_end_time_utc: string | null;
  expected_end_time_bdt: string | null;
  effective_end_time_utc: string;
  effective_end_time_bdt: string;
  all_day_start_date: string | null;
  all_day_end_date: string | null;
}

export interface SlotRecord {
  event_id: string;
  origin: "integration" | "manual";
  source_event_id: string | null;
  status: string;
  is_active: boolean;
  is_cancelled: boolean;
  is_all_day: boolean;
  patient: EntityRef;
  bed: EntityRef;
  nurse: EntityRef;
  doctor: EntityRef;
  protocol: EntityRef;
  cycle_number: number | null;
  day_number: number | null;
  notes: string | null;
  extra_data?: Record<string, unknown> | null;
  raw_source_payload?: unknown;
  time: SlotTime;
  created_at_utc: string;
  created_at_bdt: string;
  updated_at_utc: string;
  updated_at_bdt: string;
  cancelled_at_utc: string | null;
  cancelled_at_bdt: string | null;
}

export interface SlotListResponse {
  count: number;
  items: SlotRecord[];
}

export interface SlotDetailResponse {
  item: SlotRecord;
}

export interface ManualSlotPayload {
  source_event_id?: string;
  patient: { id?: string | number; name?: string; label?: string };
  bed: { id?: string | number; label?: string };
  nurse?: { id?: string | number; name?: string; label?: string };
  doctor?: { id?: string | number; name?: string; label?: string };
  protocol: { id?: string | number; name?: string; label?: string };
  cycle_number?: number;
  day_number?: number;
  status?: string;
  notes?: string;
  extra_data?: Record<string, unknown>;
  is_all_day?: boolean;
  all_day_start_date?: string;
  all_day_end_date?: string;
  start_time?: string;
  end_time?: string | null;
  expected_end_time?: string | null;
}
