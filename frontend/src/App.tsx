import FullCalendar from "@fullcalendar/react";
import dayGridPlugin from "@fullcalendar/daygrid";
import interactionPlugin from "@fullcalendar/interaction";
import timeGridPlugin from "@fullcalendar/timegrid";
import type { DatesSetArg, EventContentArg } from "@fullcalendar/core";
import { useCallback, useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";

import {
  cancelManualSlot,
  createManualSlot,
  fetchSlotDetail,
  fetchSlots,
  updateManualSlot,
} from "./api";
import type { ManualSlotPayload, SlotRecord } from "./types";

type FilterState = {
  bed: string;
  nurse: string;
  doctor: string;
  protocol: string;
  patient: string;
  status: string;
  q: string;
};

type SlotFormState = {
  patientId: string;
  patientName: string;
  bedId: string;
  bedLabel: string;
  nurseId: string;
  nurseName: string;
  doctorId: string;
  doctorName: string;
  protocolId: string;
  protocolName: string;
  cycleNumber: string;
  dayNumber: string;
  status: string;
  notes: string;
  isAllDay: boolean;
  allDayStartDate: string;
  allDayEndDate: string;
  startTime: string;
  endTime: string;
  expectedEndTime: string;
};

const INITIAL_FILTERS: FilterState = {
  bed: "",
  nurse: "",
  doctor: "",
  protocol: "",
  patient: "",
  status: "",
  q: "",
};

const INITIAL_FORM: SlotFormState = {
  patientId: "",
  patientName: "",
  bedId: "",
  bedLabel: "",
  nurseId: "",
  nurseName: "",
  doctorId: "",
  doctorName: "",
  protocolId: "",
  protocolName: "",
  cycleNumber: "",
  dayNumber: "",
  status: "scheduled",
  notes: "",
  isAllDay: false,
  allDayStartDate: "",
  allDayEndDate: "",
  startTime: "",
  endTime: "",
  expectedEndTime: "",
};

function toOptionalNumber(value: string): number | undefined {
  const normalized = value.trim();
  if (!normalized) {
    return undefined;
  }

  const parsed = Number(normalized);
  if (Number.isNaN(parsed)) {
    return undefined;
  }

  return parsed;
}

function toOptionalString(value: string): string | undefined {
  const normalized = value.trim();
  return normalized ? normalized : undefined;
}

function statusColor(slot: SlotRecord): string {
  if (slot.is_cancelled) {
    return "#e11d48";
  }

  const status = slot.status.toLowerCase();
  if (status.includes("progress")) {
    return "#0284c7";
  }
  if (status.includes("complete")) {
    return "#0f766e";
  }
  if (status.includes("hold") || status.includes("pause")) {
    return "#ca8a04";
  }

  return "#1d4ed8";
}

function formatDhaka(dt: string | null): string {
  if (!dt) {
    return "-";
  }
  return new Intl.DateTimeFormat("en-BD", {
    timeZone: "Asia/Dhaka",
    year: "numeric",
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  }).format(new Date(dt));
}

function buildManualPayload(form: SlotFormState): ManualSlotPayload {
  if (!form.patientName.trim()) {
    throw new Error("Patient name is required.");
  }
  if (!form.bedLabel.trim()) {
    throw new Error("Bed label is required.");
  }
  if (!form.protocolName.trim()) {
    throw new Error("Protocol name is required.");
  }

  const payload: ManualSlotPayload = {
    patient: {
      id: toOptionalNumber(form.patientId),
      name: form.patientName.trim(),
      label: form.patientName.trim(),
    },
    bed: {
      id: toOptionalNumber(form.bedId),
      label: form.bedLabel.trim(),
    },
    protocol: {
      id: toOptionalNumber(form.protocolId),
      name: form.protocolName.trim(),
      label: form.protocolName.trim(),
    },
    cycle_number: toOptionalNumber(form.cycleNumber),
    day_number: toOptionalNumber(form.dayNumber),
    status: toOptionalString(form.status),
    notes: toOptionalString(form.notes),
  };

  if (form.nurseName.trim() || form.nurseId.trim()) {
    payload.nurse = {
      id: toOptionalNumber(form.nurseId),
      name: toOptionalString(form.nurseName),
      label: toOptionalString(form.nurseName),
    };
  }

  if (form.doctorName.trim() || form.doctorId.trim()) {
    payload.doctor = {
      id: toOptionalNumber(form.doctorId),
      name: toOptionalString(form.doctorName),
      label: toOptionalString(form.doctorName),
    };
  }

  if (form.isAllDay) {
    if (!form.allDayStartDate || !form.allDayEndDate) {
      throw new Error("all_day_start_date and all_day_end_date are required for all-day slots.");
    }
    payload.is_all_day = true;
    payload.all_day_start_date = form.allDayStartDate;
    payload.all_day_end_date = form.allDayEndDate;
    return payload;
  }

  if (!form.startTime.trim()) {
    throw new Error("start_time is required for timed slots.");
  }

  if (!form.endTime.trim() && !form.expectedEndTime.trim()) {
    throw new Error("Provide end_time or expected_end_time for timed slots.");
  }

  payload.start_time = form.startTime.trim();
  payload.end_time = form.endTime.trim() ? form.endTime.trim() : null;
  payload.expected_end_time = form.endTime.trim()
    ? form.expectedEndTime.trim() || null
    : form.expectedEndTime.trim() || null;

  return payload;
}

function mapSlotToForm(slot: SlotRecord): SlotFormState {
  return {
    patientId: slot.patient?.id != null ? String(slot.patient.id) : "",
    patientName: slot.patient?.label ?? "",
    bedId: slot.bed?.id != null ? String(slot.bed.id) : "",
    bedLabel: slot.bed?.label ?? "",
    nurseId: slot.nurse?.id != null ? String(slot.nurse.id) : "",
    nurseName: slot.nurse?.label ?? "",
    doctorId: slot.doctor?.id != null ? String(slot.doctor.id) : "",
    doctorName: slot.doctor?.label ?? "",
    protocolId: slot.protocol?.id != null ? String(slot.protocol.id) : "",
    protocolName: slot.protocol?.label ?? "",
    cycleNumber: slot.cycle_number != null ? String(slot.cycle_number) : "",
    dayNumber: slot.day_number != null ? String(slot.day_number) : "",
    status: slot.status ?? "scheduled",
    notes: slot.notes ?? "",
    isAllDay: slot.is_all_day,
    allDayStartDate: slot.time.all_day_start_date ?? "",
    allDayEndDate: slot.time.all_day_end_date ?? "",
    startTime: slot.time.start_time_bdt ?? "",
    endTime: slot.time.end_time_bdt ?? "",
    expectedEndTime: slot.time.expected_end_time_bdt ?? "",
  };
}

export default function App() {
  const [slots, setSlots] = useState<SlotRecord[]>([]);
  const [windowStart, setWindowStart] = useState("");
  const [windowEnd, setWindowEnd] = useState("");
  const [filters, setFilters] = useState<FilterState>(INITIAL_FILTERS);
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const [selectedSlot, setSelectedSlot] = useState<SlotRecord | null>(null);
  const [detailOpen, setDetailOpen] = useState(false);

  const [formOpen, setFormOpen] = useState(false);
  const [formState, setFormState] = useState<SlotFormState>(INITIAL_FORM);
  const [editingEventId, setEditingEventId] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const loadSlots = useCallback(async () => {
    if (!windowStart || !windowEnd) {
      return;
    }

    setLoading(true);
    setErrorMessage(null);
    try {
      const response = await fetchSlots({
        window_start: windowStart,
        window_end: windowEnd,
        bed: filters.bed,
        nurse: filters.nurse,
        doctor: filters.doctor,
        protocol: filters.protocol,
        patient: filters.patient,
        status: filters.status,
        q: filters.q,
      });
      setSlots(response.items);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to load slots.";
      setErrorMessage(message);
    } finally {
      setLoading(false);
    }
  }, [filters, windowEnd, windowStart]);

  const calendarEvents = useMemo(
    () =>
      slots.map((slot) => ({
        id: slot.event_id,
        title: slot.patient?.label || "Unnamed Patient",
        start: slot.time.start_time_bdt,
        end: slot.time.effective_end_time_bdt,
        allDay: slot.is_all_day,
        backgroundColor: statusColor(slot),
        borderColor: statusColor(slot),
        textColor: "#0f172a",
        extendedProps: {
          patientLabel: slot.patient?.label ?? "Unknown",
          bedLabel: slot.bed?.label ?? "Unknown Bed",
          status: slot.status,
        },
      })),
    [slots],
  );

  const handleDatesSet = useCallback(
    (arg: DatesSetArg) => {
      setWindowStart(arg.startStr);
      setWindowEnd(arg.endStr);
    },
    [setWindowStart, setWindowEnd],
  );

  const handleRefresh = useCallback(async () => {
    await loadSlots();
  }, [loadSlots]);

  const handleFilterChange = (key: keyof FilterState, value: string) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
  };

  const openCreateForm = () => {
    setEditingEventId(null);
    setFormState(INITIAL_FORM);
    setFormOpen(true);
    setErrorMessage(null);
  };

  const openEditFormFromSelected = () => {
    if (!selectedSlot || selectedSlot.origin !== "manual") {
      return;
    }
    setEditingEventId(selectedSlot.event_id);
    setFormState(mapSlotToForm(selectedSlot));
    setFormOpen(true);
  };

  const handleSubmitForm = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    setSubmitting(true);
    setErrorMessage(null);
    try {
      const payload = buildManualPayload(formState);

      if (editingEventId) {
        await updateManualSlot(editingEventId, payload);
      } else {
        await createManualSlot(payload);
      }

      setFormOpen(false);
      setEditingEventId(null);
      setFormState(INITIAL_FORM);
      await loadSlots();
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to save slot.";
      setErrorMessage(message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleEventClick = async (eventId: string) => {
    setErrorMessage(null);
    try {
      const response = await fetchSlotDetail(eventId);
      setSelectedSlot(response.item);
      setDetailOpen(true);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to load slot details.";
      setErrorMessage(message);
    }
  };

  const handleCancelSelected = async () => {
    if (!selectedSlot || selectedSlot.origin !== "manual") {
      return;
    }

    setSubmitting(true);
    setErrorMessage(null);
    try {
      await cancelManualSlot(selectedSlot.event_id);
      setDetailOpen(false);
      setSelectedSlot(null);
      await loadSlots();
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to cancel slot.";
      setErrorMessage(message);
    } finally {
      setSubmitting(false);
    }
  };

  useEffect(() => {
    void loadSlots();
  }, [loadSlots]);

  return (
    <div className="page-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Calendar Helper Service</p>
          <h1>Bed Session Timeline (BD Time)</h1>
        </div>
        <div className="topbar-actions">
          <button className="btn btn-secondary" onClick={handleRefresh} type="button">
            Refresh
          </button>
          <button className="btn btn-primary" onClick={openCreateForm} type="button">
            + Manual Slot
          </button>
        </div>
      </header>

      <section className="filter-grid">
        <input
          placeholder="Bed"
          value={filters.bed}
          onChange={(e) => handleFilterChange("bed", e.target.value)}
        />
        <input
          placeholder="Nurse"
          value={filters.nurse}
          onChange={(e) => handleFilterChange("nurse", e.target.value)}
        />
        <input
          placeholder="Doctor"
          value={filters.doctor}
          onChange={(e) => handleFilterChange("doctor", e.target.value)}
        />
        <input
          placeholder="Protocol"
          value={filters.protocol}
          onChange={(e) => handleFilterChange("protocol", e.target.value)}
        />
        <input
          placeholder="Patient"
          value={filters.patient}
          onChange={(e) => handleFilterChange("patient", e.target.value)}
        />
        <input
          placeholder="Status"
          value={filters.status}
          onChange={(e) => handleFilterChange("status", e.target.value)}
        />
        <input
          className="search-input"
          placeholder="Search text"
          value={filters.q}
          onChange={(e) => handleFilterChange("q", e.target.value)}
        />
      </section>

      <section className="calendar-wrap">
        {loading ? <div className="message">Loading slots...</div> : null}
        {errorMessage ? <div className="message message-error">{errorMessage}</div> : null}

        <FullCalendar
          plugins={[dayGridPlugin, timeGridPlugin, interactionPlugin]}
          initialView="dayGridMonth"
          headerToolbar={{
            left: "prev,next today",
            center: "title",
            right: "dayGridMonth,timeGridWeek,timeGridDay",
          }}
          timeZone="Asia/Dhaka"
          datesSet={handleDatesSet}
          events={calendarEvents}
          eventClick={(arg) => {
            void handleEventClick(arg.event.id);
          }}
          eventContent={(arg: EventContentArg) => (
            <div className="event-card">
              <div className="event-title">{arg.event.extendedProps.patientLabel as string}</div>
              <div className="event-meta">{arg.event.extendedProps.bedLabel as string}</div>
            </div>
          )}
          height="auto"
          nowIndicator
        />
      </section>

      {detailOpen && selectedSlot ? (
        <div className="overlay" role="presentation" onClick={() => setDetailOpen(false)}>
          <div className="modal" role="dialog" aria-modal="true" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>Slot Details</h2>
              <button className="btn btn-secondary" onClick={() => setDetailOpen(false)} type="button">
                Close
              </button>
            </div>

            <div className="details-grid">
              <div><strong>Origin:</strong> {selectedSlot.origin}</div>
              <div><strong>Status:</strong> {selectedSlot.status}</div>
              <div><strong>Patient:</strong> {selectedSlot.patient?.label ?? "-"}</div>
              <div><strong>Bed:</strong> {selectedSlot.bed?.label ?? "-"}</div>
              <div><strong>Nurse:</strong> {selectedSlot.nurse?.label ?? "-"}</div>
              <div><strong>Doctor:</strong> {selectedSlot.doctor?.label ?? "-"}</div>
              <div><strong>Protocol:</strong> {selectedSlot.protocol?.label ?? "-"}</div>
              <div><strong>Cycle:</strong> {selectedSlot.cycle_number ?? "-"}</div>
              <div><strong>Day:</strong> {selectedSlot.day_number ?? "-"}</div>
              <div><strong>Start (BDT):</strong> {formatDhaka(selectedSlot.time.start_time_bdt)}</div>
              <div><strong>End (BDT):</strong> {formatDhaka(selectedSlot.time.effective_end_time_bdt)}</div>
              <div><strong>Start (UTC):</strong> {selectedSlot.time.start_time_utc}</div>
              <div><strong>End (UTC):</strong> {selectedSlot.time.effective_end_time_utc}</div>
              <div><strong>Notes:</strong> {selectedSlot.notes || "-"}</div>
            </div>

            {selectedSlot.origin === "manual" ? (
              <div className="modal-actions">
                <button className="btn btn-secondary" type="button" onClick={openEditFormFromSelected}>
                  Edit
                </button>
                <button className="btn btn-danger" type="button" disabled={submitting} onClick={handleCancelSelected}>
                  Cancel Slot
                </button>
              </div>
            ) : null}
          </div>
        </div>
      ) : null}

      {formOpen ? (
        <div className="overlay" role="presentation" onClick={() => setFormOpen(false)}>
          <div className="modal modal-form" role="dialog" aria-modal="true" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>{editingEventId ? "Edit Manual Slot" : "Create Manual Slot"}</h2>
              <button className="btn btn-secondary" onClick={() => setFormOpen(false)} type="button">
                Close
              </button>
            </div>

            <form className="form-grid" onSubmit={handleSubmitForm}>
              <label>
                Patient Name*
                <input
                  value={formState.patientName}
                  onChange={(e) => setFormState((prev) => ({ ...prev, patientName: e.target.value }))}
                  required
                />
              </label>
              <label>
                Patient ID
                <input
                  value={formState.patientId}
                  onChange={(e) => setFormState((prev) => ({ ...prev, patientId: e.target.value }))}
                />
              </label>
              <label>
                Bed Label*
                <input
                  value={formState.bedLabel}
                  onChange={(e) => setFormState((prev) => ({ ...prev, bedLabel: e.target.value }))}
                  required
                />
              </label>
              <label>
                Bed ID
                <input
                  value={formState.bedId}
                  onChange={(e) => setFormState((prev) => ({ ...prev, bedId: e.target.value }))}
                />
              </label>
              <label>
                Protocol Name*
                <input
                  value={formState.protocolName}
                  onChange={(e) => setFormState((prev) => ({ ...prev, protocolName: e.target.value }))}
                  required
                />
              </label>
              <label>
                Protocol ID
                <input
                  value={formState.protocolId}
                  onChange={(e) => setFormState((prev) => ({ ...prev, protocolId: e.target.value }))}
                />
              </label>
              <label>
                Nurse Name
                <input
                  value={formState.nurseName}
                  onChange={(e) => setFormState((prev) => ({ ...prev, nurseName: e.target.value }))}
                />
              </label>
              <label>
                Doctor Name
                <input
                  value={formState.doctorName}
                  onChange={(e) => setFormState((prev) => ({ ...prev, doctorName: e.target.value }))}
                />
              </label>
              <label>
                Cycle Number
                <input
                  value={formState.cycleNumber}
                  onChange={(e) => setFormState((prev) => ({ ...prev, cycleNumber: e.target.value }))}
                />
              </label>
              <label>
                Day Number
                <input
                  value={formState.dayNumber}
                  onChange={(e) => setFormState((prev) => ({ ...prev, dayNumber: e.target.value }))}
                />
              </label>
              <label>
                Status
                <input
                  value={formState.status}
                  onChange={(e) => setFormState((prev) => ({ ...prev, status: e.target.value }))}
                />
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={formState.isAllDay}
                  onChange={(e) => setFormState((prev) => ({ ...prev, isAllDay: e.target.checked }))}
                />
                All Day
              </label>

              {formState.isAllDay ? (
                <>
                  <label>
                    All Day Start*
                    <input
                      type="date"
                      value={formState.allDayStartDate}
                      onChange={(e) => setFormState((prev) => ({ ...prev, allDayStartDate: e.target.value }))}
                      required
                    />
                  </label>
                  <label>
                    All Day End*
                    <input
                      type="date"
                      value={formState.allDayEndDate}
                      onChange={(e) => setFormState((prev) => ({ ...prev, allDayEndDate: e.target.value }))}
                      required
                    />
                  </label>
                </>
              ) : (
                <>
                  <label>
                    Start Time* (ISO)
                    <input
                      placeholder="2026-04-20T10:00:00"
                      value={formState.startTime}
                      onChange={(e) => setFormState((prev) => ({ ...prev, startTime: e.target.value }))}
                      required
                    />
                  </label>
                  <label>
                    End Time (ISO)
                    <input
                      placeholder="2026-04-20T12:00:00"
                      value={formState.endTime}
                      onChange={(e) => setFormState((prev) => ({ ...prev, endTime: e.target.value }))}
                    />
                  </label>
                  <label>
                    Expected End Time (ISO)
                    <input
                      placeholder="2026-04-20T12:00:00"
                      value={formState.expectedEndTime}
                      onChange={(e) => setFormState((prev) => ({ ...prev, expectedEndTime: e.target.value }))}
                    />
                  </label>
                </>
              )}

              <label className="full-width">
                Notes
                <textarea
                  rows={3}
                  value={formState.notes}
                  onChange={(e) => setFormState((prev) => ({ ...prev, notes: e.target.value }))}
                />
              </label>

              <div className="modal-actions full-width">
                <button className="btn btn-primary" disabled={submitting} type="submit">
                  {submitting ? "Saving..." : editingEventId ? "Save Changes" : "Create Slot"}
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}
    </div>
  );
}
