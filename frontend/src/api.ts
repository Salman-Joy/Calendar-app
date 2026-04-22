import type { ManualSlotPayload, SlotDetailResponse, SlotListResponse } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:5000";

class ApiRequestError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  let data: unknown = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const message =
      typeof data === "object" &&
      data !== null &&
      "error" in data &&
      typeof (data as { error?: { message?: string } }).error?.message === "string"
        ? (data as { error: { message: string } }).error.message
        : `Request failed with status ${response.status}`;

    throw new ApiRequestError(message, response.status);
  }

  return data as T;
}

export async function fetchSlots(params: Record<string, string>): Promise<SlotListResponse> {
  const searchParams = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    const normalized = value.trim();
    if (normalized) {
      searchParams.set(key, normalized);
    }
  });

  return request<SlotListResponse>(`/api/v1/calender/slots?${searchParams.toString()}`);
}

export async function fetchSlotDetail(eventId: string): Promise<SlotDetailResponse> {
  return request<SlotDetailResponse>(`/api/v1/calender/slots/${eventId}`);
}

export async function createManualSlot(payload: ManualSlotPayload): Promise<SlotDetailResponse> {
  return request<SlotDetailResponse>("/api/v1/calender/manual/slots", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateManualSlot(eventId: string, payload: ManualSlotPayload): Promise<SlotDetailResponse> {
  return request<SlotDetailResponse>(`/api/v1/calender/manual/slots/${eventId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function cancelManualSlot(eventId: string): Promise<SlotDetailResponse> {
  return request<SlotDetailResponse>(`/api/v1/calender/manual/slots/${eventId}/cancel`, {
    method: "POST",
  });
}
