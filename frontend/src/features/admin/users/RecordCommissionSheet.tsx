"use client";

import { useState, type FormEvent } from "react";

import { Sheet } from "@/components/ui/Sheet";
import { parseAmount } from "@/core/format/money-input";
import { useDecision } from "@/features/admin/api/queue";

type Kind = "PAYMENT" | "WAIVER" | "CORRECTION";

const KINDS: readonly { value: Kind; label: string; noteLabel: string }[] = [
  { value: "PAYMENT", label: "They paid", noteLabel: "EcoCash reference" },
  { value: "WAIVER", label: "Take some off", noteLabel: "Why? Only staff see this." },
  { value: "CORRECTION", label: "Add some back", noteLabel: "Why? Only staff see this." },
];

type Props = { userId: string; owed: number; onClose: () => void };

/** Writes down a payment, or changes what a worker owes. Lines can't be edited afterwards. */
export function RecordCommissionSheet({ userId, owed, onClose }: Props) {
  const record = useDecision(`/ops/billing/people/${encodeURIComponent(userId)}/commission`);
  const [kind, setKind] = useState<Kind>("PAYMENT");
  const [amount, setAmount] = useState(owed > 0 ? String(owed) : "");
  const [note, setNote] = useState("");
  const value = parseAmount(amount);
  const canSend = value !== null && note.trim().length >= 3 && !record.isPending;

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (canSend) {
      record.mutate({ kind, amount: value.toFixed(2), note: note.trim() }, { onSuccess: onClose });
    }
  }

  return (
    <Sheet title="Change what they owe" isOpen isFitContent onClose={onClose}>
      <form className="stack" style={{ gap: 14 }} onSubmit={handleSubmit}>
        <div className="chip-list" role="group" aria-label="What happened">
          {KINDS.map((option) => (
            <button
              key={option.value}
              type="button"
              className="filter-chip"
              aria-pressed={kind === option.value}
              onClick={() => setKind(option.value)}
            >
              {option.label}
            </button>
          ))}
        </div>
        <label className="field">
          <span className="field__label">Amount (US$)</span>
          <input
            className="input"
            inputMode="decimal"
            maxLength={9}
            value={amount}
            onChange={(event) => setAmount(event.target.value.replace(/[^\d.]/g, ""))}
          />
        </label>
        <label className="field">
          <span className="field__label">
            {KINDS.find((option) => option.value === kind)?.noteLabel}
          </span>
          <input
            className="input"
            maxLength={200}
            value={note}
            onChange={(event) => setNote(event.target.value)}
          />
        </label>
        <p className="meta">
          This can&apos;t be edited later. To undo a mistake, add the opposite line.
        </p>
        {record.isError && (
          <p className="field-error" role="alert">
            {record.error.message}
          </p>
        )}
        <button type="submit" className="btn btn--primary btn--block" disabled={!canSend}>
          {record.isPending ? "Saving…" : "Save"}
        </button>
      </form>
    </Sheet>
  );
}
