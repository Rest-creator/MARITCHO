import { useId } from "react";

import type { ReportReason } from "@/core/api/schemas";
import { REPORT_REASON_LABEL } from "@/core/format/report-reasons";

type Props = {
  reasons: readonly ReportReason[];
  reason: ReportReason | null;
  onReasonChange: (reason: ReportReason) => void;
  details: string;
  onDetailsChange: (details: string) => void;
};

/** One tap for what happened, and a few words if wanted. */
export function ReasonPicker({ reasons, reason, onReasonChange, details, onDetailsChange }: Props) {
  const detailsId = useId();
  return (
    <>
      <div className="stack" role="radiogroup" aria-label="What happened?" style={{ gap: 8 }}>
        {reasons.map((value) => (
          <button
            key={value}
            type="button"
            role="radio"
            aria-checked={reason === value}
            className={reason === value ? "btn btn--block btn--soft" : "btn btn--block"}
            onClick={() => onReasonChange(value)}
          >
            {REPORT_REASON_LABEL[value]}
          </button>
        ))}
      </div>
      <div className="field">
        <label htmlFor={detailsId} className="field__label">
          {reason === "OTHER" ? "What happened?" : "Anything to add? (optional)"}
        </label>
        <textarea
          id={detailsId}
          className="textarea"
          rows={2}
          maxLength={1000}
          value={details}
          onChange={(event) => onDetailsChange(event.target.value)}
        />
      </div>
    </>
  );
}
