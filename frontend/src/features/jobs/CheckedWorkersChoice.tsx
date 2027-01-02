"use client";

import type { WorkerCheck } from "@/core/api/schemas";
import { canUsePremium, useMyBilling } from "@/features/billing/hooks";
import { PremiumNotice } from "@/features/billing/PremiumNotice";

const OPTIONS: readonly { value: WorkerCheck | null; label: string; hint: string }[] = [
  { value: null, label: "Anyone", hint: "Every worker with the right skill can answer." },
  { value: "ID", label: "ID checked", hint: "Only workers whose ID Maritcho has checked." },
  {
    value: "POLICE",
    label: "Police clearance",
    hint: "Only workers with a police clearance Maritcho has checked. Fewer workers have this.",
  },
];

type Props = { value: WorkerCheck | null; onChange: (value: WorkerCheck | null) => void };

/** Who may answer a job. Asking for checked workers is part of Premium (ADR-017). */
export function CheckedWorkersChoice({ value, onChange }: Props) {
  const billing = useMyBilling();
  const isLocked = !canUsePremium(billing.data);
  return (
    <fieldset className="card card--compact stack" style={{ margin: 0, gap: 10 }}>
      <legend className="visually-hidden">Who can answer?</legend>
      <div className="label" aria-hidden="true">
        Who can answer?
      </div>
      <div className="choice-grid">
        {OPTIONS.map((option) => (
          <button
            key={option.label}
            type="button"
            className="choice"
            aria-pressed={value === option.value}
            // Something chosen while on Premium can be kept or removed afterwards.
            disabled={isLocked && option.value !== null && option.value !== value}
            onClick={() => onChange(option.value)}
          >
            {option.label}
          </button>
        ))}
      </div>
      <p className="meta" style={{ lineHeight: 1.45 }}>
        {OPTIONS.find((option) => option.value === value)?.hint}
      </p>
      <PremiumNotice>Choosing only checked workers is part of Premium.</PremiumNotice>
    </fieldset>
  );
}
