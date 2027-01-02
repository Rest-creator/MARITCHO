"use client";

import { useState } from "react";

import { formatMoney } from "@/core/format/format";
import { REPORT_REASON_LABEL } from "@/core/format/report-reasons";
import { tradeLabel } from "@/core/format/trades";
import { useDecision } from "@/features/admin/api/queue";
import type { StaffReport } from "@/features/admin/api/schemas";
import { formatFullDate, plural } from "@/features/admin/shared/admin-format";
import { PersonLine } from "@/features/admin/shared/PersonLine";

type Props = { item: StaffReport };

function aboutWhat(item: StaffReport): string {
  if (item.trade === null) return "About what they wrote or showed, not about a job";
  const job = `${tradeLabel(item.trade)} in ${item.suburb ?? "an unknown suburb"}`;
  if (item.kind === "CONTENT") return `About what they wrote or showed: ${job}`;
  return item.quote_amount !== null && item.currency !== null
    ? `${job}, agreed price ${formatMoney(item.quote_amount, item.currency)}`
    : `${job}, no price agreed yet`;
}

/** One person reported by the other side of a job: phone both, then record what you found. */
export function ReportCard({ item }: Props) {
  const decision = useDecision(`/ops/reports/${encodeURIComponent(item.id)}/close`);
  const [note, setNote] = useState("");
  const canSend = note.trim().length >= 3 && !decision.isPending;

  function close(outcome: "UPHELD" | "DISMISSED"): void {
    if (canSend) decision.mutate({ outcome, note: note.trim() });
  }

  return (
    <article className="card stack">
      <div className="row row--between">
        <h2 className="section-title">“{REPORT_REASON_LABEL[item.reason]}”</h2>
        <span className="meta">{formatFullDate(item.created_at)}</span>
      </div>
      {item.details !== null && <p>{item.details}</p>}
      <p className="meta">{aboutWhat(item)}</p>
      <PersonLine
        role={
          // Anyone can report a post or a profile, so their side isn't known.
          item.kind === "CONTENT"
            ? "Reported by"
            : `Reported by the ${item.is_subject_worker ? "client" : "worker"}`
        }
        id={item.reporter.id}
        name={item.reporter.name}
        phone={item.reporter.phone}
      />
      <PersonLine
        role={`About the ${item.is_subject_worker ? "worker" : "client"}`}
        id={item.subject.id}
        name={item.subject.name}
        phone={item.subject.phone}
      />
      {item.upheld_before > 0 && (
        <p className="banner banner--danger">
          {plural(item.upheld_before, "earlier report")} about this person turned out to be true.
        </p>
      )}
      <p className="meta">
        Call both people first.{" "}
        {item.is_subject_frozen
          ? "This account is already frozen."
          : "To freeze the account, tap the person's name."}
      </p>
      {(item.reason === "DIDNT_PAY" || item.reason === "PAID_LESS") && (
        <p className="meta">
          If the work was signed off, the worker was charged commission on the full price. If this
          is true, open the worker&apos;s page and take it off.
        </p>
      )}
      <label className="field">
        <span className="field__label">What did you find? Only staff see this.</span>
        <textarea
          className="textarea"
          rows={2}
          maxLength={500}
          value={note}
          onChange={(event) => setNote(event.target.value)}
        />
      </label>
      {decision.isError && (
        <p className="field-error" role="alert">
          {decision.error.message}
        </p>
      )}
      <div className="btn-grid">
        <button
          type="button"
          className="btn"
          disabled={!canSend}
          onClick={() => close("DISMISSED")}
        >
          Not true
        </button>
        <button
          type="button"
          className="btn btn--primary"
          disabled={!canSend}
          onClick={() => close("UPHELD")}
        >
          It&apos;s true
        </button>
      </div>
    </article>
  );
}
