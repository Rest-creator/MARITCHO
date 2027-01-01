"use client";

import { useState, type FormEvent } from "react";

import { Sheet } from "@/components/ui/Sheet";
import { useDecision } from "@/features/admin/api/queue";
import { plural } from "@/features/admin/shared/admin-format";

const MONTHS: readonly number[] = [1, 3, 6, 12];

type Props = { userId: string; onClose: () => void };

/** Switches Premium on, or makes it longer, after a payment arrives. */
export function AddPremiumSheet({ userId, onClose }: Props) {
  const add = useDecision(`/ops/billing/people/${encodeURIComponent(userId)}/premium`);
  const [months, setMonths] = useState(1);
  const [reference, setReference] = useState("");
  const canSend = reference.trim().length >= 3 && !add.isPending;

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (canSend) {
      add.mutate({ months: String(months), reference: reference.trim() }, { onSuccess: onClose });
    }
  }

  return (
    <Sheet title="Add Premium" isOpen isFitContent onClose={onClose}>
      <form className="stack" style={{ gap: 14 }} onSubmit={handleSubmit}>
        <div className="chip-list" role="group" aria-label="How long">
          {MONTHS.map((option) => (
            <button
              key={option}
              type="button"
              className="filter-chip"
              aria-pressed={months === option}
              onClick={() => setMonths(option)}
            >
              {plural(option, "month")}
            </button>
          ))}
        </div>
        <label className="field">
          <span className="field__label">EcoCash reference</span>
          <input
            className="input"
            maxLength={200}
            value={reference}
            onChange={(event) => setReference(event.target.value)}
          />
        </label>
        {add.isError && (
          <p className="field-error" role="alert">
            {add.error.message}
          </p>
        )}
        <button type="submit" className="btn btn--primary btn--block" disabled={!canSend}>
          {add.isPending ? "Saving…" : `Add ${plural(months, "month")}`}
        </button>
      </form>
    </Sheet>
  );
}
