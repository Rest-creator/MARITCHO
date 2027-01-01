"use client";

import type { PaymentMethod } from "@/core/api/schemas";

const METHODS: readonly { value: PaymentMethod; label: string }[] = [
  { value: "USD", label: "Cash (USD)" },
  { value: "ECOCASH", label: "EcoCash" },
];

type Props = { value: PaymentMethod; onChange: (method: PaymentMethod) => void };

/** How the client will pay the other person directly; Maritcho never takes the money (ADR-016). */
export function PaymentMethodPicker({ value, onChange }: Props) {
  return (
    <div className="field">
      <span className="field__label">How will you pay them?</span>
      <div className="segmented segmented--choice" role="group" aria-label="How will you pay them?">
        {METHODS.map((method) => (
          <button
            key={method.value}
            type="button"
            className="segmented__tab"
            aria-pressed={value === method.value}
            onClick={() => onChange(method.value)}
          >
            {method.label}
          </button>
        ))}
      </div>
    </div>
  );
}
