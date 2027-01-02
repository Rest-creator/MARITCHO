"use client";

import { useState, type FormEvent } from "react";

import { formatMoney } from "@/core/format/format";
import { parseAmount } from "@/core/format/money-input";
import { CommissionNote } from "@/features/billing/CommissionNote";
import { useSendCrewPrice } from "@/features/crews/hooks";

type Props = { orderId: string; commissionPercent: number | null | undefined };

/** The leader's price for the whole crew, after seeing the work. */
export function CrewPriceForm({ orderId, commissionPercent }: Props) {
  const send = useSendCrewPrice(orderId);
  const [work, setWork] = useState("");
  const [materials, setMaterials] = useState("0");
  const workAmount = parseAmount(work);
  const materialsAmount = materials.trim() === "" ? 0 : Number(materials);
  const areMaterialsValid = Number.isFinite(materialsAmount) && materialsAmount >= 0;
  const total = (workAmount ?? 0) + (areMaterialsValid ? materialsAmount : 0);
  const canSend = workAmount !== null && areMaterialsValid && !send.isPending;

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (canSend) {
      send.mutate({
        labor_amount: workAmount,
        materials_amount: Math.round(materialsAmount * 100) / 100,
      });
    }
  }

  return (
    <form className="card stack" onSubmit={handleSubmit}>
      <h2 className="section-title">Send the full price</h2>
      <p className="meta" style={{ lineHeight: 1.5 }}>
        See the work and agree the price with the client first. It covers the whole crew and
        can&apos;t be changed after you send it.
      </p>
      <div className="row" style={{ gap: 8 }}>
        {(
          [
            ["Work, whole crew", work, setWork],
            ["Materials", materials, setMaterials],
          ] as const
        ).map(([label, value, setValue]) => (
          <label key={label} className="field grow">
            <span className="field__label">{label}</span>
            <span className="input--affix input--money">
              <span className="input__prefix">$</span>
              <input
                aria-label={label}
                inputMode="decimal"
                maxLength={9}
                value={value}
                onChange={(event) => setValue(event.target.value.replace(/[^\d.]/g, ""))}
              />
            </span>
          </label>
        ))}
      </div>
      <CommissionNote percent={commissionPercent} price={total} />
      {send.error && (
        <p className="field-error" role="alert">
          {send.error.message}
        </p>
      )}
      <button type="submit" className="btn btn--primary" disabled={!canSend}>
        {send.isPending ? "Sending…" : `Send price · ${formatMoney(total)}`}
      </button>
    </form>
  );
}
