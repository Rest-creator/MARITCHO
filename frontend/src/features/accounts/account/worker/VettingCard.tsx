"use client";

import { useState } from "react";

import { Icon } from "@/components/ui/Icon";
import type { Grade } from "@/core/api/schemas";
import { gradeLabel, isVerifiedGrade } from "@/core/format/format";
import { GRADE_ORDER, GRADE_TIERS } from "@/features/accounts/account/worker/grade-tiers";
import { DocumentStep } from "@/features/accounts/account/worker/DocumentStep";
import { ReferencesStep } from "@/features/accounts/account/worker/ReferencesStep";
import type { VettingReport } from "@/features/accounts/account/worker/vetting-report";
import { VouchStep } from "@/features/accounts/account/worker/VouchStep";
import { idDocumentCopy, policeClearanceCopy } from "@/features/accounts/vetting-status";
import {
  useSubmitIdPhoto,
  useSubmitPoliceClearance,
  useWorkerVetting,
} from "@/features/workers/hooks";
import { WorkPhotosCard } from "@/features/workers/WorkPhotosCard";

type Props = { currentGrade: Grade };

/** Progressive vetting (ADR-005): each step earns a higher trust tier. */
export function VettingCard({ currentGrade }: Props) {
  const vetting = useWorkerVetting();
  const submitIdPhoto = useSubmitIdPhoto();
  const submitPoliceClearance = useSubmitPoliceClearance();
  const [vettingFeedback, setVettingFeedback] = useState<string | null>(null);
  const [vettingError, setVettingError] = useState<string | null>(null);
  const currentGradeRank = GRADE_ORDER[currentGrade];

  const report: VettingReport = {
    clear: () => {
      setVettingError(null);
      setVettingFeedback(null);
    },
    done: setVettingFeedback,
    failed: (failure, fallback) =>
      setVettingError(failure instanceof Error ? failure.message : fallback),
  };

  return (
    <section className="card stack" style={{ gap: 14 }} aria-labelledby="acc-vetting-title">
      <div className="row row--between">
        <div>
          <h2 id="acc-vetting-title" style={{ fontSize: 15, fontWeight: 700 }}>
            Vetting &amp; trust tier
          </h2>
          <div className="meta meta--secondary" style={{ marginTop: 2 }}>
            Current tier: <strong>{gradeLabel(currentGrade)}</strong> — higher tiers rank first for
            jobs
          </div>
        </div>
        <span className={isVerifiedGrade(currentGrade) ? "badge badge--emerald" : "badge"}>
          {gradeLabel(currentGrade)}
        </span>
      </div>

      {/* 5-Stage Tier Progression */}
      <div className="chip-list" style={{ gap: 6 }}>
        {GRADE_TIERS.map((tier, index) => {
          const unlocked = index <= currentGradeRank;
          return (
            <span
              key={tier.grade}
              className={unlocked ? "tag tag--verified" : "tag"}
              title={tier.requirement}
            >
              {unlocked && <Icon name="check" size={12} strokeWidth={2.4} />}
              {tier.shortLabel}
            </span>
          );
        })}
      </div>

      <DocumentStep
        title="1. National ID check (ID checked tier)"
        icon="shield"
        copy={idDocumentCopy(vetting.data)}
        submit={(url) => submitIdPhoto.mutateAsync({ id_photo_url: url })}
        isSubmitting={submitIdPhoto.isPending}
        messages={{
          sent: "ID photo sent. The Maritcho team will check it; your badge appears once it's approved.",
          uploadFailed: "Could not upload ID photo.",
          submitFailed: "Could not submit ID verification.",
        }}
        report={report}
      />
      <DocumentStep
        title="Police Clearance (Verification badge)"
        icon="fileText"
        copy={policeClearanceCopy(vetting.data)}
        submit={(url) => submitPoliceClearance.mutateAsync({ police_clearance_url: url })}
        isSubmitting={submitPoliceClearance.isPending}
        messages={{
          sent: "Certificate sent. The Maritcho team will check it; the Police Cleared badge appears once it's approved.",
          uploadFailed: "Could not upload Police Clearance photo.",
          submitFailed: "Could not submit Police Clearance.",
        }}
        report={report}
      />
      <ReferencesStep report={report} />
      <WorkPhotosCard />
      <VouchStep
        canVouchForPeers={currentGrade === "JOURNEYMAN" || currentGrade === "EXPERT"}
        report={report}
      />

      {vettingFeedback && (
        <p className="meta text-emerald" role="status">
          {vettingFeedback}
        </p>
      )}
      {vettingError && (
        <p className="field-error" role="alert">
          {vettingError}
        </p>
      )}
    </section>
  );
}
