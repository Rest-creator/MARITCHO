"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { Sheet } from "@/components/ui/Sheet";
import type { Job, MatchCandidate, PaymentMethod } from "@/core/api/schemas";
import { formatMoney } from "@/core/format/format";
import { useBookJob } from "@/features/jobs/hooks";
import { candidatePrice, candidateTitle } from "@/features/jobs/job-helpers";
import { PaymentMethodPicker } from "@/features/payments/PaymentMethodPicker";

type Props = { job: Job; candidate: MatchCandidate; onClose: () => void };

/** Confirms the hire and how the two will settle up between themselves. */
export function HireSheet({ job, candidate, onClose }: Props) {
  const router = useRouter();
  const bookJob = useBookJob();
  const [currency, setCurrency] = useState<PaymentMethod>("USD");
  const price = candidatePrice(candidate, job);
  const title = candidateTitle(candidate, job.trade);

  function handleHire(): void {
    bookJob.mutate(
      { jobId: job.id, worker_id: candidate.worker_id, currency },
      { onSuccess: () => router.replace(`/employer/jobs/${job.id}/track`) },
    );
  }

  return (
    <Sheet
      title={`Approve this ${title.toLowerCase()}?`}
      isOpen
      onClose={onClose}
      isFitContent
      footer={
        <button
          type="button"
          className="btn btn--primary btn--cta"
          disabled={bookJob.isPending}
          onClick={handleHire}
        >
          {bookJob.isPending ? "Approving…" : "Approve and hire"}
        </button>
      }
    >
      <div className="card card--quiet stack">
        <div className="row row--between">
          <span className="meta meta--secondary">Their price</span>
          <span className="strong">{price === null ? "Agreed on site" : formatMoney(price)}</span>
        </div>
        <p className="meta" style={{ lineHeight: 1.5 }}>
          The worker confirms the full price when they see the job. You pay them yourself once
          you&apos;re happy it&apos;s done. Maritcho doesn&apos;t hold any money, so don&apos;t pay
          for the whole job upfront.
        </p>
      </div>
      <PaymentMethodPicker value={currency} onChange={setCurrency} />
      {bookJob.error && (
        <p className="field-error" role="alert">
          {bookJob.error.message}
        </p>
      )}
    </Sheet>
  );
}
