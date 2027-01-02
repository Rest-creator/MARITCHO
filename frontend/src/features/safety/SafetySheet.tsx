"use client";

import { useState } from "react";

import { Sheet } from "@/components/ui/Sheet";
import type { ReportReason } from "@/core/api/schemas";
import { ReasonPicker } from "@/features/reports/ReasonPicker";
import { BlockSection } from "@/features/safety/BlockSection";
import { useReportContent } from "@/features/safety/hooks";
import { reportTarget, type PersonTarget } from "@/features/safety/person-target";

const REASONS: readonly ReportReason[] = ["OFFENSIVE", "SCAM", "UNSAFE", "OTHER"];

type Props = {
  target: PersonTarget;
  otherName: string;
  onBlocked?: (() => void) | undefined;
  onClose: () => void;
};

/** Tell Maritcho about a post, message or profile, or keep the person away (ADR-019). */
export function SafetySheet({ target, otherName, onBlocked, onClose }: Props) {
  const report = useReportContent();
  const [reason, setReason] = useState<ReportReason | null>(null);
  const [details, setDetails] = useState("");
  const words = details.trim();
  const canSend = reason !== null && !(reason === "OTHER" && words === "") && !report.isPending;

  function send(): void {
    if (reason === null || !canSend) return;
    report.mutate({
      ...reportTarget(target),
      reason,
      ...(words === "" ? {} : { details: words }),
    });
  }

  return (
    <Sheet title={`Report or block ${otherName}`} isOpen isFitContent onClose={onClose}>
      {report.isSuccess ? (
        <p className="banner banner--emerald" role="status">
          Maritcho has your report. We don&apos;t tell {otherName} who sent it.
        </p>
      ) : (
        <>
          <ReasonPicker
            reasons={REASONS}
            reason={reason}
            onReasonChange={setReason}
            details={details}
            onDetailsChange={setDetails}
          />
          {report.error && (
            <p className="field-error" role="alert">
              {report.error.message}
            </p>
          )}
          <button
            type="button"
            className="btn btn--primary btn--block"
            disabled={!canSend}
            onClick={send}
          >
            {report.isPending ? "Sending…" : "Send report"}
          </button>
        </>
      )}
      <BlockSection target={target} otherName={otherName} onBlocked={onBlocked} />
    </Sheet>
  );
}
