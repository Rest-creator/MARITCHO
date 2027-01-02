"use client";

import { useState } from "react";

import { Sheet } from "@/components/ui/Sheet";
import { ErrorState, Skeleton } from "@/components/ui/States";
import type { ReportReason } from "@/core/api/schemas";
import type { WorkRef } from "@/core/api/work";
import { formatShortDate } from "@/core/format/format";
import { REPORT_REASON_LABEL } from "@/core/format/report-reasons";
import { useMyReport, useReportPerson } from "@/features/reports/hooks";
import { ReasonPicker } from "@/features/reports/ReasonPicker";

export type ReportAbout = "worker" | "client";

const REASONS: Readonly<Record<ReportAbout, readonly ReportReason[]>> = {
  worker: ["DIDNT_COME", "TOOK_MONEY", "CHANGED_PRICE", "UNSAFE", "OTHER"],
  client: ["DIDNT_PAY", "PAID_LESS", "NOT_THERE", "UNSAFE", "OTHER"],
};

type Props = {
  work: WorkRef;
  about: ReportAbout;
  otherName: string;
  personId?: string | undefined;
  onClose: () => void;
};

/** Tell Maritcho how the other person behaved: one tap for what happened, words if wanted. */
export function ReportSheet({ work, about, otherName, personId, onClose }: Props) {
  const existing = useMyReport(work, personId);
  const report = useReportPerson(work, personId);
  const [reason, setReason] = useState<ReportReason | null>(null);
  const [details, setDetails] = useState("");
  const needsWords = reason === "OTHER" && details.trim() === "";
  const canSend = reason !== null && !needsWords && !report.isPending;
  const isOpenReport = existing.data ? !existing.data.is_closed : false;
  const isForm = existing.data !== undefined && !isOpenReport;

  function send(): void {
    if (reason === null || !canSend) return;
    const words = details.trim();
    report.mutate({ reason, ...(words === "" ? {} : { details: words }) });
  }

  return (
    <Sheet
      title={`Report ${otherName}`}
      isOpen
      isFitContent
      onClose={onClose}
      footer={
        isForm ? (
          <button
            type="button"
            className="btn btn--primary btn--cta"
            disabled={!canSend}
            onClick={send}
          >
            {report.isPending ? "Sending…" : "Send report"}
          </button>
        ) : undefined
      }
    >
      {existing.isPending && <Skeleton height={48} count={3} />}
      {existing.isError && existing.data === undefined && (
        <ErrorState message={existing.error.message} onRetry={() => void existing.refetch()} />
      )}
      {isOpenReport && existing.data && (
        <div className="stack" role="status">
          <p className="strong">Maritcho has your report.</p>
          <p className="meta meta--secondary" style={{ lineHeight: 1.5 }}>
            “{REPORT_REASON_LABEL[existing.data.reason]}”, sent{" "}
            {formatShortDate(existing.data.created_at)}. We&apos;ll phone you both before deciding
            anything. We don&apos;t tell {otherName} until then.
          </p>
        </div>
      )}
      {isForm && (
        <>
          {existing.data?.is_closed && (
            <p className="banner banner--quiet">
              We&apos;ve dealt with your last report. You can send another if it happened again.
            </p>
          )}
          <ReasonPicker
            reasons={REASONS[about]}
            reason={reason}
            onReasonChange={setReason}
            details={details}
            onDetailsChange={setDetails}
          />
          <p className="meta" style={{ lineHeight: 1.5 }}>
            Maritcho phones you both first. People who break the rules can lose their account.
          </p>
          {report.error && (
            <p className="field-error" role="alert">
              {report.error.message}
            </p>
          )}
        </>
      )}
    </Sheet>
  );
}
