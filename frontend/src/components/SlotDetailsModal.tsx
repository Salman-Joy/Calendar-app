import type { SlotRecord } from "../types";

type SlotDetailsModalProps = {
  open: boolean;
  slot: SlotRecord | null;
  submitting: boolean;
  onClose: () => void;
  onEdit: () => void;
  onCancel: () => void;
  formatTimelineBdt: (slot: SlotRecord) => string;
};

export default function SlotDetailsModal({
  open,
  slot,
  submitting,
  onClose,
  onEdit,
  onCancel,
  formatTimelineBdt,
}: SlotDetailsModalProps) {
  if (!open || !slot) {
    return null;
  }

  return (
    <div className="overlay" role="presentation" onClick={onClose}>
      <div className="modal" role="dialog" aria-modal="true" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div className="modal-title-row">
            <h2>Slot Details</h2>
            {slot.origin === "manual" ? (
              <button
                className="icon-btn icon-btn-edit"
                type="button"
                onClick={onEdit}
                aria-label="Edit slot"
                title="Edit slot"
              >
                ✎
              </button>
            ) : null}
          </div>
          <button
            className="icon-btn icon-btn-close"
            onClick={onClose}
            type="button"
            aria-label="Close"
            title="Close"
          >
            ✕
          </button>
        </div>

        <div className="details-grid">
          <div><strong>Origin:</strong> {slot.origin}</div>
          <div><strong>Status:</strong> {slot.status}</div>
          <div><strong>Patient:</strong> {slot.patient?.label ?? "-"}</div>
          <div><strong>Bed:</strong> {slot.bed?.label ?? "-"}</div>
          <div><strong>Nurse:</strong> {slot.nurse?.label ?? "-"}</div>
          <div><strong>Doctor:</strong> {slot.doctor?.label ?? "-"}</div>
          <div><strong>Protocol:</strong> {slot.protocol?.label ?? "-"}</div>
          <div><strong>Cycle:</strong> {slot.cycle_number ?? "-"}</div>
          <div className="full-width"><strong>Timeline:</strong> {formatTimelineBdt(slot)}</div>
          <div><strong>Notes:</strong> {slot.notes || "-"}</div>
        </div>

        {slot.origin === "manual" ? (
          <div className="modal-actions">
            <button className="btn btn-danger" type="button" disabled={submitting} onClick={onCancel}>
              Cancel Slot
            </button>
          </div>
        ) : null}
      </div>
    </div>
  );
}
