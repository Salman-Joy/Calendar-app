import type { SlotRecord } from "../types";

type DaySlotsModalProps = {
  open: boolean;
  dateLabel: string;
  items: SlotRecord[];
  onClose: () => void;
  onSelectSlot: (eventId: string) => void;
  formatEventRangeBdt: (slot: SlotRecord) => string;
};

export default function DaySlotsModal({
  open,
  dateLabel,
  items,
  onClose,
  onSelectSlot,
  formatEventRangeBdt,
}: DaySlotsModalProps) {
  if (!open) {
    return null;
  }

  return (
    <div className="overlay" role="presentation" onClick={onClose}>
      <div className="modal day-slots-modal" role="dialog" aria-modal="true" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>{dateLabel}</h2>
          <button className="btn btn-secondary" onClick={onClose} type="button">
            Close
          </button>
        </div>

        {items.length === 0 ? (
          <div className="message">No slots on this date.</div>
        ) : (
          <div className="day-slots-list">
            {items.map((slot) => (
              <button
                key={slot.event_id}
                className="day-slot-item"
                type="button"
                onClick={() => onSelectSlot(slot.event_id)}
              >
                <div className="day-slot-title">{slot.patient?.label ?? "Unnamed Patient"}</div>
                <div className="day-slot-meta">{slot.bed?.label ?? "Unknown Bed"}</div>
                <div className="day-slot-meta">{formatEventRangeBdt(slot)}</div>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
