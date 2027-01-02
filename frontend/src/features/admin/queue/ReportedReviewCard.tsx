"use client";

import { formatFullDate } from "@/features/admin/shared/admin-format";
import { useDecision } from "@/features/admin/api/queue";
import type { ReportedReview } from "@/features/admin/api/schemas";

type Props = { item: ReportedReview };

/** One reported review: keep it, or take it down for good. */
export function ReportedReviewCard({ item }: Props) {
  const decision = useDecision(`/ops/reviews/${encodeURIComponent(item.review_id)}/moderate`);
  const isClientReview = item.direction === "BUYER_TO_WORKER";

  return (
    <article className="card stack">
      <div className="row row--between">
        <h2 className="section-title">{item.rating} out of 5</h2>
        {item.reported_at && (
          <span className="meta">Reported {formatFullDate(item.reported_at)}</span>
        )}
      </div>
      <div className="meta">
        {item.author_name ?? "No name"} ({isClientReview ? "client" : "worker"}) about{" "}
        {item.subject_name ?? "No name"} ({isClientReview ? "worker" : "client"})
      </div>
      <p>{item.comment ?? "No written comment."}</p>
      {item.reply !== null && (
        <p>
          <span className="meta">Reply:</span> {item.reply}
        </p>
      )}
      <p>
        <span className="meta">Why it was reported:</span> {item.report_reason ?? "No reason given"}
      </p>
      <p className="meta">
        Remove it only if it is abusive, a threat, shares private details, or isn&apos;t about the
        job. A low rating alone is not a reason.
      </p>
      {decision.isError && (
        <p className="field-error" role="alert">
          {decision.error.message}
        </p>
      )}
      <div className="btn-grid">
        <button
          type="button"
          className="btn"
          disabled={decision.isPending}
          onClick={() => decision.mutate({ decision: "REMOVE" })}
        >
          Remove review
        </button>
        <button
          type="button"
          className="btn btn--primary"
          disabled={decision.isPending}
          onClick={() => decision.mutate({ decision: "KEEP" })}
        >
          Keep review
        </button>
      </div>
    </article>
  );
}
