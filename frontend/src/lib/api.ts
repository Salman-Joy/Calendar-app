import type { ApiErrorPayload, AvailabilitySlot, Booking, Calendar } from "./types";

type RequestOptions = {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  headers?: Record<string, string>;
};

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/v1";
const API_KEY_STORAGE = "calendar.apiKey";
const API_KEY_FROM_ENV = import.meta.env.VITE_API_KEY ?? "";

let apiKey = API_KEY_FROM_ENV || localStorage.getItem(API_KEY_STORAGE) || "";

function buildIdempotencyKey(): string {
  if (typeof globalThis.crypto !== "undefined" && typeof globalThis.crypto.randomUUID === "function") {
    return globalThis.crypto.randomUUID();
  }

  const randomPart = Math.random().toString(36).slice(2);
  const timePart = Date.now().toString(36);
  return `${timePart}-${randomPart}`;
}

export function setApiKey(value: string) {
  apiKey = value;
  localStorage.setItem(API_KEY_STORAGE, value);
}

export function getApiKey() {
  return apiKey;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers = new Headers({ "Content-Type": "application/json", ...(options.headers ?? {}) });
  if (apiKey) {
    headers.set("X-API-Key", apiKey);
  }

  const res = await fetch(`${API_BASE}${path}`, {
    method: options.method ?? "GET",
    headers,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });

  if (!res.ok) {
    const payload = (await res.json().catch(() => null)) as ApiErrorPayload | null;
    const message = payload?.error?.message ?? `HTTP ${res.status}`;
    const error = new Error(message) as Error & { status: number; code?: string };
    error.status = res.status;
    error.code = payload?.error?.code;
    throw error;
  }

  if (res.status === 204) {
    return undefined as T;
  }

  return (await res.json()) as T;
}

export const api = {
  async listCalendars(): Promise<Calendar[]> {
    return request<Calendar[]>("/calendars");
  },
  async createCalendar(payload: { name: string; description?: string; timezone: string }) {
    return request<Calendar>("/calendars", { method: "POST", body: payload });
  },
  async listBookings(calendarId: string, from: string, to: string): Promise<{ items: Booking[] }> {
    const params = new URLSearchParams({ calendar_id: calendarId, from, to });
    return request<{ items: Booking[] }>(`/bookings?${params.toString()}`);
  },
  async createBooking(payload: unknown): Promise<{ booking: Booking }> {
    return request<{ booking: Booking }>("/bookings", {
      method: "POST",
      body: payload,
      headers: { "Idempotency-Key": buildIdempotencyKey() },
    });
  },
  async updateBooking(id: string, payload: unknown): Promise<{ booking: Booking }> {
    return request<{ booking: Booking }>(`/bookings/${id}`, { method: "PATCH", body: payload });
  },
  async cancelBooking(id: string): Promise<{ booking: Booking }> {
    return request<{ booking: Booking }>(`/bookings/${id}/cancel`, { method: "POST" });
  },
  async replaceRules(calendarId: string, payload: unknown): Promise<{ count: number }> {
    return request<{ count: number }>(`/calendars/${calendarId}/availability/rules`, {
      method: "PUT",
      body: payload,
    });
  },
  async replaceExceptions(calendarId: string, payload: unknown): Promise<{ count: number }> {
    return request<{ count: number }>(`/calendars/${calendarId}/availability/exceptions`, {
      method: "PUT",
      body: payload,
    });
  },
  async searchAvailability(
    calendarId: string,
    from: string,
    to: string,
    durationMins: number,
    timezone: string,
  ): Promise<{ calendar_id: string; slots: AvailabilitySlot[] }> {
    const params = new URLSearchParams({
      calendar_id: calendarId,
      from,
      to,
      duration_mins: String(durationMins),
      timezone,
    });
    return request<{ calendar_id: string; slots: AvailabilitySlot[] }>(`/availability/search?${params.toString()}`);
  },
  async createApiKey(payload: { name: string; scopes: string[]; expires_at?: string | null }) {
    return request<{ api_key: { id: string; name: string; key_prefix: string; scopes: string[] }; raw_key: string }>(
      "/api-keys",
      { method: "POST", body: payload },
    );
  },
  async rotateApiKey(id: string) {
    return request<{ api_key: { id: string; key_prefix: string; scopes: string[] }; raw_key: string }>(
      `/api-keys/${id}/rotate`,
      { method: "POST" },
    );
  },
  async deleteApiKey(id: string) {
    return request<{ status: string }>(`/api-keys/${id}`, { method: "DELETE" });
  },
  async patchSeries(seriesId: string, payload: unknown) {
    return request<{ series_id: string; affected_booking_ids: string[] }>(`/series/${seriesId}`, {
      method: "PATCH",
      body: payload,
    });
  },
};
